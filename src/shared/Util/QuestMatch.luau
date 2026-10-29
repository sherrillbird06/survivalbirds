--!strict
-- Pure quest rules shared by QuestService and the quest UI: which event each
-- objective type counts, whether an event matches an objective, applying
-- progress, and a quest's status for a player. No quest is special-cased.

local Quests = require(script.Parent.Parent.Config.Quests)
local Types = require(script.Parent.Parent.Types)

type Quest = Quests.Quest
type Objective = Quests.Objective
type QuestState = Types.QuestState

export type Status = "Locked" | "Available" | "Active" | "Ready" | "Completed"

-- The quest half of a profile (or of a QuestSnapshot).
export type Book = {
	active: { [string]: QuestState },
	completed: { [string]: number },
}

local EVENT_FOR: { [string]: Types.QuestEventType } = {
	Kill = "EnemyKilled",
	KillNamed = "EnemyKilled",
	KillPlayer = "PlayerKilled",
	Reach = "ZoneEntered",
	Interact = "Interacted",
	Retrieve = "ItemCollected",
	Collect = "ItemCollected",
	Deliver = "Delivered",
	Clear = "EventCompleted",
	Defend = "EventCompleted",
	Activity = "EventCompleted",
}

local QuestMatch = {}

function QuestMatch.eventType(objective: Objective): Types.QuestEventType
	return EVENT_FOR[objective.type]
end

function QuestMatch.required(objective: Objective): number
	return objective.count or 1
end

-- Fields an objective requires from its own keys, on top of its filter.
local function implied(objective: Objective): { [string]: string }
	local fields: { [string]: string } = {}
	if objective.type == "Reach" and objective.zone then
		fields.zone = objective.zone
	end
	if objective.target then
		fields.target = objective.target
	end
	if objective.item then
		fields.item = objective.item
	end
	if objective.to then
		fields.to = objective.to
	end
	return fields
end

function QuestMatch.matches(objective: Objective, event: Types.QuestEvent): boolean
	if EVENT_FOR[objective.type] ~= event.type then
		return false
	end
	for key, value in implied(objective) do
		if event.fields[key] ~= value then
			return false
		end
	end
	if objective.filter then
		for key, value in objective.filter do
			if event.fields[key] ~= value then
				return false
			end
		end
	end
	return true
end

function QuestMatch.current(quest: Quest, state: QuestState): Objective?
	return quest.objectives[state.stage]
end

function QuestMatch.isReady(quest: Quest, state: QuestState): boolean
	return state.stage > #quest.objectives
end

-- Applies one event to an active quest, in place. Returns whether progress
-- changed and whether the current objective was finished by it.
function QuestMatch.apply(quest: Quest, state: QuestState, event: Types.QuestEvent): (boolean, boolean)
	local objective = quest.objectives[state.stage]
	if objective == nil or not QuestMatch.matches(objective, event) then
		return false, false
	end
	local needed = QuestMatch.required(objective)
	state.count = math.min(needed, state.count + (event.count or 1))
	if state.count >= needed then
		state.stage += 1
		state.count = 0
		return true, true
	end
	return true, false
end

-- Why a quest can't be taken yet, or nil when it can.
function QuestMatch.lockReason(quest: Quest, book: Book, level: number, pvp: boolean): string?
	if quest.pvp and not pvp then
		return "Needs PvP (rogue players or the contested zone)"
	end
	if quest.minLevel and level < quest.minLevel then
		return `Requires level {quest.minLevel}`
	end
	local requires: { string } = quest.requires or {}
	for _, requiredId in requires do
		if not book.completed[requiredId] then
			local required = Quests.get(requiredId)
			return `Complete "{if required then required.title else requiredId}" first`
		end
	end
	return nil
end

function QuestMatch.status(quest: Quest, book: Book, level: number, pvp: boolean): Status
	local state = book.active[quest.id]
	if state then
		return if QuestMatch.isReady(quest, state) then "Ready" else "Active"
	end
	if book.completed[quest.id] and not quest.repeatable then
		return "Completed"
	end
	return if QuestMatch.lockReason(quest, book, level, pvp) then "Locked" else "Available"
end

-- "Kill Ashjaws 2/5", "Reach the radio tower".
function QuestMatch.objectiveText(objective: Objective, count: number): string
	local needed = QuestMatch.required(objective)
	return if needed > 1 then `{objective.text} {count}/{needed}` else objective.text
end

return QuestMatch
