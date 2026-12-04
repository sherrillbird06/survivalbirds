--!strict
-- Plays the authored weapon animations in Config/Clips on the local character: a reload or a jam
-- clear when the server starts one (fitted to its length), a shot when a round goes. Played on
-- the character's own Animator, they replicate to every other player. A weapon with no clips
-- set does nothing here and keeps the procedural pose.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Clips = require(Shared.Config.Clips)
local Weapons = require(Shared.Config.Weapons)
local MeleeConfig = require(Shared.Config.Melee)
local WeaponController = require(script.Parent.WeaponController)
local CameraController = require(script.Parent.CameraController)

type WeaponDef = Weapons.WeaponDef

local player = Players.LocalPlayer
-- loaded tracks for the weapon in hand, by clip name
local tracks: { [string]: AnimationTrack } = {}
local loadedFor: string? = nil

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
				track.Priority = Clips.PRIORITY
				track.Looped = false
				tracks[name] = track
			else
				warn(`[ClipController] couldn't load {def.id} {name} ({id})`)
			end
		end
	end
end

-- Plays a clip so it lasts `seconds` (or at its own speed without one).
local function play(name: string, fade: number, seconds: number?)
	local track: AnimationTrack? = tracks[name]
	if track == nil then
		return
	end
	for other, playing in tracks do
		if other ~= name then
			playing:Stop(fade)
		end
	end
	track:Stop(0)
	track:Play(fade)
	if seconds and seconds > 0 then
		-- the length isn't known until the animation has loaded
		task.spawn(function()
			local waited = 0
			while track.Length <= 0 and waited < 1 do
				waited += task.wait()
			end
			if track.Length > 0 and track.IsPlaying then
				track:AdjustSpeed(track.Length / seconds)
			end
		end)
	end
end

function ClipController.start()
	WeaponController.EquippedChanged:Connect(function(def: WeaponDef?)
		load(def)
	end)
	WeaponController.ReloadStarted:Connect(function(def: WeaponDef, clearing: boolean, seconds: number)
		load(def)
		play(if clearing then "Clear" else "Reload", Clips.FADE_IN, seconds)
	end)
	WeaponController.Swung:Connect(function(def: WeaponDef, kind: number)
		load(def)
		if kind == 5 then
			play("Critical", Clips.FIRE_FADE, MeleeConfig.setFor(def.id).crit.duration)
		else
			play(`Swing{kind}`, Clips.FIRE_FADE, 60 / def.rpm)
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
	player.CharacterAdded:Connect(function()
		table.clear(tracks) -- the old Animator went with the old character
		loadedFor = nil
	end)
end

return ClipController
