--!strict
-- The seasonal manhunt (brief §4.2). A season is a run of weeks that unlock
-- one per real week from `STARTS_AT`. Each week has a Scout card with three
-- objectives that count in any order. Some weeks end in a High-Value Target:
-- a named enemy (Config.NamedEnemies) worth hunting once the scout is done.
-- Objectives reuse the quest objective shape and Util/QuestMatch, so any quest
-- event drives them (EnemyKilled carries faction / creature / role / named /
-- zone / district). Progress lives in profile.quests.season.progress.

local Quests = require(script.Parent.Quests)

export type Objective = Quests.Objective
export type Reward = { xp: number, scrip: number, rarity: string? } -- rarity: a gear roll

export type Week = {
	scout: string, -- card title
	region: string, -- where the week's hunt leads
	objectives: { Objective },
	reward: Reward,
	hvt: string?, -- named enemy hunted after the scout
	hvtReward: Reward?,
}

local function kill(text: string, count: number, filter: { [string]: string }): Objective
	return { type = "Kill", text = text, count = count, filter = filter }
end

local function reach(text: string, zone: string): Objective
	return { type = "Reach", text = text, zone = zone }
end

local function activities(count: number): Objective
	return {
		type = "Activity",
		text = if count > 1 then "Complete world activities" else "Complete a world activity",
		count = count,
	}
end

local SCOUT_REWARD: Reward = { xp = 400, scrip = 80 }
local HVT_REWARD: Reward = { xp = 900, scrip = 200, rarity = "HighEnd" }

local WEEKS: { Week } = {
	{
		scout = "Scout 1",
		region = "Suburbs",
		objectives = {
			kill("Kill Scavengers in the Suburbs", 8, { faction = "Scavengers", district = "Suburbs" }),
			kill("Kill Ashjaws", 5, { creature = "PackHunter" }),
			activities(1),
		},
		reward = SCOUT_REWARD,
	},
	{
		scout = "Scout 2",
		region = "Flooded Downtown",
		objectives = {
			kill(
				"Kill Scavengers in Flooded Downtown",
				10,
				{ faction = "Scavengers", district = "Downtown" }
			),
			reach("Reach the radio tower", "RadioTower"),
			activities(2),
		},
		reward = SCOUT_REWARD,
	},
	{
		scout = "Scout 3",
		region = "Rail Yard",
		objectives = {
			kill("Kill Scavengers in the Rail Yard", 10, { faction = "Scavengers", district = "RailYard" }),
			{
				type = "Clear",
				text = "Clear the Fuel Depot",
				filter = { kind = "Capture" },
				zone = "ScavCamp",
			},
			kill("Kill Scavenger snipers", 2, { faction = "Scavengers", role = "Sniper" }),
		},
		reward = SCOUT_REWARD,
		hvt = "Rust",
		hvtReward = HVT_REWARD,
	},
	{
		scout = "Scout 4",
		region = "Financial Ruins",
		objectives = {
			kill("Kill Militia", 10, { faction = "Militia" }),
			reach("Find the Militia outpost", "MilitiaPost"),
			kill("Kill Militia snipers", 2, { faction = "Militia", role = "Sniper" }),
		},
		reward = SCOUT_REWARD,
	},
	{
		scout = "Scout 5",
		region = "Financial Ruins",
		objectives = {
			kill("Kill Militia in the Financial Ruins", 12, { faction = "Militia", district = "Financial" }),
			kill("Kill Militia medics", 3, { faction = "Militia", role = "Medic" }),
			activities(2),
		},
		reward = SCOUT_REWARD,
	},
	{
		scout = "Scout 6",
		region = "Militia Outpost",
		objectives = {
			kill("Kill Militia at the outpost", 8, { faction = "Militia", zone = "MilitiaPost" }),
			kill("Kill Raiders", 4, { faction = "Raiders" }),
			kill("Kill Ashjaws", 8, { creature = "PackHunter" }),
		},
		reward = SCOUT_REWARD,
		hvt = "Hask",
		hvtReward = HVT_REWARD,
	},
	{
		scout = "Scout 7",
		region = "Forest Outskirts & Ridge",
		objectives = {
			kill("Kill Cultists", 10, { faction = "Cultists" }),
			reach("Find the cult's shrine", "CultShrine"),
			kill("Kill Ashjaws in the Ridge woods", 6, { creature = "PackHunter", district = "Ridge" }),
		},
		reward = SCOUT_REWARD,
	},
	{
		scout = "Scout 8",
		region = "Hospital Complex",
		objectives = {
			kill("Kill Cultist zealots", 12, { faction = "Cultists", role = "Zealot" }),
			kill("Kill Cultists at the hospital", 6, { faction = "Cultists", district = "Hospital" }),
			activities(2),
		},
		reward = SCOUT_REWARD,
	},
	{
		scout = "Scout 9",
		region = "The Shrine",
		objectives = {
			kill("Kill Cultists at the shrine", 8, { faction = "Cultists", zone = "CultShrine" }),
			kill("Kill Militia", 8, { faction = "Militia" }),
			kill("Kill Scavengers", 15, { faction = "Scavengers" }),
		},
		reward = SCOUT_REWARD,
		hvt = "LanternMother",
		hvtReward = HVT_REWARD,
	},
	{
		scout = "Scout 10",
		region = "The city at night",
		objectives = {
			kill("Kill Raiders", 10, { faction = "Raiders" }),
			kill("Kill Raiders in Flooded Downtown", 4, { faction = "Raiders", district = "Downtown" }),
			reach("Find the Raider den", "RaiderDen"),
		},
		reward = SCOUT_REWARD,
	},
	{
		scout = "Scout 11",
		region = "Container Port",
		objectives = {
			kill("Kill Raiders at the den", 8, { faction = "Raiders", zone = "RaiderDen" }),
			kill("Kill Raider snipers", 3, { faction = "Raiders", role = "Sniper" }),
			activities(3),
		},
		reward = SCOUT_REWARD,
		hvt = "Nightjar",
		hvtReward = { xp = 1500, scrip = 400, rarity = "HighEnd" },
	},
}

local Season = {}

Season.ID = "S1"
Season.NAME = "SEASON 1: ASHFALL"
Season.STARTS_AT = 1791763200 -- 2026-10-12 00:00 UTC, a Monday
Season.WEEK_SECONDS = 7 * 24 * 60 * 60
Season.WEEKS = WEEKS

-- Week unlocked at unix time `now` (1 before the season, #WEEKS after it).
function Season.weekAt(now: number): number
	return math.clamp(math.floor((now - Season.STARTS_AT) / Season.WEEK_SECONDS) + 1, 1, #WEEKS)
end

-- Unix time week `week` unlocks.
function Season.unlocksAt(week: number): number
	return Season.STARTS_AT + (week - 1) * Season.WEEK_SECONDS
end

-- Progress keys in profile.quests.season.progress.
function Season.objectiveKey(week: number, index: number): string
	return `w{week}o{index}`
end
function Season.scoutKey(week: number): string
	return `w{week}scout`
end
function Season.hvtKey(week: number): string
	return `w{week}hvt`
end

return table.freeze(Season)
