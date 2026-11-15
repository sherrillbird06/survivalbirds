--!strict
-- Plays Config/Audio on game events, so nothing is timed by guesswork: shots when a shot
-- happens, reload clicks at set points through the reload, a death when a Humanoid dies,
-- a step per stride walked on what's underfoot. Being hit makes no sound of its own.
-- World sounds come from a pool of positioned emitters, your own from the camera.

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
local Weapons = require(Shared.Config.Weapons)
local WeaponController = require(script.Parent.WeaponController)

type Emitter = { attachment: Attachment, sound: Sound }
type Walker = { last: Vector3, walked: number }

local POOL_SIZE = 28
local SURFACE_SOUND: { [string]: string } = {
	Concrete = "Hit_Concrete",
	Metal = "Hit_Metal",
	Wood = "Hit_Wood",
	Dirt = "Hit_Dirt",
}
-- Reload clicks, by how far through the reload they land.
local RELOAD_STEPS = {
	{ at = 0.16, name = "Mag_Out" },
	{ at = 0.68, name = "Mag_In" },
	{ at = 0.88, name = "Bolt_Rack" },
}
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
local reloadStep = 1

local SoundController = { priority = 40 }

local function pickId(def: Audio.Sound): string?
	if #def.ids == 0 then
		return nil
	end
	return def.ids[rng:NextInteger(1, #def.ids)]
end

local function pitchOf(def: Audio.Sound): number
	local spread = def.pitch or 0
	return 1 + rng:NextNumber(-spread, spread)
end

-- Your own sound: no position, always full and clear.
function SoundController.play(name: string)
	local def = Audio.SOUNDS[name]
	local id = def and pickId(def)
	if id == nil then
		return
	end
	local existing: Sound? = localSounds[name]
	local sound: Sound
	if existing then
		sound = existing
	else
		sound = Instance.new("Sound")
		sound.Name = name
		sound.Parent = SoundService
		localSounds[name] = sound
	end
	sound.SoundId = id
	sound.Volume = def.volume
	sound.PlaybackSpeed = pitchOf(def)
	sound.TimePosition = 0
	sound:Play()
end

-- A sound out in the world.
function SoundController.playAt(name: string, position: Vector3)
	local def = Audio.SOUNDS[name]
	local id = def and pickId(def)
	if id == nil or #emitters == 0 then
		return
	end
	local emitter = emitters[nextEmitter]
	nextEmitter = nextEmitter % #emitters + 1
	emitter.attachment.WorldPosition = position
	local sound = emitter.sound
	sound.SoundId = id
	sound.Volume = def.volume
	sound.PlaybackSpeed = pitchOf(def)
	sound.RollOffMaxDistance = def.rollOff or 120
	sound.TimePosition = 0
	sound:Play()
end

function SoundController.impact(position: Vector3, surface: string)
	SoundController.playAt(SURFACE_SOUND[surface], position)
end

local function fireSound(def: Weapons.WeaponDef): string
	return if def.class == "Pistol" then "Pistol_Fire" else "Rifle_Fire"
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
		local humanoid = model:FindFirstChildOfClass("Humanoid") or model:WaitForChild("Humanoid", 5)
		if humanoid and humanoid:IsA("Humanoid") then
			humanoid.Died:Once(function()
				local at = position()
				if at and model:GetAttribute("Creature") == nil then
					SoundController.playAt("Death", at)
				end
			end)
		end
	end)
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
	if progress == nil then
		reloadStep = 1
		return
	end
	local step = RELOAD_STEPS[reloadStep]
	if step and progress >= step.at then
		reloadStep += 1
		SoundController.play(step.name)
	end
end

function SoundController.init()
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
		sound.RollOffMinDistance = 8
		sound.Parent = attachment
		emitters[index] = { attachment = attachment, sound = sound }
	end
	holder = part

	WeaponController.Fired:Connect(function(def: Weapons.WeaponDef)
		if def.melee then
			return -- a blade is quiet; what it hits makes the sound
		end
		SoundController.play(fireSound(def))
	end)
	WeaponController.DryFired:Connect(function()
		SoundController.play("Dry_Click")
	end)
	WeaponController.EquippedChanged:Connect(function(def: Weapons.WeaponDef?)
		if def then
			SoundController.play("Draw")
		end
	end)
	Net.ShotFired:onClient(function(shot: Types.ShotReplication)
		local def = Weapons.get(shot.weaponId)
		if def and not def.melee then
			SoundController.playAt(fireSound(def), shot.origin)
		end
	end)
	Net.HitConfirm:onClient(function()
		SoundController.play("Hitmarker")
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
	end
	local ambience = Instance.new("Sound")
	ambience.Name = "Ambience"
	ambience.SoundId = Audio.AMBIENCE.id
	ambience.Volume = Audio.AMBIENCE.volume
	ambience.Looped = true
	ambience.Parent = SoundService
	ambience:Play()
	startBeds()

	local tag = CombatConfig.COMBATANT_TAG
	CollectionService:GetInstanceAddedSignal(tag):Connect(track)
	for _, instance in CollectionService:GetTagged(tag) do
		track(instance)
	end
	local last = 0
	RunService.Heartbeat:Connect(function()
		stepReload()
		local now = os.clock()
		if now - last > 0.08 then
			last = now
			stepFootsteps()
		end
	end)
end

return SoundController
