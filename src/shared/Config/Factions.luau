--!strict
-- Human factions (brief §5.1). Each faction has its own look, health, AI
-- tendencies and territory. Scavengers ship in M3; the others follow in M9.

export type Faction = {
	id: string,
	displayName: string,
	color: Color3, -- armband / map marker accent
	health: number,
	skinTones: { Color3 },
	clothing: { torso: { Color3 }, legs: { Color3 } }, -- body-color stand-ins until outfits are modeled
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
		skinTones = {
			Color3.fromRGB(234, 192, 160),
			Color3.fromRGB(198, 146, 108),
			Color3.fromRGB(141, 98, 70),
			Color3.fromRGB(96, 66, 50),
		},
		clothing = {
			torso = { Color3.fromRGB(92, 74, 56), Color3.fromRGB(70, 76, 58), Color3.fromRGB(88, 60, 46) },
			legs = { Color3.fromRGB(52, 54, 48), Color3.fromRGB(66, 58, 48), Color3.fromRGB(44, 46, 52) },
		},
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
