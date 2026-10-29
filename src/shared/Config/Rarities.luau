--!strict
-- Item rarities (brief §4.3), worst to best. `weight` is the base drop weight,
-- `statScale` multiplies rolled stats, `minors` is how many minor attributes
-- gear and weapons roll, `talentChance` the odds of a talent.

export type Rarity = {
	id: string,
	displayName: string,
	color: Color3,
	weight: number,
	statScale: number,
	minors: number,
	talentChance: number,
	levelBonus: number, -- added to gear score
}

local LIST: { Rarity } = {
	{
		id = "Worn",
		displayName = "Worn",
		color = Color3.fromRGB(150, 152, 154),
		weight = 40,
		statScale = 0.6,
		minors = 0,
		talentChance = 0,
		levelBonus = 0,
	},
	{
		id = "Standard",
		displayName = "Standard",
		color = Color3.fromRGB(92, 186, 92),
		weight = 30,
		statScale = 0.75,
		minors = 1,
		talentChance = 0,
		levelBonus = 5,
	},
	{
		id = "Specialized",
		displayName = "Specialized",
		color = Color3.fromRGB(70, 140, 235),
		weight = 18,
		statScale = 0.85,
		minors = 1,
		talentChance = 0.2,
		levelBonus = 10,
	},
	{
		id = "Superior",
		displayName = "Superior",
		color = Color3.fromRGB(170, 96, 232),
		weight = 8,
		statScale = 0.93,
		minors = 2,
		talentChance = 0.6,
		levelBonus = 15,
	},
	{
		id = "HighEnd",
		displayName = "High-End",
		color = Color3.fromRGB(232, 184, 48),
		weight = 3.5,
		statScale = 1,
		minors = 2,
		talentChance = 1,
		levelBonus = 20,
	},
	{
		id = "Exotic",
		displayName = "Exotic",
		color = Color3.fromRGB(240, 92, 40),
		weight = 0.5,
		statScale = 1.1,
		minors = 2,
		talentChance = 1,
		levelBonus = 25,
	},
}

local BY_ID: { [string]: Rarity } = {}
local RANK: { [string]: number } = {}
for index, rarity in LIST do
	BY_ID[rarity.id] = rarity
	RANK[rarity.id] = index
end

local Rarities = {}

Rarities.LIST = LIST

function Rarities.get(id: string): Rarity
	return BY_ID[id] or LIST[1]
end

-- 1 (Worn) .. 6 (Exotic); higher is rarer.
function Rarities.rank(id: string): number
	return RANK[id] or 1
end

return table.freeze(Rarities)
