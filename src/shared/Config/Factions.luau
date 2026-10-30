--!strict
-- Human factions (brief §5.1). Each faction has its own look, health, AI
-- tendencies and territory. Scavengers ship in M3; the others follow in M9.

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
		displayName = "Scavenger",
		color = Color3.fromRGB(176, 92, 40),
		health = 100,
		skins = { 1, 2, 3, 4, 5, 6, 7 },
		-- patched-together survivors: coats, scarves, scavenged armor
		outfits = {
			{
				jacket = "SurvivorCoat",
				pants = "Cargo",
				boots = "Work",
				gloves = "Fingerless",
				headwear = "Beanie",
				faceCover = "Bandana",
				chestRig = "Bandolier",
				backpack = "Satchel",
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
}

local Factions = {}

function Factions.get(id: string): Faction?
	return FACTIONS[id]
end

return table.freeze(Factions)
