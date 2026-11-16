--!strict
-- The fallout on screen, Metro-style (Config/Radiation, RadiationService): no meters. You read the
-- filter on your watch (HudController/Watch); the screen itself only tells you what the mask does.
--   mask on, outside   the rubber rim of the mask round the edge of your view, and your breath
--                      fogging the glass, more and more as the filter runs out, and grime
--                      building up on it until you wipe it (B)
--   no mask / spent    the edges pulse red, quicker as the air gets hotter
--   the dose           as it climbs the world goes a sick green and loses its colour
-- Down in the clean air of the Undercroft there's nothing at all.

local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")

local ActionController = require(script.Parent.Parent.ActionController)

local player = Players.LocalPlayer

local Radiation = {}

local RIM = Color3.fromRGB(6, 7, 6)
local DANGER = Color3.fromRGB(170, 18, 10)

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

	-- the breath on the glass, under the rim
	local fog = Instance.new("Frame")
	fog.Size = UDim2.fromScale(1, 1)
	fog.BorderSizePixel = 0
	fog.BackgroundColor3 = Color3.fromRGB(196, 202, 198)
	fog.BackgroundTransparency = 1
	local fogShape = Instance.new("UIGradient")
	fogShape.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.1),
		NumberSequenceKeypoint.new(0.35, 0.7),
		NumberSequenceKeypoint.new(0.6, 0.85),
		NumberSequenceKeypoint.new(1, 0.25),
	})
	fogShape.Rotation = 90
	fogShape.Parent = fog
	fog.Parent = visor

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
		table.insert(strips, { frame = frame, gradient = gradient })
	end

	-- the sickness
	local tint = Instance.new("ColorCorrectionEffect")
	tint.Name = "AG_Radiation"
	tint.Parent = Lighting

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
			return
		end
		visor.Enabled = true
		local dose = character:GetAttribute("RadDose")
		local share = if type(dose) == "number" then math.clamp(dose, 0, 1) else 0
		local left = character:GetAttribute("FilterLeft")
		local seconds = if type(left) == "number" then left else 0
		local wearing = character:GetAttribute("Masked") == true
		local clean = character:GetAttribute("CleanAir") == true
		local levelValue = character:GetAttribute("RadLevel")
		local level = if type(levelValue) == "number" then levelValue else 0
		local exposed = not clean and not (wearing and seconds > 0)

		masked += ((if wearing and not clean then 1 else 0) - masked) * math.min(1, dt * 6)
		-- breathing: harder when the filter's nearly spent and when the dose is up
		local spent = 1 - math.clamp(seconds / 60, 0, 1) -- the last minute fogs it up
		breath += dt * (1.6 + spent * 1.4 + share * 1.5)
		local exhale = math.max(0, math.sin(breath)) ^ 2
		-- grime on the glass builds up over a trip outside until you wipe it (B, ActionController)
		local dirt = ActionController.grime() * 0.38
		fog.BackgroundTransparency = 1 - masked * (0.04 + dirt + exhale * (0.1 + spent * 0.32))

		-- danger: red at the edges, quicker the hotter it is
		pulse += dt * (2.5 + level * 1.4)
		local alarm = if exposed then 0.55 + 0.45 * math.abs(math.sin(pulse)) else 0
		local solid = math.max(masked * 0.96, alarm * 0.75)
		local reach = math.max(masked * 0.8, alarm * 0.55)
		local color = RIM:Lerp(DANGER, if exposed then 0.6 + 0.4 * alarm else 0)
		for _, strip in strips do
			strip.frame.BackgroundColor3 = color
			strip.frame.Visible = solid > 0.01
			fade(strip.gradient, solid, reach)
		end

		local sick = math.clamp((share - 0.15) / 0.85, 0, 1) * (0.85 + 0.15 * math.sin(pulse * 0.5))
		tint.TintColor = Color3.new(1, 1, 1):Lerp(Color3.fromRGB(200, 235, 150), sick)
		tint.Saturation = -0.35 * sick
	end
end

return Radiation
