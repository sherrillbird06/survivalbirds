--!strict
-- What can be made, from two scavenged resources above all, as Metro does it: Scrap and
-- Chemicals (plus Cloth for anything soft). Field recipes can be made anywhere (J opens the
-- list); bench recipes need the workbench in the Undercroft (CraftingService). Every recipe costs
-- more than its result sells for, so crafting stretches supplies rather than printing scrip.

export type Recipe = {
	id: string,
	name: string,
	output: string?, -- Config/Items id; nil for a service (Maintain)
	count: number?,
	inputs: { [string]: number },
	bench: boolean, -- needs the workbench
	description: string,
}

local RECIPES: { Recipe } = {
	{
		id = "Filter",
		name = "Mask Filter",
		output = "Filter",
		count = 1,
		inputs = { Chemicals = 3, Scrap = 1 },
		bench = false,
		description = "Pack a spent canister with fresh charcoal and seal it.",
	},
	{
		id = "Medkit",
		name = "Medkit",
		output = "Medkit",
		count = 1,
		inputs = { Chemicals = 3, Cloth = 2 },
		bench = false,
		description = "Disinfectant, dressings, something for the pain.",
	},
	{
		id = "GunOil",
		name = "Gun Oil",
		output = "GunOil",
		count = 1,
		inputs = { Chemicals = 2, Cloth = 1 },
		bench = false,
		description = "Solvent and rag: a gun cleaned in the field.",
	},
	{
		id = "Ammo9mm",
		name = "9mm Rounds x12",
		output = "Ammo9mm",
		count = 12,
		inputs = { Scrap = 3, Chemicals = 2 },
		bench = true,
		description = "Reloaded brass on the press.",
	},
	{
		id = "Ammo556",
		name = "5.56 Rounds x15",
		output = "Ammo556",
		count = 15,
		inputs = { Scrap = 5, Chemicals = 3 },
		bench = true,
		description = "Reloaded brass on the press.",
	},
	{
		id = "Ammo762",
		name = "7.62 Rounds x5",
		output = "Ammo762",
		count = 5,
		inputs = { Scrap = 4, Chemicals = 3 },
		bench = true,
		description = "Heavy rifle rounds, loaded by hand.",
	},
	{
		id = "Maintain",
		name = "Strip and Service",
		inputs = { Chemicals = 2, Scrap = 1 },
		bench = true,
		description = "Every gun you carry stripped, cleaned and oiled: good as new.",
	},
}

local byId: { [string]: Recipe } = {}
for _, recipe in RECIPES do
	byId[recipe.id] = recipe
end

local Crafting = {}

Crafting.RECIPES = RECIPES
Crafting.BENCH_TAG = "Workbench"
Crafting.BENCH_REACH = 10

function Crafting.get(id: unknown): Recipe?
	return if type(id) == "string" then byId[id] else nil
end

return table.freeze(Crafting)
