--!strict
-- The forest: the Ridge district composed from assets/blender/scripts/build_wild.py instead of
-- the old stamped trees and cabins. Only what's listed in DROP goes; the stands, the valley
-- road, the crates and every site stay. Set ENABLED false to get the old forest back.

local Wild = {}

Wild.ENABLED = true
Wild.SEED = 1919
Wild.DISTRICT = "Ridge"
Wild.VALLEY_Z = -2600 -- the sniping lane along the valley road
Wild.VALLEY_HALF = 180
Wild.VALLEY_TREES = 0.2 -- share of trees that still grow in it
Wild.ROAD_HALF = 26

-- Pieces of the generated forest this replaces.
Wild.DROP = table.freeze({
	Trunk = true,
	TreePine = true,
	TreeBroad = true,
	TreeSlim = true,
	TreeDead = true,
	Bush = true,
	Fern = true,
	House = true,
	HouseFront = true,
	HouseBack = true,
	Shell = true,
	Roof = true,
})

-- How many of each across the district. `gap` keeps them apart, so a giant has room and ferns
-- can crowd; `grove` pulls them into patches rather than an even sprinkle.
Wild.SCATTER = table.freeze({
	{ model = "OakC", count = 340, gap = 40, scale = { 0.85, 1.2 }, trunk = 8.4 },
	{ model = "OakA", count = 560, gap = 34, scale = { 0.8, 1.2 }, trunk = 7 },
	{ model = "OakB", count = 520, gap = 30, scale = { 0.8, 1.2 }, trunk = 6 },
	{ model = "SpruceC", count = 420, gap = 26, scale = { 0.85, 1.15 }, trunk = 4.4 },
	{ model = "SpruceA", count = 880, gap = 22, scale = { 0.8, 1.2 }, trunk = 3.8 },
	{ model = "SpruceB", count = 980, gap = 18, scale = { 0.75, 1.2 }, trunk = 3 },
	{ model = "BirchA", count = 700, gap = 12, scale = { 0.8, 1.15 }, trunk = 1.9, grove = true },
	{ model = "BirchB", count = 800, gap = 10, scale = { 0.8, 1.2 }, trunk = 1.6, grove = true },
	{ model = "SnagA", count = 320, gap = 18, scale = { 0.8, 1.3 }, trunk = 3.4 },
	{ model = "SnagB", count = 280, gap = 20, scale = { 0.8, 1.2 }, trunk = 4 },
	{ model = "RockB", count = 380, gap = 22, scale = { 0.7, 1.3 } },
	{ model = "RockA", count = 1100, gap = 12, scale = { 0.6, 1.3 } },
	{ model = "LogA", count = 480, gap = 24, scale = { 0.8, 1.15 } },
	{ model = "LogB", count = 620, gap = 16, scale = { 0.8, 1.2 } },
	{ model = "StumpA", count = 600, gap = 8, scale = { 0.8, 1.3 } },
	{ model = "ShrubA", count = 1500, gap = 6, scale = { 0.7, 1.25 }, grove = true },
	{ model = "ShrubB", count = 2000, gap = 5, scale = { 0.7, 1.25 }, grove = true },
	{ model = "BrambleA", count = 1800, gap = 5, scale = { 0.7, 1.3 }, grove = true },
	{ model = "FernB", count = 5000, gap = 3, scale = { 0.7, 1.3 }, grove = true },
	{ model = "FernA", count = 7500, gap = 2, scale = { 0.7, 1.3 }, grove = true },
	{ model = "GrassB", count = 4000, gap = 2, scale = { 0.7, 1.3 }, grove = true },
	{ model = "GrassA", count = 6000, gap = 2, scale = { 0.7, 1.3 } },
	{ model = "MossPatch", count = 3000, gap = 4, scale = { 0.7, 1.4 }, grove = true },
	{ model = "Litter", count = 9000, gap = 4, scale = { 0.8, 1.5 } },
} :: {
	{
		model: string,
		count: number,
		gap: number,
		scale: { number },
		trunk: number?,
		grove: boolean?,
	}
})
Wild.GROVES = 520
Wild.GROVE_RADIUS = table.freeze({ 36, 80 })

-- Half-size each location keeps clear and levels, in studs.
Wild.FOOTPRINT = table.freeze({
	Cabin = Vector2.new(30, 30),
	Camp = Vector2.new(20, 20),
	RoadStop = Vector2.new(46, 32),
	House = Vector2.new(32, 30),
} :: { [string]: Vector2 })

-- Set by hand: `near` is where to start looking for level ground. A filling station stays on the
-- road's south shoulder, pumps towards the road.
Wild.PLACES = table.freeze({
	{ model = "Cabin", near = Vector3.new(-4490, 0, -2260), yaw = 0 },
	{ model = "Camp", near = Vector3.new(-4270, 0, -2150), yaw = 200 },
	{ model = "House", near = Vector3.new(-4610, 0, -2360), yaw = 0 },
	{ model = "RoadStop", near = Vector3.new(-4340, 0, -2557), yaw = 0, shoulder = true },
	{ model = "RoadStop", near = Vector3.new(-6100, 0, -2557), yaw = 0, shoulder = true },
} :: { { model: string, near: Vector3, yaw: number, shoulder: boolean? } })

-- More, rolled across the district.
Wild.ROLLED = table.freeze({ Cabin = 8, Camp = 8, House = 3 } :: { [string]: number })

-- The ground itself: low swells and hollows, and bedrock breaking through.
-- The frame houses' walls: weathered clapboard (assets/textures/build_town_tex.py), each house
-- a different faded paint. Applied to the kit's Siding meshes at build time.
Wild.CLAPBOARD = table.freeze({
	color = "rbxassetid://133194699822979",
	normal = "rbxassetid://77841090355986",
	rough = "rbxassetid://104092551075620",
})
Wild.HOUSE_PAINT = table.freeze({
	Color3.fromRGB(214, 208, 194),
	Color3.fromRGB(176, 188, 196),
	Color3.fromRGB(200, 188, 150),
	Color3.fromRGB(172, 182, 160),
	Color3.fromRGB(196, 170, 160),
})

Wild.HUMMOCKS = 1800
Wild.HUMMOCK_RADIUS = table.freeze({ 10, 34 })
Wild.HUMMOCK_RISE = table.freeze({ 0.6, 3.4 })
Wild.OUTCROPS = 110
Wild.OUTCROP_RADIUS = table.freeze({ 7, 19 })
Wild.MAX_LOCATION_HEIGHT = 34 -- none on the high ridge line
Wild.MAX_LOCATION_SLOPE = 4 -- studs of rise across a footprint

return table.freeze(Wild)
