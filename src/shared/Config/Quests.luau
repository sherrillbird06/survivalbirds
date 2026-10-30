--!strict
-- Quests (brief §4.1). Every quest is data: a giver, an ordered list of
-- objectives and rewards. QuestService never special-cases a quest; it matches
-- typed game events against the current objective (see Util/QuestMatch).
--
-- Objective types and the event each one counts:
--   Kill        EnemyKilled     filter on faction / creature / role / zone
--   KillNamed   EnemyKilled     filter.named = a Config.NamedEnemies id
--   KillPlayer  PlayerKilled    filter.rogue / filter.contested = "true" (PvP bounties only ever
--                               target rogues or players in the Contested Zone, brief §6)
--   Reach       ZoneEntered     `zone`
--   Interact    Interacted      `target` = a QuestInteract part's InteractId
--   Retrieve    ItemCollected   `item` from a QuestPickup part (only given while this is the objective)
--   Collect     ItemCollected   `item`, counted from pickups after the objective starts
--   Deliver     Delivered       `item` x `count` handed to giver `to` (taken from the inventory)
--   Clear       EventCompleted  filter.kind = "Capture" (control point cleared)
--   Defend      EventCompleted  filter.kind = "Hold" (survive the waves)
--   Activity    EventCompleted  any world activity, optionally filtered by kind

export type ObjectiveType =
	"Kill"
	| "KillNamed"
	| "KillPlayer"
	| "Reach"
	| "Interact"
	| "Retrieve"
	| "Collect"
	| "Deliver"
	| "Clear"
	| "Defend"
	| "Activity"

export type Objective = {
	type: ObjectiveType,
	text: string, -- shown in the tracker, e.g. "Kill Ashjaws"
	count: number?, -- default 1
	filter: { [string]: string }?, -- event fields that must match exactly
	zone: string?, -- Reach target; also where the waypoint points
	item: string?, -- Retrieve / Collect / Deliver item id
	to: string?, -- Deliver: giver id
	target: string?, -- Interact: InteractId
}

export type RewardItem = { item: string, rarity: string?, count: number? } -- item "AnyGear" rolls a random gear piece

export type Rewards = { xp: number, scrip: number, items: { RewardItem }? }

export type Quest = {
	id: string,
	giver: string, -- Config.QuestGivers id
	title: string,
	summary: string,
	objectives: { Objective },
	rewards: Rewards,
	requires: { string }?, -- quests that must be completed first
	minLevel: number?,
	repeatable: boolean?,
	pvp: boolean?, -- needs PvP (rogue / contested zone), offered only when PvP is enabled
}

local LIST: { Quest } = {
	-- Quartermaster Mara Voss (safehouse)
	{
		id = "PestControl",
		giver = "Quartermaster",
		title = "Pest Control",
		summary = "Ashjaw packs have started circling the south fence at dusk. Thin them out before they work up the nerve.",
		objectives = {
			{ type = "Kill", text = "Kill Ashjaws", count = 5, filter = { creature = "PackHunter" } },
		},
		rewards = { xp = 300, scrip = 50, items = { { item = "ArmorKit", count = 2 } } },
		repeatable = true,
	},
	{
		id = "StaticOnTheRidge",
		giver = "Quartermaster",
		title = "Static on the Ridge",
		summary = "The relay on the old radio tower went quiet three nights ago. Get up there and bring the transmitter back online.",
		objectives = {
			{ type = "Reach", text = "Reach the radio tower", zone = "RadioTower" },
			{
				type = "Interact",
				text = "Repair the transmitter",
				target = "Transmitter",
				zone = "RadioTower",
			},
		},
		rewards = { xp = 250, scrip = 40 },
	},
	{
		id = "HoldTheLine",
		giver = "Quartermaster",
		title = "Hold the Line",
		summary = "Scavengers want the water purifier. Start it up and keep them off it until the tanks are full.",
		objectives = {
			{
				type = "Defend",
				text = "Defend the water purifier",
				filter = { kind = "Hold", activity = "PurifierHold" },
				zone = "Purifier",
			},
		},
		rewards = { xp = 400, scrip = 80, items = { { item = "AnyGear", rarity = "Superior" } } },
	},
	{
		id = "TakeTheCamp",
		giver = "Quartermaster",
		title = "Take the Camp",
		summary = "The scavenger camp east of here controls the road. Clear every last one of them out of it.",
		objectives = {
			{
				type = "Clear",
				text = "Clear the scavenger camp",
				filter = { kind = "Capture", activity = "CampCapture" },
				zone = "ScavCamp",
			},
		},
		rewards = { xp = 400, scrip = 80 },
	},
	{
		id = "RustNeverSleeps",
		giver = "Quartermaster",
		title = "Rust Never Sleeps",
		summary = "With the camp gone, their lieutenant Rust fell back to the rail yard. End him.",
		objectives = {
			{ type = "KillNamed", text = "Eliminate Rust", filter = { named = "Rust" }, zone = "RustYard" },
		},
		rewards = { xp = 500, scrip = 120, items = { { item = "AnyGear", rarity = "HighEnd" } } },
		requires = { "TakeTheCamp" },
	},
	{
		id = "RogueHunter",
		giver = "Quartermaster",
		title = "Rogue Hunter",
		summary = "A rogue agent is picking off survivors in the contested zone. Put them down.",
		objectives = {
			{ type = "KillPlayer", text = "Eliminate rogue players", count = 3, filter = { rogue = "true" } },
		},
		rewards = { xp = 600, scrip = 150 },
		pvp = true,
		repeatable = true,
	},
	{
		id = "ContestedGround",
		giver = "Quartermaster",
		title = "Contested Ground",
		summary = "Other crews are stripping the contested zone before we can. Thin them out.",
		objectives = {
			{
				type = "KillPlayer",
				text = "Eliminate players in the Contested Zone",
				count = 2,
				filter = { contested = "true" },
			},
		},
		rewards = { xp = 500, scrip = 120 },
		pvp = true,
		repeatable = true,
	},

	-- Dr. Ilya Brandt (clinic)
	{
		id = "FieldSamples",
		giver = "Researcher",
		title = "Field Samples",
		summary = "The Ashjaw glands could tell us how the mutation spreads. Bring me fresh ones; not the rotten ones.",
		objectives = {
			{ type = "Collect", text = "Collect mutant glands", count = 5, item = "MutantGland" },
			{
				type = "Deliver",
				text = "Deliver the glands to Dr. Brandt",
				count = 5,
				item = "MutantGland",
				to = "Researcher",
			},
		},
		rewards = { xp = 350, scrip = 60, items = { { item = "Medkit", count = 2 } } },
	},
	{
		id = "MedicalRun",
		giver = "Researcher",
		title = "Medical Run",
		summary = "There's a cache of medical supplies in the old hospital annex. Recover it and bring it back here.",
		objectives = {
			{
				type = "Retrieve",
				text = "Recover the medical supplies",
				item = "MedicalSupplies",
				zone = "HospitalAnnex",
			},
			{
				type = "Deliver",
				text = "Bring the supplies to Dr. Brandt",
				item = "MedicalSupplies",
				to = "Researcher",
			},
		},
		rewards = { xp = 300, scrip = 50, items = { { item = "Medkit", count = 1 } } },
	},
	{
		id = "ThinTheHerd",
		giver = "Researcher",
		title = "Thin the Herd",
		summary = "Every scavenger raid brings me more patients. Fewer scavengers, fewer patients.",
		objectives = {
			{ type = "Kill", text = "Kill scavengers", count = 8, filter = { faction = "Scavengers" } },
		},
		rewards = { xp = 300, scrip = 50 },
		repeatable = true,
	},
	{
		id = "Airlift",
		giver = "Researcher",
		title = "Airlift",
		summary = "Anything worth studying comes out of the contested zone contaminated. Get it out on a helicopter.",
		objectives = {
			{
				type = "Interact",
				text = "Extract contaminated loot",
				target = "Extraction",
				zone = "Contested",
			},
		},
		rewards = { xp = 400, scrip = 100 },
		pvp = true,
		repeatable = true,
	},
	{
		id = "KeepTheLightsOn",
		giver = "Researcher",
		title = "Keep the Lights On",
		summary = "The district only works if someone keeps it working. Help out wherever the radio says help is needed.",
		objectives = {
			{ type = "Activity", text = "Complete world activities", count = 2 },
		},
		rewards = { xp = 450, scrip = 90, items = { { item = "AnyGear", rarity = "Specialized" } } },
	},
}

local BY_ID: { [string]: Quest } = {}
for _, quest in LIST do
	BY_ID[quest.id] = quest
end

local Quests = {}

Quests.LIST = LIST
Quests.MAX_ACTIVE = 8

function Quests.get(id: string): Quest?
	return BY_ID[id]
end

-- Quests a giver hands out, in list order.
function Quests.byGiver(giverId: string): { Quest }
	local list = {}
	for _, quest in LIST do
		if quest.giver == giverId then
			table.insert(list, quest)
		end
	end
	return list
end

return Quests
