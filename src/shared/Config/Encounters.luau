--!strict
-- Encounters (testers, 2026-12-02: "there were no enemies to fight"): once it's been quiet near a
-- player out on the surface for a while, a group turns up a short walk away. Who comes depends on
-- the air (Config/Radiation): scavengers and ferals in clean air, harder and bigger groups the
-- worse it gets, raiders and stalkers after dark. EncounterService runs it; the map's fixed spawns
-- (SpawnService) still hold their ground.

export type Group = {
	kind: "Squad" | "Pack",
	faction: string?, -- Config/Factions id (a squad)
	roles: { string }?, -- AiRoles.Role per member (a squad)
	creature: string?, -- Config/Creatures id (a pack)
}

type Entry = { weight: number, night: boolean?, group: Group }

local function squad(faction: string, roles: { string }): Group
	return { kind = "Squad", faction = faction, roles = roles }
end

local function pack(creature: string): Group
	return { kind = "Pack", creature = creature }
end

-- By the air's level, 0 clean .. 3 deadly. `night = true` only after dark, `false` only by day.
local ROSTERS: { [number]: { Entry } } = {
	[0] = {
		{ weight = 4, group = squad("Scavengers", { "Rusher", "Flanker" }) },
		{ weight = 3, group = squad("Scavengers", { "Rusher", "Suppressor", "Flanker" }) },
		{ weight = 3, group = squad("Ferals", { "Horde", "Horde", "Horde" }) },
		{ weight = 2, group = pack("PackHunter") },
		{ weight = 3, night = true, group = squad("Raiders", { "Rusher", "Flanker" }) },
	},
	[1] = {
		{ weight = 4, group = squad("Scavengers", { "Rusher", "Suppressor", "Flanker" }) },
		{ weight = 2, group = squad("Scavengers", { "Rusher", "Suppressor", "Flanker", "Sniper" }) },
		{ weight = 3, group = squad("Ferals", { "Horde", "Horde", "Horde", "Horde", "Horde" }) },
		{ weight = 3, group = pack("PackHunter") },
		{ weight = 3, night = true, group = squad("Raiders", { "Rusher", "Flanker", "Suppressor" }) },
		{ weight = 2, night = true, group = pack("Stalker") },
	},
	[2] = {
		{ weight = 3, group = squad("Scavengers", { "Rusher", "Suppressor", "Flanker", "Sniper" }) },
		{ weight = 3, group = squad("Militia", { "Suppressor", "Flanker", "Sniper" }) },
		{ weight = 2, group = pack("Brute") },
		{ weight = 2, group = pack("PackHunter") },
		{ weight = 2, group = squad("Ferals", { "Horde", "Horde", "Horde", "Horde", "Horde", "Horde" }) },
		{
			weight = 3,
			night = true,
			group = squad("Raiders", { "Rusher", "Flanker", "Suppressor", "Sniper" }),
		},
		{ weight = 2, night = true, group = pack("Stalker") },
	},
	[3] = {
		{ weight = 4, group = squad("Militia", { "Suppressor", "Flanker", "Sniper", "Medic" }) },
		{ weight = 3, group = squad("Cultists", { "Zealot", "Zealot", "Zealot", "Flanker" }) },
		{
			weight = 2,
			group = squad("Scavengers", { "Rusher", "Suppressor", "Flanker", "Sniper", "Medic" }),
		},
		{ weight = 2, group = pack("Brute") },
		{
			weight = 3,
			night = true,
			group = squad("Raiders", { "Rusher", "Flanker", "Suppressor", "Sniper" }),
		},
		{ weight = 2, night = true, group = pack("Stalker") },
	},
}

local Encounters = {
	TICK = 5, -- seconds between looks
	QUIET_SECONDS = table.freeze({ min = 75, max = 120 }), -- how long it stays quiet near a player
	RANGE = table.freeze({ min = 140, max = 220 }), -- studs from the player a group turns up
	NEAR = 350, -- hostiles this close mean it isn't quiet
	LEAVE = 900, -- a group nobody is this close to...
	LEAVE_SECONDS = 30, -- ...for this long slips away (no loot, no credit)
	MAX_PER_PLAYER = 2, -- groups sent after one player at once
	MAX_TOTAL = 12, -- in the whole server
	-- no group turns up in these (zone ids): the shelters and the Undercroft
	CALM_ZONES = table.freeze({ "Safehouse", "Clinic", "Shelter", "Undercroft" }),
}

-- Who turns up in air of `level` (clamped 0..3), by day or by night.
function Encounters.pick(level: number, night: boolean, rng: Random): Group
	local roster = ROSTERS[math.clamp(math.floor(level), 0, 3)]
	local total = 0
	for _, entry in roster do
		if entry.night == nil or entry.night == night then
			total += entry.weight
		end
	end
	local roll = rng:NextNumber() * total
	for _, entry in roster do
		if entry.night == nil or entry.night == night then
			roll -= entry.weight
			if roll <= 0 then
				return entry.group
			end
		end
	end
	return roster[1].group
end

return table.freeze(Encounters)
