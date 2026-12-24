--!strict
-- PvP status tags at the top left (brief §6): which zone you're in (CONTESTED
-- ZONE / SAFE ZONE), ROGUE with its clock and bounty, and the contaminated load.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Theme = require(Shared.Config.Theme)
local Style = require(script.Parent.Style)
local PvpController = require(script.Parent.Parent.PvpController)

local UPDATE = 0.2

local PvpStatus = {}

local function clock(seconds: number): string
	local whole = math.max(0, math.ceil(seconds))
	return string.format("%d:%02d", whole // 60, whole % 60)
end

function PvpStatus.mount(gui: ScreenGui): ((dt: number) -> ())?
	local stack = Instance.new("Frame")
	stack.Name = "PvpStatus"
	stack.BackgroundTransparency = 1
	stack.Position = UDim2.fromOffset(24, 72)
	stack.Size = UDim2.fromOffset(320, 120)
	stack.Parent = gui
	local layout = Instance.new("UIListLayout")
	layout.Padding = UDim.new(0, 4)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = stack

	local function tag(order: number): (Frame, TextLabel, Frame)
		local panel = Style.panel(stack, UDim2.fromOffset(0, 24))
		panel.AutomaticSize = Enum.AutomaticSize.X
		panel.LayoutOrder = order
		panel.Visible = false
		local padding = Instance.new("UIPadding")
		padding.PaddingLeft = UDim.new(0, 12)
		padding.PaddingRight = UDim.new(0, 10)
		padding.Parent = panel
		local bar = Instance.new("Frame")
		bar.Position = UDim2.fromOffset(-12, 0)
		bar.Size = UDim2.new(0, 3, 1, 0)
		bar.BorderSizePixel = 0
		bar.Parent = panel
		local text = Style.label(panel, "", 14, true)
		text.AnchorPoint = Vector2.new(0, 0.5)
		text.Position = UDim2.fromScale(0, 0.5)
		return panel, text, bar
	end
	local function paint(bar: Frame, text: TextLabel, color: Color3)
		bar.BackgroundColor3 = color
		text.TextColor3 = color
	end

	local zoneTag, zoneText, zoneBar = tag(1)
	local rogueTag, rogueText, rogueBar = tag(2)
	local bagTag, bagText, bagBar = tag(3)
	paint(rogueBar, rogueText, Theme.DANGER)
	paint(bagBar, bagText, Theme.HAZARD)

	local nextUpdate = 0
	return function()
		if os.clock() < nextUpdate then
			return
		end
		nextUpdate = os.clock() + UPDATE
		local state = PvpController.getState()
		local t = Workspace:GetServerTimeNow()

		zoneTag.Visible = state ~= nil and (state.contested or state.safe)
		if state and state.contested then
			zoneText.Text = "CONTESTED ZONE  ·  PVP ON"
			paint(zoneBar, zoneText, Theme.DANGER)
		elseif state and state.safe then
			zoneText.Text = "SAFE ZONE  ·  NO PVP"
			paint(zoneBar, zoneText, Theme.HEALTH)
		end

		rogueTag.Visible = state ~= nil and state.rogue
		if state and state.rogue then
			rogueText.Text = `ROGUE  {clock(state.rogueEndsAt - t)}  ·  BOUNTY {state.bounty}`
		end

		bagTag.Visible = state ~= nil and state.contaminated > 0
		if state and state.contaminated > 0 then
			bagText.Text = `CONTAMINATED  {state.contaminated} / {state.contaminatedLimit}  ·  TAKE IT HOME`
		end
	end
end

return PvpStatus
