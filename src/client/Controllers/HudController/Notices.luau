--!strict
-- Pickup and status toasts on the right edge ("+24 5.56 ROUNDS", "INVENTORY
-- FULL"). Newest at the bottom; each slides in, holds, then fades.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local Rarities = require(Shared.Config.Rarities)
local Style = require(script.Parent.Style)

local MAX_SHOWN = 6
local HOLD_SECONDS = 3.5
local WIDTH = 260
local MAX_WIDTH = 480
local HEIGHT = 26

local Notices = {}

-- A message from this client itself (checking your magazine), shown like the server's.
local shown: ((Types.Notice) -> ())? = nil
function Notices.push(text: string, kind: "Loot" | "Info" | "Warning" | "Quest"?)
	if shown then
		shown({ text = text, kind = kind or "Info" })
	end
end

function Notices.mount(gui: ScreenGui): ((dt: number) -> ())?
	local column = Instance.new("Frame")
	column.Name = "Notices"
	column.AnchorPoint = Vector2.new(1, 1)
	column.Position = UDim2.new(1, -24, 0.72, 0)
	column.Size = UDim2.fromOffset(MAX_WIDTH, MAX_SHOWN * (HEIGHT + 4))
	column.BackgroundTransparency = 1
	local layout = Instance.new("UIListLayout")
	layout.VerticalAlignment = Enum.VerticalAlignment.Bottom
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Right
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, 4)
	layout.Parent = column
	column.Parent = gui

	local order = 0
	local function show(notice: Types.Notice)
		order += 1
		local accent = if notice.kind == "Warning"
			then Theme.DANGER
			elseif notice.kind == "Quest" then Theme.ACCENT
			elseif notice.rarity then Rarities.get(notice.rarity).color
			else Theme.LINE

		local group = Instance.new("CanvasGroup")
		group.Size = UDim2.fromOffset(WIDTH, HEIGHT)
		group.BackgroundTransparency = 1
		group.LayoutOrder = order
		group.GroupTransparency = 1
		local panel = Style.panel(group, UDim2.fromScale(1, 1))
		local bar = Instance.new("Frame")
		bar.Size = UDim2.new(0, 3, 1, 0)
		bar.BackgroundColor3 = accent
		bar.BorderSizePixel = 0
		bar.Parent = panel
		local text = Style.label(panel, string.upper(notice.text), 12, true)
		text.AnchorPoint = Vector2.new(0, 0.5)
		text.Position = UDim2.new(0, 12, 0.5, 0)
		text.TextColor3 = if notice.kind == "Warning" then Theme.DANGER else Theme.TEXT
		group.Parent = column
		-- widen for long lines (quest updates) so nothing is clipped
		group.Size = UDim2.fromOffset(math.clamp(text.TextBounds.X + 28, WIDTH, MAX_WIDTH), HEIGHT)

		local children = column:GetChildren()
		local toasts = {}
		for _, child in children do
			if child:IsA("CanvasGroup") then
				table.insert(toasts, child)
			end
		end
		table.sort(toasts, function(a: CanvasGroup, b: CanvasGroup): boolean
			return a.LayoutOrder < b.LayoutOrder
		end)
		for index = 1, #toasts - MAX_SHOWN do
			toasts[index]:Destroy()
		end

		TweenService:Create(group, TweenInfo.new(0.15), { GroupTransparency = 0 }):Play()
		task.delay(HOLD_SECONDS, function()
			if group.Parent then
				local fade = TweenService:Create(group, TweenInfo.new(0.4), { GroupTransparency = 1 })
				fade.Completed:Once(function()
					group:Destroy()
				end)
				fade:Play()
			end
		end)
	end
	shown = show
	Net.Notify:onClient(show)
	return nil
end

return Notices
