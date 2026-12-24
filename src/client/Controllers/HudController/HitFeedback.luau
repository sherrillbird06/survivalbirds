--!strict
-- Feedback for server-confirmed hits, part of the combat HUD: four short arcs round the reticle on
-- every hit (white, red on a kill, larger on a headshot), and a kill line beside the reticle only
-- when the kill was another player. No damage numbers by design.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local CombatHud = require(Shared.Util.CombatHud)
local HudStyle = require(script.Parent.HudStyle)
local aimPoint = require(script.Parent.AimPoint)

type Popup = { line: Frame, label: TextLabel, startedAt: number }

local MARKER_TIME = 0.25
local MARKER_DIAMETER = 30
local MARKER_THICKNESS = 2
local HEADSHOT_SCALE = 1.4
local POPUP_TIME = 2.2
local POPUP_LIMIT = 4

-- A conical gradient tiled four times round the ring leaves four arcs of ARC_SHARE of a quarter
-- each, centred on the diagonals.
local ARC_SHARE = 0.34
local ARC_ROTATION = 0 -- Studio-checked: 0 puts the arcs on the diagonals

local HitFeedback = {}

local function arcs(): NumberSequence
	local from, to = 0.5 - ARC_SHARE / 2, 0.5 + ARC_SHARE / 2
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(from - 0.001, 1),
		NumberSequenceKeypoint.new(from, 0),
		NumberSequenceKeypoint.new(to, 0),
		NumberSequenceKeypoint.new(to + 0.001, 1),
		NumberSequenceKeypoint.new(1, 1),
	})
end

function HitFeedback.mount(_gui: ScreenGui, combat: Frame): ((dt: number) -> ())?
	local holder = Instance.new("Frame")
	holder.Name = "Hits"
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.Position = UDim2.fromScale(0.5, 0.5)
	holder.Size = UDim2.fromOffset(420, 220)
	holder.BackgroundTransparency = 1
	holder.Parent = combat

	local marker = Instance.new("Frame")
	marker.Name = "Hitmarker"
	marker.AnchorPoint = Vector2.new(0.5, 0.5)
	marker.Position = UDim2.fromScale(0.5, 0.5)
	marker.Size = UDim2.fromOffset(MARKER_DIAMETER, MARKER_DIAMETER)
	marker.BackgroundTransparency = 1
	marker.Parent = holder
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(1, 0)
	corner.Parent = marker
	local scale = Instance.new("UIScale")
	scale.Parent = marker
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = MARKER_THICKNESS
	stroke.Color = HudStyle.WHITE
	stroke.Transparency = 1
	stroke.Parent = marker
	local gradient = Instance.new("UIGradient")
	gradient.Type = Enum.GradientType.Conical
	gradient.Scale = 0.25
	gradient.TileMode = Enum.GradientTileMode.Repeat
	gradient.Rotation = ARC_ROTATION
	gradient.Transparency = arcs()
	gradient.Parent = stroke
	local markerAt = -math.huge

	-- Player-kill lines stack downward from just right of the reticle.
	local popupList = Instance.new("Frame")
	popupList.Name = "KillFeed"
	popupList.Position = UDim2.new(0.5, 40, 0.5, 26)
	popupList.Size = UDim2.fromOffset(170, 80)
	popupList.BackgroundTransparency = 1
	popupList.Parent = holder
	local listLayout = Instance.new("UIListLayout")
	listLayout.SortOrder = Enum.SortOrder.LayoutOrder
	listLayout.Padding = UDim.new(0, 2)
	listLayout.Parent = popupList
	local popups: { Popup } = {}
	local popupOrder = 0

	local function popup(text: string)
		popupOrder += 1
		-- On the same dark see-through backing as the prompts, so it reads on pale tile.
		local line = Instance.new("Frame")
		line.AutomaticSize = Enum.AutomaticSize.XY
		line.Size = UDim2.fromOffset(0, 0)
		line.LayoutOrder = popupOrder
		line.BackgroundColor3 = HudStyle.BLACK
		line.BackgroundTransparency = HudStyle.BACKING
		line.BorderSizePixel = 0
		line.Parent = popupList
		local pad = Instance.new("UIPadding")
		pad.PaddingLeft = UDim.new(0, 6)
		pad.PaddingRight = UDim.new(0, 6)
		pad.PaddingTop = UDim.new(0, 2)
		pad.PaddingBottom = UDim.new(0, 2)
		pad.Parent = line
		local label = Instance.new("TextLabel")
		label.AutomaticSize = Enum.AutomaticSize.XY
		label.Size = UDim2.fromOffset(0, 16)
		label.Text = text
		HudStyle.tag(label, "Hud", "HudSmall")
		label.Parent = line
		table.insert(popups, { line = line, label = label, startedAt = os.clock() })
		while #popups > POPUP_LIMIT do
			popups[1].line:Destroy()
			table.remove(popups, 1)
		end
	end

	Net.HitConfirm:onClient(function(hit: Types.HitConfirm)
		if not hit.landed then
			return -- it passed through
		end
		markerAt = os.clock()
		stroke.Color = if hit.killed then Theme.DANGER else HudStyle.WHITE
		scale.Scale = if hit.headshot then HEADSHOT_SCALE else 1

		if hit.killed and hit.targetIsPlayer then
			popup(`KILLED  {string.upper(hit.targetName)}`)
		end
	end)

	return function()
		local now = os.clock()
		holder.Position = aimPoint()
		local markerAlpha = math.clamp((now - markerAt) / MARKER_TIME, 0, 1)
		stroke.Transparency = markerAlpha * markerAlpha

		for index = #popups, 1, -1 do
			local entry = popups[index]
			local alpha = (now - entry.startedAt) / POPUP_TIME
			if alpha >= 1 then
				entry.line:Destroy()
				table.remove(popups, index)
			elseif alpha > 0.7 then
				local fadeOut = (alpha - 0.7) / 0.3
				entry.label.TextTransparency = fadeOut
				entry.line.BackgroundTransparency =
					CombatHud.backingTransparency(HudStyle.BACKING, 1 - fadeOut)
			end
		end
	end
end

return HitFeedback
