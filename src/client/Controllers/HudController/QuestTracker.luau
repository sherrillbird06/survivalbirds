--!strict
-- Tracked quest in the top-right corner: title in the accent color, the
-- current objective with its count, and the distance to the waypoint.
-- J opens the quest log; T there changes which quest is tracked.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Theme = require(Shared.Config.Theme)
local QuestGivers = require(Shared.Config.QuestGivers)
local QuestMatch = require(Shared.Util.QuestMatch)
local QuestController = require(script.Parent.Parent.QuestController)
local Style = require(script.Parent.Style)

local WIDTH = 280

local QuestTracker = {}

function QuestTracker.mount(gui: ScreenGui): ((dt: number) -> ())?
	local frame = Instance.new("Frame")
	frame.Name = "QuestTracker"
	frame.AnchorPoint = Vector2.new(1, 0)
	frame.Position = UDim2.new(1, -24, 0, 96)
	frame.Size = UDim2.fromOffset(WIDTH, 52)
	frame.BackgroundTransparency = 1
	frame.Parent = gui

	local bar = Instance.new("Frame")
	bar.Size = UDim2.new(0, 2, 1, 0)
	bar.BackgroundColor3 = Theme.ACCENT
	bar.BorderSizePixel = 0
	bar.Parent = frame

	local title = Style.label(frame, "", 13, true)
	title.Position = UDim2.fromOffset(10, 2)
	title.TextColor3 = Theme.ACCENT
	local objective = Style.label(frame, "", 12)
	objective.Position = UDim2.fromOffset(10, 20)
	objective.AutomaticSize = Enum.AutomaticSize.Y
	objective.Size = UDim2.new(1, -60, 0, 0)
	objective.TextWrapped = true
	objective.TextXAlignment = Enum.TextXAlignment.Left
	local distance = Style.label(frame, "", 12, true)
	distance.AnchorPoint = Vector2.new(1, 0)
	distance.Position = UDim2.new(1, 0, 0, 20)
	distance.TextColor3 = Theme.TEXT_DIM

	return function()
		local quest, state = QuestController.getTracked()
		frame.Visible = quest ~= nil
		if quest == nil or state == nil then
			return
		end
		local titleText = string.upper(quest.title)
		if title.Text ~= titleText then
			title.Text = titleText
		end
		local current = QuestMatch.current(quest, state)
		local objectiveText: string
		if current then
			objectiveText = QuestMatch.objectiveText(current, state.count)
		else
			local giver = QuestGivers.get(quest.giver)
			objectiveText = `Return to {if giver then giver.displayName else quest.giver}`
		end
		if objective.Text ~= objectiveText then
			objective.Text = objectiveText
		end
		local position = QuestController.getWaypoint()
		local meters = if position then QuestController.distanceTo(position) else nil
		distance.Text = if meters then `{meters} M` else ""
	end
end

return QuestTracker
