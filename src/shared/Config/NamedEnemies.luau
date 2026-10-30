--!strict
-- Named enemies / high-value targets (brief §4.1, §4.2). Each spawns at a part
-- tagged "NamedSpawn" whose NamedId attribute names an entry here, with an
-- escort squad, and respawns `respawn` seconds after it dies. The model gets a
-- "Named" attribute, which kill events (KillNamed objectives) and loot read.

export type Named = {
	id: string,
	displayName: string,
	title: string, -- shown under the name, e.g. "Scavenger Lieutenant"
	faction: string,
	role: string, -- Config.AiRoles role for the named enemy itself
	health: number,
	escort: { string }, -- roles of the squad around them
	respawn: number,
	lootTable: string,
	ai: { [string]: any }?, -- per-spawn AI overrides
	site: string, -- Config.Map.SITES key of their hideout, for map markers
}

local NAMED: { [string]: Named } = {
	Rust = {
		id = "Rust",
		displayName = "Rust",
		title = "Scavenger Lieutenant",
		faction = "Scavengers",
		role = "Suppressor",
		health = 450,
		escort = { "Rusher", "Flanker" },
		respawn = 90,
		lootTable = "Named",
		ai = { accuracy = 0.55, behavior = "Guard", sightRange = 90 }, -- only engages the yard and its approaches
		site = "RustYard",
	},
	Hask = {
		id = "Hask",
		displayName = "Colonel Hask",
		title = "Militia Commander",
		faction = "Militia",
		role = "Suppressor",
		health = 600,
		escort = { "Sniper", "Medic", "Suppressor", "Flanker" },
		respawn = 120,
		lootTable = "Named",
		ai = { behavior = "Guard", guardRadius = 40, accuracy = 0.6, throwCooldown = 14 },
		site = "MilitiaPost",
	},
	LanternMother = {
		id = "LanternMother",
		displayName = "The Lantern Mother",
		title = "Cult Matriarch",
		faction = "Cultists",
		role = "Flanker",
		health = 450,
		escort = { "Zealot", "Zealot", "Zealot" },
		respawn = 120,
		lootTable = "Named",
		ai = { behavior = "Guard", guardRadius = 50, throwCooldown = 7, commands = { lurk = false } },
		site = "CultShrine",
	},
	Nightjar = {
		id = "Nightjar",
		displayName = "Nightjar",
		title = "Raider Captain",
		faction = "Raiders",
		role = "Flanker",
		health = 550,
		escort = { "Rusher", "Suppressor", "Sniper" },
		respawn = 120,
		lootTable = "Named",
		ai = { behavior = "Guard", guardRadius = 50, accuracy = 0.7 },
		site = "RaiderDen",
	},
}

local NamedEnemies = {}

NamedEnemies.TAG = "NamedSpawn"

function NamedEnemies.get(id: string): Named?
	return NAMED[id]
end

return table.freeze(NamedEnemies)
