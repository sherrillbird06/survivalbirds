--!strict
-- Loot tables per source (brief §4.3). Guns and ammunition are scarce by design (owner's call,
-- 2026-11-15): everyone starts with a knife, a firearm is a find, and rounds come a handful at a time. Each roll picks one weighted entry:
-- a specific item, or "AnyGear" / "AnyWeapon" for a random template of that
-- kind. Gear score comes from the table's `level`; `rarityBias` shifts rarity
-- odds toward the top (0 = base weights, 1 = much better).

export type Entry = {
	item: string, -- template id, "AnyGear", "AnyWeapon", "Clothing:<pool>" or "Nothing"
	weight: number,
	count: { min: number, max: number }?, -- stackables
}

export type LootTable = {
	rolls: number,
	level: number,
	rarityBias: number,
	entries: { Entry },
}

local TABLES: { [string]: LootTable } = {
	Scavenger = {
		rolls = 1,
		level = 100,
		rarityBias = 0,
		entries = {
			{ item = "Nothing", weight = 25 },
			{ item = "AnyGear", weight = 24 },
			{ item = "AnyWeapon", weight = 2 },
			{ item = "Ammo556", weight = 9, count = { min = 4, max = 12 } },
			{ item = "Ammo9mm", weight = 5, count = { min = 2, max = 6 } },
			{ item = "Scrap", weight = 9, count = { min = 1, max = 3 } },
			{ item = "Cloth", weight = 6, count = { min = 1, max = 3 } },
			{ item = "ArmorKit", weight = 6, count = { min = 1, max = 1 } },
			{ item = "Medkit", weight = 4, count = { min = 1, max = 1 } },
		},
	},
	Militia = {
		rolls = 1,
		level = 108,
		rarityBias = 0.2,
		entries = {
			{ item = "K91Rifle", weight = 1 },
			{ item = "Ammo762", weight = 5, count = { min = 3, max = 8 } },
			{ item = "Nothing", weight = 20 },
			{ item = "AnyGear", weight = 26 },
			{ item = "AnyWeapon", weight = 2 },
			{ item = "Ammo556", weight = 10, count = { min = 6, max = 15 } },
			{ item = "ArmorKit", weight = 14, count = { min = 1, max = 2 } },
			{ item = "Medkit", weight = 8, count = { min = 1, max = 1 } },
			{ item = "BunkerKeycard", weight = 1, count = { min = 1, max = 1 } },
		},
	},
	Cultists = {
		rolls = 1,
		level = 100,
		rarityBias = 0.1,
		entries = {
			{ item = "Nothing", weight = 28 },
			{ item = "AnyGear", weight = 18 },
			{ item = "Cloth", weight = 20, count = { min = 1, max = 4 } },
			{ item = "Scrap", weight = 10, count = { min = 1, max = 3 } },
			{ item = "MutantGland", weight = 12, count = { min = 1, max = 1 } },
			{ item = "Medkit", weight = 6, count = { min = 1, max = 1 } },
		},
	},
	Raiders = {
		rolls = 1,
		level = 112,
		rarityBias = 0.45,
		entries = {
			{ item = "Nothing", weight = 15 },
			{ item = "AnyGear", weight = 32 },
			{ item = "AnyWeapon", weight = 4 },
			{ item = "Ammo556", weight = 8, count = { min = 6, max = 12 } },
			{ item = "Ammo9mm", weight = 5, count = { min = 3, max = 8 } },
			{ item = "ArmorKit", weight = 10, count = { min = 1, max = 2 } },
		},
	},
	Apex = {
		rolls = 4,
		level = 120,
		rarityBias = 0.8,
		entries = {
			{ item = "HarrowTalon", weight = 30, count = { min = 1, max = 2 } },
			{ item = "AnyGear", weight = 50 },
			{ item = "MutantGland", weight = 15, count = { min = 2, max = 4 } },
			{ item = "Ashbreaker", weight = 5 },
			{ item = "BunkerKeycard", weight = 9, count = { min = 1, max = 1 } },
		},
	},
	Burrower = {
		rolls = 1,
		level = 104,
		rarityBias = 0.2,
		entries = {
			{ item = "Nothing", weight = 20 },
			{ item = "MutantGland", weight = 35, count = { min = 1, max = 2 } },
			{ item = "BoneShard", weight = 25, count = { min = 1, max = 3 } },
			{ item = "AnyGear", weight = 20 },
		},
	},
	Stalker = {
		rolls = 1,
		level = 108,
		rarityBias = 0.35,
		entries = {
			{ item = "Nothing", weight = 10 },
			{ item = "MutantGland", weight = 30, count = { min = 1, max = 3 } },
			{ item = "BoneShard", weight = 20, count = { min = 2, max = 5 } },
			{ item = "AnyGear", weight = 30 },
			{ item = "Ashbreaker", weight = 1 },
		},
	},
	Brute = {
		rolls = 2,
		level = 112,
		rarityBias = 0.5,
		entries = {
			{ item = "ChitinPlate", weight = 40, count = { min = 1, max = 3 } },
			{ item = "MutantGland", weight = 20, count = { min = 1, max = 2 } },
			{ item = "AnyGear", weight = 30 },
			{ item = "ArmorKit", weight = 10, count = { min = 1, max = 2 } },
		},
	},
	Crawler = {
		rolls = 1,
		level = 100,
		rarityBias = 0,
		entries = {
			{ item = "Nothing", weight = 30 },
			{ item = "GloamGland", weight = 45, count = { min = 1, max = 2 } },
			{ item = "AnyGear", weight = 15 },
			{ item = "Medkit", weight = 10, count = { min = 1, max = 1 } },
		},
	},
	Ferals = {
		rolls = 1,
		level = 95,
		rarityBias = 0,
		entries = {
			{ item = "Nothing", weight = 50 },
			{ item = "Cloth", weight = 20, count = { min = 1, max = 2 } },
			{ item = "Scrap", weight = 15, count = { min = 1, max = 2 } },
			{ item = "Ammo9mm", weight = 5, count = { min = 2, max = 4 } },
			{ item = "AnyGear", weight = 5 },
		},
	},
	PackHunter = {
		rolls = 1,
		level = 100,
		rarityBias = 0.1,
		entries = {
			{ item = "Nothing", weight = 20 },
			{ item = "MutantGland", weight = 30, count = { min = 1, max = 2 } },
			{ item = "BoneShard", weight = 22, count = { min = 1, max = 4 } },
			{ item = "AnyGear", weight = 18 },
			{ item = "Ashbreaker", weight = 0.6 },
		},
	},
	-- named enemies / high-value targets: two good rolls
	Named = {
		rolls = 2,
		level = 110,
		rarityBias = 1,
		entries = {
			{ item = "K91Rifle", weight = 3 },
			{ item = "AnyGear", weight = 60 },
			{ item = "AnyWeapon", weight = 6 },
			{ item = "Ashbreaker", weight = 2 },
			{ item = "ArmorKit", weight = 10, count = { min = 2, max = 3 } },
			{ item = "BunkerKeycard", weight = 7, count = { min = 1, max = 1 } },
		},
	},
	-- extra roll on every kill and crate inside the Contested Zone (brief §6: the best loot)
	Contested = {
		rolls = 1,
		level = 115,
		rarityBias = 0.8,
		entries = {
			{ item = "K91Rifle", weight = 3 },
			{ item = "Ammo762", weight = 5, count = { min = 4, max = 10 } },
			{ item = "AnyGear", weight = 55 },
			{ item = "AnyWeapon", weight = 8 },
			{ item = "Ashbreaker", weight = 2 },
			{ item = "ArmorKit", weight = 10, count = { min = 1, max = 2 } },
			{ item = "Medkit", weight = 8, count = { min = 1, max = 1 } },
			{ item = "BunkerKeycard", weight = 3, count = { min = 1, max = 1 } },
		},
	},
	-- what's left in a house (TownSection's search spots): mostly scraps, sometimes something good
	House = {
		rolls = 1,
		level = 98,
		rarityBias = 0,
		entries = {
			{ item = "Nothing", weight = 24 },
			{ item = "Scrap", weight = 16, count = { min = 1, max = 3 } },
			{ item = "Cloth", weight = 14, count = { min = 1, max = 3 } },
			{ item = "Ammo9mm", weight = 5, count = { min = 2, max = 4 } },
			{ item = "Ammo556", weight = 4, count = { min = 3, max = 8 } },
			{ item = "Medkit", weight = 5, count = { min = 1, max = 1 } },
			{ item = "ArmorKit", weight = 4, count = { min = 1, max = 1 } },
			{ item = "AnyGear", weight = 7 },
			{ item = "AnyWeapon", weight = 1 },
			{ item = "Clothing:Civilian", weight = 8 },
		},
	},
	HouseWardrobe = {
		rolls = 1,
		level = 100,
		rarityBias = 0.1,
		entries = {
			{ item = "Nothing", weight = 22 },
			{ item = "Cloth", weight = 26, count = { min = 1, max = 4 } },
			{ item = "AnyGear", weight = 30 },
			{ item = "Clothing:Civilian", weight = 34 }, -- a wardrobe is mostly clothes
			{ item = "ArmorKit", weight = 7, count = { min = 1, max = 1 } },
			{ item = "Scrap", weight = 7, count = { min = 1, max = 2 } },
		},
	},
	HouseMedicine = {
		rolls = 1,
		level = 98,
		rarityBias = 0,
		entries = {
			{ item = "Nothing", weight = 20 },
			{ item = "Medkit", weight = 36, count = { min = 1, max = 2 } },
			{ item = "Cloth", weight = 20, count = { min = 1, max = 2 } },
			{ item = "ArmorKit", weight = 10, count = { min = 1, max = 1 } },
			{ item = "Scrap", weight = 4, count = { min = 1, max = 1 } },
		},
	},
	-- the city's ground floors (MapService/Buildings): what's left on a shop's shelves and counter
	Shop = {
		rolls = 1,
		level = 100,
		rarityBias = 0.05,
		entries = {
			{ item = "Nothing", weight = 22 },
			{ item = "Scrap", weight = 14, count = { min = 1, max = 3 } },
			{ item = "Cloth", weight = 12, count = { min = 1, max = 3 } },
			{ item = "Medkit", weight = 12, count = { min = 1, max = 1 } },
			{ item = "Ammo9mm", weight = 6, count = { min = 2, max = 5 } },
			{ item = "Ammo556", weight = 5, count = { min = 3, max = 9 } },
			{ item = "ArmorKit", weight = 6, count = { min = 1, max = 1 } },
			{ item = "AnyGear", weight = 9 },
			{ item = "AnyWeapon", weight = 1 },
			{ item = "Clothing:Civilian", weight = 8 },
		},
	},
	-- an office lobby's desks and filing cabinets: papers mostly, now and then a guard's kit
	Office = {
		rolls = 1,
		level = 102,
		rarityBias = 0.1,
		entries = {
			{ item = "Nothing", weight = 26 },
			{ item = "Scrap", weight = 18, count = { min = 1, max = 3 } },
			{ item = "Ammo9mm", weight = 7, count = { min = 2, max = 6 } },
			{ item = "Medkit", weight = 8, count = { min = 1, max = 1 } },
			{ item = "ArmorKit", weight = 8, count = { min = 1, max = 1 } },
			{ item = "AnyGear", weight = 12 },
			{ item = "AnyWeapon", weight = 1 },
		},
	},
	Crate = {
		rolls = 2,
		level = 105,
		rarityBias = 0.5,
		entries = {
			{ item = "K91Rifle", weight = 1 },
			{ item = "Ammo762", weight = 4, count = { min = 3, max = 8 } },
			{ item = "AnyGear", weight = 40 },
			{ item = "AnyWeapon", weight = 4 },
			{ item = "Ammo556", weight = 8, count = { min = 9, max = 18 } },
			{ item = "Ammo9mm", weight = 5, count = { min = 4, max = 9 } },
			{ item = "ArmorKit", weight = 12, count = { min = 1, max = 2 } },
			{ item = "Medkit", weight = 10, count = { min = 1, max = 2 } },
			{ item = "BunkerKeycard", weight = 1.5, count = { min = 1, max = 1 } },
		},
	},
	-- District pools (Config/Loot): what a kind of container holds in a district that has its own.
	Medical = {
		rolls = 2,
		level = 105,
		rarityBias = 0.3,
		entries = {
			{ item = "Medkit", weight = 30, count = { min = 1, max = 1 } },
			{ item = "Filter", weight = 16, count = { min = 1, max = 2 } },
			{ item = "Chemicals", weight = 26, count = { min = 1, max = 3 } },
			{ item = "Cloth", weight = 16, count = { min = 1, max = 3 } },
			{ item = "ArmorKit", weight = 5, count = { min = 1, max = 1 } },
			{ item = "Electronics", weight = 7, count = { min = 1, max = 1 } },
			{ item = "Clothing:Medical", weight = 10 },
		},
	},
	Industrial = {
		rolls = 2,
		level = 105,
		rarityBias = 0.2,
		entries = {
			{ item = "Scrap", weight = 40, count = { min = 2, max = 5 } },
			{ item = "Chemicals", weight = 16, count = { min = 1, max = 2 } },
			{ item = "Electronics", weight = 14, count = { min = 1, max = 2 } },
			{ item = "Filter", weight = 7, count = { min = 1, max = 1 } },
			{ item = "Ammo556", weight = 4, count = { min = 3, max = 8 } },
			{ item = "AnyGear", weight = 10 },
			{ item = "GunOil", weight = 7, count = { min = 1, max = 1 } },
		},
	},
	Port = {
		rolls = 2,
		level = 108,
		rarityBias = 0.3,
		entries = {
			{ item = "Scrap", weight = 18, count = { min = 1, max = 4 } },
			{ item = "Valuables", weight = 14, count = { min = 1, max = 1 } },
			{ item = "Electronics", weight = 12, count = { min = 1, max = 2 } },
			{ item = "Ammo556", weight = 8, count = { min = 4, max = 10 } },
			{ item = "Filter", weight = 9, count = { min = 1, max = 1 } },
			{ item = "AnyGear", weight = 20 },
			{ item = "AnyWeapon", weight = 2 },
		},
	},
	Valuables = {
		rolls = 2,
		level = 110,
		rarityBias = 0.5,
		entries = {
			{ item = "Valuables", weight = 34, count = { min = 1, max = 2 } },
			{ item = "Electronics", weight = 20, count = { min = 1, max = 2 } },
			{ item = "Medkit", weight = 5, count = { min = 1, max = 1 } },
			{ item = "Filter", weight = 8, count = { min = 1, max = 1 } },
			{ item = "AnyGear", weight = 15 },
		},
	},
	Military = {
		rolls = 2,
		level = 115,
		rarityBias = 0.6,
		entries = {
			{ item = "Ammo556", weight = 22, count = { min = 6, max = 15 } },
			{ item = "Ammo762", weight = 10, count = { min = 3, max = 8 } },
			{ item = "Ammo9mm", weight = 10, count = { min = 6, max = 12 } },
			{ item = "ArmorKit", weight = 14, count = { min = 1, max = 1 } },
			{ item = "Medkit", weight = 8, count = { min = 1, max = 1 } },
			{ item = "Filter", weight = 10, count = { min = 1, max = 2 } },
			{ item = "AnyGear", weight = 18 },
			{ item = "AnyWeapon", weight = 4 },
			{ item = "K91Rifle", weight = 1 },
			{ item = "BunkerKeycard", weight = 1, count = { min = 1, max = 1 } },
			{ item = "GunOil", weight = 6, count = { min = 1, max = 2 } },
			{ item = "Clothing:Military", weight = 14 },
			{ item = "Clothing:MilitaryRare", weight = 1 }, -- the ghillie suit
		},
	},
	-- Vault 7's lockers (BunkerService): the best guns and the most ammo on the map, behind a
	-- keycard and level-4 air
	Bunker = {
		rolls = 3,
		level = 125,
		rarityBias = 0.9,
		entries = {
			{ item = "K91Rifle", weight = 5 },
			{ item = "Ammo762", weight = 8, count = { min = 8, max = 20 } },
			{ item = "AnyWeapon", weight = 14 },
			{ item = "AnyGear", weight = 28 },
			{ item = "Ammo556", weight = 14, count = { min = 12, max = 30 } },
			{ item = "Ammo9mm", weight = 10, count = { min = 8, max = 18 } },
			{ item = "Medkit", weight = 10, count = { min = 1, max = 2 } },
			{ item = "ArmorKit", weight = 10, count = { min = 1, max = 2 } },
			{ item = "Filter", weight = 10, count = { min = 1, max = 3 } },
			{ item = "Clothing:Military", weight = 10 },
			{ item = "Clothing:MilitaryRare", weight = 3 },
			-- no keycard in here: a vault that hands out the card to open it again is a farm
		},
	},
}

-- The fallout (owner's call, 2026-11-16): the surface is deadly but it pays. Nothing comes up
-- empty any more, anything you search gives an extra roll, and filters turn up on people and in
-- buildings (not in animals) so a trip out can pay for its own air.
local SEARCHED: { [string]: boolean } =
	{ House = true, HouseWardrobe = true, HouseMedicine = true, Shop = true, Office = true, Crate = true }
local CREATURES: { [string]: boolean } = {
	Apex = true,
	Burrower = true,
	Stalker = true,
	Brute = true,
	Crawler = true,
	Ferals = true,
	PackHunter = true,
}
-- Phase 3 scarcity (2026-11-18): enemies and bodies can come up empty again (their tables'
-- "Nothing" weights stand); containers don't pad with "Nothing" because whether a container is
-- empty at all is decided by its district (Config/Loot); and searching no longer gives a free
-- extra roll. Filters still turn up on people and in buildings, not in animals: a fifth of the
-- odds (testers, 2026-12-02: "filters should be a better drop").
local POOLS: { [string]: boolean } =
	{ Medical = true, Industrial = true, Port = true, Valuables = true, Military = true, Bunker = true }
for id, tbl in TABLES do
	local total = 0
	for _, entry in tbl.entries do
		if entry.item == "Nothing" and SEARCHED[id] then
			entry.weight = 0
		end
		total += entry.weight
	end
	if not CREATURES[id] and not POOLS[id] then
		table.insert(
			tbl.entries,
			{ item = "Filter", weight = math.max(3, total * 0.2), count = { min = 1, max = 2 } }
		)
	end
end

local LootTables = {}

function LootTables.get(id: string): LootTable?
	return TABLES[id]
end

-- Every table id, sorted.
function LootTables.ids(): { string }
	local ids = {}
	for id in TABLES do
		table.insert(ids, id)
	end
	table.sort(ids)
	return ids
end

return table.freeze(LootTables)
