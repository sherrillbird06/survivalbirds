--!strict
-- Item templates (brief §4.3). An ItemInstance (Types) points at a template by
-- `itemId` and carries its own rolled rarity, gear score and stats.
-- Stat ranges are for gear score 100 and scale linearly with gear score and
-- the rarity's statScale (Util/ItemRoll).

export type Kind = "Weapon" | "Gear" | "Clothing" | "Ammo" | "Material" | "Consumable" | "Quest"
export type StatId = "armor" | "health" | "weaponDamage" | "headshotDamage" | "creatureDamage" | "reloadSpeed"

export type StatDef = {
	displayName: string,
	percent: boolean,
	core: { min: number, max: number }?,
	minor: { min: number, max: number }?,
}

export type Brand = {
	id: string,
	displayName: string,
	core: StatId,
	-- set bonuses by pieces worn; keys are stat ids or "armorPct" (bonus % of total armor)
	bonuses: { [number]: { [string]: number } },
}

-- One effect a piece of clothing can roll (docs/superpowers/specs/2026-11-26-wearables-design.md):
-- the range is at a statScale of 1 and scales with the rolled rarity (Util/ItemRoll).
export type Effect = { stat: "armor" | "radResist" | "concealment" | "carry", min: number, max: number }

export type ItemTemplate = {
	id: string,
	displayName: string,
	kind: Kind,
	description: string,
	icon: string, -- short glyph shown on inventory tiles until icon art exists
	weight: number,
	slot: string?, -- equip slot (weapons and gear)
	weaponId: string?, -- Config.Weapons id for weapons
	brand: string?, -- gear brand id
	exoticTalent: string?, -- fixed talent; also forces Exotic rarity
	maxStack: number?, -- stackables (ammo, materials, consumables)
	caliber: string?, -- ammo
	use: "Heal" | "Armor" | "Clean" | nil, -- consumables (Clean: the gun in hand)
	amount: number?, -- consumable strength
	slots: { string }?, -- every slot a one-piece fills (absent: just `slot`)
	effects: { Effect }?, -- clothing
	pool: string?, -- clothing: where it's found ("Civilian", "Military", "Medical", "Cult", "Raider")
	look: { [string]: string }?, -- clothing: Config/Appearance look slot -> style id
}

local STATS: { [string]: StatDef } = {
	armor = {
		displayName = "Armor",
		percent = false,
		core = { min = 55, max = 75 },
		minor = { min = 8, max = 16 },
	},
	health = { displayName = "Health", percent = false, minor = { min = 5, max = 12 } },
	weaponDamage = {
		displayName = "Weapon Damage",
		percent = true,
		core = { min = 0.06, max = 0.1 },
		minor = { min = 0.02, max = 0.05 },
	},
	headshotDamage = { displayName = "Headshot Damage", percent = true, minor = { min = 0.05, max = 0.12 } },
	creatureDamage = {
		displayName = "Damage to Creatures",
		percent = true,
		minor = { min = 0.04, max = 0.1 },
	},
	reloadSpeed = { displayName = "Reload Speed", percent = true, minor = { min = 0.04, max = 0.1 } },
}

local BRANDS: { [string]: Brand } = {
	Ridgeback = {
		id = "Ridgeback",
		displayName = "Ridgeback Outfitters",
		core = "armor",
		bonuses = { [2] = { armorPct = 0.1 }, [3] = { health = 15 }, [4] = { armorPct = 0.15 } },
	},
	Kessler = {
		id = "Kessler",
		displayName = "Kessler Arms",
		core = "weaponDamage",
		bonuses = {
			[2] = { weaponDamage = 0.08 },
			[3] = { headshotDamage = 0.15 },
			[4] = { weaponDamage = 0.1 },
		},
	},
	Lantern = {
		id = "Lantern",
		displayName = "Lantern Field Supply",
		core = "armor",
		bonuses = { [2] = { reloadSpeed = 0.15 }, [3] = { creatureDamage = 0.15 }, [4] = { health = 20 } },
	},
}

local GEAR_SLOTS = { "Mask", "Chest", "Backpack", "Gloves", "Holster", "Boots" }
local GEAR_NOUNS: { [string]: { name: string, icon: string, weight: number } } = {
	Mask = { name = "Respirator", icon = "MSK", weight = 1 },
	Chest = { name = "Plate Carrier", icon = "VST", weight = 4 },
	Backpack = { name = "Pack", icon = "BAG", weight = 3 },
	Gloves = { name = "Gloves", icon = "GLV", weight = 0.5 },
	Holster = { name = "Belt Rig", icon = "BLT", weight = 0.5 }, -- (slot id kept for saves)
	Boots = { name = "Boots", icon = "BTS", weight = 1.5 },
}

local TEMPLATES: { ItemTemplate } = {
	{
		id = "R4Carbine",
		displayName = "R-4 Carbine",
		kind = "Weapon",
		description = "Reliable automatic carbine. Red-dot optic.",
		icon = "AR",
		weight = 3.5,
		slot = "Primary",
		weaponId = "R4Carbine",
	},
	{
		id = "K91Rifle",
		displayName = "K-91 Longrifle",
		kind = "Weapon",
		description = "Bolt-action rifle with a 4x scope. Five rounds; one to the head is enough. Hold Shift when scoped to steady your breath.",
		icon = "SNP",
		weight = 4.6,
		slot = "Primary",
		weaponId = "K91Rifle",
	},
	{
		id = "P9Sidearm",
		displayName = "P9 Sidearm",
		kind = "Weapon",
		description = "Semi-automatic pistol. Iron sights.",
		icon = "PST",
		weight = 1.2,
		slot = "Sidearm",
		weaponId = "P9Sidearm",
	},
	{
		id = "Ashbreaker",
		displayName = "Ashbreaker",
		kind = "Weapon",
		description = "A scavenger-built carbine with a jaw trophy wired to the stock.",
		icon = "EXO",
		weight = 3.8,
		slot = "Primary",
		weaponId = "R4Carbine",
		exoticTalent = "Ashbreaker",
	},
	{
		id = "Knife",
		displayName = "Survival Knife",
		kind = "Weapon",
		description = "What everyone starts with. Quiet, and it never runs dry.",
		icon = "KNF",
		weight = 0.4,
		slot = "Melee",
		weaponId = "Knife",
	},
	{
		id = "Ammo556",
		displayName = "5.56 Rounds",
		kind = "Ammo",
		description = "Rifle ammunition.",
		icon = "556",
		weight = 0.01,
		maxStack = 600,
		caliber = "5.56x45mm",
	},
	{
		id = "Ammo762",
		displayName = "7.62 Rifle Rounds",
		kind = "Ammo",
		description = "Full-power rounds for the K-91.",
		icon = "762",
		weight = 0.02,
		maxStack = 200,
		caliber = "7.62x54mmR",
	},
	{
		id = "Ammo9mm",
		displayName = "9mm Rounds",
		kind = "Ammo",
		description = "Pistol ammunition.",
		icon = "9MM",
		weight = 0.01,
		maxStack = 300,
		caliber = "9x19mm",
	},
	{
		id = "Scrap",
		displayName = "Scrap",
		kind = "Material",
		description = "Salvaged metal for crafting.",
		icon = "SCR",
		weight = 0.1,
		maxStack = 100,
	},
	{
		id = "Cloth",
		displayName = "Cloth",
		kind = "Material",
		description = "Rags and webbing.",
		icon = "CLT",
		weight = 0.05,
		maxStack = 100,
	},
	{
		id = "MutantGland",
		displayName = "Mutant Gland",
		kind = "Material",
		description = "Taken from a mutated creature. Researchers pay well.",
		icon = "GLD",
		weight = 0.2,
		maxStack = 50,
	},
	{
		id = "HarrowTalon",
		displayName = "Skyharrow Talon",
		kind = "Material",
		description = "A hooked talon as long as a forearm, from the thing that hunts the rooftops.",
		icon = "TLN",
		weight = 1,
		maxStack = 10,
	},
	{
		id = "ChitinPlate",
		displayName = "Chitin Plate",
		kind = "Material",
		description = "A slab of Shellback carapace. Stops a round better than steel.",
		icon = "CHT",
		weight = 0.6,
		maxStack = 30,
	},
	{
		id = "GloamGland",
		displayName = "Gloam Gland",
		kind = "Material",
		description = "Pale, light-starved tissue from a Gloamcrawler. It flinches from a torch even now.",
		icon = "GLM",
		weight = 0.2,
		maxStack = 50,
	},
	{
		id = "BoneShard",
		displayName = "Bone Shard",
		kind = "Material",
		description = "Splintered dorsal plate.",
		icon = "BNE",
		weight = 0.1,
		maxStack = 100,
	},
	{
		id = "MedicalSupplies",
		displayName = "Medical Supplies",
		kind = "Quest",
		description = "A sealed case of bandages, antibiotics and saline. Dr. Brandt is waiting for it.",
		icon = "MED+",
		weight = 2,
		maxStack = 5,
	},
	{
		id = "GunOil",
		displayName = "Gun Oil",
		kind = "Consumable",
		description = "Solvent and a rag. Cleans the gun in your hands (or on your back) and clears a jam.",
		icon = "OIL",
		weight = 0.2,
		maxStack = 5,
		use = "Clean",
		amount = 0.45,
	},
	{
		id = "Chemicals",
		displayName = "Chemicals",
		kind = "Material",
		description = "Solvents, reagents, cleaning fluid. Filters, medkits and gun oil are made from it.",
		icon = "CHM",
		weight = 0.15,
		maxStack = 50,
	},
	{
		id = "Electronics",
		displayName = "Electronics",
		kind = "Material",
		description = "Boards, wire and old components. Worth something to the right buyer.",
		icon = "ELC",
		weight = 0.2,
		maxStack = 20,
	},
	{
		id = "Valuables",
		displayName = "Valuables",
		kind = "Material",
		description = "Watches, rings, a cigarette case. Nobody wears them any more, but Quill pays.",
		icon = "VAL",
		weight = 0.1,
		maxStack = 10,
	},
	{
		id = "BunkerKeycard",
		displayName = "Vault Keycard",
		kind = "Material",
		description = "A pre-war military pass, still coded. Swiped at Vault 7's blast door it opens the door for a little while, for anyone near enough to get in.",
		icon = "KEY",
		weight = 0.1,
		maxStack = 3,
	},
	{
		id = "Filter",
		displayName = "Mask Filter",
		kind = "Consumable",
		description = "A canister for your gas mask. Five minutes of clean air outside; the next one goes in by itself.",
		icon = "FLT",
		weight = 0.3,
		maxStack = 10,
	},
	{
		id = "ArmorKit",
		displayName = "Armor Kit",
		kind = "Consumable",
		description = "Restores 60 armor.",
		icon = "ARM",
		weight = 0.5,
		maxStack = 5,
		use = "Armor",
		amount = 60,
	},
	{
		id = "Medkit",
		displayName = "Medkit",
		kind = "Consumable",
		description = "Restores 40 health.",
		icon = "MED",
		weight = 0.5,
		maxStack = 5,
		use = "Heal",
		amount = 40,
	},
}

for _, brand in BRANDS do
	for _, slot in GEAR_SLOTS do
		local noun = GEAR_NOUNS[slot]
		table.insert(TEMPLATES, {
			id = `Gear_{brand.id}_{slot}`,
			displayName = `{brand.id} {noun.name}`,
			kind = "Gear",
			description = `{brand.displayName} {string.lower(noun.name)}.`,
			icon = noun.icon,
			weight = noun.weight,
			slot = slot,
			brand = brand.id,
		})
	end
end

-- Clothing (the wearables design): found like everything else. The catalog grows in Config/Items'
-- clothing section; looks point at Config/Appearance styles until the clothing art replaces them.
local CLOTHING: { ItemTemplate } = {
	{
		id = "Shirt_Worn",
		displayName = "Worn Shirt",
		kind = "Clothing",
		description = "A thin, much-mended shirt.",
		icon = "SHT",
		weight = 0.6,
		slot = "Top",
		pool = "Civilian",
		look = { jacket = "Rags" },
	},
	{
		id = "Trousers_Worn",
		displayName = "Worn Trousers",
		kind = "Clothing",
		description = "Patched trousers, frayed at the hem.",
		icon = "TRS",
		weight = 0.8,
		slot = "Bottom",
		pool = "Civilian",
		look = { pants = "RagsPants" },
	},
}
table.move(CLOTHING, 1, #CLOTHING, #TEMPLATES + 1, TEMPLATES)

-- Every slot something can be worn in, in the order the pack lists them. The saved ids of the gear
-- slots stay as they were; SLOT_NAMES is what players see.
local WEAR_SLOTS = {
	"Head",
	"Face",
	"Mask",
	"Top",
	"Outerwear",
	"Bottom",
	"Chest",
	"Holster",
	"Backpack",
	"Gloves",
	"Boots",
}
local SLOT_NAMES: { [string]: string } = {
	Head = "Head",
	Face = "Face",
	Mask = "Gas mask",
	Top = "Top",
	Outerwear = "Outerwear",
	Bottom = "Bottom",
	Chest = "Vest",
	Holster = "Belt",
	Backpack = "Pack",
	Gloves = "Gloves",
	Boots = "Boots",
}

local BY_ID: { [string]: ItemTemplate } = {}
for _, template in TEMPLATES do
	BY_ID[template.id] = template
end

local Items = {}

Items.STATS = STATS
Items.BRANDS = BRANDS
Items.GEAR_SLOTS = GEAR_SLOTS
Items.WEAR_SLOTS = table.freeze(WEAR_SLOTS)
Items.SLOT_NAMES = table.freeze(SLOT_NAMES)
Items.WEAPON_SLOTS = { "Primary", "Sidearm", "Melee" }
Items.HOTBAR_SLOTS = { [1] = "Primary", [2] = "Sidearm", [3] = "Melee" } :: { [number]: string }
Items.BASE_CARRY = 60 -- carry weight without a backpack
Items.BACKPACK_CARRY = 25 -- extra carry weight with any backpack equipped
Items.STASH_CAPACITY = 200 -- item entries (stacks count once)

function Items.get(id: string): ItemTemplate?
	return BY_ID[id]
end

-- Every template of one kind (used by loot tables for "any gear" / "any weapon" rolls).
function Items.ofKind(kind: Kind): { ItemTemplate }
	local list = {}
	for _, template in TEMPLATES do
		if template.kind == kind and template.exoticTalent == nil then
			table.insert(list, template)
		end
	end
	return list
end

-- Every slot an item fills: a one-piece's `slots`, else its one `slot`.
function Items.slotsOf(template: ItemTemplate): { string }
	if template.slots then
		return template.slots
	end
	return if template.slot then { template.slot } else {}
end

-- Clothing found in one loot pool.
function Items.clothingIn(pool: string): { ItemTemplate }
	local list = {}
	for _, template in TEMPLATES do
		if template.kind == "Clothing" and template.pool == pool then
			table.insert(list, template)
		end
	end
	return list
end

function Items.isStackable(template: ItemTemplate): boolean
	return template.maxStack ~= nil
end

return table.freeze(Items)
