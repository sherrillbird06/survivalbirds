--!strict
-- Encounters (testers, 2026-12-02: "there were no enemies to fight"): once it's been quiet near a
-- player out on the surface for a while, a group turns up a short walk away. Who comes depends on
-- the air (Config/Radiation): scavengers and ferals in clean air, harder and bigger groups the
-- worse it gets, raiders and stalkers after dark. EncounterService runs it; the map's fixed spawns
-- (SpawnService) still hold their ground.

local Pvp = require(script.Parent.Pvp)

export type Group = {
	kind: "Squad" | "Pack",
	faction: string?, -- Config/Factions id (a squad)
	roles: { string }?, -- AiRoles.Role per member (a squad)
	creature: string?, -- Config/Creatures id (a pack)
}

type Entry = { weight: number, night: boolean?, group: Group }

-- frozen: a group is handed out as it is, so nothing that gets one can change the roster
local function squad(faction: string, roles: { string }): Group
	local group: Group = { kind = "Squad", faction = faction, roles = table.freeze(roles) }
	return table.freeze(group)
end

local function pack(creature: string): Group
	local group: Group = { kind = "Pack", creature = creature }
	return table.freeze(group)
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
	-- no group turns up in these (zone ids): every PvP safe zone (the shelters, the Undercroft)
	CALM_ZONES = Pvp.SAFE_ZONES,
	-- how often one of the map's own spawns sits out a while when it could fill (SpawnService),
	-- by the district's air: clean air has quiet streets, deadly air is reliably deadly
	QUIET_CHANCE = table.freeze({ [0] = 0.2, [1] = 0.1, [2] = 0.05, [3] = 0 }),
}

-- `scale` (1 or more) makes meetings that many times likelier: testers (server Config/TestMode).

-- The chance a fixed spawn sits out, in air of `level` (clamped 0..3).
function Encounters.quietChance(level: number, scale: number?): number
	return Encounters.QUIET_CHANCE[math.clamp(math.floor(level), 0, 3)] / (scale or 1)
end

-- Whether a player's quiet spell (`quiet` seconds of QUIET_SECONDS) is over after `elapsed`.
function Encounters.quietOver(elapsed: number, quiet: number, scale: number?): boolean
	return elapsed >= quiet / (scale or 1)
end

-- Where each member of `group` stands, from the spot it's sent to: a squad in a line along X,
-- SQUAD_SPACING apart (AiService.spawnSquad), a pack in a ring PACK_RING across
-- (CreatureService.spawnPack), with its centre. A spot is only good if all of these are.
local SQUAD_SPACING = 5
local PACK_RING = 4
function Encounters.footprint(group: Group): { Vector3 }
	local spots = {}
	if group.kind == "Squad" then
		local count = if group.roles then #group.roles else 1
		for index = 1, count do
			table.insert(spots, Vector3.new((index - (count + 1) / 2) * SQUAD_SPACING, 0, 0))
		end
	else
		table.insert(spots, Vector3.zero)
		for step = 0, 5 do
			local angle = step / 6 * math.pi * 2
			table.insert(spots, Vector3.new(math.cos(angle), 0, math.sin(angle)) * PACK_RING)
		end
	end
	return spots
end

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
