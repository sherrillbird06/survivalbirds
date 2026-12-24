--!strict
-- Plays Config/Audio on game events, so nothing is timed by guesswork: shots when a shot
-- happens (in layers, for the guns that have them: Guns), the case landing after it's thrown, a weapon's reload laid over its reload
-- time, a melee weapon's own whoosh and blows (Blows, from MeleeController), a step per stride walked on what's underfoot, a growl when a
-- creature winds up. Being hit makes no sound of its own, and nor does dying (owner, 2026-12-10).
-- World sounds come from a pool of positioned emitters, your own from the camera.
-- Wearing the mask outside, you hear yourself breathe in it and the world comes through muffled
-- (Audio.MASK_*), as in Metro: everything here plays through the "World" sound group, whose
-- equalizer cuts the highs while the mask is in use; the breath is in a group of its own.

local CollectionService = game:GetService("CollectionService")
local ContentProvider = game:GetService("ContentProvider")
local MaterialService = game:GetService("MaterialService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Audio = require(Shared.Config.Audio)
local Map = require(Shared.Config.Map)
local CombatConfig = require(Shared.Config.Combat)
local Clips = require(Shared.Config.Clips)
local Effects = require(Shared.Config.Effects)
local ClipSounds = require(Shared.Util.ClipSounds)
local Weapons = require(Shared.Config.Weapons)
local WeaponController = require(script.Parent.WeaponController)
local CameraController = require(script.Parent.CameraController)
local GunSound = require(Shared.Util.GunSound)
local MeleeFeel = require(Shared.Util.MeleeFeel)
local ShotTail = require(Shared.Util.ShotTail)
local Blows = require(script.Blows)
local Guns = require(script.Guns)
local Tail = require(script.Tail)

type Emitter = { attachment: Attachment, sound: Sound }
type Walker = { last: Vector3, walked: number }

local POOL_SIZE = 28
local NEAR = 8 -- studs: world sounds play at full volume this close, then roll off
local SURFACE_SOUND: { [string]: string } = {
	Concrete = "Hit_Concrete",
	Metal = "Hit_Metal",
	Wood = "Hit_Wood",
	Dirt = "Hit_Dirt",
}
-- How a reload sounds, for a gun whose clips don't voice it (ClipSounds.handled). A whole
-- recording, started `offset` seconds in and played at `speed`, so
-- its mag-out, mag-in and bolt land through the weapon's reload time; or steps at set points
-- (0..1) through it. Keyed by weapon id, then by class.
type ReloadPlan = { clip: string?, offset: number?, speed: number?, steps: { { at: number, name: string } }? }
local RELOADS: { [string]: ReloadPlan } = {
	K91Rifle = {
		steps = {
			{ at = 0.02, name = "Bolt_Open" },
			{ at = 0.22, name = "Bolt_Insert" },
			{ at = 0.5, name = "Bolt_Insert" },
			{ at = 0.86, name = "Bolt_Close" },
		},
	},
	Rifle = { clip = "Rifle_Reload", offset = 0.4, speed = 1.1 },
	Pistol = { clip = "Pistol_Reload", offset = 0, speed = 1 },
}
local SLIDE_HOME = 0.3 -- after a magazine seats in a gun held open, its slide is dropped
local BOLT_DELAY = 0.35 -- after a bolt-action shot, the bolt is worked
local SOFT_FLOORS: { [Enum.Material]: boolean } = {
	[Enum.Material.Grass] = true,
	[Enum.Material.LeafyGrass] = true,
	[Enum.Material.Ground] = true,
	[Enum.Material.Mud] = true,
	[Enum.Material.Sand] = true,
	[Enum.Material.Fabric] = true,
	[Enum.Material.Carpet] = true,
}

local player = Players.LocalPlayer
local rng = Random.new()
local holder: Part? = nil
local emitters: { Emitter } = {}
local nextEmitter = 1
local localSounds: { [string]: Sound } = {}
local walkers: { [Model]: Walker } = setmetatable({}, { __mode = "k" }) :: any
local tracked: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any
-- bodies whose bolt gun still holds the case of the round it fired
local spent: { [Model]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local slideBack: { [string]: string } = {} -- your guns held open on an empty magazine, by their look (lookOf)
local lastPick: { [Audio.Sound]: number } = {}
local reloadStep = 1
local reloadClip: string? = nil
local worldGroup: SoundGroup
local muffle: EqualizerSoundEffect
local breath: Sound

local SoundController = { priority = 40 }

local function pickId(def: Audio.Sound): string?
	if #def.ids == 0 then
		return nil
	end
	local index = MeleeFeel.variant(#def.ids, lastPick[def], rng:NextNumber()) -- never the same twice running
	lastPick[def] = index
	return def.ids[index]
end

local function pitchOf(def: Audio.Sound): number
	local spread = def.pitch or 0
	return (def.speed or 1) * (1 + rng:NextNumber(-spread, spread))
end

-- The world's sounds go through this group, so the gas mask muffles them (WeatherController's too).
function SoundController.group(): SoundGroup
	return worldGroup
end

-- Your own sound: no position, always full and clear. Returns the recording and speed it played.
function SoundController.play(name: string): (string?, number)
	local def = Audio.SOUNDS[name]
	local id = def and pickId(def)
	if id == nil then
		return nil, 1
	end
	local existing: Sound? = localSounds[name]
	local sound: Sound
	if existing then
		sound = existing
	else
		sound = Instance.new("Sound")
		sound.Name = name
		sound.SoundGroup = worldGroup
		sound.Parent = SoundService
		localSounds[name] = sound
	end
	local speed = pitchOf(def)
	sound.SoundId = id
	sound.Volume = def.volume
	sound.PlaybackSpeed = speed
	sound.TimePosition = 0
	sound:Play()
	return id, speed
end

-- A sound out in the world. Returns the recording and speed it played.
function SoundController.playAt(name: string, position: Vector3): (string?, number)
	local def = Audio.SOUNDS[name]
	local camera = Workspace.CurrentCamera
	if def == nil or #emitters == 0 then
		return nil, 1
	end
	if camera and (camera.CFrame.Position - position).Magnitude > (def.rollOff or 120) then
		return nil, 1 -- out of earshot: don't take an emitter from something you can hear
	end
	local id = pickId(def)
	if id == nil then
		return nil, 1
	end
	local emitter = emitters[nextEmitter]
	nextEmitter = nextEmitter % #emitters + 1
	emitter.attachment.WorldPosition = position
	local sound = emitter.sound
	local speed = pitchOf(def)
	sound.SoundId = id
	sound.Volume = def.volume
	sound.PlaybackSpeed = speed
	sound.RollOffMaxDistance = def.rollOff or 120
	sound.TimePosition = 0
	sound:Play()
	return id, speed
end

-- A melee weapon's own sound (Config/Audio MELEE): your own with no position.
function SoundController.blow(weaponId: string, kind: string, position: Vector3?)
	Blows.play(weaponId, kind, position)
end

function SoundController.impact(position: Vector3, surface: string)
	SoundController.playAt(SURFACE_SOUND[surface], position)
end

local function fireSound(def: Weapons.WeaponDef): string
	if def.id == "K91Rifle" then
		return "Longrifle_Fire"
	end
	return if def.class == "Pistol" then "Pistol_Fire" else "Rifle_Fire"
end

-- What the shot's slap comes back off: how far the nearest wall is each way, level with the camera.
local wallParams = RaycastParams.new()
wallParams.FilterType = Enum.RaycastFilterType.Exclude
wallParams.RespectCanCollide = true
local function wallsAround(origin: Vector3): { number }
	wallParams.FilterDescendantsInstances = CollectionService:GetTagged(CombatConfig.COMBATANT_TAG)
	local walls: { number } = {}
	for _, way in { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis } do
		local hit = Workspace:Raycast(origin, way * Audio.GUN.slap.reach, wallParams)
		if hit then
			table.insert(walls, hit.Distance)
		end
	end
	return walls
end

-- The gun a body holds, where it isn't the weapon's own model (CombatService sets WeaponModel).
local function lookOf(model: Model?): string
	local look = model and model:GetAttribute("WeaponModel")
	return if type(look) == "string" then look else ""
end

-- Which set of layers this shot plays: the shooter's own look (the scrap guns) if it has
-- one, else the weapon's.
local function gunOf(weaponId: string, shooter: Model?): string
	local look = lookOf(shooter)
	if Guns.has(look) and Audio.GUNS[look].weapon == weaponId then
		return look
	end
	return weaponId
end

-- A layered gun's shot (Guns), with its report also rung through the space you're in (Tail).
local function layeredShot(gunId: string, at: Vector3?)
	local camera = Workspace.CurrentCamera
	local ear = if camera then camera.CFrame.Position else Vector3.zero
	local report: string?, speed: number
	local heard = Audio.GUN.ring
	if at then
		local distance = (ear - at).Magnitude
		report, speed = Guns.remote(gunId, at, distance)
		heard *= GunSound.loudness(distance) * GunSound.versions(distance)
	else
		report, speed = Guns.own(gunId, Tail.getSpace() or "Open", wallsAround(ear))
	end
	if report then
		Tail.play(report, heard, speed)
	end
end

-- A case thrown `thrown` seconds from now: it lands beside the body a moment later, by what's
-- underfoot. `size` is how it rings (Audio.Gun `case`).
local anyCases = false
for _, bank in Audio.CASINGS do
	anyCases = anyCases or #bank.ids > 0
end
local function throwCase(model: Model, thrown: number, size: number)
	if not anyCases then
		return
	end
	local casing = Audio.GUN.casing
	local root = model:FindFirstChild("HumanoidRootPart")
	local camera = Workspace.CurrentCamera
	if root == nil or not root:IsA("BasePart") or camera == nil then
		return
	end
	if (root.Position - camera.CFrame.Position).Magnitude > casing.reach then
		return
	end
	local from = root.Position + root.CFrame.RightVector * 2
	wallParams.FilterDescendantsInstances = CollectionService:GetTagged(CombatConfig.COMBATANT_TAG)
	local floor = Workspace:Raycast(from, -Vector3.yAxis * 12, wallParams)
	if floor then
		local fall = casing.fall + rng:NextNumber(-casing.spread, casing.spread)
		local surface = Effects.surfaceOf(floor.Material)
		local mine = model == Players.LocalPlayer.Character
		Guns.casing(surface, floor.Position, thrown + fall, size, mine)
	end
end

-- A bolt gun's bolt throws the last shot's case (a clip's BoltCycle or BoltOpen marker).
local function boltThrows(model: Model, marker: string)
	local thrown = Audio.GUN.casing.thrown[marker]
	if thrown and spent[model] then
		spent[model] = nil
		throwCase(model, thrown, 1)
	end
end

-- A shot, with its tail in the space you're in (Tail), and for a bolt-action, the bolt worked a
-- moment after.
local function shotSounds(def: Weapons.WeaponDef, at: Vector3?, shooter: Model?)
	local gun = Audio.GUNS[def.id]
	if gun and gun.bolt and shooter then
		spent[shooter] = true
	end
	if Guns.has(def.id) then
		layeredShot(gunOf(def.id, shooter), at)
		if gun and not gun.bolt and shooter then
			throwCase(shooter, 0, gun.case) -- after the shot, so it never takes a voice from it
		end
		return
	end
	local function play(name: string): (string?, number)
		if at then
			return SoundController.playAt(name, at)
		end
		return SoundController.play(name)
	end
	local fire = fireSound(def)
	local id, speed = play(fire)
	if id then
		local camera = Workspace.CurrentCamera
		local distance = if at and camera then (camera.CFrame.Position - at).Magnitude else 0
		Tail.play(id, ShotTail.gain(distance, NEAR, Audio.SOUNDS[fire].rollOff or 120), speed)
	end
	if def.id == "K91Rifle" and not ClipSounds.voiced(def.id, "Bolt") then
		task.delay(BOLT_DELAY, play, "Bolt_Cycle")
	end
end

-- A fresh magazine seated in a gun of yours held open: its slide is dropped a moment later.
local function dropSlide(weaponId: string)
	local look = slideBack[weaponId]
	slideBack[weaponId] = nil
	if look ~= lookOf(player.Character) or not ClipSounds.handled(weaponId) then
		return
	end
	task.delay(SLIDE_HOME, function()
		local def = WeaponController.getEquipped()
		if def and def.id == weaponId then
			SoundController.play(`{weaponId}_SlideHome`)
		end
	end)
end

-- A clip's sounds, from its own markers (Clips.MARKER_SOUNDS): your own unpositioned, anyone
-- else's at their body. Anything that isn't one of the game's clips is passed over at once. A
-- track played again before it stopped is already voiced.
local voiced: { [AnimationTrack]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local function voice(model: Model, animationTrack: AnimationTrack)
	local animation: Animation? = animationTrack.Animation
	if voiced[animationTrack] or animation == nil then
		return
	end
	local name = Clips.nameOf(animation.Name, animation.AnimationId)
	if Clips.clipNameOf(name) == nil then
		return
	end
	local weaponId = Clips.weaponOf(name)
	local gun = weaponId and Audio.GUNS[weaponId]
	if gun and not gun.bolt and string.find(name, "_Fire%w*$") then
		return -- a self-loader's shot: nothing in it to voice, up to 12 times a second
	end
	voiced[animationTrack] = true
	local connections: { RBXScriptConnection } = {}
	for _, marker in ClipSounds.MARKERS do
		table.insert(
			connections,
			animationTrack:GetMarkerReachedSignal(marker):Connect(function()
				local sound = ClipSounds.soundFor(marker, weaponId)
				boltThrows(model, marker)
				if weaponId and model == player.Character then
					if marker == "MagIn" then
						dropSlide(weaponId)
					elseif marker == "SlideBack" then
						slideBack[weaponId] = nil -- worked by hand
					end
				end
				if sound == nil then
					return
				elseif model == player.Character then
					SoundController.play(sound)
				else
					local root = model:FindFirstChild("HumanoidRootPart")
					if root and root:IsA("BasePart") then
						SoundController.playAt(sound, root.Position)
					end
				end
			end)
		)
	end
	animationTrack.Stopped:Once(function()
		voiced[animationTrack] = nil
		for _, connection in connections do
			connection:Disconnect()
		end
	end)
end

local function track(instance: Instance)
	if tracked[instance] or not instance:IsA("Model") then
		return
	end
	tracked[instance] = true
	local model = instance
	local function position(): Vector3?
		local root = model:FindFirstChild("HumanoidRootPart")
		return if root and root:IsA("BasePart") then root.Position else nil
	end
	task.spawn(function()
		-- the Creature attribute is set by the time the Humanoid is in
		if model:FindFirstChildOfClass("Humanoid") == nil then
			model:WaitForChild("Humanoid", 5)
		end
		local humanoid = model:FindFirstChildOfClass("Humanoid")
		local animator = humanoid
			and (humanoid:FindFirstChildOfClass("Animator") or humanoid:WaitForChild("Animator", 5))
		if animator and animator:IsA("Animator") then
			animator.AnimationPlayed:Connect(function(animationTrack: AnimationTrack)
				voice(model, animationTrack)
			end)
		end
		-- a creature growls as it winds up to strike (Agent / CreatureService set TellAt)
		if model:GetAttribute("Creature") ~= nil then
			model:GetAttributeChangedSignal("TellAt"):Connect(function()
				local at = position()
				if at and rng:NextNumber() < 0.7 then
					SoundController.playAt("Growl", at)
				end
			end)
		end
	end)
end

-- The space the camera is in, for the shots' tails: a roof overhead (anything solid within 40
-- studs straight up; leaves and other non-colliding dressing don't count) makes it enclosed.
local spaceParams = RaycastParams.new()
spaceParams.FilterType = Enum.RaycastFilterType.Exclude
spaceParams.RespectCanCollide = true
local ROOF_REACH = 40
local function stepSpace()
	local camera = Workspace.CurrentCamera
	if camera == nil then
		return
	end
	local at = camera.CFrame.Position
	spaceParams.FilterDescendantsInstances = CollectionService:GetTagged(CombatConfig.COMBATANT_TAG)
	local roofed = Workspace:Raycast(at, Vector3.yAxis * ROOF_REACH, spaceParams) ~= nil
	local district = Map.districtAt(at.X, at.Z)
	Tail.setSpace(ShotTail.space(Map.AREA, if district then district.style else nil, roofed))
end

local function stepFootsteps()
	local camera = Workspace.CurrentCamera
	if camera == nil then
		return
	end
	local origin = camera.CFrame.Position
	for _, instance in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
		if instance:IsA("Model") and instance:GetAttribute("Creature") == nil then
			local root = instance:FindFirstChild("HumanoidRootPart")
			local humanoid = instance:FindFirstChildOfClass("Humanoid")
			if
				root
				and root:IsA("BasePart")
				and humanoid
				and (root.Position - origin).Magnitude < Audio.STEP_RANGE
			then
				local walker = walkers[instance]
				if walker == nil then
					walker = { last = root.Position, walked = 0 }
					walkers[instance] = walker
				end
				if humanoid.FloorMaterial ~= Enum.Material.Air then
					local moved = root.Position - walker.last
					walker.walked += Vector3.new(moved.X, 0, moved.Z).Magnitude
					if walker.walked >= Audio.STRIDE then
						walker.walked = 0
						local name = if SOFT_FLOORS[humanoid.FloorMaterial] then "Step_Soft" else "Step_Hard"
						if instance == player.Character then
							SoundController.play(name)
						else
							SoundController.playAt(name, root.Position - Vector3.yAxis * 2.5)
						end
					end
				end
				walker.last = root.Position
			end
		end
	end
end

local function stepReload()
	local progress = WeaponController.getReloadProgress()
	local def = WeaponController.getEquipped()
	if progress == nil or def == nil then
		local clip = reloadClip and localSounds[reloadClip]
		if clip and clip.IsPlaying and progress == nil and def == nil then
			clip:Stop() -- put away mid-reload
		end
		reloadClip = nil
		reloadStep = 1
		return
	end
	local plan = RELOADS[def.id] or RELOADS[def.class]
	if plan == nil then
		return
	end
	if reloadStep == 1 and reloadClip == nil and plan.clip and not ClipSounds.handled(def.id) then
		reloadClip = plan.clip
		SoundController.play(plan.clip)
		local sound = localSounds[plan.clip]
		if sound then
			sound.TimePosition = plan.offset or 0
			sound.PlaybackSpeed = plan.speed or 1
		end
	end
	-- a reload clip that sounds its own steps from its markers leaves them to it
	local steps = if ClipSounds.voiced(def.id, "Reload") then nil else plan.steps
	local step = steps and steps[reloadStep]
	if step and progress >= step.at then
		reloadStep += 1
		SoundController.play(step.name)
	end
end

-- The mask in use (worn, outside clean air): breathing, faster when running or the filter is
-- nearly spent, and the world muffled.
local function stepMask()
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil then
		muffle.Enabled = false
		Tail.setMuffled(false)
		Blows.setMuffled(false)
		Guns.setMuffled(false)
		breath:Stop()
		return
	end
	local inUse = humanoid.Health > 0
		and character:GetAttribute("Masked") == true
		and character:GetAttribute("SafeAir") ~= true
	muffle.Enabled = inUse
	Tail.setMuffled(inUse)
	Blows.setMuffled(inUse)
	Guns.setMuffled(inUse)
	if not inUse then
		if breath.IsPlaying then
			breath:Stop()
		end
		return
	end
	if not breath.IsPlaying then
		breath:Play()
	end
	local left = character:GetAttribute("FilterLeft")
	local seconds = if type(left) == "number" then left else 0
	local root = character:FindFirstChild("HumanoidRootPart")
	local moving = if root and root:IsA("BasePart")
		then Vector3.new(root.AssemblyLinearVelocity.X, 0, root.AssemblyLinearVelocity.Z).Magnitude
		else 0
	-- the pace sets the breath: slow and even standing still, quicker walking, heavy and fast
	-- running; a spent filter makes it labour on top of that
	local pace = if moving > 14 then 0.42 elseif moving > 2 then 0.1 else -0.08
	local strain = pace + (if seconds < 30 then 0.2 else 0) + (if seconds <= 0 then 0.2 else 0)
	breath.PlaybackSpeed += ((1 + strain) - breath.PlaybackSpeed) * 0.04
	breath.Volume = Audio.MASK_BREATH.volume * (1 + math.max(0, strain) * 1.1)
end

function SoundController.init()
	worldGroup = Instance.new("SoundGroup")
	worldGroup.Name = "World"
	worldGroup.Parent = SoundService
	muffle = Instance.new("EqualizerSoundEffect")
	muffle.HighGain = Audio.MASK_MUFFLE.high
	muffle.MidGain = Audio.MASK_MUFFLE.mid
	muffle.LowGain = Audio.MASK_MUFFLE.low
	muffle.Enabled = false
	muffle.Parent = worldGroup
	Tail.init(Audio.MASK_MUFFLE)
	Blows.init(Audio.MASK_MUFFLE)
	Guns.init(Audio.MASK_MUFFLE)
	local maskGroup = Instance.new("SoundGroup")
	maskGroup.Name = "Mask"
	maskGroup.Parent = SoundService
	breath = Instance.new("Sound")
	breath.Name = "MaskBreath"
	breath.SoundId = Audio.MASK_BREATH.id
	breath.Volume = Audio.MASK_BREATH.volume
	breath.Looped = true
	breath.SoundGroup = maskGroup
	breath.Parent = SoundService

	local part = Instance.new("Part")
	part.Name = "AG_Sounds"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part.Size = Vector3.one * 0.1
	part.CFrame = CFrame.new(0, -500, 0)
	for index = 1, POOL_SIZE do
		local attachment = Instance.new("Attachment")
		attachment.Parent = part
		local sound = Instance.new("Sound")
		sound.RollOffMode = Enum.RollOffMode.InverseTapered
		sound.RollOffMinDistance = NEAR
		sound.SoundGroup = worldGroup
		sound.Parent = attachment
		emitters[index] = { attachment = attachment, sound = sound }
	end
	holder = part

	WeaponController.Fired:Connect(function(def: Weapons.WeaponDef)
		if def.melee then
			return -- MeleeController sounds the whoosh and the blow
		end
		shotSounds(def, nil, player.Character)
		local mag = WeaponController.getAmmo()
		local gun = Audio.GUNS[def.id]
		if gun and gun.bolt then
			return
		end
		if mag < Audio.GUN.low then
			SoundController.play("Low_Round")
		end
		slideBack[def.id] = nil
		if mag == 0 then
			-- a pistol's slide locks back on the last one; an AK's bolt just closes on nothing
			if SoundController.play(`{def.id}_SlideLock`) then
				slideBack[def.id] = lookOf(player.Character)
			elseif Audio.SOUNDS[`{def.id}_SlideLock`] or not Guns.has(def.id) then
				SoundController.play("Last_Round")
			end
		end
	end)
	player.CharacterAdded:Connect(function()
		table.clear(slideBack)
	end)
	WeaponController.DryFired:Connect(function()
		local def = WeaponController.getEquipped()
		local own = def and `{def.id}_Dry`
		SoundController.play(if own and Audio.SOUNDS[own] then own else "Dry_Click")
	end)
	WeaponController.EquippedChanged:Connect(function(def: Weapons.WeaponDef?)
		if def and not ClipSounds.voiced(def.id, "Draw") then
			SoundController.play("Draw")
		end
	end)
	Net.ShotFired:onClient(function(shot: Types.ShotReplication)
		local def = Weapons.get(shot.weaponId)
		if def and not def.melee then
			shotSounds(def, shot.origin, shot.shooter)
			if shot.hitCharacter then
				SoundController.playAt("Hit_Flesh", shot.endPoint) -- someone near you took a round
			end
		end
	end)
	-- Your hits, heard: a thud on a body, a crunch and a jolt on a head, the body dropping on a kill.
	-- A melee blow has already sounded as it landed (MeleeController).
	Net.HitConfirm:onClient(function(hit: Types.HitConfirm)
		local held = WeaponController.getEquipped()
		if not (held and held.melee) then
			if hit.headshot then
				SoundController.play("Hit_Head")
				CameraController.shake(0.06)
			elseif GunSound.farHit((CameraController.getEyePosition() - hit.position).Magnitude) then
				task.delay(Audio.FAR_HIT.wait, SoundController.play, "Hit_Far")
			else
				SoundController.play("Hit_Flesh")
			end
		end
		if hit.killed then
			task.delay(0.25, SoundController.playAt, "Kill_Fall", hit.position)
		end
	end)
end

-- District beds (Audio.BEDS): one looping Sound per bed, faded up for the district the
-- camera is in and down everywhere else. Styles that share a recording share the Sound.
local function startBeds()
	local byId: { [string]: Sound? } = {}
	local sounds: { Sound } = {}
	for _, bed in Audio.BEDS do
		if byId[bed.id] == nil then
			local sound = Instance.new("Sound")
			sound.Name = "Bed"
			sound.SoundId = bed.id
			sound.Volume = 0
			sound.Looped = true
			sound.SoundGroup = worldGroup
			sound.Parent = SoundService
			byId[bed.id] = sound
			table.insert(sounds, sound)
		end
	end
	local current: string? = nil
	task.spawn(function()
		while true do
			task.wait(1)
			local camera = Workspace.CurrentCamera
			local at = if camera then camera.CFrame.Position else Vector3.zero
			local district = Map.districtAt(at.X, at.Z)
			local style = if district then district.style else nil
			if style ~= current then
				current = style
				local bed = if style then Audio.BEDS[style] else nil
				for _, sound in sounds do
					local want = if bed and sound.SoundId == bed.id then bed.volume else 0
					if want > 0 and not sound.IsPlaying then
						sound:Play()
					end
					TweenService:Create(sound, TweenInfo.new(Audio.BED_FADE), { Volume = want }):Play()
				end
			end
		end
	end)
end

function SoundController.start()
	-- walls and effects are ready before you deploy, not white for the first few seconds
	task.spawn(function()
		local assets = ReplicatedStorage:FindFirstChild("Assets")
		ContentProvider:PreloadAsync({ MaterialService, assets or MaterialService })
	end)
	if holder then
		holder.Parent = Workspace.CurrentCamera
		Blows.start(Workspace.CurrentCamera)
		Guns.start(Workspace.CurrentCamera)
	end
	local ambience = Instance.new("Sound")
	ambience.Name = "Ambience"
	ambience.SoundId = Audio.AMBIENCE.id
	ambience.Volume = Audio.AMBIENCE.volume
	ambience.Looped = true
	ambience.SoundGroup = worldGroup
	ambience.Parent = SoundService
	ambience:Play()
	startBeds()

	local tag = CombatConfig.COMBATANT_TAG
	CollectionService:GetInstanceAddedSignal(tag):Connect(track)
	for _, instance in CollectionService:GetTagged(tag) do
		track(instance)
	end
	local last, lastSpace = 0, 0
	local function profiledSound()
		stepReload()
		stepMask()
		local now = os.clock()
		if now - last > 0.08 then
			last = now
			stepFootsteps()
		end
		if now - lastSpace > 0.25 then
			lastSpace = now
			stepSpace()
		end
	end
	RunService.Heartbeat:Connect(function()
		debug.profilebegin("AG_Sound")
		profiledSound()
		debug.profileend()
	end)
end

return SoundController
