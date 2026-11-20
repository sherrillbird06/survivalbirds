--!strict
-- How overgrown the town houses and their yards are (MapService/TownYard): the reference is a
-- white house going under ivy at dusk, with bushes against it, a dead tree, rocks and a fire.

local TownYard = {}

-- ivy on the walls (CityDressing's pieces, scaled to the wall)
-- (the second-pass houses carry their own modelled ivy: these alpha patches stay off)
TownYard.IVY = table.freeze({
	chance = 0, -- of a house having any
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

-- the lot round a house (Assets.Yard): what somebody's home had and left. Positions are studs in
-- the house's frame (front toward -Z): the front fence runs at z = -FRONT, the back at z = BACK,
-- the sides at x = +-SIDE.
TownYard.LOT = table.freeze({ front = 20, back = 43, side = 29 })
TownYard.YARD = table.freeze({
	drive = 0.7, -- a driveway down the wider side, when the side yard is wide enough
	car = 0.55, -- a car left on it (StreetKit)
	cars = { "Sedan", "Sedan", "SedanFlat", "SedanBurnt" },
	path = 0.85, -- slabs from the gate to the door
	mailbox = 0.7,
	bins = { 0, 2 },
	bike = 0.25,
	hedge = 0.35, -- grown out along the front fence
	-- the back garden: up to this many of these, each at most once
	back = { 2, 4 },
	backyard = {
		{ name = "YardShed", weight = 5, corner = true },
		{ name = "YardLine", weight = 5 },
		{ name = "YardSwing", weight = 3 },
		{ name = "YardSlide", weight = 2 },
		{ name = "YardTramp", weight = 2 },
		{ name = "YardPatio", weight = 4, near = true },
		{ name = "YardBBQ", weight = 3, near = true },
		{ name = "YardKennel", weight = 2 },
		{ name = "YardPool", weight = 1 },
	} :: { { name: string, weight: number, corner: boolean?, near: boolean? } },
})

return table.freeze(TownYard)
