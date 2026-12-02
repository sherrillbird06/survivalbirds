--!strict
-- The fallout on screen, Metro-style (Config/Radiation, RadiationService): no meters. You read the
-- filter on your watch (HudController/Watch); the screen itself only tells you what the mask does.
--   mask on, outside   the mask's own frame round your view (round eyepieces, or one panoramic
--                      lens), your breath fogging the glass, more and more as the filter runs
--                      out, and grime building up on it until you wipe it (B); all painted
--                      (assets/ui/build_visor.py)
--   no mask / spent    the edges pulse red, quicker as the air gets hotter
--   the dose           as it climbs the world goes a sick green and loses its colour
--   hot air            the hotter the district, the more the light sickens and flattens, and
--                      faint green specks drift in it (the air you shouldn't be breathing)
-- Down in the clean air of the Undercroft there's nothing at all.

local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ActionController = require(script.Parent.Parent.ActionController)
local Life = require(ReplicatedStorage.Shared.Config.Life)
local Masks = require(ReplicatedStorage.Shared.Config.Masks)

local player = Players.LocalPlayer

local Radiation = {}

-- The air by the district's level (RadLevel 0-4): how far the light turns, loses colour and
-- flattens, and how many specks drift round you each second.
local HAZE_TINT = Color3.fromRGB(214, 228, 176)
local HAZE_PER_LEVEL = { tint = 0.07, saturation = -0.07, contrast = -0.03, specks = 7 }

local RIM = Color3.fromRGB(6, 7, 6)
local DANGER = Color3.fromRGB(170, 18, 10)

-- The painted glass (assets/ui/build_visor.py, 2048 x 1024): the mask's own frame, round
-- eyepieces or one panoramic lens, then the breath and the grime on the glass.
local VISOR = {
	Round = "rbxassetid://75762367264359",
	Panoramic = "rbxassetid://121103438282633",
	Grime = "rbxassetid://107663165762805",
	Condensation = "rbxassetid://92336974540510",
}

local function layer(parent: Instance, image: string, z: number): ImageLabel
	local label = Instance.new("ImageLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Image = image
	label.ImageTransparency = 1
	label.ScaleType = Enum.ScaleType.Stretch
	label.ZIndex = z
	label.Parent = parent
	return label
end

-- One edge of the view: dark at the edge, clear toward the middle.
local function edge(parent: Instance, anchor: Vector2, size: UDim2, rotation: number): (Frame, UIGradient)
	local frame = Instance.new("Frame")
	frame.AnchorPoint = anchor
	frame.Position = UDim2.fromScale(anchor.X, anchor.Y)
	frame.Size = size
	frame.BorderSizePixel = 0
	frame.BackgroundColor3 = RIM
	local gradient = Instance.new("UIGradient")
	gradient.Rotation = rotation
	gradient.Parent = frame
	frame.Parent = parent
	return frame, gradient
end

local function fade(gradient: UIGradient, solid: number, reach: number)
	-- solid: how opaque right at the edge; reach: how far in (0..1 of the strip) before it's clear
	gradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1 - solid),
		NumberSequenceKeypoint.new(math.clamp(reach * 0.45, 0.01, 0.98), 1 - solid * 0.55),
		NumberSequenceKeypoint.new(math.clamp(reach, 0.02, 0.99), 1),
		NumberSequenceKeypoint.new(1, 1),
	})
end

function Radiation.mount(_gui: ScreenGui): ((dt: number) -> ())?
	-- its own layer under the rest of the HUD
	local visor = Instance.new("ScreenGui")
	visor.Name = "AG_Visor"
	visor.IgnoreGuiInset = true
	visor.ResetOnSpawn = false
	visor.DisplayOrder = -5
	visor.Parent = player:WaitForChild("PlayerGui")

	-- the breath and the grime on the glass, under the mask's frame
	local fog = layer(visor, VISOR.Condensation, 1)
	local grime = layer(visor, VISOR.Grime, 2)
	local rim = layer(visor, VISOR.Round, 3)

	-- the rim: four strips, darkest where two meet so the view reads as round
	local strips: { { frame: Frame, gradient: UIGradient } } = {}
	type Spec = { anchor: Vector2, size: UDim2, rotation: number }
	local specs: { Spec } = {
		{ anchor = Vector2.new(0, 0.5), size = UDim2.fromScale(0.3, 1), rotation = 0 },
		{ anchor = Vector2.new(1, 0.5), size = UDim2.fromScale(0.3, 1), rotation = 180 },
		{ anchor = Vector2.new(0.5, 0), size = UDim2.fromScale(1, 0.32), rotation = 90 },
		{ anchor = Vector2.new(0.5, 1), size = UDim2.fromScale(1, 0.32), rotation = 270 },
	}
	for _, spec in specs do
		local frame, gradient = edge(visor, spec.anchor, spec.size, spec.rotation)
		frame.ZIndex = 4
		table.insert(strips, { frame = frame, gradient = gradient })
	end

	-- the sickness
	local tint = Instance.new("ColorCorrectionEffect")
	tint.Name = "AG_Radiation"
	tint.Parent = Lighting

	-- the hot air: a cast over the light, and specks drifting through the air round the camera
	local haze = Instance.new("ColorCorrectionEffect")
	haze.Name = "AG_RadHaze"
	haze.Parent = Lighting
	local volume = Instance.new("Part")
	volume.Name = "AG_Spores"
	volume.Anchored = true
	volume.CanCollide = false
	volume.CanQuery = false
	volume.CanTouch = false
	volume.Transparency = 1
	volume.Size = Vector3.new(36, 16, 36)
	volume.Parent = Workspace.CurrentCamera
	local spores = Instance.new("ParticleEmitter")
	spores.Texture = Life.DOT
	spores.Shape = Enum.ParticleEmitterShape.Box
	spores.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	spores.Rate = 0
	spores.Lifetime = NumberRange.new(5, 9)
	spores.Speed = NumberRange.new(0.05, 0.3)
	spores.SpreadAngle = Vector2.new(180, 180)
	spores.Acceleration = Vector3.new(0, 0.05, 0)
	spores.Drag = 2
	spores.WindAffectsDrag = true
	spores.Size = NumberSequence.new(0.05, 0.09)
	spores.Color = ColorSequence.new(Color3.fromRGB(150, 220, 110))
	spores.LightEmission = 0.8
	spores.LightInfluence = 0.3
	spores.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.25, 0.35),
		NumberSequenceKeypoint.new(0.75, 0.35),
		NumberSequenceKeypoint.new(1, 1),
	})
	spores.Parent = volume
	local hot = 0 -- eases between districts

	local masked = 0 -- eases the rim in and out as the mask goes on and off
	local breath = 0
	local pulse = 0
	return function(dt: number)
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		if character == nil or humanoid == nil or humanoid.Health <= 0 then
			visor.Enabled = false
			tint.TintColor = Color3.new(1, 1, 1)
			tint.Saturation = 0
			haze.Enabled = false
			spores.Rate = 0
			return
		end
		visor.Enabled = true
		local dose = character:GetAttribute("RadDose")
		local share = if type(dose) == "number" then math.clamp(dose, 0, 1) else 0
		local left = character:GetAttribute("FilterLeft")
		local seconds = if type(left) == "number" then left else 0
		local wearing = character:GetAttribute("Masked") == true
		local clean = character:GetAttribute("SafeAir") == true -- underground, a shelter, a clean district
		local levelValue = character:GetAttribute("RadLevel")
		local level = if type(levelValue) == "number" then levelValue else 0
		local exposed = not clean and not (wearing and seconds > 0)

		masked += ((if wearing and not clean then 1 else 0) - masked) * math.min(1, dt * 6)
		-- breathing: harder when the filter's nearly spent and when the dose is up
		local spent = 1 - math.clamp(seconds / 60, 0, 1) -- the last minute fogs it up
		breath += dt * (1.6 + spent * 1.4 + share * 1.5)
		local exhale = math.max(0, math.sin(breath)) ^ 2
		local model = character:GetAttribute("MaskModel")
		local asset = if type(model) == "string" then model else nil
		local frame = Masks.visorOf(asset)
		-- breath fog, and grime that builds up over a trip outside until you wipe it (B,
		-- ActionController), on the glass: a mask without any (the IMP Savan) shows neither
		local glass = if Masks.hasGlass(asset) then masked else 0
		local dirt = ActionController.grime()
		fog.ImageTransparency = 1 - glass * math.clamp(0.06 + exhale * (0.22 + spent * 0.55), 0, 1)
		grime.ImageTransparency = 1 - glass * math.clamp(dirt, 0, 1) * 0.9
		rim.Image = if frame == "Panoramic" then VISOR.Panoramic else VISOR.Round
		-- a mask without glass (the IMP Savan's shroud) has no frame to draw
		rim.ImageTransparency = if frame == "None" then 1 else 1 - masked

		-- danger: red at the edges, quicker the hotter it is
		pulse += dt * (2.5 + level * 1.4)
		local alarm = if exposed then 0.55 + 0.45 * math.abs(math.sin(pulse)) else 0
		-- the painted frame is the mask now; the strips only carry the alarm
		local solid = alarm * 0.75
		local reach = alarm * 0.55
		local color = RIM:Lerp(DANGER, if exposed then 0.6 + 0.4 * alarm else 0)
		for _, strip in strips do
			strip.frame.BackgroundColor3 = color
			strip.frame.Visible = solid > 0.01
			fade(strip.gradient, solid, reach)
		end

		local sick = math.clamp((share - 0.15) / 0.85, 0, 1) * (0.85 + 0.15 * math.sin(pulse * 0.5))
		tint.TintColor = Color3.new(1, 1, 1):Lerp(Color3.fromRGB(200, 235, 150), sick)
		tint.Saturation = -0.35 * sick

		-- the district's air: none in clean air, more with each level
		hot += ((if clean then 0 else math.clamp(level, 0, 4)) - hot) * math.min(1, dt * 0.8)
		haze.Enabled = hot > 0.02
		haze.TintColor = Color3.new(1, 1, 1):Lerp(HAZE_TINT, math.min(1, hot * HAZE_PER_LEVEL.tint))
		haze.Saturation = hot * HAZE_PER_LEVEL.saturation
		haze.Contrast = hot * HAZE_PER_LEVEL.contrast
		spores.Rate = hot * HAZE_PER_LEVEL.specks
		volume.CFrame = Workspace.CurrentCamera.CFrame
	end
end

return Radiation
