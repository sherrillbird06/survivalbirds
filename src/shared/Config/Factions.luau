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
				gasMask = "Respirator",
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
		emblem = "Fang",
		accent1 = 1,
		accent2 = 8,
		-- Scavengers rush and flank in groups: quick to react, loose aim, few hold back.
		ai = { reactionTime = 0.5, accuracy = 0.45, retreatAt = 0.15 },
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
		emblem = "Chevron",
		accent1 = 4,
		accent2 = 7,
		-- Militia hold their ground and pin targets down; grenades flush them out.
		ai = {
			behavior = "Defensive",
			guardRadius = 60,
			reactionTime = 0.5,
			accuracy = 0.6,
			retreatAt = 0.2,
			throwable = "Frag",
			throwCooldown = 24,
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
		emblem = "Ember",
		accent1 = 2,
		accent2 = 8,
		-- Cultists wait crouched out of sight, then rush in with blades and fire.
		ai = {
			behavior = "Aggressive",
			sightRange = 60,
			hearingRange = 90,
			fieldOfView = 200,
			reactionTime = 0.35,
			accuracy = 0.4,
			retreatAt = 0,
			throwable = "Firebomb",
			throwCooldown = 16,
			commands = { lurk = true },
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
				gasMask = "Respirator",
			},
		},
		emblem = "Crossbars",
		accent1 = 2,
		accent2 = 8,
		-- Raiders come at night and hit hard: quick, accurate, rarely back off.
		ai = {
			behavior = "Aggressive",
			reactionTime = 0.4,
			aimSpeed = 320,
			accuracy = 0.65,
			damageScale = 0.42,
			retreatAt = 0.1,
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
		emblem = "Bars",
		accent1 = 8,
		accent2 = 8,
		ai = { accuracy = 0 },
		hostileTo = { "Scavengers", "Militia", "Cultists", "Raiders" },
		lootTable = "Ferals",
	},
}

local Factions = {}

function Factions.get(id: string): Faction?
	return FACTIONS[id]
end

return table.freeze(Factions)
