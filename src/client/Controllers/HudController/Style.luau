--!strict
-- Shared HUD layout constants and element builders, so every widget uses the
-- same slate panels, 1px lines and all-caps type.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Theme = require(ReplicatedStorage.Shared.Config.Theme)

local Style = {}

Style.BOTTOM_MARGIN = 18
Style.SLOT_SIZE = Vector2.new(54, 40)
Style.SLOT_GAP = 4
-- V and 1-9; touch screens show only V, 1 and 2 (the slots in use), leaving room for the buttons
Style.SLOT_COUNT = if UserInputService.TouchEnabled then 3 else 10
Style.HOTBAR_WIDTH = Style.SLOT_COUNT * Style.SLOT_SIZE.X + (Style.SLOT_COUNT - 1) * Style.SLOT_GAP

function Style.label(parent: Instance, text: string, textSize: number, bold: boolean?): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.FontFace = if bold then Theme.FONT_BOLD else Theme.FONT
	label.Text = text
	label.TextSize = textSize
	label.TextColor3 = Theme.TEXT
	label.AutomaticSize = Enum.AutomaticSize.XY
	label.Size = UDim2.fromOffset(0, 0)
	label.Parent = parent
	return label
end

-- Translucent slate panel with a thin outline.
function Style.panel(parent: Instance, size: UDim2): Frame
	local frame = Instance.new("Frame")
	frame.Size = size
	frame.BackgroundColor3 = Theme.PANEL
	frame.BackgroundTransparency = Theme.PANEL_TRANSPARENCY
	frame.BorderSizePixel = 0
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.LINE
	stroke.Transparency = 0.8
	stroke.Thickness = 1
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = frame
	frame.Parent = parent
	return frame
end

function Style.fill(parent: Instance, color: Color3): Frame
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.Size = UDim2.fromScale(1, 1)
	fill.BackgroundColor3 = color
	fill.BorderSizePixel = 0
	fill.Parent = parent
	return fill
end

return Style
