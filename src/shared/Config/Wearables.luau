--!strict
-- What you wear (docs/superpowers/specs/2026-11-26-wearables-design.md): the kit issued on every
-- respawn, and the caps on what clothing can add up to.

export type KitEntry = { item: string, rarity: string?, count: number?, wear: boolean? }

local Wearables = {}

-- Issued on every respawn (and to a new survivor): it can't be looted off you, sold, traded or
-- stashed, and it's gone when you die. `wear` puts it on when the slot is free. The knife is
-- separate: everyone always has one (InventoryService).
local KIT: { KitEntry } = {
	{ item = "Shirt_Worn", rarity = "Worn", wear = true },
	{ item = "Trousers_Worn", rarity = "Worn", wear = true },
	{ item = "Gear_Lantern_Mask", rarity = "Worn", wear = true },
	{ item = "Filter", count = 1 },
	{ item = "P9Sidearm", rarity = "Worn", wear = true },
}
Wearables.KIT = table.freeze(KIT)

-- However many pieces stack up, clothing keeps out at most this share of the dose, and slows being
-- spotted by at most this share.
Wearables.RAD_RESIST_CAP = 0.6
Wearables.CONCEALMENT_CAP = 0.5

-- The chance each piece an enemy was wearing drops when it dies.
Wearables.NPC_WEAR_DROP = 0.2

return table.freeze(Wearables)
