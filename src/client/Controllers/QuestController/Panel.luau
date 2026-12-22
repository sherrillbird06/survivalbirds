--!strict
-- Quest dialog and quest log view, in the inventory's visual language: a slate
-- panel on the right with the giver's name and line on top, the quest list on
-- the left of the panel, the selected quest's summary, objective checklist and
-- rewards on the right, and key hints at the bottom. Stateless: the controller
-- passes a view model to render().

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Motion = require(Shared.Util.Motion)
local Theme = require(Shared.Config.Theme)
local Items = require(Shared.Config.Items)
local Rarities = require(Shared.Config.Rarities)
local Quests = require(Shared.Config.Quests)
local QuestMatch = require(Shared.Util.QuestMatch)

export type Row = {
	quest: Quests.Quest,
	status: QuestMatch.Status,
	state: Types.QuestState?,
}

export type ViewModel = {
	title: string,
	bark: string?,
	rows: { Row },
	selected: Row?,
	tracked: string?,
	lockReason: string?,
	primary: string?, -- "ACCEPT" / "TURN IN"
	canAbandon: boolean,
	abandonArmed: boolean,
	canTrack: boolean,
	closeKey: string,
}

export type Callbacks = { onSelect: (index: number) -> () }

export type Panel = {
	render: (model: ViewModel) -> (),
	setVisible: (visible: boolean) -> (),
}

local PANEL_WIDTH = 680
local LIST_WIDTH = 230
local MARGIN = 40
local PADDING = 20
local REFERENCE_HEIGHT = 780

local STATUS_TEXT: { [string]: string } = {
	Available = "NEW",
	Active = "ACTIVE",
	Ready = "TURN IN",
	Completed = "DONE",
	Locked = "LOCKED",
}

local Panel = {}

local function label(parent: Instance, text: string, size: number, bold: boolean?, color: Color3?): TextLabel
	local textLabel = Instance.new("TextLabel")
	textLabel.BackgroundTransparency = 1
	textLabel.FontFace = if bold then Theme.FONT_BOLD else Theme.FONT
	textLabel.Text = text
	textLabel.TextSize = size
	textLabel.TextColor3 = color or Theme.TEXT
	textLabel.TextXAlignment = Enum.TextXAlignment.Left
	textLabel.AutomaticSize = Enum.AutomaticSize.XY
	textLabel.Size = UDim2.fromOffset(0, 0)
	textLabel.Parent = parent
	return textLabel
end

local function line(
	parent: Instance,
	text: string,
	size: number,
	color: Color3?,
	bold: boolean?,
	order: number
): TextLabel
	local textLabel = label(parent, text, size, bold, color)
	textLabel.AutomaticSize = Enum.AutomaticSize.Y
	textLabel.Size = UDim2.fromScale(1, 0)
	textLabel.TextWrapped = true
	textLabel.LayoutOrder = order
	return textLabel
end

local function stroke(parent: Instance, color: Color3, transparency: number, thickness: number)
	local outline = Instance.new("UIStroke")
	outline.Color = color
	outline.Transparency = transparency
	outline.Thickness = thickness
	outline.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	outline.Parent = parent
end

local function list(parent: Instance, gap: number)
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, gap)
	layout.Parent = parent
end

local function clear(container: Instance)
	for _, child in container:GetChildren() do
		if not child:IsA("UIListLayout") and not child:IsA("UIPadding") then
			child:Destroy()
		end
	end
end

local function spacer(parent: Instance, height: number, order: number)
	local frame = Instance.new("Frame")
	frame.BackgroundTransparency = 1
	frame.Size = UDim2.new(1, 0, 0, height)
	frame.LayoutOrder = order
	frame.Parent = parent
end

-- Objective row: a small box (filled when done, outlined when current) and the text.
local function objectiveRow(parent: Instance, text: string, done: boolean, current: boolean, order: number)
	local row = Instance.new("Frame")
	row.BackgroundTransparency = 1
	row.AutomaticSize = Enum.AutomaticSize.Y
	row.Size = UDim2.fromScale(1, 0)
	row.LayoutOrder = order
	local box = Instance.new("Frame")
	box.Size = UDim2.fromOffset(10, 10)
	box.Position = UDim2.fromOffset(0, 3)
	box.BackgroundColor3 = Theme.ACCENT
	box.BackgroundTransparency = if done then 0 else 1
	box.BorderSizePixel = 0
	stroke(box, if done or current then Theme.ACCENT else Theme.LINE, if done or current then 0 else 0.6, 1)
	box.Parent = row
	local textLabel = label(
		row,
		text,
		15,
		current,
		if done then Theme.TEXT_DIM elseif current then Theme.TEXT else Theme.TEXT_DIM
	)
	textLabel.Position = UDim2.fromOffset(18, 0)
	textLabel.AutomaticSize = Enum.AutomaticSize.Y
	textLabel.Size = UDim2.new(1, -18, 0, 0)
	textLabel.TextWrapped = true
	row.Parent = parent
end

local function keycap(parent: Instance, key: string, order: number)
	local cap = Instance.new("Frame")
	cap.BackgroundTransparency = 1
	cap.AutomaticSize = Enum.AutomaticSize.X
	cap.Size = UDim2.fromOffset(20, 20)
	cap.LayoutOrder = order
	stroke(cap, Theme.LINE, 0.3, 1)
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 5)
	padding.PaddingRight = UDim.new(0, 5)
	padding.Parent = cap
	local text = label(cap, key, 12, true)
	text.AutomaticSize = Enum.AutomaticSize.X
	text.Size = UDim2.fromScale(0, 1)
	cap.Parent = parent
end

local function hint(parent: Instance, key: string, text: string, order: number, color: Color3?)
	local row = Instance.new("Frame")
	row.BackgroundTransparency = 1
	row.AutomaticSize = Enum.AutomaticSize.X
	row.Size = UDim2.fromOffset(0, 20)
	row.LayoutOrder = order
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.VerticalAlignment = Enum.VerticalAlignment.Center
	layout.Padding = UDim.new(0, 6)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = row
	keycap(row, key, 1)
	label(row, text, 12, true, color).LayoutOrder = 2
	row.Parent = parent
end

local function rewardText(rewards: Quests.Rewards): { string }
	local lines = { `+{rewards.xp} XP   ·   +{rewards.scrip} SCRIP` }
	local items: { Quests.RewardItem } = rewards.items or {}
	for _, reward in items do
		if reward.item == "AnyGear" then
			local rarity = Rarities.get(reward.rarity or "Standard")
			table.insert(lines, `{string.upper(rarity.displayName)} GEAR PIECE`)
		else
			local template = Items.get(reward.item)
			local name = if template then string.upper(template.displayName) else reward.item
			table.insert(lines, if (reward.count or 1) > 1 then `{reward.count} x {name}` else name)
		end
	end
	return lines
end

local function details(container: Frame, model: ViewModel)
	clear(container)
	local row = model.selected
	if row == nil then
		line(container, "NO QUESTS", 14, Theme.TEXT_DIM, true, 1)
		return
	end
	local quest = row.quest
	line(container, string.upper(quest.title), 14, Theme.ACCENT, true, 1)
	local statusText = STATUS_TEXT[row.status] or row.status
	if model.tracked == quest.id then
		statusText ..= "   ·   TRACKED"
	end
	line(container, statusText, 12, Theme.TEXT_DIM, true, 2)
	line(container, quest.summary, 15, Theme.TEXT, false, 3)
	if model.lockReason then
		line(container, model.lockReason, 12, Theme.DANGER, true, 4)
	end

	spacer(container, 4, 10)
	line(container, "OBJECTIVES", 12, Theme.TEXT_DIM, true, 11)
	local state = row.state
	for index, objective in quest.objectives do
		local done = row.status == "Completed"
			or row.status == "Ready"
			or (state ~= nil and index < state.stage)
		local current = state ~= nil and index == state.stage
		local text = if current and state
			then QuestMatch.objectiveText(objective, state.count)
			else QuestMatch.objectiveText(objective, if done then QuestMatch.required(objective) else 0)
		objectiveRow(container, text, done, current, 11 + index)
	end

	spacer(container, 4, 40)
	line(container, "REWARDS", 12, Theme.TEXT_DIM, true, 41)
	for index, text in rewardText(quest.rewards) do
		line(container, text, 15, Theme.TEXT, true, 41 + index)
	end
end

local function questList(container: ScrollingFrame, model: ViewModel, callbacks: Callbacks)
	clear(container)
	for index, row in model.rows do
		local selected = model.selected == row
		local button = Instance.new("TextButton")
		button.Text = ""
		button.AutoButtonColor = false
		button.Size = UDim2.new(1, -6, 0, 42)
		button.BackgroundColor3 = if selected then Color3.fromRGB(40, 46, 52) else Color3.fromRGB(24, 28, 32)
		button.BackgroundTransparency = 0.1
		button.BorderSizePixel = 0
		button.LayoutOrder = index
		stroke(
			button,
			if selected then Theme.ACCENT else Theme.LINE,
			if selected then 0 else 0.85,
			if selected then 1.5 else 1
		)
		local statusColor = if row.status == "Available" or row.status == "Ready"
			then Theme.ACCENT
			elseif row.status == "Active" then Theme.TEXT
			else Theme.TEXT_DIM
		local status = label(button, STATUS_TEXT[row.status] or row.status, 12, true, statusColor)
		status.Position = UDim2.fromOffset(10, 5)
		local title = label(
			button,
			string.upper(row.quest.title),
			12,
			true,
			if row.status == "Completed" or row.status == "Locked" then Theme.TEXT_DIM else Theme.TEXT
		)
		title.Position = UDim2.fromOffset(10, 19)
		if model.tracked == row.quest.id then
			local dot = Instance.new("Frame")
			dot.AnchorPoint = Vector2.new(1, 0.5)
			dot.Position = UDim2.new(1, -10, 0.5, 0)
			dot.Size = UDim2.fromOffset(6, 6)
			dot.Rotation = 45
			dot.BackgroundColor3 = Theme.ACCENT
			dot.BorderSizePixel = 0
			dot.Parent = button
		end
		button.Activated:Connect(function()
			callbacks.onSelect(index)
		end)
		button.Parent = container
	end
end

function Panel.mount(parent: Instance, callbacks: Callbacks): Panel
	local gui = Instance.new("ScreenGui")
	gui.Name = "AG_Quests"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 5
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Enabled = false

	local uiScale = Instance.new("UIScale")
	uiScale.Parent = gui
	local function fitViewport()
		local camera = Workspace.CurrentCamera
		local height = if camera then camera.ViewportSize.Y else REFERENCE_HEIGHT
		uiScale.Scale = math.clamp(height / REFERENCE_HEIGHT, 0.55, 1.25)
	end
	fitViewport()
	local camera = Workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(fitViewport)
	end

	local backdrop = Instance.new("Frame")
	backdrop.Size = UDim2.fromScale(1, 1)
	backdrop.BackgroundColor3 = Color3.new(0, 0, 0)
	backdrop.BorderSizePixel = 0
	local gradient = Instance.new("UIGradient")
	gradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.75),
		NumberSequenceKeypoint.new(0.45, 0.7),
		NumberSequenceKeypoint.new(1, 0.25),
	})
	gradient.Parent = backdrop
	backdrop.Parent = gui

	local panel = Instance.new("Frame")
	panel.AnchorPoint = Vector2.new(1, 0.5)
	panel.Position = UDim2.new(1, -MARGIN, 0.5, 0)
	panel.Size = UDim2.new(0, PANEL_WIDTH, 1, -2 * MARGIN)
	panel.BackgroundColor3 = Theme.PANEL
	panel.BackgroundTransparency = 0.15
	panel.BorderSizePixel = 0
	stroke(panel, Theme.LINE, 0.8, 1)
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, PADDING)
	padding.PaddingRight = UDim.new(0, PADDING)
	padding.PaddingTop = UDim.new(0, PADDING)
	padding.PaddingBottom = UDim.new(0, PADDING)
	padding.Parent = panel
	panel.Parent = gui

	local header = Instance.new("Frame")
	header.BackgroundTransparency = 1
	header.AutomaticSize = Enum.AutomaticSize.Y
	header.Size = UDim2.fromScale(1, 0)
	list(header, 4)
	header.Parent = panel

	local body = Instance.new("Frame")
	body.BackgroundTransparency = 1
	body.Position = UDim2.fromOffset(0, 70)
	body.Size = UDim2.new(1, 0, 1, -70 - 36)
	body.Parent = panel

	local rule = Instance.new("Frame")
	rule.Position = UDim2.fromOffset(0, -10)
	rule.Size = UDim2.new(1, 0, 0, 1)
	rule.BackgroundColor3 = Theme.LINE
	rule.BackgroundTransparency = 0.8
	rule.BorderSizePixel = 0
	rule.Parent = body

	local rows = Instance.new("ScrollingFrame")
	rows.Size = UDim2.new(0, LIST_WIDTH, 1, 0)
	rows.BackgroundTransparency = 1
	rows.BorderSizePixel = 0
	rows.ScrollBarThickness = 3
	rows.ScrollBarImageColor3 = Theme.LINE
	rows.AutomaticCanvasSize = Enum.AutomaticSize.Y
	rows.CanvasSize = UDim2.new()
	list(rows, 6)
	rows.Parent = body

	local info = Instance.new("Frame")
	info.BackgroundTransparency = 1
	info.Position = UDim2.fromOffset(LIST_WIDTH + 20, 0)
	info.Size = UDim2.new(1, -(LIST_WIDTH + 20), 1, 0)
	info.ClipsDescendants = true
	list(info, 6)
	info.Parent = body

	local footer = Instance.new("Frame")
	footer.AnchorPoint = Vector2.new(0, 1)
	footer.Position = UDim2.fromScale(0, 1)
	footer.Size = UDim2.new(1, 0, 0, 24)
	footer.BackgroundTransparency = 1
	local footerLayout = Instance.new("UIListLayout")
	footerLayout.FillDirection = Enum.FillDirection.Horizontal
	footerLayout.VerticalAlignment = Enum.VerticalAlignment.Center
	footerLayout.Padding = UDim.new(0, 18)
	footerLayout.SortOrder = Enum.SortOrder.LayoutOrder
	footerLayout.Parent = footer
	footer.Parent = panel

	local function render(model: ViewModel)
		clear(header)
		line(header, string.upper(model.title), 12, Theme.TEXT_DIM, true, 1)
		if model.bark then
			line(header, `"{model.bark}"`, 15, Theme.TEXT_DIM, false, 2)
		end
		questList(rows, model, callbacks)
		details(info, model)

		clear(footer)
		local order = 0
		local function addHint(key: string, text: string, color: Color3?)
			order += 1
			hint(footer, key, text, order, color)
		end
		if model.primary then
			addHint("F", model.primary)
		end
		if model.canTrack then
			addHint("T", "TRACK")
		end
		if model.canAbandon then
			if model.abandonArmed then
				addHint("X", "CONFIRM ABANDON", Theme.DANGER)
			else
				addHint("X", "ABANDON")
			end
		end
		addHint("W/S", "SELECT")
		addHint(model.closeKey, "CLOSE")
	end

	gui.Parent = parent
	return {
		render = render,
		setVisible = function(visible: boolean)
			if visible and not gui.Enabled then
				Motion.reveal(gui)
			end
			gui.Enabled = visible
		end,
	}
end

return Panel
