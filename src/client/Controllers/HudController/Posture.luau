--!strict
-- The guard's posture under the crosshair, as Deepwoken shows it: a thin bar that fills from
-- both ends toward the middle as blocked hits wear the guard, red when it's nearly gone, and
-- a word over it when a hit is parried or the guard breaks. Hidden while the guard is fresh.

local Players = game:GetService("Players")

local GuardController = require(script.Parent.Parent.GuardController)
local Style = require(script.Parent.Style)

local WIDTH = 150
local HEIGHT = 5
local FLASH_TIME = 0.7
local WORDS: { [string]: { text: string, color: Color3 } } = {
	Parried = { text = "PARRIED", color = Color3.fromRGB(255, 232, 170) },
	Broken = { text = "GUARD BROKEN", color = Color3.fromRGB(235, 96, 80) },
}

local player = Players.LocalPlayer

local Posture = {}

function Posture.mount(gui: ScreenGui): ((dt: number) -> ())?
	local bar = Instance.new("Frame")
	bar.Name = "Posture"
	bar.AnchorPoint = Vector2.new(0.5, 0)
	bar.Position = UDim2.new(0.5, 0, 0.5, 46)
	bar.Size = UDim2.fromOffset(WIDTH, HEIGHT)
	bar.BackgroundColor3 = Color3.fromRGB(20, 20, 20)
	bar.BackgroundTransparency = 0.35
	bar.BorderSizePixel = 0
	bar.Visible = false
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(200, 196, 186)
	stroke.Transparency = 0.5
	stroke.Parent = bar
	bar.Parent = gui
	local fills: { Frame } = {}
	for _, side in { 0, 1 } do
		local fill = Instance.new("Frame")
		fill.AnchorPoint = Vector2.new(side, 0)
		fill.Position = UDim2.fromScale(side, 0)
		fill.Size = UDim2.fromScale(0, 1)
		fill.BorderSizePixel = 0
		fill.BackgroundColor3 = Color3.fromRGB(226, 206, 150)
		fill.Parent = bar
		table.insert(fills, fill)
	end

	local word = Style.label(gui, "", 14, true)
	word.AnchorPoint = Vector2.new(0.5, 1)
	word.Position = UDim2.new(0.5, 0, 0.5, 42)
	word.TextTransparency = 1
	word.TextStrokeTransparency = 1
	local flashAt = -math.huge
	GuardController.Result.Event:Connect(function(kind: string)
		local look = WORDS[kind]
		if look then
			word.Text = look.text
			word.TextColor3 = look.color
			flashAt = os.clock()
		end
	end)

	return function(_dt: number)
		local character = player.Character
		local worn = if character then character:GetAttribute("Posture") else nil
		local share = if type(worn) == "number" then math.clamp(worn, 0, 1) else 0
		local guarding = character ~= nil and character:GetAttribute("Blocking") == true
		bar.Visible = share > 0 or guarding
		for _, fill in fills do
			fill.Size = UDim2.fromScale(share / 2, 1)
			fill.BackgroundColor3 = if share > 0.75
				then Color3.fromRGB(220, 90, 70)
				else Color3.fromRGB(226, 206, 150)
		end
		stroke.Transparency = if guarding then 0.1 else 0.5
		local t = (os.clock() - flashAt) / FLASH_TIME
		local alpha = if t < 1 then t * t else 1
		word.TextTransparency = alpha
		word.TextStrokeTransparency = 0.4 + 0.6 * alpha
	end
end

return Posture
