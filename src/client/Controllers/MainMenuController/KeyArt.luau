--!strict
-- Main menu key art (brief §7.1), staged live instead of painted: two
-- survivors in gas masks stand in a dark two-tone hallway facing an Ashjaw
-- silhouetted in a bright doorway at the far end. Fluorescent tubes (one
-- flickering), drifting dust and a slow camera drift give the "subtle animated
-- loop"; a desaturated grade and shallow focus give it a painterly feel.
-- Everything is client-only and removed when the player deploys.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Look = require(Shared.Util.Look)
local Pose = require(Shared.Util.Pose)
local AppearanceConfig = require(Shared.Config.Appearance)

export type Scene = { destroy: () -> () }

local ORIGIN = Vector3.new(0, 2600, 0)
local LENGTH = 72
local WIDTH = 24
local HEIGHT = 14
local DOOR = Vector3.new(10, 11, 0)

local KeyArt = {}

local function part(
	parent: Instance,
	size: Vector3,
	position: Vector3,
	color: Color3,
	material: Enum.Material
): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.Size = size
	p.Position = ORIGIN + position
	p.Color = color
	p.Material = material
	p.Parent = parent
	return p
end

local function survivor(parent: Instance, preset: string, position: Vector3, yaw: number): Model?
	local template = ReplicatedStorage:FindFirstChild("AG_Rigs")
	local base = template and template:FindFirstChild("Preview")
	if base == nil or not base:IsA("Model") then
		return nil
	end
	local rig = base:Clone()
	local root = rig:FindFirstChild("HumanoidRootPart") :: BasePart
	local humanoid = rig:FindFirstChildOfClass("Humanoid") :: Humanoid
	root.Anchored = true
	rig:PivotTo(
		CFrame.new(ORIGIN + position + Vector3.yAxis * (humanoid.HipHeight + root.Size.Y / 2))
			* CFrame.Angles(0, yaw, 0)
	)
	rig.Parent = parent
	local look = table.clone(AppearanceConfig.DEFAULT)
	for _, entry in AppearanceConfig.PRESETS do
		if entry.id == preset then
			for key, value in entry.look do
				look[key] = value
			end
		end
	end
	task.spawn(Look.apply, rig, look)
	return rig
end

-- The creature from the imported asset, placed by its bounds in the doorway.
local function creature(parent: Instance)
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local creatures = assets and assets:FindFirstChild("Creatures")
	local source = creatures and creatures:FindFirstChild("PackHunter")
	if source == nil or not source:IsA("Model") then
		return
	end
	local model = source:Clone()
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("BasePart") then
			descendant.Anchored = true
			descendant.CanCollide = false
		end
	end
	model.Parent = parent
	local box, size = model:GetBoundingBox()
	local target = ORIGIN + Vector3.new(0, size.Y / 2, -LENGTH - 2)
	model:TranslateBy(target - box.Position)
end

function KeyArt.build(): Scene
	local set = Instance.new("Model")
	set.Name = "AG_KeyArt"
	local mauve = Color3.fromRGB(62, 46, 54)
	local grey = Color3.fromRGB(104, 104, 102)
	local z = -LENGTH / 2
	part(
		set,
		Vector3.new(WIDTH, 1, LENGTH + 20),
		Vector3.new(0, -0.5, z),
		Color3.fromRGB(38, 38, 40),
		Enum.Material.Slate
	).Reflectance =
		0.06
	part(
		set,
		Vector3.new(WIDTH, 1, LENGTH + 20),
		Vector3.new(0, HEIGHT + 0.5, z),
		Color3.fromRGB(30, 30, 32),
		Enum.Material.Concrete
	)
	for _, side in { -1, 1 } do
		local x = side * (WIDTH / 2 + 0.5)
		part(set, Vector3.new(1, 5, LENGTH + 20), Vector3.new(x, 2.5, z), mauve, Enum.Material.SmoothPlastic)
		part(
			set,
			Vector3.new(1, HEIGHT - 5, LENGTH + 20),
			Vector3.new(x, 5 + (HEIGHT - 5) / 2, z),
			grey,
			Enum.Material.Concrete
		)
		for pz = 0, -LENGTH + 10, -20 do
			part(
				set,
				Vector3.new(2, HEIGHT, 2),
				Vector3.new(side * (WIDTH / 2 - 0.5), HEIGHT / 2, pz),
				grey,
				Enum.Material.Concrete
			)
		end
	end
	-- end wall with the doorway, and the blinding room beyond it
	local endZ = -LENGTH
	local sideWidth = (WIDTH - DOOR.X) / 2
	part(
		set,
		Vector3.new(sideWidth, HEIGHT, 1),
		Vector3.new(-(DOOR.X / 2 + sideWidth / 2), HEIGHT / 2, endZ),
		grey,
		Enum.Material.Concrete
	)
	part(
		set,
		Vector3.new(sideWidth, HEIGHT, 1),
		Vector3.new(DOOR.X / 2 + sideWidth / 2, HEIGHT / 2, endZ),
		grey,
		Enum.Material.Concrete
	)
	part(
		set,
		Vector3.new(DOOR.X, HEIGHT - DOOR.Y, 1),
		Vector3.new(0, DOOR.Y + (HEIGHT - DOOR.Y) / 2, endZ),
		grey,
		Enum.Material.Concrete
	)
	local glow = part(
		set,
		Vector3.new(WIDTH, HEIGHT + 6, 1),
		Vector3.new(0, HEIGHT / 2, endZ - 14),
		Color3.fromRGB(255, 238, 210),
		Enum.Material.Neon
	)
	local surface = Instance.new("SurfaceLight")
	surface.Face = Enum.NormalId.Front
	surface.Brightness = 6
	surface.Range = 60
	surface.Angle = 80
	surface.Color = Color3.fromRGB(255, 232, 200)
	surface.Parent = glow
	glow.CFrame = CFrame.lookAt(glow.Position, glow.Position + Vector3.zAxis)
	part(
		set,
		Vector3.new(WIDTH, 1, 16),
		Vector3.new(0, -0.5, endZ - 8),
		Color3.fromRGB(80, 78, 74),
		Enum.Material.Concrete
	)
	creature(set)

	-- fluorescent tubes; two dead, one flickering
	local flicker: { PointLight } = {}
	local index = 0
	for tz = -8, -LENGTH + 12, -20 do
		index += 1
		local tube = part(
			set,
			Vector3.new(1.2, 0.3, 7),
			Vector3.new(0, HEIGHT - 0.2, tz),
			Color3.fromRGB(205, 225, 235),
			Enum.Material.Neon
		)
		if index == 3 or index == 6 then
			tube.Material = Enum.Material.SmoothPlastic
			tube.Color = Color3.fromRGB(60, 62, 64)
		else
			local lamp = Instance.new("PointLight")
			lamp.Brightness = 1.1
			lamp.Range = 20
			lamp.Color = Color3.fromRGB(200, 220, 235)
			lamp.Parent = tube
			if index == 2 then
				table.insert(flicker, lamp)
			end
		end
	end

	-- dust motes drifting in the air
	local dustVolume = part(
		set,
		Vector3.new(WIDTH - 2, HEIGHT - 2, LENGTH),
		Vector3.new(0, HEIGHT / 2, z),
		Color3.new(1, 1, 1),
		Enum.Material.SmoothPlastic
	)
	dustVolume.Transparency = 1
	dustVolume.CanCollide = false
	dustVolume.CanQuery = false
	local dust = Instance.new("ParticleEmitter")
	dust.Shape = Enum.ParticleEmitterShape.Box
	dust.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	dust.Rate = 60
	dust.Lifetime = NumberRange.new(8, 14)
	dust.Speed = NumberRange.new(0.1, 0.5)
	dust.SpreadAngle = Vector2.new(180, 180)
	dust.Size = NumberSequence.new(0.07)
	dust.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.2, 0.45),
		NumberSequenceKeypoint.new(0.8, 0.45),
		NumberSequenceKeypoint.new(1, 1),
	})
	dust.Color = ColorSequence.new(Color3.fromRGB(255, 236, 210))
	dust.LightEmission = 0.5
	dust.Acceleration = Vector3.new(0, -0.02, 0)
	dust.Parent = dustVolume

	set.Parent = Workspace

	-- the two survivors, backs to us, facing the doorway
	local rigs = {
		survivor(set, "Hazmat", Vector3.new(-3.6, 0, -16), 0),
		survivor(set, "Ranger", Vector3.new(3.2, 0, -21), 0.12),
	}
	local posers = {}
	for i, rig in rigs do
		if rig then
			local poser = Pose.new(rig)
			if poser then
				table.insert(posers, { poser = poser, crouch = i == 2 })
			end
			-- a flashlight from the first survivor's chest
			if i == 1 then
				local chest = rig:FindFirstChild("UpperTorso")
				if chest and chest:IsA("BasePart") then
					local beam = Instance.new("SpotLight")
					beam.Face = Enum.NormalId.Front
					beam.Angle = 35
					beam.Range = 50
					beam.Brightness = 2
					beam.Color = Color3.fromRGB(255, 230, 190)
					beam.Shadows = true
					beam.Parent = chest
				end
			end
		end
	end

	-- grade and focus
	local grade = Instance.new("ColorCorrectionEffect")
	grade.Name = "AG_KeyArtGrade"
	grade.Saturation = -0.4
	grade.Contrast = 0.18
	grade.Brightness = -0.03
	grade.TintColor = Color3.fromRGB(226, 230, 240)
	grade.Parent = Lighting
	local focus = Instance.new("DepthOfFieldEffect")
	focus.Name = "AG_KeyArtFocus"
	focus.FocusDistance = 18
	focus.InFocusRadius = 12
	focus.NearIntensity = 0.1
	focus.FarIntensity = 0.35
	focus.Parent = Lighting

	local camera = Workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Scriptable
	local previousFov = camera.FieldOfView
	camera.FieldOfView = 55
	local started = os.clock()
	local rng = Random.new()
	local nextFlicker = 0

	local connections = {
		RunService.PreAnimation:Connect(function()
			for _, entry in posers do
				entry.poser:remove()
			end
		end),
		RunService.PreSimulation:Connect(function(dt: number)
			for _, entry in posers do
				entry.poser:apply(dt, {
					stance = if entry.crouch then "Crouch" else "Stand",
					pitch = 0,
					lean = 0,
					armed = true,
				})
			end
		end),
		RunService.RenderStepped:Connect(function()
			local t = os.clock() - started
			local eye = ORIGIN
				+ Vector3.new(
					0.9 + math.sin(t * 0.07) * 0.6,
					4.6 + math.sin(t * 0.11) * 0.15,
					7 + math.sin(t * 0.12) * 1.6
				)
			camera.CFrame = CFrame.lookAt(eye, ORIGIN + Vector3.new(0, 4.2, -LENGTH))
			if os.clock() >= nextFlicker then
				for _, lamp in flicker do
					lamp.Enabled = rng:NextNumber() > 0.35
				end
				nextFlicker = os.clock() + rng:NextNumber(0.04, 0.6)
			end
		end),
	}

	return {
		destroy = function()
			for _, connection in connections do
				connection:Disconnect()
			end
			for _, entry in posers do
				entry.poser:remove()
			end
			camera.FieldOfView = previousFov
			grade:Destroy()
			focus:Destroy()
			set:Destroy()
		end,
	}
end

return KeyArt
