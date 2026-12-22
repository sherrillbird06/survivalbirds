--!strict
-- Shot visuals for local shots (immediately) and replicated player/NPC shots: a muzzle
-- flash and smoke, a short streak of tracer, and an impact that depends on what was hit
-- (Config/Effects): dust and chips, sparks, splinters or dirt, with a mark left on the
-- surface. Bodies spray and leave blood on the floor and on any wall behind them.
-- Particles come from one hidden part; marks and streaks are pooled client-only parts
-- under the camera, so they never replicate or block rays.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Effects = require(Shared.Config.Effects)
local Weapons = require(Shared.Config.Weapons)
local MeleeFeel = require(Shared.Util.MeleeFeel)
local CameraController = require(script.Parent.CameraController)
local SoundController = require(script.Parent.SoundController)
local ViewmodelController = require(script.Parent.ViewmodelController)
local WeaponController = require(script.Parent.WeaponController)

type Streak = { part: BasePart, position: Vector3, direction: Vector3, left: number }
type Pool = { parts: { BasePart }, next: number }

local TEX = Effects.TEXTURES
local TRACER = Effects.TRACER
local FLASH_LIGHT_TIME = 0.05

local player = Players.LocalPlayer
local folder = Instance.new("Folder")
folder.Name = "AG_Vfx"

local rng = Random.new()
local anchor: Attachment? = nil
local emitters: { [string]: ParticleEmitter } = {}
local light: PointLight? = nil
local lightOffAt = 0
local streaks: { Streak } = {}
local tracerPool: Pool = { parts = {}, next = 1 }
local holes: Pool = { parts = {}, next = 1 }
local bloods: Pool = { parts = {}, next = 1 }

local normalParams = RaycastParams.new()
normalParams.FilterType = Enum.RaycastFilterType.Exclude

local VfxController = { priority = 60 }

local function take(pool: Pool): BasePart
	local part = pool.parts[pool.next]
	pool.next = pool.next % #pool.parts + 1
	return part
end

local function range(low: number, high: number): NumberRange
	return NumberRange.new(low, high)
end

local function emitter(name: string, texture: string, properties: { [string]: any }): ParticleEmitter
	local made = Instance.new("ParticleEmitter")
	made.Name = name
	made.Texture = texture
	made.Rate = 0
	made.Enabled = false
	made.LightInfluence = 1
	made.Rotation = range(0, 360)
	made.RotSpeed = range(-60, 60)
	for key, value in properties do
		(made :: any)[key] = value
	end
	made.Parent = anchor
	emitters[name] = made
	return made
end

local function emit(name: string, count: number, color: Color3?)
	local made = emitters[name]
	if color then
		made.Color = ColorSequence.new(color)
	end
	made:Emit(count)
end

-- Points the emitters' +Y along `normal` at `position`.
local function aimAt(position: Vector3, normal: Vector3)
	local a = anchor
	if a then
		local side = if math.abs(normal.Y) < 0.9 then Vector3.yAxis else Vector3.xAxis
		local right = side:Cross(normal).Unit
		a.WorldCFrame = CFrame.fromMatrix(position, right, normal, right:Cross(normal))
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

local function muzzleFlash(position: Vector3, direction: Vector3, scale: number)
	aimAt(position, direction)
	emitters.Flash.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.5 * scale),
		NumberSequenceKeypoint.new(0.5, 1.2 * scale),
		NumberSequenceKeypoint.new(1, 0.2 * scale),
	})
	emit("Flash", 1)
	emit("Smoke", 1)
	local glow = light
	local a = anchor
	if glow and a then
		glow.Enabled = true
		lightOffAt = os.clock() + FLASH_LIGHT_TIME
	end
end

-- A short bright streak that flies to where the round went, instead of a beam that
-- joins the gun to the target. Close shots don't get one: it would cross the camera.
local function tracer(from: Vector3, to: Vector3)
	local offset = to - from
	local length = offset.Magnitude
	if length < TRACER.minDistance then
		return
	end
	local part = take(tracerPool)
	part.Size = Vector3.new(TRACER.width, TRACER.width, TRACER.length)
	part.Transparency = TRACER.transparency
	local direction = offset / length
	table.insert(streaks, {
		part = part,
		position = from + direction * TRACER.startAhead,
		direction = direction,
		left = length - TRACER.startAhead,
	})
end

local function updateStreaks(dt: number)
	for index = #streaks, 1, -1 do
		local streak = streaks[index]
		local step = TRACER.speed * dt
		streak.position += streak.direction * step
		streak.left -= step
		if streak.left <= 0 then
			streak.part.Transparency = 1
			table.remove(streaks, index)
		else
			streak.part.CFrame = CFrame.lookAlong(streak.position, streak.direction)
		end
	end
	if light and light.Enabled and os.clock() > lightOffAt then
		light.Enabled = false
	end
end

-- Lays a pooled flat mark on a surface, turned at random.
local function mark(pool: Pool, position: Vector3, normal: Vector3, size: number, texture: string?)
	local part = take(pool)
	part.Size = Vector3.new(size, 0.02, size)
	local side = if math.abs(normal.Y) < 0.9 then Vector3.yAxis else Vector3.xAxis
	local right = side:Cross(normal).Unit
	local frame = CFrame.fromMatrix(position + normal * 0.03, right, normal, right:Cross(normal))
	part.CFrame = frame * CFrame.Angles(0, rng:NextNumber(0, math.pi * 2), 0)
	local decal = part:FindFirstChildOfClass("Decal")
	if decal then
		if texture then
			decal.Texture = texture
		end
		decal.Transparency = 0
	end
end

local function canMark(part: Instance): boolean
	return part:IsA("Terrain") or (part:IsA("BasePart") and part.Anchored)
end

local function bloodAt(position: Vector3, normal: Vector3, size: number)
	local texture = if rng:NextNumber() < 0.5 then TEX.blood1 else TEX.blood2
	mark(bloods, position, normal, size, texture)
end

-- Blood from a body hit: on the floor beneath it and, if one's close, the wall behind it.
local function bloodSpatter(position: Vector3, direction: Vector3)
	local camera = Workspace.CurrentCamera
	normalParams.FilterDescendantsInstances = { folder, camera :: Instance, player.Character :: Instance }
	local floor = Workspace:Raycast(position, -Vector3.yAxis * 8, normalParams)
	if floor and canMark(floor.Instance) and not isCharacterPart(floor.Instance) then
		bloodAt(floor.Position, floor.Normal, rng:NextNumber(1.6, 3))
	end
	local wall = Workspace:Raycast(position, direction * Effects.BLOOD_WALL_REACH, normalParams)
	if wall and canMark(wall.Instance) and not isCharacterPart(wall.Instance) then
		bloodAt(wall.Position, wall.Normal, rng:NextNumber(1.8, 3.4))
	end
end

local function impact(
	position: Vector3,
	normal: Vector3,
	direction: Vector3,
	material: Enum.Material?,
	hitPart: Instance?,
	hitCharacter: boolean
)
	aimAt(position, normal)
	if hitCharacter then
		emit("Dust", 4, Effects.BLOOD_MIST)
		emit("Chips", 5, Effects.BLOOD_MIST)
		bloodSpatter(position, direction)
		return
	end
	local surface = Effects.surfaceOf(material)
	local look = Effects.SURFACES[surface]
	if look.dust > 0 then
		emit("Dust", look.dust, look.color)
	end
	if look.chips > 0 then
		emit("Chips", look.chips, look.chipColor)
	end
	if look.sparks > 0 then
		emit("Sparks", look.sparks)
	end
	if hitPart and canMark(hitPart) then
		mark(holes, position, normal, look.markSize, if surface == "Metal" then TEX.holeMetal else TEX.hole)
	end
	SoundController.impact(position, surface)
end

-- A melee blow landing: off a body, a few dark drops thrown along the swing; off anything else,
-- its dust and chips, and off metal sparks, more of either the heavier the hit (MeleeFeel). It
-- leaves no mark: those are bullet holes. MeleeController calls it and sounds it.
function VfxController.blow(
	position: Vector3,
	normal: Vector3,
	sweep: Vector3, -- the way the blow travels
	material: Enum.Material?,
	hitBody: boolean,
	hitStop: number
)
	if hitBody then
		local along = sweep + normal * 0.5
		aimAt(position, if along.Magnitude > 0.1 then along.Unit else normal)
		emit("Dust", 1, Effects.BLOOD_MIST)
		emit("Chips", MeleeFeel.drops(hitStop), Effects.BLOOD_MIST)
		bloodSpatter(position, sweep)
		return
	end
	aimAt(position, normal)
	local look = Effects.SURFACES[Effects.surfaceOf(material)]
	if look.dust > 0 then
		emit("Dust", look.dust, look.color)
	end
	if look.chips > 0 then
		emit("Chips", look.chips, look.chipColor)
	end
	if look.sparks > 0 then
		emit("Sparks", MeleeFeel.sparks(hitStop))
	end
end

-- The server only relays where a shot ended: what it struck there, from a short cast on this client.
function VfxController.probe(shot: Types.ShotReplication): RaycastResult?
	local offset = shot.endPoint - shot.origin
	if offset.Magnitude < 0.1 then
		return nil
	end
	local direction = offset.Unit
	normalParams.FilterDescendantsInstances = { folder, Workspace.CurrentCamera :: Instance }
	return Workspace:Raycast(shot.endPoint - direction * 0.5, direction, normalParams)
end

local function onLocalShot(def: Weapons.WeaponDef, endPoint: Vector3, result: RaycastResult?)
	if def.melee then
		return -- MeleeController's
	end
	local muzzle = ViewmodelController.getMuzzlePosition()
		or toolMuzzle(player.Character)
		or CameraController.getEyePosition()
	local offset = endPoint - muzzle
	local direction = if offset.Magnitude > 0.1 then offset.Unit else Vector3.zAxis
	muzzleFlash(muzzle, direction, if def.class == "Pistol" then 0.75 else 1)
	tracer(muzzle, endPoint)
	if result then
		impact(
			result.Position,
			result.Normal,
			direction,
			result.Material,
			result.Instance,
			isCharacterPart(result.Instance)
		)
	end
end

local function onRemoteShot(shot: Types.ShotReplication)
	local def = Weapons.get(shot.weaponId)
	if def and def.melee then
		return -- MeleeController's
	end
	local muzzle = toolMuzzle(shot.shooter) or shot.origin
	local offset = shot.endPoint - shot.origin
	if offset.Magnitude < 0.1 then
		return
	end
	local direction = offset.Unit
	muzzleFlash(muzzle, direction, if def and def.class == "Pistol" then 0.75 else 1)
	tracer(muzzle, shot.endPoint)

	local probe = VfxController.probe(shot)
	if probe then
		impact(probe.Position, probe.Normal, direction, probe.Material, probe.Instance, shot.hitCharacter)
	elseif shot.hitCharacter then
		impact(shot.endPoint, -direction, direction, nil, nil, true)
	end
end

local function hiddenPart(name: string, color: Color3, material: Enum.Material): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Color = color
	part.Material = material
	part.Transparency = 1
	part.Parent = folder
	return part
end

local function markPool(pool: Pool, name: string, count: number, texture: string)
	for index = 1, count do
		local part = hiddenPart(name, Color3.new(), Enum.Material.SmoothPlastic)
		part.Size = Vector3.new(0.1, 0.02, 0.1)
		part.CFrame = CFrame.new(0, -500, 0)
		local decal = Instance.new("Decal")
		decal.Face = Enum.NormalId.Top
		decal.Texture = texture
		decal.Transparency = 1
		decal.Parent = part
		pool.parts[index] = part
	end
end

function VfxController.init()
	local base = hiddenPart("Host", Color3.new(), Enum.Material.SmoothPlastic)
	base.Size = Vector3.one * 0.1
	base.CFrame = CFrame.new(0, -500, 0)
	local at = Instance.new("Attachment")
	at.Parent = base
	anchor = at

	local glow = Instance.new("PointLight")
	glow.Color = Color3.fromRGB(255, 196, 110)
	glow.Brightness = 1.8
	glow.Range = 9
	glow.Shadows = false
	glow.Enabled = false
	glow.Parent = at
	light = glow

	emitter("Flash", TEX.flash, {
		Lifetime = range(0.04, 0.06),
		Speed = range(0, 0),
		LightEmission = 1,
		LightInfluence = 0,
		Brightness = 2,
	})
	emitter("Smoke", TEX.smoke, {
		Lifetime = range(0.5, 0.9),
		Speed = range(0.8, 2.2),
		Drag = 3,
		Acceleration = Vector3.yAxis * 1.4,
		Size = NumberSequence.new(0.25, 1.5),
		Transparency = NumberSequence.new(0.78, 1),
		Color = ColorSequence.new(Color3.fromRGB(190, 190, 186)),
	})
	emitter("Dust", TEX.smoke, {
		Lifetime = range(0.3, 0.65),
		Speed = range(3, 8),
		Drag = 7,
		SpreadAngle = Vector2.new(32, 32),
		Acceleration = -Vector3.yAxis * 3,
		Size = NumberSequence.new(0.2, 1.3),
		Transparency = NumberSequence.new(0.35, 1),
	})
	emitter("Chips", TEX.chip, {
		Lifetime = range(0.25, 0.55),
		Speed = range(10, 22),
		SpreadAngle = Vector2.new(42, 42),
		Acceleration = -Vector3.yAxis * 60,
		Size = NumberSequence.new(0.1),
		RotSpeed = range(-500, 500),
	})
	emitter("Sparks", TEX.spark, {
		Lifetime = range(0.08, 0.22),
		Speed = range(18, 40),
		SpreadAngle = Vector2.new(48, 48),
		Acceleration = -Vector3.yAxis * 70,
		Size = NumberSequence.new(0.09, 0),
		Orientation = Enum.ParticleOrientation.VelocityParallel,
		LightEmission = 1,
		LightInfluence = 0,
		Brightness = 3,
		Rotation = range(0, 0),
		RotSpeed = range(0, 0),
	})

	for index = 1, TRACER.pool do
		local part = hiddenPart("Tracer", TRACER.color, Enum.Material.Neon)
		part.CFrame = CFrame.new(0, -500, 0)
		tracerPool.parts[index] = part
	end
	markPool(holes, "Hole", Effects.HOLE_POOL, TEX.hole)
	markPool(bloods, "Blood", Effects.BLOOD_POOL, TEX.blood1)

	WeaponController.Fired:Connect(onLocalShot)
	Net.ShotFired:onClient(onRemoteShot)
end

function VfxController.start()
	folder.Parent = Workspace.CurrentCamera
	RunService.RenderStepped:Connect(function(dt: number)
		debug.profilebegin("AG_Vfx")
		updateStreaks(dt)
		debug.profileend()
	end)
end

return VfxController
