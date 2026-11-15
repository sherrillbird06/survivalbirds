--!strict
-- How overgrown the town houses and their yards are (MapService/TownYard): the reference is a
-- white house going under ivy at dusk, with bushes against it, a dead tree, rocks and a fire.

local TownYard = {}

-- ivy on the walls (CityDressing's pieces, scaled to the wall)
TownYard.IVY = table.freeze({
	chance = 0.92, -- of a house having any
	front = 0.85, -- of a patch each side of the front door, on top of the rest
	count = { 3, 6 }, -- climbing patches, on any wall
	hanging = 2, -- at most, off the eaves
	rise = { "IvyRiseA", "IvyRiseB", "IvyRiseB", "IvyRiseC" },
	hang = { "IvyHangA", "IvyHangB" },
})

-- bushes against the walls (Flora)
TownYard.BUSHES = table.freeze({
	count = { 2, 5 },
	names = { "BushA", "BushB", "BushLow", "BushLow" },
	scale = { 0.8, 1.4 },
})

-- a dead tree in the yard (Wild's snags), this tall in studs
TownYard.DEAD_TREE = table.freeze({
	chance = 0.4,
	names = { "SnagA", "SnagB" },
	height = { 22, 34 },
})

-- a few rocks and broken stone in the grass (Wild's rocks), each this tall
TownYard.ROCKS = table.freeze({
	chance = 0.45,
	count = { 2, 5 },
	names = { "RockA", "RockB" },
	size = { 1.0, 2.6 },
})

-- somebody's fire still burning out front
TownYard.FIRE = table.freeze({
	chance = 0.06,
	color = Color3.fromRGB(255, 150, 70),
	brightness = 1.3,
	range = 22,
})

return table.freeze(TownYard)
