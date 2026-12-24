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
	pool: string?, -- clothing: where it's found ("Civilian", "Military", "MilitaryRare", "Medical",
	-- "Cult", "Raider"); loot tables name a pool as "Clothing:<pool>"
	look: { [string]: string }?, -- clothing: Config/Appearance look slot -> style id
	event: boolean?, -- an event reward: tagged EVENT in the pack
	crafted: boolean?, -- only ever made at the bench (Config/Crafting): never found or sold
	maxCondition: number?, -- the best a makeshift gun can be cleaned up to (Config/Upkeep ceiling)
	model: string?, -- a weapon's own look in Assets.Weapons (else its weaponId's): Util/WeaponModel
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
	-- Makeshift melee (testers, 2026-12-03): bench-made from scrap (Config/Crafting), each worn in
	-- its own holster: the machete in a tyre-rubber sheath on the hip, the club in a loop on the back.
	{
		id = "ScrapMachete",
		displayName = "Scrap Machete",
		kind = "Weapon",
		description = "An old crosscut saw ground into a blade. Wide cuts, slower than a knife.",
		icon = "MCH",
		weight = 1.1,
		slot = "Melee",
		weaponId = "ScrapMachete",
		crafted = true,
	},
	{
		id = "PipeClub",
		displayName = "Pipe Club",
		kind = "Weapon",
		description = "Water pipe with an iron tee screwed on the end. Two hands, slow, and it lands hard.",
		icon = "CLB",
		weight = 2.6,
		slot = "Melee",
		weaponId = "PipeClub",
		crafted = true,
	},
	-- Makeshift guns (testers, 2026-12-02): bench-made from scrap on a found gun's pattern, always
	-- worn and rough (Config/Crafting), so the real thing from the hot zones is plainly better.
	{
		id = "ScrapPistol",
		displayName = "Scrap Pistol",
		kind = "Weapon",
		description = "A P9 frame rebuilt from scrap on the bench. It fires, mostly: clean it often.",
		icon = "PST",
		weight = 1.4,
		slot = "Sidearm",
		weaponId = "P9Sidearm",
		crafted = true,
		maxCondition = 0.4, -- it always may jam (Config/Upkeep)
		model = "ScrapPistol", -- built on the P9's points (assets/blender/scripts/build_weapon_scrap_pistol.py)
	},
	{
		id = "ScrapCarbine",
		displayName = "Scrap Carbine",
		kind = "Weapon",
		description = "An R-4 receiver patched up with scrap and wire. Rough, loud and quick to jam.",
		icon = "AR",
		weight = 3.9,
		slot = "Primary",
		weaponId = "R4Carbine",
		crafted = true,
		maxCondition = 0.4,
		model = "ScrapCarbine", -- on the R-4's points (assets/blender/scripts/build_weapon_scrap_carbine.py)
	},
	{
		id = "Ammo556", -- saved in profiles, so the id stays: the R-4 is 5.45
		displayName = "5.45 Rounds",
		kind = "Ammo",
		description = "Rifle ammunition.",
		icon = "545",
		weight = 0.01,
		maxStack = 600,
		caliber = "5.45x39mm",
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
		displayName = "9x18 Rounds",
		kind = "Ammo",
		description = "Pistol ammunition.",
		icon = "9MM",
		weight = 0.01,
		maxStack = 300,
		caliber = "9x18mm",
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
	{
		id = "Helmet_Steel",
		displayName = "Steel Helmet",
		kind = "Clothing",
		description = "An army steel pot, dented and repainted more than once.",
		icon = "HLM",
		weight = 1.4,
		slot = "Head",
		pool = "Military",
		effects = {
			{ stat = "armor", min = 6, max = 12 } :: Effect,
		},
		look = { headwear = "HelmetOlive" },
	},
	{
		id = "Ushanka",
		displayName = "Ushanka",
		kind = "Clothing",
		description = "A fur hat with the flaps tied up. Warm enough to sleep in.",
		icon = "USH",
		weight = 0.4,
		slot = "Head",
		pool = "Civilian",
		look = { headwear = "HoodUpBrown" },
	},
	{
		id = "Beanie_Charcoal",
		displayName = "Charcoal Beanie",
		kind = "Clothing",
		description = "A knitted cap.",
		icon = "BNE",
		weight = 0.15,
		slot = "Head",
		pool = "Civilian",
		look = { headwear = "BeanieCharcoal" },
	},
	{
		id = "Beanie_Olive",
		displayName = "Olive Beanie",
		kind = "Clothing",
		description = "A knitted cap.",
		icon = "BNE",
		weight = 0.15,
		slot = "Head",
		pool = "Civilian",
		look = { headwear = "BeanieOlive" },
	},
	{
		id = "Beanie_Rust",
		displayName = "Rust Beanie",
		kind = "Clothing",
		description = "A knitted cap.",
		icon = "BNE",
		weight = 0.15,
		slot = "Head",
		pool = "Civilian",
		look = { headwear = "BeanieRust" },
	},
	{
		id = "Boonie",
		displayName = "Boonie Hat",
		kind = "Clothing",
		description = "A soft field hat. The brim breaks up the shape of a head.",
		icon = "BON",
		weight = 0.2,
		slot = "Head",
		pool = "Military",
		effects = {
			{ stat = "concealment", min = 0.03, max = 0.06 } :: Effect,
		},
		look = { headwear = "BoonieOlive" },
	},
	{
		id = "Hood_Cult",
		displayName = "Ash Hood",
		kind = "Clothing",
		description = "A black hood, the way the Ashen wear them.",
		icon = "HOD",
		weight = 0.3,
		slot = "Head",
		pool = "Cult",
		effects = {
			{ stat = "concealment", min = 0.04, max = 0.08 } :: Effect,
		},
		look = { headwear = "HoodUpBlack" },
	},
	{
		id = "Balaclava",
		displayName = "Balaclava",
		kind = "Clothing",
		description = "Black wool with eye holes. Nobody wears one to be friendly.",
		icon = "BAL",
		weight = 0.1,
		slot = "Face",
		pool = "Raider",
		effects = {
			{ stat = "concealment", min = 0.05, max = 0.1 } :: Effect,
		},
		look = { faceCover = "KnitBalaclavaBlack" },
	},
	{
		id = "Bandana",
		displayName = "Bandana",
		kind = "Clothing",
		description = "A cotton square tied over the nose and mouth.",
		icon = "BND",
		weight = 0.05,
		slot = "Face",
		pool = "Civilian",
		look = { faceCover = "BandanaRed" },
	},
	{
		id = "Gaiter",
		displayName = "Neck Gaiter",
		kind = "Clothing",
		description = "A tube of stretch cloth, pulled up over the face.",
		icon = "GTR",
		weight = 0.1,
		slot = "Face",
		pool = "Civilian",
		look = { faceCover = "GaiterOlive" },
	},
	{
		id = "Goggles",
		displayName = "Goggles",
		kind = "Clothing",
		description = "Rubber-rimmed goggles. They keep the ash out of your eyes.",
		icon = "GGL",
		weight = 0.2,
		slot = "Face",
		pool = "Civilian",
		look = { eyewear = "GogglesBlack" },
	},
	{
		id = "DustMask",
		displayName = "Dust Mask",
		kind = "Clothing",
		description = "A paper mask. Better than breathing the dust bare.",
		icon = "DST",
		weight = 0.05,
		slot = "Face",
		pool = "Medical",
		effects = {
			{ stat = "radResist", min = 0.02, max = 0.04 } :: Effect,
		},
		look = { faceCover = "DustMaskWhite" },
	},
	{
		id = "Sweater_Wool",
		displayName = "Wool Sweater",
		kind = "Clothing",
		description = "A thick knitted sweater, darned at the elbows.",
		icon = "SWT",
		weight = 0.7,
		slot = "Top",
		pool = "Civilian",
		look = { jacket = "SweaterMoss" },
	},
	{
		id = "FieldShirt",
		displayName = "Field Shirt",
		kind = "Clothing",
		description = "A camouflaged army shirt with buttoned pockets.",
		icon = "FSH",
		weight = 0.5,
		slot = "Top",
		pool = "Military",
		look = { jacket = "BDUWoodland" },
	},
	{
		id = "LeatherJacket",
		displayName = "Leather Jacket",
		kind = "Clothing",
		description = "Cracked black leather, studded at the shoulders.",
		icon = "LTH",
		weight = 1.5,
		slot = "Top",
		pool = "Raider",
		effects = {
			{ stat = "armor", min = 1, max = 3 } :: Effect,
		},
		look = { jacket = "LeatherBlack" },
	},
	{
		id = "Scrubs",
		displayName = "Scrubs Top",
		kind = "Clothing",
		description = "A hospital top, washed thin.",
		icon = "SCR",
		weight = 0.3,
		slot = "Top",
		pool = "Medical",
		look = { jacket = "ScrubsTeal" },
	},
	{
		id = "Telogreika",
		displayName = "Telogreika",
		kind = "Clothing",
		description = "A quilted cotton jacket. Stops the cold and, now and then, a blade.",
		icon = "TLG",
		weight = 1.6,
		slot = "Outerwear",
		pool = "Civilian",
		effects = {
			{ stat = "armor", min = 3, max = 6 } :: Effect,
		},
		look = { jacket = "QuiltedOlive" },
	},
	{
		id = "Greatcoat",
		displayName = "Greatcoat",
		kind = "Clothing",
		description = "A long wool army coat, heavy as a blanket.",
		icon = "GRT",
		weight = 2.4,
		slot = "Outerwear",
		pool = "Military",
		effects = {
			{ stat = "armor", min = 4, max = 8 } :: Effect,
		},
		look = { coat = "LongcoatOlive" },
	},
	{
		id = "Raincoat",
		displayName = "Raincoat",
		kind = "Clothing",
		description = "A rubberised coat. The fallout runs off it with the rain.",
		icon = "RNC",
		weight = 0.9,
		slot = "Outerwear",
		pool = "Civilian",
		effects = {
			{ stat = "radResist", min = 0.02, max = 0.05 } :: Effect,
		},
		look = { coat = "TrenchSlate" },
	},
	{
		id = "OZK",
		displayName = "OZK Suit",
		kind = "Clothing",
		description = "A rubber protection suit: cape, trousers and overboots in one.",
		icon = "OZK",
		weight = 2.8,
		slot = "Outerwear",
		slots = { "Outerwear", "Bottom" },
		pool = "Military",
		effects = {
			{ stat = "radResist", min = 0.15, max = 0.3 } :: Effect,
		},
		look = { jacket = "CoverallGrey", pants = "CoverallPantsGrey" },
	},
	{
		id = "Hazmat",
		displayName = "Hazmat Suit",
		kind = "Clothing",
		description = "A sealed suit with its own hood. Hot, loud and worth it.",
		icon = "HZM",
		weight = 2.2,
		slot = "Outerwear",
		slots = { "Head", "Outerwear", "Bottom" },
		pool = "Medical",
		effects = {
			{ stat = "radResist", min = 0.3, max = 0.5 } :: Effect,
		},
		look = { jacket = "Hazmat", pants = "HazmatPants", headwear = "HoodUpOlive" },
	},
	{
		id = "Ghillie",
		displayName = "Ghillie Suit",
		kind = "Clothing",
		description = "Netting and rag strips over a field uniform. Lie still and you're part of the ground.",
		icon = "GHL",
		weight = 2.6,
		slot = "Outerwear",
		slots = { "Head", "Outerwear", "Bottom" },
		pool = "MilitaryRare",
		effects = {
			{ stat = "concealment", min = 0.2, max = 0.35 } :: Effect,
		},
		look = {
			jacket = "BDUWoodland",
			pants = "BDUPantsWoodland",
			headwear = "BoonieDrab",
			neck = "CapeDrab",
		},
	},
	{
		id = "Robe_Cult",
		displayName = "Ash Robe",
		kind = "Clothing",
		description = "A long robe, grey with ash, belted with cord.",
		icon = "RBE",
		weight = 1.2,
		slot = "Outerwear",
		slots = { "Outerwear", "Bottom" },
		pool = "Cult",
		look = { jacket = "Robe", pants = "RobePants" },
	},
	{
		id = "Trousers_Padded",
		displayName = "Padded Trousers",
		kind = "Clothing",
		description = "Quilted work trousers. Stiff, warm, and they turn a scratch.",
		icon = "PDT",
		weight = 1.2,
		slot = "Bottom",
		pool = "Civilian",
		effects = {
			{ stat = "armor", min = 2, max = 4 } :: Effect,
		},
		look = { pants = "WorkGrey" },
	},
	{
		id = "Trousers_Cargo",
		displayName = "Cargo Trousers",
		kind = "Clothing",
		description = "Trousers with deep pockets down the legs.",
		icon = "CRG",
		weight = 0.8,
		slot = "Bottom",
		pool = "Civilian",
		effects = {
			{ stat = "carry", min = 4, max = 8 } :: Effect,
		},
		look = { pants = "CargoKhaki" },
	},
	{
		id = "Trousers_Work",
		displayName = "Work Trousers",
		kind = "Clothing",
		description = "Heavy canvas trousers, stained at the knees.",
		icon = "WRK",
		weight = 0.9,
		slot = "Bottom",
		pool = "Civilian",
		look = { pants = "WorkDuck" },
	},
	{
		id = "Trousers_Field",
		displayName = "Field Trousers",
		kind = "Clothing",
		description = "Camouflaged army trousers with cargo pockets.",
		icon = "FTR",
		weight = 0.8,
		slot = "Bottom",
		pool = "Military",
		effects = {
			{ stat = "carry", min = 2, max = 4 } :: Effect,
		},
		look = { pants = "BDUPantsWoodland" },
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
		if template.kind == kind and template.exoticTalent == nil and not template.crafted then
			table.insert(list, template)
		end
	end
	return list
end

-- Every gun and melee weapon there is, crafted and named ones too, by slot (the testers' menu).
function Items.weapons(): { ItemTemplate }
	local list = {}
	for _, slot in Items.WEAPON_SLOTS do
		for _, template in TEMPLATES do
			if template.kind == "Weapon" and template.slot == slot then
				table.insert(list, template)
			end
		end
	end
	return list
end

-- The rounds a caliber takes.
function Items.ammoFor(caliber: string): ItemTemplate?
	for _, template in TEMPLATES do
		if template.kind == "Ammo" and template.caliber == caliber then
			return template
		end
	end
	return nil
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
