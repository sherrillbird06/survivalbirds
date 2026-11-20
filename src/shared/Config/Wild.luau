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

-- Firebreaks and rides cut straight through the stands: long sightlines for the forest's
-- snipers (the owner's forest-sniping footage), clear of trees but grown over with low stuff.
-- { from, to, half-width } on the ground plane (x, z).
Wild.RIDES = table.freeze({
	{ a = Vector2.new(-5800, -7000), b = Vector2.new(-5800, -3100), half = 24 },
	{ a = Vector2.new(-4100, -6900), b = Vector2.new(-4100, -3100), half = 20 },
	{ a = Vector2.new(-6900, -4700), b = Vector2.new(-3300, -4700), half = 22 },
} :: { { a: Vector2, b: Vector2, half: number } })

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
	{ model = "OakC", count = 600, gap = 40, scale = { 0.85, 1.2 }, trunk = 8.4 },
	{ model = "OakA", count = 1000, gap = 34, scale = { 0.8, 1.2 }, trunk = 7 },
	{ model = "OakB", count = 950, gap = 30, scale = { 0.8, 1.2 }, trunk = 6 },
	{ model = "SpruceC", count = 760, gap = 26, scale = { 0.85, 1.15 }, trunk = 4.4 },
	{ model = "SpruceA", count = 1600, gap = 22, scale = { 0.8, 1.2 }, trunk = 3.8 },
	{ model = "SpruceB", count = 1800, gap = 18, scale = { 0.75, 1.2 }, trunk = 3 },
	{ model = "BirchA", count = 1200, gap = 12, scale = { 0.8, 1.15 }, trunk = 1.9, grove = true },
	{ model = "BirchB", count = 1400, gap = 10, scale = { 0.8, 1.2 }, trunk = 1.6, grove = true },
	{ model = "SnagA", count = 420, gap = 18, scale = { 0.8, 1.3 }, trunk = 3.4 },
	{ model = "SnagB", count = 360, gap = 20, scale = { 0.8, 1.2 }, trunk = 4 },
	{ model = "RockB", count = 380, gap = 22, scale = { 0.7, 1.3 } },
	{ model = "RockA", count = 1100, gap = 12, scale = { 0.6, 1.3 } },
	{ model = "StumpA", count = 600, gap = 8, scale = { 0.8, 1.3 } },
	{ model = "BushA", count = 2400, gap = 7, scale = { 0.75, 1.25 }, grove = true, kit = "Flora" },
	{ model = "BushLow", count = 3600, gap = 6, scale = { 0.75, 1.3 }, grove = true, kit = "Flora" },
	{ model = "Sapling", count = 1600, gap = 8, scale = { 0.8, 1.4 }, kit = "Flora" },
	{ model = "BrambleA", count = 2600, gap = 5, scale = { 0.7, 1.3 }, grove = true },
	{ model = "FernB", count = 4500, gap = 3, scale = { 0.7, 1.3 }, grove = true },
	{ model = "FernA", count = 7500, gap = 2, scale = { 0.7, 1.3 }, grove = true },
	{ model = "Nettle", count = 1500, gap = 4, scale = { 0.8, 1.2 }, grove = true, kit = "Flora" },
	{ model = "Dock", count = 1500, gap = 4, scale = { 0.8, 1.3 }, kit = "Flora" },
	{ model = "Foxtail", count = 2000, gap = 3, scale = { 0.8, 1.3 }, kit = "Flora" },
	{ model = "Thistle", count = 300, gap = 5, scale = { 0.8, 1.2 }, kit = "Flora" },
	{ model = "Parsley", count = 500, gap = 4, scale = { 0.8, 1.2 }, kit = "Flora" },
	{ model = "TussockDry", count = 3000, gap = 3, scale = { 0.8, 1.4 }, kit = "Flora" },
	{ model = "Tussock", count = 6000, gap = 2.5, scale = { 0.8, 1.4 }, kit = "Flora" },
} :: {
	{
		model: string,
		count: number,
		gap: number,
		scale: { number },
		trunk: number?,
		grove: boolean?,
		kit: string?, -- "Flora" for the flora kit; the forest kit otherwise
	}
})
Wild.GROVES = 700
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
-- (No brick on houses: the forest houses come from the house kit (TownSection), and the cabins'
-- walls are stained timber, WildSection.dressWalls. These sets stay for the city's use.)
local function brick(color: string, normal: string, rough: string, tint: Color3)
	return table.freeze({
		color = "rbxassetid://" .. color,
		normal = "rbxassetid://" .. normal,
		rough = "rbxassetid://" .. rough,
		tint = tint,
	})
end
local RED = { "135160936340803", "92400290323630", "77501743554354" }
local BROWN = { "136624948095390", "115492242129887", "85578680997916" }
Wild.HOUSE_WALLS = table.freeze({
	brick(RED[1], RED[2], RED[3], Color3.new(1, 1, 1)),
	brick(BROWN[1], BROWN[2], BROWN[3], Color3.new(1, 1, 1)),
	brick(RED[1], RED[2], RED[3], Color3.fromRGB(214, 200, 188)), -- weathered pale
	brick(BROWN[1], BROWN[2], BROWN[3], Color3.fromRGB(178, 166, 152)), -- sooted
})
-- Flat cards on the ground (moss patches, leaf litter) went too: the forest floor's texture
-- carries both. Flat plant cards the kit's buildings carry read as stickers, so they come off, and the
-- flora kit's real plants go round the walls instead (MapService/Fill).
Wild.STRIP = table.freeze({ Grass = true } :: { [string]: boolean })

-- Terrain grass patches in the forest floor (WildSection.clearings): cells of GRASS_CELL studs
-- whose noise is over the threshold, and more of them along the valley.
Wild.GRASS_CELL = 16
Wild.GRASS_THRESHOLD = 0.22

Wild.HUMMOCKS = 1800
Wild.HUMMOCK_RADIUS = table.freeze({ 10, 34 })
Wild.HUMMOCK_RISE = table.freeze({ 0.6, 3.4 })
Wild.OUTCROPS = 110
Wild.OUTCROP_RADIUS = table.freeze({ 7, 19 })
Wild.MAX_LOCATION_HEIGHT = 34 -- none on the high ridge line
Wild.MAX_LOCATION_SLOPE = 4 -- studs of rise across a footprint

return table.freeze(Wild)
