--!strict
-- Plays the authored weapon animations in Config/Clips on the local character: a reload or a jam
-- clear when the server starts one (fitted to its length), a shot when a round goes. Played on
-- the character's own Animator, they replicate to every other player. A weapon with no clips
-- set does nothing here and keeps the procedural pose.
--
-- The guard (melee): raising it snaps the parry out over the held block (looped until it drops),
-- a parry landing beats the deflect over it, a hit on it the blocked shove; being parried or
-- having the guard broken throws the recoil, fitted to the stun left.
--
-- Drawing a blade plays its draw out of the holster (fitted to the draw's action). The Body clips
-- go with no weapon: the watch raised, held and lowered with WatchController, and the gas mask
-- put on or taken off when the server says so (MaskSwap, MaskSwapAt; AppearanceService), with the
-- left hand alone while a weapon is in the right. The vault, the mantle, the dive roll and the
-- slide play over their move (MovementController.ActionStarted), fitted to its length. A blow
-- landing (CombatService's HitSeq) jolts or reels the trunk; the hold-F interactions play through
-- ClipController.playInteract (InteractController).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Clips = require(Shared.Config.Clips)
local Weapons = require(Shared.Config.Weapons)
local MeleeConfig = require(Shared.Config.Melee)
local Actions = require(Shared.Config.Actions)
local SwingTiming = require(Shared.Util.SwingTiming)
local WeaponController = require(script.Parent.WeaponController)
local CameraController = require(script.Parent.CameraController)
local GuardController = require(script.Parent.GuardController)
local WatchController = require(script.Parent.WatchController)
local MovementController = require(script.Parent.MovementController)

type WeaponDef = Weapons.WeaponDef

local player = Players.LocalPlayer
-- loaded tracks for the weapon in hand, by clip name
local tracks: { [string]: AnimationTrack } = {}
local loadedFor: string? = nil
-- the guard as last shown, and the stun the recoil was last played for
local guardShown = false
local stunSeen: number? = nil

-- the Body clips, loaded on the character's Animator whatever is in hand
local bodyTracks: { [string]: AnimationTrack } = {}
local bodyFor: Animator? = nil
local watchShown = false
local maskSeen: unknown = nil
local HANDOFF = 0.06 -- the watch's raise hands over to its hold this close to its end

local GUARD_HELD = { "Block", "Parry", "Deflect", "Blocked" }
local RECOIL_MIN = 0.4 -- a stun caught late still gets a readable recoil
local BEAT_OF: { [string]: string } = { Parried = "Deflect", Blocked = "Blocked" }

local ClipController = { priority = 64 }

local function animator(): Animator?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return humanoid and humanoid:FindFirstChildOfClass("Animator")
end

local function stopAll(fade: number)
	for _, track in tracks do
		track:Stop(fade)
	end
end

local function unload()
	stopAll(Clips.FADE_OUT)
	for _, track in tracks do
		track:Destroy()
	end
	table.clear(tracks)
	loadedFor = nil
end

local function load(def: WeaponDef?)
	if def and loadedFor == def.id then
		return
	end
	unload()
	local set = if def then Clips.get(def.id) else nil
	local target = animator()
	if def == nil or set == nil or target == nil then
		return
	end
	loadedFor = def.id
	for name, id in set :: { [string]: string } do
		if id ~= "" then
			local animation = Instance.new("Animation")
			animation.Name = `{Clips.PREFIX}_{def.id}_{name}`
			animation.AnimationId = id
			local ok, track = pcall(function()
				return target:LoadAnimation(animation)
			end)
			if ok and track then
				track.Priority = Clips.PRIORITY_OF[name] or Clips.PRIORITY
				track.Looped = Clips.LOOPED[name] == true
				tracks[name] = track
			else
				warn(`[ClipController] couldn't load {def.id} {name} ({id})`)
			end
		end
	end
end

-- Speeds a just-started track up or down so it lasts `seconds`, less a `tail` (clip seconds) that
-- plays on after it (Clips.MOVE_TAIL).
local function fit(track: AnimationTrack, seconds: number?, tail: number?)
	if seconds and seconds > 0 then
		-- the length isn't known until the animation has loaded
		task.spawn(function()
			local waited = 0
			while track.Length <= 0 and waited < 1 do
				waited += task.wait()
			end
			if track.Length > 0 and track.IsPlaying then
				track:AdjustSpeed(math.max(track.Length - (tail or 0), 0.01) / seconds)
			end
		end)
	end
end

-- Plays a clip so it lasts `seconds` (or at its own speed without one), stopping every other
-- clip but `keep` (a guard beat plays over the held block).
local function play(name: string, fade: number, seconds: number?, keep: string?)
	local track: AnimationTrack? = tracks[name]
	if track == nil then
		return
	end
	for other, playing in tracks do
		if other ~= name and other ~= keep then
			playing:Stop(fade)
		end
	end
	track:Stop(0)
	track:Play(fade)
	fit(track, seconds)
end

-- An M1's clip played over its wind-up (Util/SwingTiming): drawn back to the chamber, held
-- there, cut through at the clip's own speed, then the follow-through. Each segment sets the
-- track's speed on schedule; a newer swing, or any clip that stops this one, ends the schedule.
local swingToken = 0
local function playSwing(def: WeaponDef, kind: number)
	local name = `Swing{kind}`
	local track: AnimationTrack? = tracks[name]
	if track == nil then
		return
	end
	play(name, Clips.FIRE_FADE, nil)
	swingToken += 1
	local token = swingToken
	local clip = 60 / def.rpm
	local startedAt = os.clock()
	task.spawn(function()
		local waited = 0
		while track.Length <= 0 and waited < 1 do
			waited += task.wait()
		end
		if track.Length <= 0 then
			return
		end
		local due = startedAt
		for index, segment in SwingTiming.segments(def.id, clip) do
			local wait = due - os.clock()
			if wait > 0 then
				task.wait(wait)
			end
			if token ~= swingToken or not track.IsPlaying then
				return
			end
			if index == 2 then
				track.TimePosition = segment.from * track.Length -- the hold sits exactly on the chamber
			end
			if segment.seconds > 0 then
				track:AdjustSpeed((segment.to - segment.from) * track.Length / segment.seconds)
			end
			due += segment.seconds
		end
	end)
end

local function loadBody(): boolean
	local target = animator()
	if target == nil then
		return false
	end
	if bodyFor == target then
		return true
	end
	for _, track in bodyTracks do
		track:Destroy()
	end
	table.clear(bodyTracks)
	bodyFor = target
	for name, id in Clips.BODY do
		-- the run and crouch-walk loops are GaitController's
		if id ~= "" and not Clips.isGaitLoop(name) then
			local animation = Instance.new("Animation")
			animation.Name = `{Clips.PREFIX}_Body_{name}`
			animation.AnimationId = id
			local ok, track = pcall(function()
				return target:LoadAnimation(animation)
			end)
			if ok and track then
				track.Priority = Clips.PRIORITY_OF[name] or Clips.PRIORITY
				track.Looped = Clips.LOOPED[name] == true
				bodyTracks[name] = track
			else
				warn(`[ClipController] couldn't load Body {name} ({id})`)
			end
		end
	end
	return true
end

local function playBody(name: string, fade: number, seconds: number?)
	local track: AnimationTrack? = bodyTracks[name]
	if track then
		track:Stop(0)
		track:Play(fade)
		fit(track, seconds, Clips.MOVE_TAIL[name])
	end
end

local function stopBody(name: string, fade: number)
	local track: AnimationTrack? = bodyTracks[name]
	if track then
		track:Stop(fade)
	end
end

-- Each frame: a blow landing on this character (CombatService bumps HitSeq): a light jolt, or a
-- reeling step back for a hard one. The pose layer's flinch kicks the body on top.
local hitSeen: unknown = nil
local function stepHit()
	local character = player.Character
	if character == nil then
		return
	end
	local seq = character:GetAttribute("HitSeq")
	if seq == hitSeen then
		return
	end
	hitSeen = seq
	if type(seq) ~= "number" or not loadBody() then
		return
	end
	local power = character:GetAttribute("HitPower")
	local heavy = type(power) == "number" and power >= Clips.HIT_HEAVY_POWER
	stopBody(if heavy then "HitLight" else "HitHeavy", Clips.HIT_FADE)
	playBody(if heavy then "HitHeavy" else "HitLight", Clips.HIT_FADE)
end

-- Each frame: the watch up, held (the raise hands over to the hold as it ends) and down.
local function stepWatch()
	local raised = WatchController.isRaised()
	if not raised and not watchShown then
		return
	end
	if not loadBody() then
		return
	end
	local raise: AnimationTrack? = bodyTracks.WatchRaise
	local hold: AnimationTrack? = bodyTracks.WatchHold
	if raised and not watchShown then
		stopBody("WatchLower", Clips.FIRE_FADE)
		playBody("WatchRaise", Clips.FIRE_FADE)
	elseif watchShown and not raised then
		stopBody("WatchRaise", Clips.FIRE_FADE)
		stopBody("WatchHold", Clips.FIRE_FADE)
		playBody("WatchLower", Clips.FIRE_FADE)
	elseif hold and not hold.IsPlaying then
		local arrived = raise == nil
			or not raise.IsPlaying
			or (raise.Length > 0 and raise.TimePosition >= raise.Length - HANDOFF)
		if arrived then
			playBody("WatchHold", HANDOFF)
			stopBody("WatchRaise", HANDOFF)
		end
	end
	watchShown = raised
end

-- Each frame: a gun being put away (the server sets Holstering to the clip's time as it starts).
local holsterSeen: unknown = nil
local function stepHolster()
	local character = player.Character
	local seconds = if character then character:GetAttribute("Holstering") else nil
	if seconds == holsterSeen then
		return
	end
	holsterSeen = seconds
	if type(seconds) == "number" and tracks.Holster then
		play("Holster", Clips.FIRE_FADE, seconds)
	end
end

-- Each frame: a mask going on or coming off (the server stamps MaskSwapAt as it starts).
local function stepMask()
	local character = player.Character
	if character == nil then
		return
	end
	local at = character:GetAttribute("MaskSwapAt")
	if at == maskSeen then
		return
	end
	maskSeen = at
	if typeof(at) ~= "number" or not loadBody() then
		return
	end
	local on = character:GetAttribute("MaskSwap") == "On"
	local oneHand = WeaponController.getEquipped() ~= nil
	playBody(`{if on then "MaskOn" else "MaskOff"}{if oneHand then "OneHand" else ""}`, Clips.FIRE_FADE)
end

local function isPlaying(name: string): boolean
	local track: AnimationTrack? = tracks[name]
	return track ~= nil and track.IsPlaying
end

local function stopGuard(fade: number)
	for _, name in GUARD_HELD do
		local track = tracks[name]
		if track then
			track:Stop(fade)
		end
	end
end

-- The guard comes down: the parry's step played back to front (from where it is, if a quick tap
-- still has it going), so the lead foot lifts back to the stance instead of dragging over a fade.
local function lowerGuard()
	local parry: AnimationTrack? = tracks.Parry
	if parry == nil or parry.Length <= 0 then
		stopGuard(Clips.FADE_OUT)
		return
	end
	for _, name in GUARD_HELD do
		local track = tracks[name]
		if track and name ~= "Parry" then
			track:Stop(Clips.FIRE_FADE)
		end
	end
	if not parry.IsPlaying then
		parry:Play(Clips.FIRE_FADE)
		parry.TimePosition = parry.Length
	end
	parry:AdjustSpeed(-parry.Length / Clips.TIMES.Parry)
end

-- Each frame: the recoil when a new stun lands, the parry and the held block as the guard goes
-- up, and the guard's clips let go as it drops.
local function stepGuard()
	local character = player.Character
	local stunnedUntil = if character then character:GetAttribute("StunnedUntil") else nil
	local stunned = false
	if typeof(stunnedUntil) == "number" then
		local left = stunnedUntil - Workspace:GetServerTimeNow()
		stunned = left > 0
		if stunnedUntil ~= stunSeen then
			stunSeen = stunnedUntil
			if stunned then
				guardShown = false
				play("Recoil", Clips.HIT_FADE, math.max(left, RECOIL_MIN))
			end
		end
	else
		stunSeen = nil
	end
	local raised = GuardController.isRaised()
		and not stunned
		and (tracks :: { [string]: AnimationTrack? }).Block ~= nil
	if raised and not guardShown then
		play("Block", Clips.FADE_IN, nil)
		play("Parry", Clips.FIRE_FADE, Clips.TIMES.Parry, "Block")
	elseif guardShown and not raised then
		if stunned then
			stopGuard(Clips.FADE_OUT)
		else
			lowerGuard()
		end
	elseif raised and not isPlaying("Block") and not isPlaying("Recoil") then
		play("Block", Clips.FADE_IN, nil) -- a swing or the recoil cut it
	end
	guardShown = raised
end

-- Plays a hold-F interaction's Body clip (Config/Clips INTERACT, searchClip, doorClip) over `seconds`, or at
-- its own speed, and returns its track (for its markers), or nil with no clip uploaded.
function ClipController.playInteract(name: string, seconds: number?): AnimationTrack?
	if not loadBody() then
		return nil
	end
	local track: AnimationTrack? = bodyTracks[name]
	if track == nil then
		return nil
	end
	playBody(name, Clips.FADE_IN, seconds)
	return track
end

-- Lets an interaction's clip go (the hold let go or the prompt gone).
function ClipController.stopInteract(name: string)
	stopBody(name, Clips.FADE_OUT)
end

function ClipController.start()
	WeaponController.EquippedChanged:Connect(function(def: WeaponDef?)
		load(def)
		if def and tracks.Draw then
			-- drawn from where it rides, in the time its draw action takes (ActionController): a
			-- blade from its sheath or the club off the back, a rifle off the back, the pistol
			-- from the thigh
			local fromBack = if def.melee
				then MeleeConfig.setFor(def.id).sling.part == "UpperTorso"
				else def.class ~= "Pistol"
			local action =
				Actions.get(if fromBack then "DrawBack" elseif def.melee then "DrawSheath" else "DrawHip")
			play("Draw", Clips.FIRE_FADE, if action then action.duration else nil)
		end
	end)
	WeaponController.ReloadStarted:Connect(function(def: WeaponDef, clearing: boolean, seconds: number)
		load(def)
		play(if clearing then "Clear" else "Reload", Clips.FADE_IN, seconds)
	end)
	WeaponController.ReloadStopped:Connect(function()
		for _, name in { "Reload", "Clear" } do
			local track = tracks[name]
			if track and track.IsPlaying then
				track:Stop(Clips.FADE_IN)
			end
		end
	end)
	WeaponController.Swung:Connect(function(def: WeaponDef, kind: number)
		load(def)
		if kind == 5 then
			play("Critical", Clips.FIRE_FADE, MeleeConfig.setFor(def.id).crit.duration)
		else
			playSwing(def, kind)
		end
	end)
	WeaponController.Fired:Connect(function(def: WeaponDef)
		load(def)
		if CameraController.isAiming() then
			play("FireAim", Clips.FIRE_FADE, nil)
		else
			play("Fire", Clips.FIRE_FADE, nil)
		end
	end)
	MovementController.ActionStarted:Connect(function(move: string, seconds: number)
		local clip = Clips.forMove(move, WeaponController.getEquipped() ~= nil)
		if clip and loadBody() then
			playBody(clip, Clips.FIRE_FADE, seconds)
		end
	end)
	GuardController.Result.Event:Connect(function(kind: string)
		local beat = BEAT_OF[kind] -- a broken guard reels instead (the stun's recoil)
		if beat and guardShown then
			play(beat, Clips.HIT_FADE, Clips.TIMES[beat], "Block")
		end
	end)
	-- The frame a move the gait loop picks up from ends, its clip lets go (playing its tail) as
	-- quickly as GaitController brings the loop in where its feet are (both on RenderStepped).
	local moveSeen: string? = nil
	local function stepMoveOut()
		local state = MovementController.getState()
		if state == moveSeen then
			return
		end
		local ended = moveSeen
		moveSeen = state
		local track = if ended and Clips.GAIT_ENTRY[ended] then bodyTracks[ended] else nil
		if track and track.IsPlaying then
			track:Stop(Clips.MOVE_OUT_FADE)
		end
	end
	local function profiledClip()
		stepMoveOut()
		stepGuard()
		stepWatch()
		stepMask()
		stepHolster()
		stepHit()
	end
	RunService.RenderStepped:Connect(function()
		debug.profilebegin("AG_Clip")
		profiledClip()
		debug.profileend()
	end)
	local function spawned(character: Model)
		maskSeen = character:GetAttribute("MaskSwapAt") -- a respawn's issued mask just appears
		hitSeen = character:GetAttribute("HitSeq")
	end
	player.CharacterAdded:Connect(function(character: Model)
		table.clear(tracks) -- the old Animator went with the old character
		loadedFor = nil
		guardShown = false
		stunSeen = nil
		table.clear(bodyTracks)
		bodyFor = nil
		watchShown = false
		spawned(character)
	end)
	if player.Character then
		spawned(player.Character)
	end
end

return ClipController
