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
	rarity: string?, -- a weapon or gear output's rarity (default Worn)
	condition: number?, -- a weapon output's condition, 0..1 (Config/Upkeep; default new)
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
	-- Makeshift guns (testers, 2026-12-02: "craft makeshift weapons until you get the good ones"):
	-- always Worn, at the bottom of the gear score and at 30% condition, so they jam (and cleaning
	-- only gets them to 40%: Config/Items maxCondition); a gun from the hot zones beats them.
	{
		id = "ScrapPistol",
		name = "Scrap Pistol",
		output = "ScrapPistol",
		count = 1,
		inputs = { Scrap = 6, Chemicals = 2 },
		bench = true,
		description = "A pistol rebuilt from scrap. It fires, mostly.",
		rarity = "Worn",
		condition = 0.3,
	},
	{
		id = "ScrapCarbine",
		name = "Scrap Carbine",
		output = "ScrapCarbine",
		count = 1,
		inputs = { Scrap = 12, Chemicals = 4, Electronics = 1 },
		bench = true,
		description = "A carbine patched up with scrap and wire. Rough, loud, quick to jam.",
		rarity = "Worn",
		condition = 0.3,
	},
	-- makeshift melee (testers, 2026-12-03)
	{
		id = "ScrapMachete",
		name = "Scrap Machete",
		output = "ScrapMachete",
		count = 1,
		inputs = { Scrap = 5, Cloth = 1 },
		bench = true,
		description = "Grind an old saw blade into a machete; tape the grip, stitch a tyre sheath.",
		rarity = "Worn",
	},
	{
		id = "PipeClub",
		name = "Pipe Club",
		output = "PipeClub",
		count = 1,
		inputs = { Scrap = 7, Cloth = 1 },
		bench = true,
		description = "A pipe, a cast-iron tee and some bolts. Tape for the hands, webbing to carry it.",
		rarity = "Worn",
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
