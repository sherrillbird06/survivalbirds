--!strict
-- World event banner at the top center (brief §7.2): the activity's title in
-- the accent color over its status ("WAVE 2 / 3", "AREA SECURED"). Completed
-- and failed results linger briefly; an active one hides if updates stop.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local Style = require(script.Parent.Style)

local RESULT_SECONDS = 5
local STALE_SECONDS = 20

local EventBanner = {}

function EventBanner.mount(gui: ScreenGui): ((dt: number) -> ())?
	local group = Instance.new("CanvasGroup")
	group.Name = "EventBanner"
	group.AnchorPoint = Vector2.new(0.5, 0)
	group.Position = UDim2.new(0.5, 0, 0, 56)
	group.Size = UDim2.fromOffset(420, 58)
	group.BackgroundTransparency = 1
	group.GroupTransparency = 1
	group.Parent = gui

	local panel = Style.panel(group, UDim2.fromScale(1, 1))
	local accent = Instance.new("Frame")
	accent.Size = UDim2.new(1, 0, 0, 2)
	accent.BackgroundColor3 = Theme.ACCENT
	accent.BorderSizePixel = 0
	accent.Parent = panel

	local title = Style.label(panel, "", 11, true)
	title.AnchorPoint = Vector2.new(0.5, 0)
	title.Position = UDim2.new(0.5, 0, 0, 8)
	title.TextColor3 = Theme.ACCENT
	local text = Style.label(panel, "", 20, true)
	text.AnchorPoint = Vector2.new(0.5, 0)
	text.Position = UDim2.new(0.5, 0, 0, 24)

	local hideAt = math.huge
	local shown = false

	Net.ActivityState:onClient(function(state: Types.ActivityState)
		title.Text = string.upper(state.title)
		text.Text = state.text
		local color = if state.state == "Failed" then Theme.DANGER else Theme.ACCENT
		accent.BackgroundColor3 = color
		title.TextColor3 = color
		hideAt = os.clock() + (if state.state == "Active" then STALE_SECONDS else RESULT_SECONDS)
		if not shown then
			shown = true
			TweenService:Create(group, TweenInfo.new(0.2), { GroupTransparency = 0 }):Play()
		end
	end)

	return function()
		if shown and os.clock() > hideAt then
			shown = false
			TweenService:Create(group, TweenInfo.new(0.5), { GroupTransparency = 1 }):Play()
		end
	end
end

return EventBanner
