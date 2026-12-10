--!strict
-- Quests (brief §4.1). One service for every quest: it turns game signals into
-- typed events (EnemyKilled, PlayerKilled, ZoneEntered, Interacted,
-- ItemCollected, Delivered, EventCompleted) and matches each against the
-- current objective of every active quest (Util/QuestMatch). Quests are taken
-- and turned in at quest givers; rewards are XP, scrip and items. Progress
-- lives in profile.quests and is replicated to the owner after each change.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Game = require(Shared.Config.Game)
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local ItemRoll = require(Shared.Util.ItemRoll)
local QuestMatch = require(Shared.Util.QuestMatch)
local Quests = require(Shared.Config.Quests)
local QuestGivers = require(Shared.Config.QuestGivers)
local Items = require(Shared.Config.Items)
local Progression = require(Shared.Config.Progression)
local Map = require(Shared.Config.Map)
local CombatConfig = require(Shared.Config.Combat)
local PvpConfig = require(Shared.Config.Pvp)
local DataService = require(script.Parent.DataService)
local CombatService = require(script.Parent.CombatService)
local InventoryService = require(script.Parent.InventoryService)
local ZoneService = require(script.Parent.ZoneService)
local ActivityService = require(script.Parent.ActivityService)
local Givers = require(script.Givers)

type Quest = Quests.Quest
type QuestEvent = Types.QuestEvent

local INTERACT_TAG = "QuestInteract" -- part; InteractId, ActionText, HoldSeconds attributes
local PICKUP_TAG = "QuestPickup" -- part; ItemId, ActionText attributes
local REWARD_LEVEL = 105 -- gear score of reward items

local giverRoots: { [string]: BasePart } = {}
local rng = Random.new()

local QuestService = {
	priority = 80,
	-- Fires (player, event) for every quest event, before quests count it (season, stats).
	Event = Signal.new(),
}

local function book(player: Player): Types.Quests?
	local profile = DataService.get(player)
	return if profile then profile.quests else nil
end

local function sendSnapshot(player: Player)
	local quests = book(player)
	if quests then
		Net.QuestSnapshot:fireClient(player, {
			active = quests.active,
			completed = quests.completed,
			pvp = CombatConfig.PVP_ENABLED,
		})
	end
end

local function nearGiver(player: Player, giverId: string): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local giverRoot = giverRoots[giverId]
	if not root or not giverRoot then
		return false
	end
	return (root.Position - giverRoot.Position).Magnitude <= QuestGivers.TALK_RANGE + 4
end

-- Objectives that are already satisfied when they become current (standing in the Reach zone).
local function settleInstant(player: Player, quest: Quest, state: Types.QuestState): boolean
	local objective = QuestMatch.current(quest, state)
	if
		objective
		and objective.type == "Reach"
		and objective.zone
		and ZoneService.isIn(player, objective.zone)
	then
		QuestMatch.apply(quest, state, { type = "ZoneEntered", fields = { zone = objective.zone } })
		return true
	end
	return false
end

-- Chains through objectives that are already satisfied.
local function settleAll(player: Player, quest: Quest, state: Types.QuestState)
	local remaining = #quest.objectives
	while remaining > 0 and settleInstant(player, quest, state) do
		remaining -= 1
	end
end

local function announceProgress(player: Player, quest: Quest, state: Types.QuestState, finished: boolean)
	if QuestMatch.isReady(quest, state) then
		local giver = QuestGivers.get(quest.giver)
		InventoryService.notify(
			player,
			`{quest.title}: return to {if giver then giver.displayName else quest.giver}`,
			"Quest"
		)
		return
	end
	local objective = QuestMatch.current(quest, state)
	if objective == nil then
		return
	end
	if finished then
		InventoryService.notify(player, `{quest.title}: {objective.text}`, "Quest")
	else
		InventoryService.notify(player, QuestMatch.objectiveText(objective, state.count), "Quest")
	end
end

-- Feeds one event to every active quest of a player.
function QuestService.emit(player: Player, event: QuestEvent)
	if not Game.QUESTS then
		return
	end
	QuestService.Event:Fire(player, event)
	local quests = book(player)
	if quests == nil then
		return
	end
	local changed = false
	for questId, state in quests.active do
		local quest = Quests.get(questId)
		if quest then
			local progressed, finished = QuestMatch.apply(quest, state, event)
			if progressed then
				changed = true
				if finished then
					settleAll(player, quest, state)
				end
				announceProgress(player, quest, state, finished)
			end
		end
	end
	if changed then
		sendSnapshot(player)
	end
end

-- XP from any source (quests, bounties), with level-up toasts.
function QuestService.awardXp(player: Player, amount: number)
	local profile = DataService.get(player)
	if profile == nil or amount <= 0 then
		return
	end
	local level, xp, gained = Progression.add(profile.level, profile.xp, amount)
	profile.level, profile.xp = level, xp
	InventoryService.notify(player, `+{amount} XP`, "Quest")
	if gained > 0 then
		InventoryService.notify(player, `LEVEL {level}`, "Quest")
	end
	DataService.replicate(player)
end

local function rewardRolls(quest: Quest): { ItemRoll.Roll }
	local rolls = {}
	local rewards: { Quests.RewardItem } = quest.rewards.items or {}
	for _, reward in rewards do
		local template: Items.ItemTemplate?
		if reward.item == "AnyGear" then
			local options = Items.ofKind("Gear")
			template = options[rng:NextInteger(1, #options)]
		else
			template = Items.get(reward.item)
		end
		if template then
			table.insert(
				rolls,
				if template.maxStack
					then ItemRoll.stack(template, reward.count or 1)
					else ItemRoll.equipment(template, reward.rarity or "Standard", REWARD_LEVEL, rng)
			)
		end
	end
	return rolls
end

local function accept(player: Player, quest: Quest, force: boolean?): boolean
	local profile = DataService.get(player)
	if profile == nil then
		return false
	end
	local quests = profile.quests
	if QuestMatch.status(quest, quests, profile.level, CombatConfig.PVP_ENABLED) ~= "Available" then
		return false
	end
	if not force and not nearGiver(player, quest.giver) then
		return false
	end
	local count = 0
	for _ in quests.active do
		count += 1
	end
	if count >= Quests.MAX_ACTIVE then
		InventoryService.notify(player, "TOO MANY ACTIVE QUESTS", "Warning")
		return false
	end
	local state: Types.QuestState = { stage = 1, count = 0, acceptedAt = os.time() }
	quests.active[quest.id] = state
	settleAll(player, quest, state) -- already standing where the first objective points
	InventoryService.notify(player, `QUEST ACCEPTED: {quest.title}`, "Quest")
	sendSnapshot(player)
	return true
end

local function turnIn(player: Player, quest: Quest, force: boolean?): boolean
	local quests = book(player)
	local state = quests and quests.active[quest.id]
	if quests == nil or state == nil or not QuestMatch.isReady(quest, state) then
		return false
	end
	if not force and not nearGiver(player, quest.giver) then
		return false
	end
	quests.active[quest.id] = nil
	quests.completed[quest.id] = os.time()
	InventoryService.notify(player, `QUEST COMPLETE: {quest.title}`, "Quest")

	local profile = DataService.get(player)
	if profile then
		profile.currency.scrip += quest.rewards.scrip
		if quest.rewards.scrip > 0 then
			InventoryService.notify(player, `+{quest.rewards.scrip} SCRIP`, "Quest")
		end
	end
	QuestService.awardXp(player, quest.rewards.xp)
	local overflow = InventoryService.grant(player, rewardRolls(quest), true, false)
	if #overflow > 0 then
		InventoryService.toStash(player, overflow)
		InventoryService.notify(player, "REWARD SENT TO STASH", "Info")
	end
	sendSnapshot(player)
	return true
end

-- Hands over Deliver items to this giver for every quest that wants them.
local function deliver(player: Player, giverId: string)
	local quests = book(player)
	if quests == nil then
		return
	end
	for questId, state in quests.active do
		local quest = Quests.get(questId)
		local objective = if quest then QuestMatch.current(quest, state) else nil
		if objective and objective.type == "Deliver" and objective.to == giverId and objective.item then
			local wanted = QuestMatch.required(objective) - state.count
			local taken = InventoryService.takeItem(player, objective.item, wanted)
			if taken > 0 then
				local template = Items.get(objective.item)
				InventoryService.notify(
					player,
					`DELIVERED {taken} {if template
						then string.upper(template.displayName)
						else objective.item}`,
					"Quest"
				)
				QuestService.emit(player, {
					type = "Delivered",
					count = taken,
					fields = { item = objective.item, to = giverId },
				})
			end
		end
	end
end

local function onTalk(player: Player, giverId: string)
	deliver(player, giverId)
	sendSnapshot(player)
	Net.QuestDialog:fireClient(player, giverId)
end

local function onAction(player: Player, request: Types.QuestAction)
	local quest = Quests.get(request.questId)
	local quests = book(player)
	if quest == nil or quests == nil then
		return
	end
	if request.action == "Accept" then
		accept(player, quest)
	elseif request.action == "TurnIn" then
		turnIn(player, quest)
	elseif request.action == "Abandon" and quests.active[quest.id] then
		quests.active[quest.id] = nil
		InventoryService.notify(player, `QUEST ABANDONED: {quest.title}`, "Info")
		sendSnapshot(player)
	end
end

local function validateAction(payload: unknown): Types.QuestAction?
	local raw = Guard.table(payload, 2)
	if raw == nil then
		return nil
	end
	local action = Guard.oneOf(raw.action, { "Accept", "Abandon", "TurnIn" })
	local questId = Guard.string(raw.questId, 64)
	if action == nil or questId == nil then
		return nil
	end
	return { action = action :: any, questId = questId }
end

-- Kill credit: every player who damaged the victim counts the kill.
local function onDefeated(victim: Model, killer: Model?, players: { Player })
	local root = victim:FindFirstChild("HumanoidRootPart") :: BasePart?
	local zone = if root then ZoneService.zoneAt(root.Position) else nil
	local victimPlayer = Players:GetPlayerFromCharacter(victim)
	if victimPlayer then
		local killerPlayer = if killer then Players:GetPlayerFromCharacter(killer) else nil
		local victimProfile = DataService.get(victimPlayer)
		if killerPlayer and killerPlayer ~= victimPlayer then
			QuestService.emit(killerPlayer, {
				type = "PlayerKilled",
				fields = {
					zone = zone or "",
					rogue = if victimProfile and victimProfile.rogueStatus.active then "true" else "false",
					contested = if root
							and ZoneService.contains(PvpConfig.CONTESTED_ZONE, root.Position)
						then "true"
						else "false",
				},
			})
		end
		return
	end
	local fields: { [string]: string } = { zone = zone or "" }
	local district = if root then Map.districtAt(root.Position.X, root.Position.Z) else nil
	if district then
		fields.district = district.id
	end
	for _, key in { "Faction", "Creature", "Named", "Role" } do
		local value = victim:GetAttribute(key)
		if type(value) == "string" then
			fields[string.lower(key)] = value
		end
	end
	for _, player in players do
		QuestService.emit(player, { type = "EnemyKilled", fields = fields })
	end
end

-- Whether a player's current objective in any quest matches (for interact / pickup prompts).
local function currentObjective(player: Player, predicate: (Quests.Objective) -> boolean): Quests.Objective?
	local quests = book(player)
	if quests == nil then
		return nil
	end
	for questId, state in quests.active do
		local quest = Quests.get(questId)
		local objective = if quest then QuestMatch.current(quest, state) else nil
		if objective and predicate(objective) then
			return objective
		end
	end
	return nil
end

local function makePrompt(
	part: BasePart,
	actionText: string,
	objectText: string,
	hold: number
): ProximityPrompt
	local prompt = Instance.new("ProximityPrompt")
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	prompt.ActionText = actionText
	prompt.ObjectText = objectText
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = hold
	prompt.MaxActivationDistance = 8
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("QuestOnly", true) -- the client shows it only while a quest needs it
	prompt.Parent = part
	return prompt
end

local function setupInteract(instance: Instance)
	local target = instance:GetAttribute("InteractId")
	if not instance:IsA("BasePart") or type(target) ~= "string" then
		return
	end
	local actionText = instance:GetAttribute("ActionText")
	local hold = instance:GetAttribute("HoldSeconds")
	local prompt = makePrompt(
		instance,
		if type(actionText) == "string" then actionText else "Interact",
		instance.Name,
		if type(hold) == "number" then hold else 2
	)
	prompt:SetAttribute("QuestTarget", target)
	prompt.Triggered:Connect(function(player: Player)
		QuestService.emit(player, { type = "Interacted", fields = { target = target } })
	end)
end

local function setupPickup(instance: Instance)
	local itemId = instance:GetAttribute("ItemId")
	if not instance:IsA("BasePart") or type(itemId) ~= "string" then
		return
	end
	local template = Items.get(itemId)
	if template == nil then
		return
	end
	local actionText = instance:GetAttribute("ActionText")
	local prompt = makePrompt(
		instance,
		if type(actionText) == "string" then actionText else "Take",
		template.displayName,
		1
	)
	prompt:SetAttribute("QuestItem", itemId)
	prompt.Triggered:Connect(function(player: Player)
		local objective = currentObjective(player, function(candidate: Quests.Objective): boolean
			return candidate.type == "Retrieve" and candidate.item == itemId
		end)
		if objective == nil then
			InventoryService.notify(player, "NOTHING YOU NEED HERE", "Info")
			return
		end
		local overflow =
			InventoryService.grant(player, { ItemRoll.stack(template, objective.count or 1) }, true)
		if #overflow > 0 then
			InventoryService.notify(player, "TOO HEAVY TO CARRY", "Warning")
		end
	end)
end

local function setupGiver(instance: Instance)
	local giverId = instance:GetAttribute("GiverId")
	local giver = if type(giverId) == "string" then QuestGivers.get(giverId) else nil
	if not instance:IsA("BasePart") or giver == nil then
		return
	end
	if not QuestGivers.ACTIVE[giver.id] then
		instance:Destroy() -- the old surface storyline: its givers stay out of the world
		return
	end
	local spawned = Givers.build(instance, giver, function(player: Player)
		onTalk(player, giver.id)
	end)
	giverRoots[giver.id] = spawned.root
end

local function eachTagged(tag: string, setup: (Instance) -> ())
	CollectionService:GetInstanceAddedSignal(tag):Connect(setup)
	for _, instance in CollectionService:GetTagged(tag) do
		setup(instance)
	end
end

-- QA: accept / turn in without walking to the giver, and inject events.
function QuestService.qa(player: Player, command: string, questId: string?): string
	local quest = if questId then Quests.get(questId) else nil
	if command == "accept" and quest then
		return tostring(accept(player, quest, true))
	elseif command == "turnin" and quest then
		return tostring(turnIn(player, quest, true))
	end
	return "unknown"
end

function QuestService.init()
	if Game.QUESTS then
		Net.QuestAction:onServer(validateAction, onAction)
	end
end

function QuestService.start()
	if not Game.QUESTS then
		-- no givers stand in the world: their spots in a baked map come out
		for _, spot in CollectionService:GetTagged(QuestGivers.TAG) do
			spot:Destroy()
		end
		return
	end
	eachTagged(QuestGivers.TAG, setupGiver)
	eachTagged(INTERACT_TAG, setupInteract)
	eachTagged(PICKUP_TAG, setupPickup)

	CombatService.Defeated:Connect(onDefeated)
	ZoneService.Entered:Connect(function(player: Player, zoneId: string)
		QuestService.emit(player, { type = "ZoneEntered", fields = { zone = zoneId } })
	end)
	InventoryService.Collected:Connect(function(player: Player, itemId: string, count: number)
		QuestService.emit(player, { type = "ItemCollected", count = count, fields = { item = itemId } })
	end)
	ActivityService.Completed:Connect(function(activityId: string, kind: string, players: { Player })
		local activity = {
			type = "EventCompleted" :: Types.QuestEventType,
			fields = { activity = activityId, kind = kind },
		}
		for _, player in players do
			QuestService.emit(player, activity)
		end
	end)

	DataService.ProfileLoaded:Connect(sendSnapshot)
	for _, player in Players:GetPlayers() do
		if DataService.get(player) then
			sendSnapshot(player)
		end
	end
end

return QuestService
