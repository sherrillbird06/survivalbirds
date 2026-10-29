--!strict
-- Feedback for server-confirmed hits: crosshair hitmarker (white, red on a
-- kill, larger on a headshot), floating damage numbers (toggleable in settings),
-- and kill popups beside the crosshair. XP values join the popups with progression.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local ProfileController = require(script.Parent.Parent.ProfileController)
local Style = require(script.Parent.Style)

type Number = { gui: BillboardGui, label: TextLabel, anchor: Attachment, startedAt: number, origin: Vector3 }
type Popup = { label: TextLabel, startedAt: number }

local MARKER_TIME = 0.28
local MARKER_ARM = Vector2.new(9, 2)
local MARKER_OFFSET = 9
local NUMBER_TIME = 0.8
local NUMBER_RISE = 2
local NUMBER_POOL = 16
local POPUP_TIME = 2.2
local POPUP_LIMIT = 4

local HitFeedback = {}

function HitFeedback.mount(gui: ScreenGui): ((dt: number) -> ())?
	-- Hitmarker: four short diagonal arms around the screen center.
	local marker = Instance.new("Frame")
	marker.Name = "Hitmarker"
	marker.AnchorPoint = Vector2.new(0.5, 0.5)
	marker.Position = UDim2.fromScale(0.5, 0.5)
	marker.Size = UDim2.fromOffset(1, 1)
	marker.BackgroundTransparency = 1
	marker.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Parent = marker
	local arms: { Frame } = {}
	for _, diagonal in { Vector2.new(1, 1), Vector2.new(-1, 1), Vector2.new(1, -1), Vector2.new(-1, -1) } do
		local arm = Instance.new("Frame")
		arm.AnchorPoint = Vector2.new(0.5, 0.5)
		arm.Size = UDim2.fromOffset(MARKER_ARM.X, MARKER_ARM.Y)
		arm.Position = UDim2.fromOffset(diagonal.X * MARKER_OFFSET, diagonal.Y * MARKER_OFFSET)
		arm.Rotation = if diagonal.X * diagonal.Y > 0 then 45 else -45
		arm.BorderSizePixel = 0
		arm.BackgroundTransparency = 1
		arm.Parent = marker
		table.insert(arms, arm)
	end
	local markerAt = -math.huge

	-- Damage numbers: pooled billboards anchored to attachments in Terrain (client-only).
	local numbers: { Number } = {}
	local nextNumber = 1
	for i = 1, NUMBER_POOL do
		local anchor = Instance.new("Attachment")
		anchor.Parent = Workspace.Terrain
		local billboard = Instance.new("BillboardGui")
		billboard.Size = UDim2.fromOffset(80, 24)
		billboard.AlwaysOnTop = true
		billboard.LightInfluence = 0
		billboard.Adornee = anchor
		billboard.Enabled = false
		billboard.Parent = gui
		local label = Style.label(billboard, "", 18, true)
		label.AutomaticSize = Enum.AutomaticSize.None
		label.Size = UDim2.fromScale(1, 1)
		label.TextStrokeTransparency = 0.6
		numbers[i] =
			{ gui = billboard, label = label, anchor = anchor, startedAt = -math.huge, origin = Vector3.zero }
	end

	-- Kill popups stack downward from just right of the crosshair.
	local popupList = Instance.new("Frame")
	popupList.Name = "KillFeed"
	popupList.Position = UDim2.new(0.5, 40, 0.5, 26)
	popupList.Size = UDim2.fromOffset(300, 100)
	popupList.BackgroundTransparency = 1
	popupList.Parent = gui
	local listLayout = Instance.new("UIListLayout")
	listLayout.SortOrder = Enum.SortOrder.LayoutOrder
	listLayout.Padding = UDim.new(0, 2)
	listLayout.Parent = popupList
	local popups: { Popup } = {}
	local popupOrder = 0

	local function popup(text: string, color: Color3)
		popupOrder += 1
		local label = Style.label(popupList, text, 13, true)
		label.TextColor3 = color
		label.LayoutOrder = popupOrder
		label.TextStrokeTransparency = 0.7
		table.insert(popups, { label = label, startedAt = os.clock() })
		while #popups > POPUP_LIMIT do
			popups[1].label:Destroy()
			table.remove(popups, 1)
		end
	end

	Net.HitConfirm:onClient(function(hit: Types.HitConfirm)
		markerAt = os.clock()
		local color = if hit.killed then Theme.DANGER else Theme.TEXT
		for _, arm in arms do
			arm.BackgroundColor3 = color
		end
		scale.Scale = if hit.headshot then 1.35 else 1

		if ProfileController.settings().damageNumbers then
			local entry = numbers[nextNumber]
			nextNumber = nextNumber % NUMBER_POOL + 1
			entry.origin = hit.position + Vector3.new(math.random() - 0.5, 0.5, math.random() - 0.5)
			entry.anchor.WorldPosition = entry.origin
			entry.label.Text = tostring(math.round(hit.damage))
			entry.label.TextColor3 = if hit.killed
				then Theme.DANGER
				elseif hit.headshot then Theme.CRIT
				else Theme.TEXT
			entry.startedAt = os.clock()
			entry.gui.Enabled = true
		end

		if hit.killed then
			popup(`KILLED  {string.upper(hit.targetName)}`, Theme.TEXT)
			if hit.headshot then
				popup("HEADSHOT", Theme.CRIT)
			end
		end
	end)

	return function()
		local now = os.clock()

		local markerAlpha = math.clamp((now - markerAt) / MARKER_TIME, 0, 1)
		for _, arm in arms do
			arm.BackgroundTransparency = markerAlpha
		end

		for _, entry in numbers do
			if entry.gui.Enabled then
				local alpha = (now - entry.startedAt) / NUMBER_TIME
				if alpha >= 1 then
					entry.gui.Enabled = false
				else
					entry.anchor.WorldPosition = entry.origin + Vector3.yAxis * NUMBER_RISE * alpha
					entry.label.TextTransparency = alpha ^ 2
					entry.label.TextStrokeTransparency = 0.6 + 0.4 * alpha
				end
			end
		end

		for index = #popups, 1, -1 do
			local entry = popups[index]
			local alpha = (now - entry.startedAt) / POPUP_TIME
			if alpha >= 1 then
				entry.label:Destroy()
				table.remove(popups, index)
			elseif alpha > 0.7 then
				entry.label.TextTransparency = (alpha - 0.7) / 0.3
			end
		end
	end
end

return HitFeedback
