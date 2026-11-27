--!strict
-- Human factions (brief §5.1). Each faction has its own look, health, AI
-- tendencies, weapons and territory (its spawns in Config.Map):
--   Scavengers  ragged coats; rush and flank in groups
--   Militia     organised olive kit; hold ground, suppress, throw grenades
--   Cultists    robes and bone masks; lurk, then charge with blades and firebombs
--   Raiders     black tactical kit; hit hard, out only at night
--   Ferals      mutated humans (brief §5.3): a cheap melee horde everywhere,
--               hostile to every other side

export type Faction = {
	id: string,
	displayName: string,
	color: Color3, -- map marker accent
	health: number,
	-- Members are dressed by Util/Look like players: each wears one of the
	-- outfits (partial Config.Appearance looks) with a rolled skin tone (from
	-- `skins`, palette indices), face, hair and eyes, under the faction emblem.
	skins: { number },
	outfits: { { [string]: string | number } },
	-- Config/Wardrobe ids (prefixes) members may wear instead of the outfit's own jacket and
	-- pants, about half the time, so a crowd of them isn't all in uniform.
	wardrobe: { shirts: { string }, pants: { string } }?,
	-- Modelled layers over the outfit (Config.Appearance gear ids by slot): each slot is worn
	-- `chance` of the time, one of `ids`. This is what gives a faction its silhouette.
	layers: { [string]: { chance: number, ids: { string } } }?,
	-- Clothing and gear worn over all that (Util/Outfit.Wear: per wear slot, a chance, item ids and
	-- the rarities they come in). Unlike the look, these are real items: each can drop when the
	-- member dies, at the rarity it was worn (a gas mask's rarity is which mask it is).
	wear: { [string]: { chance: number, ids: { string }, rarities: { string }? } }?,
	emblem: string,
	accent1: number, -- Config.Appearance ACCENTS indices
	accent2: number,
	ai: { [string]: any }, -- baseline for members; role presets refine it (see Config.AiRoles)
	hostileTo: { string }, -- other faction ids; players are always hostile
	lootTable: string, -- Config.LootTables id rolled for each player who helped kill one
}

local FACTIONS: { [string]: Faction } = {
	Scavengers = {
		id = "Scavengers",
		wardrobe = {
			shirts = {
				"Hoodie",
				"ZipHoodie",
				"Flannel",
				"Tee",
				"Thermal",
				"Sweater",
				"Denim",
				"Puffer",
				"Windbreaker",
				"Overcoat",
				"HiVis",
				"Coverall",
				"Scrubs",
				"Track",
			},
			pants = {
				"Jeans",
				"Work",
				"Joggers",
				"Chinos",
				"Hiking",
				"Cargo",
				"Shorts",
				"CoverallPants",
				"TrackPants",
			},
		},
		displayName = "Scavenger",
		color = Color3.fromRGB(176, 92, 40),
		health = 100,
		skins = { 1, 2, 3, 4, 5, 6, 7 },
		-- patched-together survivors: coats, scarves, scavenged armor
		outfits = {
			{
				jacket = "SurvivorCoat",
				pants = "Cargo",
				backpack = "Satchel",
			},
			{
				jacket = "Hoodie",
				pants = "Jeans",
				backpack = "None",
			},
			{
				jacket = "HoodieRust",
				pants = "Cargo",
				backpack = "Satchel",
			},
			{
				jacket = "Polo",
				pants = "Jeans",
				backpack = "None",
			},
			{
				jacket = "Undershirt",
				pants = "Jeans",
				boots = "Sneakers",
				headwear = "Cap",
				faceCover = "Shemagh",
				chestRig = "ChestRig",
				backpack = "None",
			},
			{
				jacket = "Parka",
				pants = "Fatigues",
				boots = "Combat",
				backpack = "Rucksack",
			},
			{
				jacket = "Tactical",
				pants = "Cargo",
				boots = "Work",
				gloves = "Work",
				headwear = "Helmet",
				chestRig = "PlateCarrier",
				backpack = "None",
				holster = "Thigh",
			},
		},
		layers = {
			coat = {
				chance = 0.45,
				ids = { "DusterTan", "DusterBrown", "LongcoatBrown", "LongcoatOlive", "ParkaOlive" },
			},
			neck = {
				chance = 0.5,
				ids = { "ScarfRed", "ScarfGrey", "NeckWrapSand", "NeckWrapRust", "ScarfMustard" },
			},
			headwear = {
				chance = 0.6,
				ids = {
					"BeanieRust",
					"BeanieCharcoal",
					"BoonieKhaki",
					"BallCapTan",
					"HoodUpBrown",
					"WesternBrown",
					"KnitBandMustard",
				},
			},
			faceCover = {
				chance = 0.35,
				ids = { "BandanaRed", "BandanaTan", "ClothWrapBeige", "DustMaskGrey", "GaiterTan" },
			},
			eyewear = {
				chance = 0.3,
				ids = { "GogglesBlack", "JarGogglesRag", "SunglassesRound", "WeldingBrass" },
			},
			armor = { chance = 0.3, ids = { "PadsTan", "BandolierLeather" } },
			belt = { chance = 0.5, ids = { "KitField", "BeltOlive", "LanternBrass" } },
			backpack = { chance = 0.6, ids = { "SatchelCanvas", "PathfinderCanvas", "RucksackCoyote" } },
			boots = { chance = 0.8, ids = { "WorkBootsBrown", "TallBootsBrown", "FurBootsBrown" } },
			gloves = { chance = 0.5, ids = { "FingerlessOlive", "LeatherGlovesBrown" } },
		},
		emblem = "Fang",
		accent1 = 1,
		accent2 = 8,
		-- Scavengers rush and flank in groups: quick to react, loose aim, few hold back.
		-- ordinary eyes and ears: easy enough to slip past in the dark
		-- and no stomach for a losing fight: lose half the group and the rest scatter
		ai = { reactionTime = 0.5, accuracy = 0.45, retreatAt = 0.15, breakAt = 0.5, breakFlee = true },
		-- real clothing worn over the look (Util/Outfit): what can drop off the body (LootService)
		wear = {
			Head = { chance = 0.45, ids = { "Beanie_Charcoal", "Beanie_Olive", "Beanie_Rust", "Ushanka" } },
			Face = { chance = 0.25, ids = { "Bandana", "Gaiter", "Goggles" } },
			-- scrounged civilian masks: the GM-41, or the side-canister GM-41S
			Mask = { chance = 0.2, ids = { "Gear_Lantern_Mask" }, rarities = { "Worn", "Worn", "Standard" } },
			Top = { chance = 0.3, ids = { "Sweater_Wool" } },
			Outerwear = { chance = 0.35, ids = { "Telogreika", "Raincoat" } },
			Bottom = { chance = 0.4, ids = { "Trousers_Work", "Trousers_Cargo", "Trousers_Padded" } },
		},
		hostileTo = {},
		lootTable = "Scavenger",
	},
	Militia = {
		id = "Militia",
		wardrobe = {
			shirts = { "BDU", "FieldJacket", "Tactical", "Quilted", "Police", "Security", "Thermal" },
			pants = { "BDUPants", "TacticalPants", "Cargo", "PolicePants" },
		},
		displayName = "Militia",
		color = Color3.fromRGB(96, 120, 70),
		health = 120,
		skins = { 1, 2, 3, 4, 5, 6, 7 },
		outfits = {
			{
				jacket = "FieldShirt",
				pants = "Fatigues",
				boots = "Combat",
				gloves = "Tactical",
				headwear = "Helmet",
				chestRig = "PlateCarrier",
				backpack = "AssaultPack",
				faceCover = "None",
			},
			{
				jacket = "FieldShirt",
				pants = "Fatigues",
				boots = "Combat",
				gloves = "Work",
				headwear = "Cap",
				chestRig = "ChestRig",
				backpack = "None",
				holster = "Thigh",
				faceCover = "None",
			},
			{
				jacket = "Parka",
				pants = "Fatigues",
				boots = "Combat",
				gloves = "Tactical",
				chestRig = "PlateCarrier",
				backpack = "Rucksack",
				faceCover = "None",
			},
		},
		layers = {
			coat = { chance = 0.2, ids = { "ParkaOlive", "TrenchKhaki" } },
			neck = { chance = 0.3, ids = { "NeckWrapSand", "ScarfOlive" } },
			headwear = { chance = 1, ids = { "HelmetOlive", "HelmetOlive", "PatrolCapOlive", "BoonieOlive" } },
			faceCover = { chance = 0.3, ids = { "GaiterOlive", "KnitBalaclavaOlive" } },
			eyewear = { chance = 0.4, ids = { "ShootersTan", "GogglesBlack", "AviatorsGold" } },
			armor = { chance = 0.7, ids = { "PadsOlive" } },
			belt = { chance = 0.8, ids = { "BeltOlive", "KitField" } },
			chestRig = { chance = 1, ids = { "CarrierOlive", "RigOlive", "CarrierCoyote" } },
			boots = { chance = 1, ids = { "CombatBootsBlack", "CombatBootsDesert" } },
		},
		emblem = "Chevron",
		accent1 = 4,
		accent2 = 7,
		-- Militia hold their ground and pin targets down; grenades flush them out.
		-- disciplined sentries: sharp eyes, wide watch, harder to sneak by in daylight
		ai = {
			behavior = "Defensive",
			guardRadius = 60,
			sight = 1.3,
			fieldOfView = 150,
			-- they fall back in order when the squad is cut down, still shooting
			breakAt = 0.6,
			reactionTime = 0.5,
			accuracy = 0.6,
			retreatAt = 0.2,
			throwable = "Frag",
			throwCooldown = 24,
		},
		-- real clothing worn over the look (Util/Outfit): what can drop off the body (LootService)
		wear = {
			Head = { chance = 0.6, ids = { "Helmet_Steel", "Boonie" } },
			Face = { chance = 0.2, ids = { "Gaiter" } },
			-- issued military masks: the PV-12's panoramic visor
			Mask = { chance = 0.25, ids = { "Gear_Ridgeback_Mask" }, rarities = { "HighEnd" } },
			Top = { chance = 0.5, ids = { "FieldShirt" } },
			Outerwear = { chance = 0.3, ids = { "Greatcoat", "OZK" } },
			Bottom = { chance = 0.5, ids = { "Trousers_Field" } },
		},
		hostileTo = { "Scavengers", "Raiders", "Cultists" },
		lootTable = "Militia",
	},
	Cultists = {
		id = "Cultists",
		displayName = "Cultist",
		color = Color3.fromRGB(150, 40, 46),
		health = 90,
		skins = { 1, 2, 3, 4, 5 },
		outfits = {
			{ jacket = "Robe", faceCover = "BoneMask", boots = "Work", gloves = "None", backpack = "None" },
			{
				jacket = "Robe",
				faceCover = "BoneMask",
				boots = "Sneakers",
				gloves = "Work",
				backpack = "Satchel",
			},
		},
		layers = {
			coat = { chance = 0.35, ids = { "LongcoatBlack", "LongcoatCharcoal" } },
			neck = { chance = 0.7, ids = { "CapeBlack", "CapeDrab", "FurMantleDark" } },
			headwear = { chance = 0.8, ids = { "HoodUpBlack", "HoodUpBrown", "HoodUpCharcoal" } },
			faceCover = {
				chance = 1,
				ids = { "BoneMaskBone", "BoneMaskCharred", "BoneMaskBone", "ScrapMaskRusted" },
			},
			belt = { chance = 0.6, ids = { "LanternBrass" } },
			boots = { chance = 0.8, ids = { "TallBootsBlack", "WorkBootsBlack" } },
		},
		emblem = "Ember",
		accent1 = 2,
		accent2 = 8,
		-- Cultists wait crouched out of sight, then rush in with blades and fire.
		ai = {
			behavior = "Aggressive",
			sightRange = 60,
			hearingRange = 90,
			fieldOfView = 200,
			-- lurkers in the dark: poor eyes, keen ears (move slowly near them)
			sight = 0.8,
			hearing = 1.7,
			nightEyes = 0.8,
			reactionTime = 0.35,
			accuracy = 0.4,
			retreatAt = 0,
			throwable = "Firebomb",
			throwCooldown = 16,
			commands = { lurk = true },
		},
		-- real clothing worn over the look (Util/Outfit): what can drop off the body (LootService)
		wear = {
			Head = { chance = 0.6, ids = { "Hood_Cult" } },
			-- the IMP Savan's eyeless shroud
			Mask = { chance = 0.3, ids = { "Gear_Lantern_Mask" }, rarities = { "Specialized" } },
			Outerwear = { chance = 0.6, ids = { "Robe_Cult" } },
		},
		hostileTo = { "Scavengers", "Militia", "Raiders" },
		lootTable = "Cultists",
	},
	Raiders = {
		id = "Raiders",
		wardrobe = {
			shirts = { "Leather", "Tank", "Tee", "Hoodie", "Denim", "Flannel", "Track" },
			pants = { "LeatherPants", "Jeans", "Cargo", "Joggers", "TrackPants" },
		},
		displayName = "Raider",
		color = Color3.fromRGB(46, 46, 52),
		health = 130,
		skins = { 1, 2, 3, 4, 5, 6, 7 },
		outfits = {
			{
				jacket = "Tactical",
				pants = "Tactical",
				boots = "Combat",
				gloves = "Tactical",
				faceCover = "Balaclava",
				headwear = "Beanie",
				chestRig = "PlateCarrier",
				backpack = "AssaultPack",
				holster = "Thigh",
			},
			{
				jacket = "Tactical",
				pants = "Tactical",
				boots = "Combat",
				gloves = "Tactical",
				faceCover = "Balaclava",
				chestRig = "ChestRig",
				backpack = "None",
			},
		},
		layers = {
			coat = { chance = 0.4, ids = { "TrenchBlack", "LongcoatBlack", "TrenchSlate" } },
			neck = { chance = 0.3, ids = { "NeckWrapCharcoal", "CapeBlack" } },
			headwear = {
				chance = 0.8,
				ids = { "HelmetBlack", "BeanieCharcoal", "BallCapBlack", "HoodUpBlack" },
			},
			faceCover = {
				chance = 0.9,
				ids = {
					"KnitBalaclavaBlack",
					"HockeyMaskBlack",
					"GaiterBlack",
					"RespiratorBlack",
					"ScrapMaskSteel",
				},
			},
			eyewear = { chance = 0.5, ids = { "ShootersBlack", "GogglesBlack" } },
			armor = { chance = 0.7, ids = { "PadsBlack" } },
			belt = { chance = 0.7, ids = { "BeltBlack" } },
			chestRig = { chance = 0.9, ids = { "CarrierBlack", "RigBlack" } },
			boots = { chance = 1, ids = { "CombatBootsBlack", "TallBootsBlack" } },
		},
		emblem = "Crossbars",
		accent1 = 2,
		accent2 = 8,
		-- Raiders come at night and hit hard: quick, accurate, rarely back off.
		ai = {
			behavior = "Aggressive",
			reactionTime = 0.4,
			aimSpeed = 320,
			-- night hunters: the dark hardly hides you from them
			sight = 1.1,
			nightEyes = 0.9,
			accuracy = 0.65,
			damageScale = 0.42,
			retreatAt = 0.1,
		},
		-- real clothing worn over the look (Util/Outfit): what can drop off the body (LootService)
		wear = {
			Face = { chance = 0.7, ids = { "Balaclava" } },
			-- the IMP Strannik: hood, goggles and canister
			Mask = { chance = 0.3, ids = { "Gear_Kessler_Mask" }, rarities = { "Superior" } },
			Top = { chance = 0.5, ids = { "LeatherJacket" } },
			Bottom = { chance = 0.3, ids = { "Trousers_Cargo" } },
		},
		hostileTo = { "Militia", "Scavengers", "Cultists" },
		lootTable = "Raiders",
	},
	Ferals = {
		id = "Ferals",
		displayName = "Feral",
		color = Color3.fromRGB(150, 158, 136),
		health = 60,
		skins = { 10 },
		outfits = {
			{
				jacket = "Rags",
				pants = "Torn",
				boots = "Sneakers",
				face = "Grin",
				eyeColor = 8,
				backpack = "None",
			},
			{
				jacket = "Rags",
				pants = "Jeans",
				boots = "Work",
				face = "Stern",
				eyeColor = 8,
				backpack = "None",
			},
			{
				jacket = "Undershirt",
				pants = "Torn",
				boots = "Sneakers",
				face = "Grin",
				eyeColor = 8,
				backpack = "None",
			},
		},
		layers = {
			neck = { chance = 0.2, ids = { "NeckWrapRust" } },
			headwear = { chance = 0.15, ids = { "HoodUpBrown" } },
			faceCover = { chance = 0.15, ids = { "ClothWrapRed" } },
		},
		emblem = "Bars",
		accent1 = 8,
		accent2 = 8,
		-- half blind, all ears
		ai = { accuracy = 0, sight = 0.55, hearing = 1.6 },
		hostileTo = { "Scavengers", "Militia", "Cultists", "Raiders" },
		lootTable = "Ferals",
	},
}

local Factions = {}

function Factions.get(id: string): Faction?
	return FACTIONS[id]
end

return table.freeze(Factions)
