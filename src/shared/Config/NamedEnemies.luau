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
	},
}

local NamedEnemies = {}

NamedEnemies.TAG = "NamedSpawn"

function NamedEnemies.get(id: string): Named?
	return NAMED[id]
end

return table.freeze(NamedEnemies)
