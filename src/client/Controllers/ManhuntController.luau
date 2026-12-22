--!strict
-- The manhunt board (brief §4.2, §7.3), opened with M. It is a full-screen
-- map overlay with tabs across the top: MANHUNT | ALL | BOUNTIES |
-- ASSIGNMENTS | RETALIATION | FACTION | MATCHMAKE. Under them runs the season
-- week timeline: done weeks filled, the current one ringed, future ones
-- hollow, and High-Value Target weeks as squares. The left column holds the
-- selected week's Scout card with its three objectives, then the HVT card
-- under a red banner. The right side is the district map, with the week's
-- hunting ground, the HVT hideout, the safehouses and you marked on it.
-- Locked weeks show "UNLOCKS IN 5D 15H". Q/E change tabs, A/D change weeks.

local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Game = require(Shared.Config.Game)
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local Map = require(Shared.Config.Map)
local Season = require(Shared.Config.Season)
local Quests = require(Shared.Config.Quests)
local NamedEnemies = require(Shared.Config.NamedEnemies)
local InputConfig = require(Shared.Config.Input)
local QuestMatch = require(Shared.Util.QuestMatch)
local Motion = require(Shared.Util.Motion)
local MenuController = require(script.Parent.MenuController)
local QuestController = require(script.Parent.QuestController)

type Tab = { id: string, label: string, enabled: boolean }

local MENU = "Manhunt"
local TABS: { Tab } = {
	{ id = "Manhunt", label = "MANHUNT", enabled = true },
	{ id = "All", label = "ALL", enabled = true },
	{ id = "Bounties", label = "BOUNTIES", enabled = true },
	{ id = "Assignments", label = "ASSIGNMENTS", enabled = true },
	{ id = "Retaliation", label = "RETALIATION", enabled = false },
	{ id = "Faction", label = "FACTION", enabled = false },
	{ id = "Matchmake", label = "MATCHMAKE", enabled = false },
}
local MENU_KEYS = {
	Enum.KeyCode.Q,
	Enum.KeyCode.E,
	Enum.KeyCode.A,
	Enum.KeyCode.D,
	Enum.KeyCode.Left,
	Enum.KeyCode.Right,
	Enum.KeyCode.M,
	Enum.KeyCode.ButtonL1,
	Enum.KeyCode.ButtonR1,
	Enum.KeyCode.DPadLeft,
	Enum.KeyCode.DPadRight,
	Enum.KeyCode.ButtonB,
}
local MAP_SIZE = 520 -- pixels for the whole 4 km square
local REFERENCE_HEIGHT = 760
local DIM = Color3.fromRGB(70, 74, 80)
local INK = Color3.fromRGB(16, 18, 20)
local TIER_COLORS = { Color3.fromRGB(46, 66, 54), Color3.fromRGB(70, 66, 48), Color3.fromRGB(82, 50, 46) }

local player = Players.LocalPlayer
local snapshot: Types.SeasonSnapshot? = nil
local isOpen = false
local tabIndex = 1
local selectedWeek = 1

local screen: ScreenGui? = nil
local tabBar: Frame? = nil
local timeline: Frame? = nil
local column: ScrollingFrame? = nil
local overlay: Frame? = nil -- map markers that change with the selection
local you: Frame? = nil

local ManhuntController = { priority = 48 }

local function text(parent: Instance, value: string, size: number, bold: boolean?, color: Color3?): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.FontFace = if bold then Theme.FONT_BOLD else Theme.FONT
	label.Text = value
	label.TextSize = size
	label.TextColor3 = color or Theme.TEXT
	label.TextXAlignment = Enum.TextXAlignment.Left
	label.AutomaticSize = Enum.AutomaticSize.XY
	label.Size = UDim2.fromOffset(0, 0)
	label.Parent = parent
	return label
end

local function box(parent: Instance, size: UDim2, color: Color3, transparency: number?): Frame
	local frame = Instance.new("Frame")
	frame.Size = size
	frame.BackgroundColor3 = color
	frame.BackgroundTransparency = transparency or 0
	frame.BorderSizePixel = 0
	frame.Parent = parent
	return frame
end

local function outline(parent: GuiObject, color: Color3, thickness: number, transparency: number?)
	local line = Instance.new("UIStroke")
	line.Color = color
	line.Thickness = thickness
	line.Transparency = transparency or 0
	line.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	line.Parent = parent
end

local function clear(container: Instance)
	for _, child in container:GetChildren() do
		if not child:IsA("UIListLayout") and not child:IsA("UIPadding") then
			child:Destroy()
		end
	end
end

local function now(): number
	return Workspace:GetServerTimeNow()
end

local function countdown(seconds: number): string
	if seconds <= 0 then
		return "UNLOCKS SOON"
	end
	local days = seconds // 86400
	local hours = (seconds % 86400) // 3600
	return if days > 0 then `UNLOCKS IN {days}D {hours}H` else `UNLOCKS IN {hours}H {(seconds % 3600) // 60}M`
end

local function progress(): Types.QuestProgress
	local current = snapshot
	return if current then current.progress else {}
end

local function latestWeek(): number
	local current = snapshot
	return if current then current.week else Season.weekAt(now())
end

local function weekDone(week: number): boolean
	local data = progress()
	local def = Season.WEEKS[week]
	return data[Season.scoutKey(week)] ~= nil and (def.hvt == nil or data[Season.hvtKey(week)] ~= nil)
end

-- Map --------------------------------------------------------------------------

local function toMap(x: number, z: number): UDim2
	return UDim2.fromOffset((x + Map.HALF) / Map.SIZE * MAP_SIZE, (z + Map.HALF) / Map.SIZE * MAP_SIZE)
end

local function marker(parent: Instance, position: Vector3, color: Color3, size: number, label: string?)
	local dot = box(parent, UDim2.fromOffset(size, size), color)
	dot.AnchorPoint = Vector2.new(0.5, 0.5)
	dot.Position = toMap(position.X, position.Z)
	dot.Rotation = 45
	dot.ZIndex = 4
	if label then
		local name = text(parent, label, 12, true, color)
		name.Position = toMap(position.X, position.Z) + UDim2.fromOffset(size, -6)
		name.ZIndex = 4
	end
end

local function buildMap(parent: Frame)
	for _, district in Map.DISTRICTS do
		local rect = district.rect
		local area = box(
			parent,
			UDim2.fromOffset(
				(rect.x1 - rect.x0) / Map.SIZE * MAP_SIZE,
				(rect.z1 - rect.z0) / Map.SIZE * MAP_SIZE
			),
			TIER_COLORS[district.tier] or TIER_COLORS[1],
			0.25
		)
		area.Name = district.id
		area.Position = toMap(rect.x0, rect.z0)
		outline(area, if district.id == "Contested" then Theme.DANGER else Theme.LINE, 1, 0.75)
		local name = text(area, string.upper(district.displayName), 12, true, Theme.TEXT_DIM)
		name.Position = UDim2.fromOffset(4, 3)
		name.TextWrapped = true
		name.AutomaticSize = Enum.AutomaticSize.Y
		name.Size = UDim2.new(1, -8, 0, 0)
	end
	for _, rect in Map.RIVER do
		local water = box(
			parent,
			UDim2.fromOffset(
				(rect.x1 - rect.x0) / Map.SIZE * MAP_SIZE,
				(rect.z1 - rect.z0) / Map.SIZE * MAP_SIZE
			),
			Color3.fromRGB(40, 70, 96),
			0.2
		)
		water.Position = toMap(rect.x0, rect.z0)
		water.ZIndex = 2
	end
	for _, site in { "Haven", "Clinic" } do
		marker(parent, Map.SITES[site].position, Theme.ACCENT, 8, string.upper(site))
	end
end

-- A site's position, or else the center of the zone part with that id.
local function placeOf(zoneId: string): Vector3?
	local site = Map.SITES[zoneId]
	if site then
		return site.position
	end
	for _, part in CollectionService:GetTagged("Zone") do
		if part:IsA("BasePart") and part:GetAttribute("ZoneId") == zoneId then
			return part.Position
		end
	end
	return nil
end

-- The selected week's hunting ground and HVT hideout.
local function drawOverlay()
	local layer = overlay
	if layer == nil then
		return
	end
	clear(layer)
	if TABS[tabIndex].id ~= "Manhunt" and TABS[tabIndex].id ~= "All" then
		return
	end
	local week = Season.WEEKS[selectedWeek]
	local highlighted: { [string]: boolean } = {}
	for _, objective in week.objectives do
		local district = objective.filter and objective.filter.district
		if district and not highlighted[district] then
			highlighted[district] = true
			local def = Map.district(district)
			if def then
				local rect = def.rect
				local zone = box(
					layer,
					UDim2.fromOffset(
						(rect.x1 - rect.x0) / Map.SIZE * MAP_SIZE,
						(rect.z1 - rect.z0) / Map.SIZE * MAP_SIZE
					),
					Theme.ACCENT,
					0.82
				)
				zone.Position = toMap(rect.x0, rect.z0)
				outline(zone, Theme.ACCENT, 2)
			end
		end
		local place = if objective.zone then placeOf(objective.zone) else nil
		if place then
			marker(layer, place, Theme.ACCENT, 10, string.upper(objective.text))
		end
	end
	local named = if week.hvt then NamedEnemies.get(week.hvt) else nil
	local hideout = if named then Map.SITES[named.site] else nil
	if named and hideout then
		local open = progress()[Season.scoutKey(selectedWeek)] ~= nil
		marker(
			layer,
			hideout.position,
			if open then Theme.DANGER else DIM,
			13,
			string.upper(named.displayName)
		)
	end
end

local function updateYou()
	local dot = you
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if dot == nil then
		return
	end
	dot.Visible = root ~= nil
	if root then
		dot.Position = toMap(root.Position.X, root.Position.Z)
		local look = root.CFrame.LookVector
		dot.Rotation = math.deg(math.atan2(look.X, -look.Z))
	end
end

-- Tabs and timeline --------------------------------------------------------------

local function drawTabs()
	local bar = tabBar
	if bar == nil then
		return
	end
	clear(bar)
	for index, tab in TABS do
		local selected = index == tabIndex
		local button = Instance.new("TextButton")
		button.AutoButtonColor = false
		button.Text = if tab.enabled then tab.label else `{tab.label}  SOON`
		button.FontFace = Theme.FONT_BOLD
		button.TextSize = 16
		button.TextColor3 = if selected then INK elseif tab.enabled then Theme.TEXT else DIM
		button.BackgroundColor3 = Theme.ACCENT
		button.BackgroundTransparency = if selected then 0 else 1
		button.AutomaticSize = Enum.AutomaticSize.X
		button.Size = UDim2.fromOffset(0, 30)
		button.LayoutOrder = index
		local padding = Instance.new("UIPadding")
		padding.PaddingLeft = UDim.new(0, 14)
		padding.PaddingRight = UDim.new(0, 14)
		padding.Parent = button
		button.Activated:Connect(function()
			if tab.enabled then
				tabIndex = index
				ManhuntController.render()
			end
		end)
		button.Parent = bar
	end
end

local function drawTimeline()
	local row = timeline
	if row == nil then
		return
	end
	clear(row)
	local latest = latestWeek()
	local count = #Season.WEEKS
	local width = 640
	local spacing = width / (count - 1)
	local heading =
		text(row, `WEEK {math.min(latest, count)} / {count}   ·   {Season.NAME}`, 12, true, Theme.TEXT_DIM)
	heading.Position = UDim2.fromOffset(0, 0)
	local rail = box(row, UDim2.fromOffset(width, 2), DIM)
	rail.Position = UDim2.fromOffset(10, 39)
	local filled = box(row, UDim2.fromOffset((math.min(latest, count) - 1) * spacing, 2), Theme.ACCENT)
	filled.Position = UDim2.fromOffset(10, 39)
	for week = 1, count do
		local def = Season.WEEKS[week]
		local done = weekDone(week)
		local unlocked = week <= latest
		local node = Instance.new("TextButton")
		node.Text = ""
		node.AutoButtonColor = false
		node.AnchorPoint = Vector2.new(0.5, 0.5)
		node.Position = UDim2.fromOffset(10 + (week - 1) * spacing, 40)
		node.Size = UDim2.fromOffset(if def.hvt then 16 else 14, if def.hvt then 16 else 14)
		node.BackgroundColor3 = if done then Theme.ACCENT else Theme.PANEL
		node.BorderSizePixel = 0
		node.ZIndex = 3
		if def.hvt == nil then
			local corner = Instance.new("UICorner")
			corner.CornerRadius = UDim.new(0.5, 0)
			corner.Parent = node
		end
		outline(
			node,
			if week == latest then Theme.ACCENT elseif unlocked then Theme.TEXT else DIM,
			if week == latest then 3 else 2
		)
		node.Activated:Connect(function()
			selectedWeek = week
			ManhuntController.render()
		end)
		node.Parent = row
		local number = text(
			row,
			tostring(week),
			10,
			week == selectedWeek,
			if week == selectedWeek then Theme.ACCENT else Theme.TEXT_DIM
		)
		number.AnchorPoint = Vector2.new(0.5, 0)
		number.Position = UDim2.fromOffset(10 + (week - 1) * spacing, 54)
		if week == selectedWeek then
			local tick = box(row, UDim2.fromOffset(18, 2), Theme.ACCENT)
			tick.AnchorPoint = Vector2.new(0.5, 0)
			tick.Position = UDim2.fromOffset(10 + (week - 1) * spacing, 70)
		end
	end
end

-- Cards ----------------------------------------------------------------------------

local function card(parent: Instance, order: number, banner: Color3?): Frame
	local frame = box(parent, UDim2.fromScale(1, 0), Theme.PANEL, 0.15)
	frame.AutomaticSize = Enum.AutomaticSize.Y
	frame.LayoutOrder = order
	outline(frame, Theme.LINE, 1, 0.8)
	local layout = Instance.new("UIListLayout")
	layout.Padding = UDim.new(0, 6)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = frame
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 14)
	padding.PaddingRight = UDim.new(0, 14)
	padding.PaddingTop = UDim.new(0, if banner then 0 else 12)
	padding.PaddingBottom = UDim.new(0, 12)
	padding.Parent = frame
	if banner then
		local strip = box(frame, UDim2.new(1, 28, 0, 26), banner)
		strip.LayoutOrder = 0
		local label = text(strip, "HIGH-VALUE TARGET", 12, true, Theme.TEXT)
		label.Position = UDim2.fromOffset(14, 5)
		local stripPadding = Instance.new("UIPadding")
		stripPadding.PaddingLeft = UDim.new(0, -14)
		stripPadding.Parent = strip
	end
	return frame
end

local function objectiveRow(parent: Instance, order: number, index: number, label: string, done: boolean)
	local row = Instance.new("TextButton")
	row.AutoButtonColor = false
	row.Text = ""
	row.BackgroundColor3 = Theme.ACCENT
	row.BackgroundTransparency = 1
	row.BorderSizePixel = 0
	row.Size = UDim2.new(1, 0, 0, 30)
	row.LayoutOrder = order
	row.Parent = parent
	local check = box(row, UDim2.fromOffset(14, 14), if done then Theme.ACCENT else Theme.PANEL)
	check.AnchorPoint = Vector2.new(0, 0.5)
	check.Position = UDim2.new(0, 6, 0.5, 0)
	outline(check, if done then Theme.ACCENT else Theme.TEXT_DIM, 1)
	if done then
		local mark = text(check, "✓", 12, true, INK)
		mark.AnchorPoint = Vector2.new(0.5, 0.5)
		mark.Position = UDim2.fromScale(0.5, 0.5)
		mark.TextXAlignment = Enum.TextXAlignment.Center
	end
	local words =
		text(row, `OBJECTIVE {index}:  {label}`, 13, true, if done then Theme.TEXT_DIM else Theme.TEXT)
	words.AnchorPoint = Vector2.new(0, 0.5)
	words.Position = UDim2.new(0, 30, 0.5, 0)
	row.MouseEnter:Connect(function()
		row.BackgroundTransparency = 0
		words.TextColor3 = INK
	end)
	row.MouseLeave:Connect(function()
		row.BackgroundTransparency = 1
		words.TextColor3 = if done then Theme.TEXT_DIM else Theme.TEXT
	end)
end

local function scoutCard(parent: Instance, week: number, order: number)
	local def = Season.WEEKS[week]
	local data = progress()
	local unlocked = week <= latestWeek()
	local finished = data[Season.scoutKey(week)] ~= nil
	local frame = card(parent, order, nil)
	text(frame, string.upper(def.scout), 22, true, if unlocked then Theme.TEXT else DIM).LayoutOrder = 1
	local status = if not unlocked
		then countdown(Season.unlocksAt(week) - now())
		elseif finished then "✓ COMPLETED"
		else "IN PROGRESS"
	text(
		frame,
		`{status}   ·   {string.upper(def.region)}`,
		12,
		true,
		if finished then Theme.ACCENT elseif unlocked then Theme.TEXT_DIM else DIM
	).LayoutOrder =
		2
	if not unlocked then
		return
	end
	for index, objective in def.objectives do
		local have = data[Season.objectiveKey(week, index)] or 0
		local need = QuestMatch.required(objective)
		local label = string.upper(objective.text) .. (if need > 1 then `  {have}/{need}` else "")
		objectiveRow(frame, 10 + index, index, label, finished or have >= need)
	end
	text(frame, `REWARD  {def.reward.xp} XP  ·  {def.reward.scrip} SCRIP`, 12, true, Theme.TEXT_DIM).LayoutOrder =
		20
end

local function hvtCard(parent: Instance, week: number, order: number)
	local def = Season.WEEKS[week]
	local named = if def.hvt then NamedEnemies.get(def.hvt) else nil
	if named == nil or week > latestWeek() then
		return
	end
	local data = progress()
	local open = data[Season.scoutKey(week)] ~= nil
	local dead = data[Season.hvtKey(week)] ~= nil
	local frame = card(parent, order, if open then Theme.DANGER else DIM)
	text(frame, string.upper(named.displayName), 20, true, if open then Theme.TEXT else Theme.TEXT_DIM).LayoutOrder =
		1
	text(frame, string.upper(named.title), 12, true, Theme.TEXT_DIM).LayoutOrder = 2
	local status = if dead
		then "✓ ELIMINATED"
		elseif open then "HUNT THEM DOWN  ·  MARKED ON THE MAP"
		else "COMPLETE THE SCOUT TO REVEAL THEIR HIDEOUT"
	text(frame, status, 12, true, if dead then Theme.ACCENT elseif open then Theme.DANGER else DIM).LayoutOrder =
		3
	local reward = def.hvtReward
	if reward then
		text(
			frame,
			`REWARD  {reward.xp} XP  ·  {reward.scrip} SCRIP{if reward.rarity then "  ·  GEAR" else ""}`,
			11,
			true,
			Theme.TEXT_DIM
		).LayoutOrder =
			4
	end
end

local function questList(parent: Instance, order: number, title: string, filter: (Quests.Quest) -> boolean)
	local frame = card(parent, order, nil)
	text(frame, title, 16, true).LayoutOrder = 1
	local current = QuestController.getSnapshot()
	local shown = 0
	for _, quest in Quests.LIST do
		local state = current and current.active[quest.id]
		if filter(quest) and (state or title == "BOUNTIES") then
			shown += 1
			local objective = if state then QuestMatch.current(quest, state) else nil
			local line = if objective and state
				then QuestMatch.objectiveText(objective, state.count)
				elseif state then "Ready to turn in"
				else QuestController.status(quest)
			text(frame, string.upper(quest.title), 13, true, Theme.ACCENT).LayoutOrder = 10 + shown * 2
			text(frame, line, 15, false, Theme.TEXT_DIM).LayoutOrder = 11 + shown * 2
		end
	end
	if shown == 0 then
		text(frame, "NOTHING ACTIVE", 12, true, DIM).LayoutOrder = 2
	end
end

local function roguesCard(parent: Instance, order: number)
	local frame = card(parent, order, nil)
	text(frame, "ROGUE AGENTS", 16, true, Theme.DANGER).LayoutOrder = 1
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local shown = 0
	for _, other in Players:GetPlayers() do
		local body = other.Character
		local otherRoot = body and body:FindFirstChild("HumanoidRootPart") :: BasePart?
		if other ~= player and body and otherRoot and body:GetAttribute("Rogue") == true then
			shown += 1
			local distance = if root
				then math.floor((otherRoot.Position - root.Position).Magnitude * 0.28)
				else 0
			local bounty = body:GetAttribute("Bounty")
			text(
				frame,
				`{string.upper(other.DisplayName)}  ·  BOUNTY {if type(bounty) == "number" then bounty else 0}  ·  {distance} M`,
				12,
				true
			).LayoutOrder = 10
				+ shown
		end
	end
	if shown == 0 then
		text(frame, "NO ROGUES ON THE SERVER", 12, true, DIM).LayoutOrder = 2
	end
end

function ManhuntController.render()
	if not isOpen then
		return
	end
	drawTabs()
	drawTimeline()
	drawOverlay()
	local list = column
	if list == nil then
		return
	end
	clear(list)
	local tab = TABS[tabIndex].id
	if tab == "Manhunt" then
		scoutCard(list, selectedWeek, 1)
		hvtCard(list, selectedWeek, 2)
	elseif tab == "All" then
		scoutCard(list, selectedWeek, 1)
		hvtCard(list, selectedWeek, 2)
		questList(list, 3, "ASSIGNMENTS", function(quest)
			return not quest.pvp
		end)
		questList(list, 4, "BOUNTIES", function(quest)
			return quest.pvp == true
		end)
	elseif tab == "Bounties" then
		questList(list, 1, "BOUNTIES", function(quest)
			return quest.pvp == true
		end)
		roguesCard(list, 2)
	elseif tab == "Assignments" then
		questList(list, 1, "ASSIGNMENTS", function(quest)
			return not quest.pvp
		end)
	end
end

local function stepTab(delta: number)
	local index = tabIndex
	repeat
		index = (index - 1 + delta) % #TABS + 1
	until TABS[index].enabled
	tabIndex = index
	ManhuntController.render()
end

local function onKey(key: Enum.KeyCode)
	if key == Enum.KeyCode.Q or key == Enum.KeyCode.ButtonL1 then
		stepTab(-1)
	elseif key == Enum.KeyCode.E or key == Enum.KeyCode.ButtonR1 then
		stepTab(1)
	elseif key == Enum.KeyCode.A or key == Enum.KeyCode.Left or key == Enum.KeyCode.DPadLeft then
		selectedWeek = math.max(1, selectedWeek - 1)
		ManhuntController.render()
	elseif key == Enum.KeyCode.D or key == Enum.KeyCode.Right or key == Enum.KeyCode.DPadRight then
		selectedWeek = math.min(#Season.WEEKS, selectedWeek + 1)
		ManhuntController.render()
	elseif key == Enum.KeyCode.M or key == Enum.KeyCode.ButtonB then
		ManhuntController.close()
	end
end

function ManhuntController.open()
	if not Game.SEASON then
		return
	end
	if isOpen or not MenuController.canOpen() then
		return
	end
	selectedWeek = math.min(latestWeek(), #Season.WEEKS)
	isOpen = true
	local opened = MenuController.open(MENU, MENU_KEYS, onKey, function()
		isOpen = false
		if screen then
			screen.Enabled = false
		end
	end)
	if not opened then
		isOpen = false
		return
	end
	if screen then
		Motion.reveal(screen)
		screen.Enabled = true
	end
	ManhuntController.render()
	updateYou()
end

function ManhuntController.close()
	MenuController.close(MENU)
end

local function build()
	local gui = Instance.new("ScreenGui")
	gui.Name = "AG_Manhunt"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 12
	gui.Enabled = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	local backdrop = box(gui, UDim2.fromScale(1, 1), Color3.fromRGB(10, 12, 14), 0.08)
	backdrop.Name = "Backdrop"

	-- everything else is laid out on a 1280 x 760 canvas, scaled to the screen
	local canvas = box(gui, UDim2.fromOffset(1280, REFERENCE_HEIGHT), Color3.new(), 1)
	canvas.AnchorPoint = Vector2.new(0.5, 0.5)
	canvas.Position = UDim2.fromScale(0.5, 0.5)
	local scale = Instance.new("UIScale")
	scale.Parent = canvas
	local function fit()
		local camera = Workspace.CurrentCamera
		local size = if camera then camera.ViewportSize else Vector2.new(1280, REFERENCE_HEIGHT)
		scale.Scale = math.clamp(math.min(size.Y / REFERENCE_HEIGHT, size.X / 1280), 0.5, 1.4)
	end
	fit()
	local camera = Workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	end

	local bar = box(canvas, UDim2.new(1, -80, 0, 30), Color3.new(), 1)
	bar.Position = UDim2.fromOffset(40, 28)
	local barLayout = Instance.new("UIListLayout")
	barLayout.FillDirection = Enum.FillDirection.Horizontal
	barLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	barLayout.SortOrder = Enum.SortOrder.LayoutOrder
	barLayout.Padding = UDim.new(0, 4)
	barLayout.Parent = bar
	tabBar = bar
	local rule = box(canvas, UDim2.new(1, -80, 0, 1), Theme.LINE, 0.8)
	rule.Position = UDim2.fromOffset(40, 62)

	local row = box(canvas, UDim2.fromOffset(660, 76), Color3.new(), 1)
	row.Position = UDim2.fromOffset(40, 78)
	timeline = row

	local list = Instance.new("ScrollingFrame")
	list.BackgroundTransparency = 1
	list.BorderSizePixel = 0
	list.Position = UDim2.fromOffset(40, 166)
	list.Size = UDim2.fromOffset(470, 540)
	list.CanvasSize = UDim2.new()
	list.AutomaticCanvasSize = Enum.AutomaticSize.Y
	list.ScrollBarThickness = 3
	list.ScrollBarImageColor3 = Theme.ACCENT
	local listLayout = Instance.new("UIListLayout")
	listLayout.Padding = UDim.new(0, 10)
	listLayout.SortOrder = Enum.SortOrder.LayoutOrder
	listLayout.Parent = list
	list.Parent = canvas
	column = list

	local mapFrame = box(canvas, UDim2.fromOffset(MAP_SIZE, MAP_SIZE), Theme.PANEL, 0.3)
	mapFrame.Position = UDim2.fromOffset(1280 - 40 - MAP_SIZE, 166)
	mapFrame.ClipsDescendants = true
	outline(mapFrame, Theme.LINE, 1, 0.7)
	buildMap(mapFrame)
	local layer = box(mapFrame, UDim2.fromScale(1, 1), Color3.new(), 1)
	layer.ZIndex = 3
	overlay = layer
	local arrow = box(mapFrame, UDim2.fromOffset(10, 10), Theme.TEXT)
	arrow.AnchorPoint = Vector2.new(0.5, 0.5)
	arrow.ZIndex = 5
	outline(arrow, INK, 2)
	you = arrow
	local mapTitle = text(canvas, "THE CITY", 12, true, Theme.TEXT_DIM)
	mapTitle.Position = UDim2.fromOffset(1280 - 40 - MAP_SIZE, 146)

	local hints = text(canvas, "Q / E  TABS     A / D  WEEKS     M  CLOSE", 12, true, Theme.TEXT_DIM)
	hints.Position = UDim2.fromOffset(40, REFERENCE_HEIGHT - 34)

	gui.Parent = player:WaitForChild("PlayerGui")
	screen = gui
end

function ManhuntController.init()
	if not Game.SEASON then
		return
	end
	Net.SeasonSnapshot:onClient(function(payload: Types.SeasonSnapshot)
		snapshot = payload
		ManhuntController.render()
	end)
end

function ManhuntController.start()
	if not Game.SEASON then
		return
	end
	build()
	ContextActionService:BindActionAtPriority(
		"AG_Manhunt",
		function(_: string, state: Enum.UserInputState): Enum.ContextActionResult
			if state == Enum.UserInputState.Begin then
				if isOpen then
					ManhuntController.close()
				else
					ManhuntController.open()
				end
			end
			return Enum.ContextActionResult.Sink
		end,
		false,
		InputConfig.PRIORITY + 30,
		Enum.KeyCode.M
	)
	local nextUpdate = 0
	local function profiledManhunt()
		if isOpen and os.clock() >= nextUpdate then
			nextUpdate = os.clock() + 0.25
			updateYou()
		end
	end
	RunService.RenderStepped:Connect(function()
		debug.profilebegin("AG_Manhunt")
		profiledManhunt()
		debug.profileend()
	end)
end

return ManhuntController
