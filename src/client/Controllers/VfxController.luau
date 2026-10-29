--!strict
-- Shot visuals: muzzle flash, tracer, impact puff and bullet holes, for local
-- shots (immediately) and other players' replicated shots. Effects are pooled
-- client-only parts under the camera, so they never replicate or block rays.
-- Flipbook textures, sounds and per-material impacts come with the polish pass.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Weapons = require(Shared.Config.Weapons)
local CameraController = require(script.Parent.CameraController)
local ViewmodelController = require(script.Parent.ViewmodelController)
local WeaponController = require(script.Parent.WeaponController)

type Fade = { startedAt: number, duration: number, from: number }

local TRACER_TIME = 0.07
local FLASH_TIME = 0.05
local PUFF_TIME = 0.14
local FLASH_COLOR = Color3.fromRGB(255, 196, 110)
local DUST_COLOR = Color3.fromRGB(196, 186, 168)
local BLOOD_COLOR = Color3.fromRGB(120, 12, 12)

local player = Players.LocalPlayer
local folder = Instance.new("Folder")
folder.Name = "AG_Vfx"

local fades: { [BasePart]: Fade } = {}
local pools: { [string]: { parts: { BasePart }, next: number } } = {}

local normalParams = RaycastParams.new()
normalParams.FilterType = Enum.RaycastFilterType.Exclude

local VfxController = { priority = 60 }

local function newPart(shape: Enum.PartType, color: Color3, material: Enum.Material): Part
	local part = Instance.new("Part")
	part.Shape = shape
	part.Color = color
	part.Material = material
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	part.Parent = folder
	return part
end

local function definePool(name: string, size: number, make: () -> BasePart)
	local parts = table.create(size)
	for i = 1, size do
		parts[i] = make()
	end
	pools[name] = { parts = parts, next = 1 }
end

-- Round-robin: the oldest effect is recycled when the pool is full.
local function take(name: string): BasePart
	local pool = pools[name]
	local part = pool.parts[pool.next]
	pool.next = pool.next % #pool.parts + 1
	return part
end

local function fade(part: BasePart, from: number, duration: number)
	part.Transparency = from
	fades[part] = { startedAt = os.clock(), duration = duration, from = from }
	local light = part:FindFirstChildOfClass("PointLight")
	if light then
		light.Enabled = true
	end
end

local function updateFades()
	local now = os.clock()
	for part, entry in fades do
		local alpha = (now - entry.startedAt) / entry.duration
		if alpha >= 1 then
			part.Transparency = 1
			fades[part] = nil
			local light = part:FindFirstChildOfClass("PointLight")
			if light then
				light.Enabled = false
			end
		else
			part.Transparency = entry.from + (1 - entry.from) * alpha
		end
	end
end

local function isCharacterPart(part: Instance): boolean
	local model = part:FindFirstAncestorOfClass("Model")
	return model ~= nil and model:FindFirstChildOfClass("Humanoid") ~= nil
end

local function toolMuzzle(character: Model?): Vector3?
	local tool = character and character:FindFirstChildOfClass("Tool")
	local handle = tool and tool:FindFirstChild("Handle")
	local attachment = handle and handle:FindFirstChild("Muzzle")
	return if attachment and attachment:IsA("Attachment") then attachment.WorldPosition else nil
end

local function muzzleFlash(position: Vector3)
	local flash = take("Flash")
	flash.Size = Vector3.one * (0.35 + math.random() * 0.2)
	flash.CFrame = CFrame.new(position)
	fade(flash, 0.15, FLASH_TIME)
end

local function tracer(from: Vector3, to: Vector3)
	local length = (to - from).Magnitude
	if length < 0.5 then
		return
	end
	local part = take("Tracer")
	part.Size = Vector3.new(0.05, 0.05, length)
	part.CFrame = CFrame.lookAt(from, to) * CFrame.new(0, 0, -length / 2)
	fade(part, 0.3, TRACER_TIME)
end

local function impact(position: Vector3, normal: Vector3?, hitPart: BasePart?, hitCharacter: boolean)
	local puff = take("Puff")
	puff.Color = if hitCharacter then BLOOD_COLOR else DUST_COLOR
	puff.Size = Vector3.one * (if hitCharacter then 0.45 else 0.3)
	puff.CFrame = CFrame.new(position)
	fade(puff, 0.2, PUFF_TIME)

	-- Holes only on static geometry; they'd float off anything that moves.
	if normal and hitPart and hitPart.Anchored and not hitCharacter then
		local hole = take("Hole")
		hole.CFrame = CFrame.lookAlong(position + normal * 0.012, normal) * CFrame.Angles(0, math.pi / 2, 0)
		hole.Transparency = 0.05
	end
end

local function onLocalShot(_def: Weapons.WeaponDef, endPoint: Vector3, result: RaycastResult?)
	local muzzle = ViewmodelController.getMuzzlePosition()
		or toolMuzzle(player.Character)
		or CameraController.getEyePosition()
	muzzleFlash(muzzle)
	tracer(muzzle, endPoint)
	if result then
		impact(result.Position, result.Normal, result.Instance, isCharacterPart(result.Instance))
	end
end

local function onRemoteShot(shot: Types.ShotReplication)
	local muzzle = toolMuzzle(shot.shooter.Character) or shot.origin
	muzzleFlash(muzzle)
	tracer(muzzle, shot.endPoint)

	-- The server only relays the end point; probe it locally for a surface normal.
	local direction = shot.endPoint - shot.origin
	if direction.Magnitude < 0.1 then
		return
	end
	local camera = Workspace.CurrentCamera
	normalParams.FilterDescendantsInstances = { folder, camera :: Instance }
	local probe = Workspace:Raycast(shot.endPoint - direction.Unit * 0.5, direction.Unit, normalParams)
	if probe then
		impact(probe.Position, probe.Normal, probe.Instance, shot.hitCharacter)
	elseif shot.hitCharacter then
		impact(shot.endPoint, nil, nil, true)
	end
end

function VfxController.init()
	definePool("Flash", 8, function(): BasePart
		local part = newPart(Enum.PartType.Ball, FLASH_COLOR, Enum.Material.Neon)
		local light = Instance.new("PointLight")
		light.Color = FLASH_COLOR
		light.Brightness = 4
		light.Range = 10
		light.Shadows = false
		light.Enabled = false
		light.Parent = part
		return part
	end)
	definePool("Tracer", 24, function(): BasePart
		return newPart(Enum.PartType.Block, Color3.fromRGB(255, 226, 170), Enum.Material.Neon)
	end)
	definePool("Puff", 16, function(): BasePart
		return newPart(Enum.PartType.Ball, DUST_COLOR, Enum.Material.SmoothPlastic)
	end)
	definePool("Hole", 60, function(): BasePart
		local hole = newPart(Enum.PartType.Cylinder, Color3.fromRGB(18, 18, 18), Enum.Material.SmoothPlastic)
		hole.Size = Vector3.new(0.02, 0.2, 0.2)
		return hole
	end)

	WeaponController.Fired:Connect(onLocalShot)
	Net.ShotFired:onClient(onRemoteShot)
end

function VfxController.start()
	folder.Parent = Workspace.CurrentCamera
	RunService.RenderStepped:Connect(updateFades)
end

return VfxController
