--!strict
-- Flashlight battery tag (brief §7.2: battery icons appear only when relevant):
-- shown while the light is on or the battery isn't full, five cells and a
-- percentage, red when nearly flat.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Theme = require(ReplicatedStorage.Shared.Config.Theme)
local Style = require(script.Parent.Style)
local FlashlightController = require(script.Parent.Parent.FlashlightController)

local CELLS = 5
local LOW = 0.2

local Battery = {}

function Battery.mount(gui: ScreenGui): ((dt: number) -> ())?
	local panel = Style.panel(gui, UDim2.fromOffset(170, 26))
	panel.Name = "Battery"
	panel.AnchorPoint = Vector2.new(0, 1)
	panel.Position = UDim2.new(0, 24, 1, -24)
	panel.Visible = false
	local label = Style.label(panel, "LIGHT", 11, true)
	label.AnchorPoint = Vector2.new(0, 0.5)
	label.Position = UDim2.new(0, 10, 0.5, 0)
	local cells = {}
	for index = 1, CELLS do
		local cell = Instance.new("Frame")
		cell.AnchorPoint = Vector2.new(0, 0.5)
		cell.Position = UDim2.new(0, 56 + (index - 1) * 12, 0.5, 0)
		cell.Size = UDim2.fromOffset(9, 12)
		cell.BorderSizePixel = 0
		cell.Parent = panel
		cells[index] = cell
	end
	local percent = Style.label(panel, "", 11, true)
	percent.AnchorPoint = Vector2.new(1, 0.5)
	percent.Position = UDim2.new(1, -10, 0.5, 0)

	return function()
		local state = FlashlightController.getState()
		local fraction = if state then state.battery / state.max else 1
		panel.Visible = state ~= nil and (state.on or fraction < 0.999)
		if not panel.Visible then
			return
		end
		local color = if fraction <= LOW
			then Theme.DANGER
			elseif state and state.on then Theme.TEXT
			else Theme.TEXT_DIM
		label.TextColor3 = color
		percent.TextColor3 = color
		percent.Text = `{math.floor(fraction * 100)}%`
		for index, cell in cells do
			cell.BackgroundColor3 = color
			cell.BackgroundTransparency = if fraction * CELLS >= index - 0.5 then 0 else 0.8
		end
	end
end

return Battery
