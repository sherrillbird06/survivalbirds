--!strict
-- Where things are found (LootService, Config/LootTables). A container's loot depends on what it
-- is and where it stands:
--   * District pools: the map's containers are houses' drawers, wardrobes and medicine
--     cabinets, shops, offices and crates. In some districts a kind of container is swapped for a
--     local pool: a hospital's crates and offices hold medical supplies, the rail yard's and
--     industrial district's crates hold scrap and tools, the Contested Zone's hold military kit,
--     the financial district's offices hold valuables, the port's crates hold imported goods.
--   * Tier: more dangerous districts roll better gear (level, rarity) and come up empty less.
--   * Containers are shared and finite: whoever searches first takes what's in it, and it stays
--     empty for a while (RESPAWN) for everyone. A container can also simply be empty.

export type District = {
	swap: { [string]: string }?, -- container table -> local pool
	emptyChance: number?, -- override the tier's
}

local Loot = {}

-- How good a district's finds are, by its tier (Config/Map): chance a container is empty, extra
-- gear score, extra rarity bias.
-- `extraRoll`: chance a container that isn't empty holds a second find (Phase 6 balance: a
-- search in tier 2 should pay well over tier 1, since it burns 1.6x the filters).
Loot.TIERS = table.freeze({
	[1] = { emptyChance = 0.4, level = 0, bias = 0, extraRoll = 0 },
	-- tier 2 burns 1.6x the filters of tier 1, so it has to pay clearly more (Phase 6 measure:
	-- it paid the same as tier 1)
	[2] = { emptyChance = 0.2, level = 5, bias = 0.3, extraRoll = 0.35 },
	[3] = { emptyChance = 0.18, level = 10, bias = 0.35, extraRoll = 0.4 },
}) :: { [number]: { emptyChance: number, level: number, bias: number, extraRoll: number } }

local DISTRICTS: { [string]: District } = {
	Hospital = { swap = { Crate = "Medical", Office = "Medical", Shop = "Medical" } },
	Industrial = { swap = { Crate = "Industrial", Shop = "Industrial", Office = "Industrial" } },
	RailYard = { swap = { Crate = "Industrial", Shop = "Industrial" } },
	Port = { swap = { Crate = "Port", Shop = "Port" } },
	Financial = { swap = { Office = "Valuables", Shop = "Valuables" } },
	Contested = { swap = { Crate = "Military", Office = "Military", Shop = "Military" }, emptyChance = 0.15 },
	Ridge = { swap = { Crate = "Military" } }, -- the radio tower's old army stores
}
Loot.DISTRICTS = table.freeze(DISTRICTS)

-- Seconds a searched container stays empty, for everyone: a random time between these.
Loot.RESPAWN = table.freeze({ min = 900, max = 1500 })
-- Containers that refill only by other means (Vault 7's lockers refill when a card opens it).
Loot.NO_RESPAWN = table.freeze({ Bunker = true }) :: { [string]: boolean }

return table.freeze(Loot)
