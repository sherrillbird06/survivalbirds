--!strict
-- Shot visuals for local shots (immediately) and replicated player/NPC shots: a muzzle
-- flash and smoke, a short streak of tracer, and an impact that depends on what was hit
-- (Config/Effects): dust and chips, sparks, splinters or dirt, with a mark left on the
-- surface. Bodies spray and leave blood on the floor and on any wall behind them.
-- Particles come from small pools of emitter sets, so a shot's flash stays at the muzzle while its
-- impact plays where it landed (emitting takes the attachment's place at the end of the frame); marks and streaks are pooled client-only parts
-- under the camera, so they never replicate or block rays.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local CombatConfig = require(Shared.Config.Combat)
local Effects = require(Shared.Config.Effects)
local Weapons = require(Shared.Config.Weapons)
local MeleeFeel = require(Shared.Util.MeleeFeel)
local WeaponModel = require(Shared.Util.WeaponModel)
local CameraController = require(script.Parent.CameraController)
local SoundController = require(script.Parent.SoundController)
local ViewmodelController = require(script.Parent.ViewmodelController)
local WeaponController = require(script.Parent.WeaponController)

type Streak = { part: BasePart, position: Vector3, direction: Vector3, left: number }
type Rig = { at: Attachment, emitters: { [string]: ParticleEmitter }, light: PointLight?, offAt: number }
type Rigs = { list: { Rig }, next: number }
type Pool = { parts: { BasePart }, next: number }

local TEX = Effects.TEXTURES
local TRACER = Effects.TRACER
local FLASH = Effects.FLASH
local BLOOD = Effects.BLOOD
local OWN_BODY = 3.5 -- studs: a body hit this near your middle is your own
local MUZZLES = 6 -- shots whose flashes can be on screen at once
local IMPACTS = 16 -- enough that dust still in the air is never recoloured by a later hit

local player = Players.LocalPlayer
local folder = Instance.new("Folder")
folder.Name = "AG_Vfx"

local rng = Random.new()
local muzzles: Rigs = { list = {}, next = 1 }
local impacts: Rigs = { list = {}, next = 1 }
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

local function emitter(rig: Rig, name: string, texture: string, properties: { [string]: any })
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
	made.Parent = rig.at
	rig.emitters[name] = made
end

local function emit(rig: Rig, name: string, count: number, color: Color3?)
	local made = rig.emitters[name]
	if color then
		made.Color = ColorSequence.new(color)
	end
	made:Emit(count)
end

-- The next emitter set, its +Y along `normal` at `position`.
local function rigAt(rigs: Rigs, position: Vector3, normal: Vector3): Rig
	local rig = rigs.list[rigs.next]
	rigs.next = rigs.next % #rigs.list + 1
	local side = if math.abs(normal.Y) < 0.9 then Vector3.yAxis else Vector3.xAxis
	local right = side:Cross(normal).Unit
	rig.at.WorldCFrame = CFrame.fromMatrix(position, right, normal, right:Cross(normal))
	return rig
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

local function pulse(size: number): NumberSequence
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, size * 0.7),
		NumberSequenceKeypoint.new(0.4, size),
		NumberSequenceKeypoint.new(1, size * 0.2),
	})
end

local function muzzleFlash(position: Vector3, direction: Vector3, flash: Weapons.Flash)
	local rig = rigAt(muzzles, position, direction)
	rig.emitters.Core.Size = pulse(FLASH.core * flash.size)
	rig.emitters.Tongue.Size = pulse(FLASH.tongue * flash.size)
	rig.emitters.Glow.Size = pulse(FLASH.glow * flash.size)
	emit(rig, "Glow", 1)
	emit(rig, "Core", 2)
	emit(rig, "Tongue", 3)
	emit(rig, "Sparks", flash.sparks)
	emit(rig, "Smoke", flash.smoke)
	local glow = rig.light
	if glow then
		glow.Enabled = true
		rig.offAt = os.clock() + FLASH.lightSeconds
	end
end

-- What this gun throws from its muzzle in these hands (a scrap gun's is dirtier).
local function flashOf(def: Weapons.WeaponDef?, shooter: Model?): Weapons.Flash
	local flash = def and Weapons.feel(def, WeaponModel.lookOf(shooter, def.id)).flash
	return flash or FLASH.default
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
	local now = os.clock()
	for _, rig in muzzles.list do
		if rig.light and rig.light.Enabled and now > rig.offAt then
			rig.light.Enabled = false
		end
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

-- One big mark with small flecks scattered round it.
local function splash(hit: RaycastResult, size: NumberRange)
	if not canMark(hit.Instance) or isCharacterPart(hit.Instance) then
		return
	end
	bloodAt(hit.Position, hit.Normal, rng:NextNumber(size.Min, size.Max))
	for _ = 1, BLOOD.flecks do
		local off = rng:NextUnitVector() * rng:NextNumber(0.5, 1) * BLOOD.scatter
		local over = hit.Position + off - hit.Normal * off:Dot(hit.Normal) + hit.Normal * 0.5
		-- only where the surface goes on: never floating past an edge
		local under = Workspace:Raycast(over, -hit.Normal, normalParams)
		if under and canMark(under.Instance) and not isCharacterPart(under.Instance) then
			bloodAt(under.Position, under.Normal, rng:NextNumber(BLOOD.fleck.Min, BLOOD.fleck.Max))
		end
	end
end

-- Blood from a body hit: on the floor beneath it and, if one's close, the wall behind it.
-- Nobody's body counts as a surface: the rays would stop on the one that was hit.
local function bloodSpatter(position: Vector3, direction: Vector3)
	local ignored: { Instance } = CollectionService:GetTagged(CombatConfig.COMBATANT_TAG)
	table.insert(ignored, folder)
	table.insert(ignored, Workspace.CurrentCamera :: Instance)
	if player.Character then
		table.insert(ignored, player.Character)
	end
	normalParams.FilterDescendantsInstances = ignored
	local floor = Workspace:Raycast(position, -Vector3.yAxis * 8, normalParams)
	if floor then
		splash(floor, BLOOD.floor)
	end
	local wall = Workspace:Raycast(position, direction * Effects.BLOOD_WALL_REACH, normalParams)
	if wall then
		splash(wall, BLOOD.wall)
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
	local own = player.Character
	if hitCharacter and own and (own:GetPivot().Position - position).Magnitude < OWN_BODY then
		bloodSpatter(position, direction) -- your own wound: no spray across the camera behind you
		return
	end
	local rig = rigAt(impacts, position, if hitCharacter then direction else normal)
	if hitCharacter then
		emit(rig, "Dust", BLOOD.mist, Effects.BLOOD_MIST)
		emit(rig, "Chips", BLOOD.drops, Effects.BLOOD_MIST)
		emit(rig, "Spray", BLOOD.spray)
		bloodSpatter(position, direction)
		return
	end
	local surface = Effects.surfaceOf(material)
	local look = Effects.SURFACES[surface]
	if look.dust > 0 then
		emit(rig, "Dust", look.dust, look.color)
	end
	if look.chips > 0 then
		emit(rig, "Chips", look.chips, look.chipColor)
	end
	if look.sparks > 0 then
		emit(rig, "Sparks", look.sparks)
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
		local struck = rigAt(impacts, position, if along.Magnitude > 0.1 then along.Unit else normal)
		emit(struck, "Dust", 1, Effects.BLOOD_MIST)
		emit(struck, "Chips", MeleeFeel.drops(hitStop), Effects.BLOOD_MIST)
		bloodSpatter(position, sweep)
		return
	end
	local rig = rigAt(impacts, position, normal)
	local look = Effects.SURFACES[Effects.surfaceOf(material)]
	if look.dust > 0 then
		emit(rig, "Dust", look.dust, look.color)
	end
	if look.chips > 0 then
		emit(rig, "Chips", look.chips, look.chipColor)
	end
	if look.sparks > 0 then
		emit(rig, "Sparks", MeleeFeel.sparks(hitStop))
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
	-- the way the round went, from the eye: a muzzle poking past something close would point back
	local offset = endPoint - CameraController.getEyePosition()
	local direction = if offset.Magnitude > 0.1 then offset.Unit else Vector3.zAxis
	muzzleFlash(muzzle, direction, flashOf(def, player.Character))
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
	muzzleFlash(muzzle, direction, flashOf(def, shot.shooter))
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

local function newRig(rigs: Rigs, base: BasePart): Rig
	local at = Instance.new("Attachment")
	at.Parent = base
	local rig: Rig = { at = at, emitters = {}, light = nil, offAt = 0 }
	table.insert(rigs.list, rig)
	return rig
end

local function muzzleRig(base: BasePart)
	local rig = newRig(muzzles, base)
	local glow = Instance.new("PointLight")
	glow.Color = FLASH.light
	glow.Brightness = FLASH.lightBrightness
	glow.Range = FLASH.lightRange
	glow.Shadows = false
	glow.Enabled = false
	glow.Parent = rig.at
	rig.light = glow

	-- light caught in the gas and dust round the muzzle
	emitter(rig, "Glow", TEX.smoke, {
		Lifetime = range(0.05, 0.07),
		Speed = range(0, 0),
		Color = ColorSequence.new(FLASH.flame),
		Transparency = NumberSequence.new(0.8, 1),
		LightEmission = 1,
		LightInfluence = 0,
	})
	-- burning gas in torn, tumbling puffs, so no two flashes have the same shape
	emitter(rig, "Tongue", TEX.smoke, {
		Lifetime = range(0.03, 0.07),
		Speed = range(4, 22),
		SpreadAngle = Vector2.new(35, 35),
		RotSpeed = range(-200, 200),
		Squash = NumberSequence.new(0.5),
		Color = ColorSequence.new(FLASH.gas, FLASH.flame),
		Transparency = NumberSequence.new(0.3, 1),
		LightEmission = 1,
		LightInfluence = 0,
		Brightness = 1.8,
	})
	emitter(rig, "Core", TEX.smoke, {
		Lifetime = range(0.03, 0.05),
		Speed = range(0, 6),
		SpreadAngle = Vector2.new(20, 20),
		Squash = NumberSequence.new(0.25),
		Color = ColorSequence.new(FLASH.hot, FLASH.flame),
		Transparency = NumberSequence.new(0.2, 0.7),
		LightEmission = 1,
		LightInfluence = 0,
		Brightness = 1.7,
	})
	-- fine burning grains thrown ahead of the muzzle, slowed by the air
	emitter(rig, "Sparks", TEX.spark, {
		Lifetime = range(0.06, 0.2),
		Speed = range(16, 46),
		Drag = 6,
		SpreadAngle = Vector2.new(22, 22),
		Acceleration = -Vector3.yAxis * 14,
		Size = NumberSequence.new(0.045, 0.01),
		Squash = NumberSequence.new(1),
		Orientation = Enum.ParticleOrientation.VelocityParallel,
		Color = ColorSequence.new(FLASH.flame, FLASH.ember),
		LightEmission = 1,
		LightInfluence = 0,
		Brightness = 4,
		Rotation = range(0, 0),
		RotSpeed = range(0, 0),
	})
	emitter(rig, "Smoke", TEX.smoke, {
		Lifetime = range(0.5, 0.9),
		Speed = range(0.8, 2.2),
		Drag = 3,
		Acceleration = Vector3.yAxis * 1.4,
		Size = NumberSequence.new(0.25, 1.7),
		Transparency = NumberSequence.new(0.7, 1),
		Color = ColorSequence.new(Color3.fromRGB(190, 190, 186)),
	})
end

local function impactRig(base: BasePart)
	local rig = newRig(impacts, base)
	emitter(rig, "Dust", TEX.smoke, {
		Lifetime = range(0.3, 0.65),
		Speed = range(3, 8),
		Drag = 7,
		SpreadAngle = Vector2.new(32, 32),
		Acceleration = -Vector3.yAxis * 3,
		Size = NumberSequence.new(0.2, 1.3),
		Transparency = NumberSequence.new(0.35, 1),
	})
	emitter(rig, "Chips", TEX.chip, {
		Lifetime = range(0.25, 0.55),
		Speed = range(10, 22),
		SpreadAngle = Vector2.new(42, 42),
		Acceleration = -Vector3.yAxis * 60,
		Size = NumberSequence.new(0.1),
		RotSpeed = range(-500, 500),
	})
	emitter(rig, "Sparks", TEX.spark, {
		Lifetime = range(0.08, 0.24),
		Speed = range(18, 44),
		SpreadAngle = Vector2.new(52, 52),
		Acceleration = -Vector3.yAxis * 70,
		Size = NumberSequence.new(0.12, 0),
		Squash = NumberSequence.new(1.2),
		Orientation = Enum.ParticleOrientation.VelocityParallel,
		LightEmission = 1,
		LightInfluence = 0,
		Brightness = 4,
		Rotation = range(0, 0),
		RotSpeed = range(0, 0),
	})
	-- thrown on out of the body the way the round was going
	emitter(rig, "Spray", TEX.chip, {
		Lifetime = range(0.2, 0.5),
		Speed = range(9, 26),
		SpreadAngle = Vector2.new(20, 20),
		Drag = 2,
		Acceleration = -Vector3.yAxis * 45,
		Size = NumberSequence.new(0.16, 0.05),
		Squash = NumberSequence.new(1),
		Orientation = Enum.ParticleOrientation.VelocityParallel,
		Color = ColorSequence.new(Effects.BLOOD_MIST),
		Rotation = range(0, 0),
		RotSpeed = range(0, 0),
	})
end

function VfxController.init()
	local base = hiddenPart("Host", Color3.new(), Enum.Material.SmoothPlastic)
	base.Size = Vector3.one * 0.1
	base.CFrame = CFrame.new(0, -500, 0)
	for _ = 1, MUZZLES do
		muzzleRig(base)
	end
	for _ = 1, IMPACTS do
		impactRig(base)
	end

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
