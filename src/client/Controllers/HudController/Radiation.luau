--!strict
-- The fallout on the HUD (Config/Radiation, RadiationService): above the vitals, the mask's
-- filter (time left and spares) and a dose bar that fills as radiation gets in; the screen edges
-- go a sick green as the dose climbs. Underground in clean air it reads CLEAN AIR.

local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")

local Style = require(script.Parent.Style)

local player = Players.LocalPlayer

local Radiation = {}

local function clock(seconds: number): string
	local s = math.max(0, math.floor(seconds))
	return string.format("%d:%02d", s // 60, s % 60)
end

function Radiation.mount(gui: ScreenGui): ((dt: number) -> ())?
	local panel = Style.panel(gui, UDim2.fromOffset(230, 44))
	panel.Name = "Radiation"
	panel.AnchorPoint = Vector2.new(0, 1)
	panel.Position = UDim2.new(0, 18, 1, -112)

	local status = Style.label(panel, "", 12, true)
	status.Position = UDim2.fromOffset(10, 6)
	local filter = Style.label(panel, "", 12, false)
	filter.AnchorPoint = Vector2.new(1, 0)
	filter.Position = UDim2.new(1, -10, 0, 6)

	local bar = Instance.new("Frame")
	bar.Position = UDim2.fromOffset(10, 28)
	bar.Size = UDim2.new(1, -20, 0, 6)
	bar.BackgroundColor3 = Color3.fromRGB(20, 22, 18)
	bar.BorderSizePixel = 0
	bar.Parent = panel
	local fill = Instance.new("Frame")
	fill.Size = UDim2.fromScale(0, 1)
	fill.BorderSizePixel = 0
	fill.BackgroundColor3 = Color3.fromRGB(150, 190, 60)
	fill.Parent = bar

	-- the sickness at the screen's edges
	local tint = Instance.new("ColorCorrectionEffect")
	tint.Name = "AG_Radiation"
	tint.Parent = Lighting

	local pulse = 0
	return function(dt: number)
		local character = player.Character
		if character == nil then
			panel.Visible = false
			tint.TintColor = Color3.new(1, 1, 1)
			tint.Saturation = 0
			return
		end
		panel.Visible = true
		local dose = character:GetAttribute("RadDose")
		local share = if type(dose) == "number" then math.clamp(dose, 0, 1) else 0
		local left = character:GetAttribute("FilterLeft")
		local spares = character:GetAttribute("Filters")
		local masked = character:GetAttribute("Masked") == true
		local clean = character:GetAttribute("CleanAir") == true
		local seconds = if type(left) == "number" then left else 0
		local count = if type(spares) == "number" then spares else 0

		if clean then
			status.Text = "CLEAN AIR"
			status.TextColor3 = Color3.fromRGB(170, 200, 170)
		elseif not masked then
			status.Text = "NO MASK"
			status.TextColor3 = Color3.fromRGB(230, 90, 70)
		elseif seconds <= 0 then
			status.Text = "NO FILTER"
			status.TextColor3 = Color3.fromRGB(230, 90, 70)
		else
			status.Text = "MASK ON"
			status.TextColor3 = if seconds <= 30
				then Color3.fromRGB(230, 180, 70)
				else Color3.fromRGB(210, 208, 196)
		end
		filter.Text = `FILTER {clock(seconds)}  +{count}`
		fill.Size = UDim2.fromScale(share, 1)
		fill.BackgroundColor3 = Color3.fromRGB(150, 190, 60):Lerp(Color3.fromRGB(220, 70, 50), share)

		pulse += dt * (2 + share * 4)
		local sick = math.clamp((share - 0.15) / 0.85, 0, 1) * (0.85 + 0.15 * math.sin(pulse))
		tint.TintColor = Color3.new(1, 1, 1):Lerp(Color3.fromRGB(200, 235, 150), sick)
		tint.Saturation = -0.35 * sick
	end
end

return Radiation
