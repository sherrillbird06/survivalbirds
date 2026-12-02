--!strict
-- Where things are found (LootService, Config/LootTables). A container's loot depends on what it
-- is and where it stands:
--   * District pools: the map's containers are houses' drawers, wardrobes and medicine
--     cabinets, shops, offices and crates. In some districts a kind of container is swapped for a
--     local pool: a hospital's crates and offices hold medical supplies, the rail yard's and
--     industrial district's crates hold scrap and tools, the Contested Zone's hold military kit,
--     the financial district's offices hold valuables, the port's crates hold imported goods.
--   * Air (Config/Radiation, testers 2026-12-02): the worse the air a container stands in, the
--     better its gear (level, rarity), the less often it's bare, the more second finds; hot and
--     deadly air hide guns, and every level has a chance of a filter on top.
--   * Containers are shared and finite: whoever searches first takes what's in it, and it stays
--     empty for a while (RESPAWN) for everyone. A container can also simply be empty.

export type District = {
	swap: { [string]: string }?, -- container table -> local pool
}

local Loot = {}

export type Level = {
	emptyChance: number, -- chance a container is bare
	level: number, -- extra gear score
	bias: number, -- extra rarity bias (also for what enemies drop there)
	extraRoll: number, -- chance a container that isn't bare holds a second find
	weaponChance: number, -- chance of a gun on top
	filterChance: number, -- chance of a filter on top
}

-- How good the finds are, by the air's level (Config/Radiation): 0 clean .. 3 deadly. The vault's
-- own air (4) rolls as deadly, though its lockers have their own table.
Loot.LEVELS = table.freeze({
	[0] = { emptyChance = 0.4, level = 0, bias = 0, extraRoll = 0, weaponChance = 0, filterChance = 0.1 },
	[1] = {
		emptyChance = 0.25,
		level = 5,
		bias = 0.25,
		extraRoll = 0.3,
		weaponChance = 0,
		filterChance = 0.2,
	},
	[2] = {
		emptyChance = 0.15,
		level = 10,
		bias = 0.45,
		extraRoll = 0.45,
		weaponChance = 0.12,
		filterChance = 0.25,
	},
	[3] = {
		emptyChance = 0.1,
		level = 15,
		bias = 0.7,
		extraRoll = 0.6,
		weaponChance = 0.25,
		filterChance = 0.3,
	},
}) :: { [number]: Level }

function Loot.forLevel(level: number): Level
	return Loot.LEVELS[math.clamp(math.floor(level), 0, 3)]
end

local DISTRICTS: { [string]: District } = {
	Hospital = { swap = { Crate = "Medical", Office = "Medical", Shop = "Medical" } },
	Industrial = { swap = { Crate = "Industrial", Shop = "Industrial", Office = "Industrial" } },
	RailYard = { swap = { Crate = "Industrial", Shop = "Industrial" } },
	Port = { swap = { Crate = "Port", Shop = "Port" } },
	Financial = { swap = { Office = "Valuables", Shop = "Valuables" } },
	Contested = { swap = { Crate = "Military", Office = "Military", Shop = "Military" } },
	Ridge = { swap = { Crate = "Military" } }, -- the radio tower's old army stores
}
Loot.DISTRICTS = table.freeze(DISTRICTS)

-- Seconds a searched container stays empty, for everyone: a random time between these.
Loot.RESPAWN = table.freeze({ min = 900, max = 1500 })
-- Containers that refill only by other means (Vault 7's lockers refill when a card opens it).
Loot.NO_RESPAWN = table.freeze({ Bunker = true }) :: { [string]: boolean }

return table.freeze(Loot)
