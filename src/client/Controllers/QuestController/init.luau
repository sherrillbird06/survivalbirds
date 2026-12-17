--!strict
-- Quests on the client: keeps the server's quest snapshot, runs the giver
-- dialog (opened by the server after Talk) and the quest log (J), tracks one
-- quest for the HUD tracker and the world waypoint, puts "!" / "?" markers over
-- givers, and shows quest-only prompts (interact, pickup) only while a quest
-- needs them. Accepting, abandoning and turning in are requests to the server.

local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Game = require(Shared.Config.Game)
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local InputConfig = require(Shared.Config.Input)
local Quests = require(Shared.Config.Quests)
local QuestGivers = require(Shared.Config.QuestGivers)
local Map = require(Shared.Config.Map)
local Areas = require(Shared.Config.Areas)
local Travel = require(Shared.Util.Travel)
local QuestMatch = require(Shared.Util.QuestMatch)
local MenuController = require(script.Parent.MenuController)
local ProfileController = require(script.Parent.ProfileController)
local Panel = require(script.Panel)

type Quest = Quests.Quest
type Row = Panel.Row

local MENU = "Quests"
local ABANDON_CONFIRM_SECONDS = 2
local NPC_TAG = "QuestGiverNpc"
local STUDS_TO_METERS = 0.28
local STATUS_ORDER: { [string]: number } = { Ready = 1, Available = 2, Active = 3, Locked = 4, Completed = 5 }
local MENU_KEYS = {
	Enum.KeyCode.W,
	Enum.KeyCode.S,
	Enum.KeyCode.Up,
	Enum.KeyCode.Down,
	Enum.KeyCode.F,
	Enum.KeyCode.X,
	Enum.KeyCode.T,
	Enum.KeyCode.J,
	Enum.KeyCode.ButtonA,
	Enum.KeyCode.ButtonX,
	Enum.KeyCode.ButtonY,
	Enum.KeyCode.ButtonB,
	Enum.KeyCode.DPadUp,
	Enum.KeyCode.DPadDown,
}

local player = Players.LocalPlayer
local rng = Random.new()

local snapshot: Types.QuestSnapshot? = nil
local tracked: string? = nil
local isOpen = false
local dialogGiver: string? = nil -- nil = quest log
local bark: string? = nil
local selectedIndex = 1
local abandonArmedId: string? = nil
local abandonArmedAt = -math.huge
local panel: Panel.Panel? = nil
local markers: { [Model]: { label: TextLabel, marker: TextLabel } } = {}
local waypointPart: Part? = nil
local waypointLabel: TextLabel? = nil

local QuestController = {
	priority = 42,
	-- Fires () after a new snapshot or a tracking change.
	Changed = Signal.new(),
}

local function level(): number
	local profile = ProfileController.get()
	return if profile then profile.level else 1
end

function QuestController.status(quest: Quest): QuestMatch.Status
	local current = snapshot
	if current == nil then
		return "Locked"
	end
	return QuestMatch.status(quest, current, level(), current.pvp)
end

-- The tracked quest, or the most recently accepted active one.
function QuestController.getTracked(): (Quest?, Types.QuestState?)
	local current = snapshot
	if current == nil then
		return nil, nil
	end
	if tracked and current.active[tracked] then
		return Quests.get(tracked), current.active[tracked]
	end
	local bestId: string? = nil
	local bestAt = -math.huge
	for questId, state in current.active do
		if state.acceptedAt > bestAt then
			bestId, bestAt = questId, state.acceptedAt
		end
	end
	if bestId then
		return Quests.get(bestId), current.active[bestId]
	end
	return nil, nil
end

local function taggedWith(tag: string, attribute: string, value: string): BasePart?
	for _, instance in CollectionService:GetTagged(tag) do
		if instance:IsA("BasePart") and instance:GetAttribute(attribute) == value then
			return instance
		end
	end
	return nil
end

local function giverModel(giverId: string): Model?
	for _, instance in CollectionService:GetTagged(NPC_TAG) do
		if instance:IsA("Model") and instance:GetAttribute("GiverId") == giverId then
			return instance
		end
	end
	return nil
end

-- The latest quest snapshot (active and completed quests), if any.
function QuestController.getSnapshot(): Types.QuestSnapshot?
	return snapshot
end

local function myPosition(): Vector3
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	return if root then root.Position else Vector3.zero
end

-- Where the tracked quest wants the player next, and what to call it.
function QuestController.getWaypoint(): (Vector3?, string?)
	local quest, state = QuestController.getTracked()
	if quest == nil or state == nil then
		return nil, nil
	end
	local objective = QuestMatch.current(quest, state)
	local giverId = if objective == nil
		then quest.giver
		elseif objective.type == "Deliver" then objective.to
		else nil
	if giverId then
		local model = giverModel(giverId)
		local giver = QuestGivers.get(giverId)
		local name = if giver then giver.displayName else giverId
		if model == nil and Map.WORLD == "Greybox" and Areas.current() ~= "Hub" then
			-- the givers are in the Undercroft's place: point at the way down
			local at, note = Travel.waypoint(Areas.current(), myPosition(), Vector3.zero, "Hub")
			return at, note or name
		end
		return if model then model:GetPivot().Position else nil, name
	end
	if objective == nil then
		return nil, nil
	end
	local part: BasePart? = nil
	if objective.type == "Interact" and objective.target then
		part = taggedWith("QuestInteract", "InteractId", objective.target)
	elseif objective.type == "Retrieve" and objective.item then
		part = taggedWith("QuestPickup", "ItemId", objective.item)
	end
	if part == nil and objective.zone then
		part = taggedWith("Zone", "ZoneId", objective.zone)
	end
	local zoneAt = if objective.zone then Travel.zoneTarget(objective.zone) else nil
	if part == nil and Map.WORLD == "Greybox" and zoneAt then
		-- in another area's place: the way there (Util/Travel.waypoint)
		local at, note = Travel.waypoint(Areas.current(), myPosition(), zoneAt)
		return at, note or objective.text
	end
	return if part then part.Position else nil, objective.text
end

-- Distance in meters from the character to a point.
function QuestController.distanceTo(position: Vector3): number?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	return if root then math.floor((root.Position - position).Magnitude * STUDS_TO_METERS + 0.5) else nil
end

local function rows(): { Row }
	local current = snapshot
	local list: { Row } = {}
	if current == nil then
		return list
	end
	if dialogGiver then
		for _, quest in Quests.byGiver(dialogGiver) do
			local row: Row =
				{ quest = quest, status = QuestController.status(quest), state = current.active[quest.id] }
			if not (quest.pvp and row.status == "Locked") then -- PvP quests stay hidden until PvP exists
				table.insert(list, row)
			end
		end
	else
		for questId, state in current.active do
			local quest = Quests.get(questId)
			if quest then
				table.insert(list, { quest = quest, status = QuestController.status(quest), state = state })
			end
		end
	end
	table.sort(list, function(a: Row, b: Row): boolean
		local oa, ob = STATUS_ORDER[a.status] or 9, STATUS_ORDER[b.status] or 9
		if oa ~= ob then
			return oa < ob
		end
		return a.quest.title < b.quest.title
	end)
	return list
end

local function primaryFor(row: Row?): string?
	if row == nil or dialogGiver == nil or row.quest.giver ~= dialogGiver then
		return nil
	end
	if row.status == "Available" then
		return "ACCEPT"
	elseif row.status == "Ready" then
		return "TURN IN"
	end
	return nil
end

local function render()
	local view = panel
	if view == nil or not isOpen then
		return
	end
	local list = rows()
	selectedIndex = math.clamp(selectedIndex, 1, math.max(1, #list))
	local row = list[selectedIndex]
	local current = snapshot
	local giver = if dialogGiver then QuestGivers.get(dialogGiver) else nil
	local active = row ~= nil and (row.status == "Active" or row.status == "Ready")
	local trackedQuest = QuestController.getTracked()
	view.render({
		title = if giver then `{giver.displayName} · {giver.title}` else "Quest Log",
		bark = bark,
		rows = list,
		selected = row,
		tracked = if trackedQuest then trackedQuest.id else nil,
		lockReason = if row
				and row.status == "Locked"
				and current
			then QuestMatch.lockReason(row.quest, current, level(), current.pvp)
			else nil,
		primary = primaryFor(row),
		canAbandon = active,
		abandonArmed = active
			and row ~= nil
			and abandonArmedId == row.quest.id
			and os.clock() - abandonArmedAt < ABANDON_CONFIRM_SECONDS,
		canTrack = active and row ~= nil and tracked ~= row.quest.id,
		closeKey = "J",
	})
end

local function sayBark(kind: "greet" | "accept" | "turnIn" | "idle")
	local giver = if dialogGiver then QuestGivers.get(dialogGiver) else nil
	if giver then
		local lines = giver.barks[kind]
		bark = lines[rng:NextInteger(1, #lines)]
	end
end

local function onKey(key: Enum.KeyCode)
	local list = rows()
	local row = list[selectedIndex]
	if key == Enum.KeyCode.W or key == Enum.KeyCode.Up or key == Enum.KeyCode.DPadUp then
		selectedIndex = math.max(1, selectedIndex - 1)
	elseif key == Enum.KeyCode.S or key == Enum.KeyCode.Down or key == Enum.KeyCode.DPadDown then
		selectedIndex = math.min(#list, selectedIndex + 1)
	elseif key == Enum.KeyCode.F or key == Enum.KeyCode.ButtonA then
		local primary = primaryFor(row)
		if row and primary then
			Net.QuestAction:fireServer({
				action = if primary == "ACCEPT" then "Accept" else "TurnIn",
				questId = row.quest.id,
			})
			sayBark(if primary == "ACCEPT" then "accept" else "turnIn")
			if primary == "ACCEPT" then
				tracked = row.quest.id
			end
		end
	elseif key == Enum.KeyCode.X or key == Enum.KeyCode.ButtonX then
		if row and (row.status == "Active" or row.status == "Ready") then
			if abandonArmedId == row.quest.id and os.clock() - abandonArmedAt < ABANDON_CONFIRM_SECONDS then
				abandonArmedId = nil
				Net.QuestAction:fireServer({ action = "Abandon", questId = row.quest.id })
			else
				abandonArmedId = row.quest.id
				abandonArmedAt = os.clock()
				task.delay(ABANDON_CONFIRM_SECONDS, render)
			end
		end
	elseif key == Enum.KeyCode.T or key == Enum.KeyCode.ButtonY then
		if row and (row.status == "Active" or row.status == "Ready") then
			tracked = row.quest.id
			QuestController.Changed:Fire()
		end
	elseif key == Enum.KeyCode.J or key == Enum.KeyCode.ButtonB then
		QuestController.close()
		return
	end
	render()
end

-- Opens a giver's dialog, or the quest log when `giverId` is nil.
function QuestController.open(giverId: string?)
	if not Game.QUESTS then
		return
	end
	if not MenuController.canOpen() then
		return -- main menu or customizer is up
	end
	dialogGiver = giverId
	selectedIndex = 1
	abandonArmedId = nil
	bark = nil
	if giverId then
		local hasWork = false
		for _, quest in Quests.byGiver(giverId) do
			local status = QuestController.status(quest)
			if status == "Available" or status == "Ready" or status == "Active" then
				hasWork = true
			end
		end
		sayBark(if hasWork then "greet" else "idle")
	end
	isOpen = true
	MenuController.open(MENU, MENU_KEYS, onKey, function()
		isOpen = false
		if panel then
			panel.setVisible(false)
		end
	end)
	if panel then
		panel.setVisible(true)
	end
	render()
end

function QuestController.isOpen(): boolean
	return isOpen
end

function QuestController.close()
	MenuController.close(MENU)
end

-- Quest-only prompts are enabled locally only while one of our quests needs them.
local function refreshPrompts()
	local current = snapshot
	local targets: { [string]: boolean } = {}
	local items: { [string]: boolean } = {}
	if current then
		for questId, state in current.active do
			local quest = Quests.get(questId)
			local objective = if quest then QuestMatch.current(quest, state) else nil
			if objective and objective.type == "Interact" and objective.target then
				targets[objective.target] = true
			elseif objective and objective.type == "Retrieve" and objective.item then
				items[objective.item] = true
			end
		end
	end
	for _, tag in { "QuestInteract", "QuestPickup" } do
		for _, part in CollectionService:GetTagged(tag) do
			for _, child in part:GetChildren() do
				if child:IsA("ProximityPrompt") and child:GetAttribute("QuestOnly") then
					local target = child:GetAttribute("QuestTarget")
					local item = child:GetAttribute("QuestItem")
					child.Enabled = (type(target) == "string" and targets[target] == true)
						or (type(item) == "string" and items[item] == true)
				end
			end
		end
	end
end

local function markerFor(model: Model)
	if markers[model] then
		return
	end
	local giverId = model:GetAttribute("GiverId")
	local giver = if type(giverId) == "string" then QuestGivers.get(giverId) else nil
	local head = model:FindFirstChild("Head")
	if giver == nil or head == nil then
		return
	end
	local tag = Instance.new("BillboardGui")
	tag.Name = "AG_GiverTag"
	tag.Size = UDim2.fromOffset(220, 70)
	tag.StudsOffset = Vector3.new(0, 2.6, 0)
	tag.MaxDistance = 60
	tag.LightInfluence = 0
	tag.Adornee = head :: BasePart
	local marker = Instance.new("TextLabel")
	marker.BackgroundTransparency = 1
	marker.Size = UDim2.new(1, 0, 0, 30)
	marker.FontFace = Theme.FONT_BOLD
	marker.TextSize = 28
	marker.TextColor3 = Theme.ACCENT
	marker.TextStrokeTransparency = 0.5
	marker.Text = ""
	marker.Parent = tag
	local name = Instance.new("TextLabel")
	name.BackgroundTransparency = 1
	name.Position = UDim2.fromOffset(0, 32)
	name.Size = UDim2.new(1, 0, 0, 34)
	name.FontFace = Theme.FONT
	name.TextSize = 10
	name.TextColor3 = Theme.TEXT
	name.TextStrokeTransparency = 0.5
	name.Text = `{string.upper(giver.displayName)}\n{string.upper(giver.title)}`
	name.Parent = tag
	tag.Parent = head
	markers[model] = { label = name, marker = marker }
end

local function refreshMarkers()
	for _, instance in CollectionService:GetTagged(NPC_TAG) do
		if instance:IsA("Model") then
			markerFor(instance)
		end
	end
	for model, entry in markers do
		if model.Parent == nil then
			markers[model] = nil
			continue
		end
		local giverId = model:GetAttribute("GiverId")
		local text = ""
		if type(giverId) == "string" and snapshot then
			for _, quest in Quests.byGiver(giverId) do
				local status = QuestController.status(quest)
				if status == "Ready" then
					text = "?"
				elseif status == "Available" and text == "" and not quest.pvp then
					text = "!"
				end
			end
			-- deliveries also point back here
			for questId, state in (snapshot :: Types.QuestSnapshot).active do
				local quest = Quests.get(questId)
				local objective = if quest then QuestMatch.current(quest, state) else nil
				if objective and objective.type == "Deliver" and objective.to == giverId then
					text = "?"
				end
			end
		end
		entry.marker.Text = text
	end
end

local function buildWaypoint()
	local part = Instance.new("Part")
	part.Name = "AG_Waypoint"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part.Size = Vector3.one
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(180, 40)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	local diamond = Instance.new("Frame")
	diamond.AnchorPoint = Vector2.new(0.5, 0)
	diamond.Position = UDim2.fromScale(0.5, 0)
	diamond.Size = UDim2.fromOffset(12, 12)
	diamond.Rotation = 45
	diamond.BackgroundColor3 = Theme.ACCENT
	diamond.BorderSizePixel = 0
	diamond.Parent = gui
	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.Position = UDim2.fromOffset(0, 18)
	text.Size = UDim2.new(1, 0, 0, 18)
	text.FontFace = Theme.FONT_BOLD
	text.TextSize = 12
	text.TextColor3 = Theme.TEXT
	text.TextStrokeTransparency = 0.4
	text.Parent = gui
	gui.Parent = part
	part.Parent = Workspace
	waypointPart = part
	waypointLabel = text
end

local function updateWaypoint()
	local part, text = waypointPart, waypointLabel
	if part == nil or text == nil then
		return
	end
	local position = QuestController.getWaypoint()
	local gui = part:FindFirstChildOfClass("BillboardGui")
	if position == nil then
		if gui then
			gui.Enabled = false
		end
		return
	end
	if gui then
		gui.Enabled = true
	end
	part.Position = position + Vector3.yAxis * 4
	local meters = QuestController.distanceTo(position)
	text.Text = if meters then `{meters} M` else ""
end

function QuestController.init()
	if not Game.QUESTS then
		return
	end
	Net.QuestSnapshot:onClient(function(next: Types.QuestSnapshot)
		local previous = snapshot
		snapshot = next
		-- track a quest the moment it's accepted
		for questId in next.active do
			if previous == nil or previous.active[questId] == nil then
				if previous ~= nil then
					tracked = questId
				end
			end
		end
		refreshPrompts()
		refreshMarkers()
		render()
		QuestController.Changed:Fire()
	end)
	Net.QuestDialog:onClient(function(giverId: string)
		QuestController.open(giverId)
	end)
end

function QuestController.start()
	if not Game.QUESTS then
		return -- no log, no markers, no waypoint
	end
	panel = Panel.mount(player:WaitForChild("PlayerGui"), {
		onSelect = function(index: number)
			selectedIndex = index
			render()
		end,
	})
	buildWaypoint()

	ContextActionService:BindActionAtPriority(
		"AG_QuestLog",
		function(_: string, state: Enum.UserInputState): Enum.ContextActionResult
			if state == Enum.UserInputState.Begin then
				if isOpen then
					QuestController.close()
				else
					QuestController.open(nil)
				end
			end
			return Enum.ContextActionResult.Sink
		end,
		false,
		InputConfig.PRIORITY + 30,
		Enum.KeyCode.J
	)

	CollectionService:GetInstanceAddedSignal(NPC_TAG):Connect(refreshMarkers)
	ProfileController.Changed:Connect(function()
		refreshMarkers()
		render()
	end)
	RunService.RenderStepped:Connect(function()
		debug.profilebegin("AG_Quest")
		updateWaypoint()
		debug.profileend()
	end)
	task.spawn(function()
		while true do
			task.wait(1)
			refreshPrompts() -- prompts can stream in after the snapshot
			refreshMarkers()
		end
	end)
end

return QuestController
