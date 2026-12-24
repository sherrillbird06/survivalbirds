--!strict
-- The Suburbs zone's layout (docs/superpowers/specs/2026-12-23-suburbs-zone-design.md), in its own
-- coordinates: x east, z south, 0 is the level ground. Traced from the halt "472 km" at Kursk (lanes of
-- private houses, a garage cooperative against the rails, allotments over the line, a level crossing and
-- a siding) with the alley grid of the cooperative at Kaluga-2 (OpenStreetMap contributors, ODbL), then
-- scaled to play. Util/ZoneLayout turns it into ground heights, houses and garages; the rules it must
-- keep are in Tests/ZoneLayout.spec.

export type Path = { name: string, kind: string, width: number, points: { Vector2 } }
export type Poi = {
	name: string,
	title: string,
	size: "Mega" | "Major" | "Minor",
	tier: number,
	at: Vector2,
	radius: number,
	loot: string, -- what its containers hold
	hero: { string }?, -- one of these holds the rare roll, a different one each restock
	stash: string?,
	heard: string?,
	locked: string?,
	scene: string,
	ways: { string }?, -- how you can come at it
}
export type Landmark = { name: string, at: Vector2, height: number, next: string }
export type Camp = { name: string, at: Vector2, count: number, sign: string, doing: string }
export type Row = {
	name: string,
	z: number, -- the row's north edge
	double: boolean, -- two rows back to back
	kind: "Brick" | "Metal" | "Workshop",
	faces: number, -- 1 opens south, -1 opens north (a double row opens both ways)
	from: number,
	to: number,
	gaps: { number }, -- where a cross alley goes through
	burned: boolean?,
}

local function v(x: number, z: number): Vector2
	return Vector2.new(x, z)
end

local SuburbsZone = {}

SuburbsZone.LOW = v(-1200, -1080)
SuburbsZone.HIGH = v(1200, 1000)

-- Heights. The railway stands on a bank; the stream runs in a ravine and under the bank in a culvert.
SuburbsZone.RAIL_Z = 200
SuburbsZone.BANK = {
	height = 10,
	half = 14,
	slope = 1.6,
	-- where its top is wider: `side` 1 is south
	shoulders = {
		{ side = 1, from = -236, to = -44, half = 30 }, -- the platform
		{ side = 1, from = -90, to = -72, half = 40 }, -- the ticket office behind it
		{ side = -1, from = -128, to = -60, half = 28 }, -- the old low platform
	},
}
SuburbsZone.RAVINE = {
	depth = 13,
	floor = 9,
	side = 26,
	points = {
		v(1240, -700),
		v(840, -655),
		v(450, -695),
		v(90, -650),
		v(-250, -590),
		v(-560, -520),
		v(-800, -420),
		v(-880, -250),
		v(-856, 40),
		v(-815, 150),
		v(-815, 340),
		v(-850, 470),
		v(-835, 600),
	},
}
SuburbsZone.CULVERT = { x = -815, half = 6, height = 8 }
SuburbsZone.POND = { at = v(-835, 640), radius = 74, depth = 15, water = -3.5, dam = -1.4 } -- an earth dam holds it back from the ravine
SuburbsZone.HILLS = {
	{ at = v(-640, -780), radius = 170, height = 15 }, -- the chapel's
	{ at = v(420, -540), radius = 170, height = 16 }, -- the water tower's
	{ at = v(-1080, 300), radius = 220, height = 12 },
	{ at = v(1090, 760), radius = 260, height = 9 },
}

-- The commuter platform, south of the track: the doors open on this side, away from the tower and the
-- garage roofs (D20). Its middle, length and the planks at its east end.
SuburbsZone.HALT = { at = v(-140, 211), length = 140, planks = -50, car = v(-85, 264) }
-- The rarely used stop, behind the cooperative: a freight now and then is the quiet way home.
SuburbsZone.SIDING = { at = v(884, -400) }
-- Where each line goes when it leaves: every zone's station is on one railway (Config/Areas has where the
-- neighbours lie). `first` is the path's first point. Past the west end the line bends round to the north.
SuburbsZone.RAIL_EXITS = {
	{ path = "Track", first = false, to = "SouthEast" },
	{ path = "Track", first = true, to = "North" },
	{ path = "Spur", first = false, to = "North" },
}
-- The spur's bridge over the ravine, in studs along the spur.
SuburbsZone.RAIL_BRIDGE = { from = 955, to = 1045 }

SuburbsZone.PATHS = {
	{ name = "Track", kind = "Rail", width = 8, points = { v(-1200, 200), v(1200, 200) } },
	{
		name = "Spur",
		kind = "Rail",
		width = 8,
		points = {
			v(1180, 200),
			v(1070, 158),
			v(972, 76),
			v(908, -40),
			v(888, -170),
			v(884, -430),
			v(880, -640),
			v(880, -1080),
		},
	},
	{
		name = "Garden Lane", -- the test piece: houses down both sides, ending at the garages' gate
		kind = "Lane",
		width = 20,
		points = { v(-712, -92), v(-480, -132), v(-262, -98), v(-60, -124), v(60, -160), v(180, -182) },
	},
	{
		name = "Field Lane",
		kind = "Lane",
		width = 20,
		points = { v(-690, -350), v(-430, -326), v(-190, -372), v(-20, -398), v(112, -430) },
	},
	{
		name = "Halt Lane",
		kind = "Lane",
		width = 16,
		points = { v(-60, -124), v(-96, -20), v(-68, 80), v(-50, 160), v(-50, 236), v(-6, 290), v(30, 340) },
	},
	{
		name = "Well Lane",
		kind = "Lane",
		width = 14,
		points = { v(-262, -98), v(-300, -220), v(-284, -345) },
	},
	{ name = "Far Lane", kind = "Lane", width = 14, points = { v(-712, -92), v(-722, -220), v(-690, -350) } },
	{
		name = "Farm Road", -- the convoy's way in, from the farm edge past the gas point
		kind = "Lane",
		width = 24,
		points = {
			v(1200, -930),
			v(900, -850),
			v(620, -790),
			v(300, -775),
			v(92, -700),
			v(88, -560),
			v(112, -430),
			v(124, -320),
			v(180, -261),
		},
	},
	{
		name = "Crossing Road",
		kind = "Asphalt",
		width = 22,
		points = {
			v(836, -826),
			v(838, -655),
			v(828, -400),
			v(832, -100),
			v(846, 100),
			v(850, 200),
			v(838, 330),
			v(810, 520),
			v(850, 760),
			v(840, 1000),
		},
	},
	{
		name = "Dacha Lane",
		kind = "Lane",
		width = 18,
		points = { v(30, 340), v(26, 470), v(-14, 640), v(6, 900) },
	},
	{ name = "Plum Row", kind = "Lane", width = 14, points = { v(26, 450), v(-300, 462), v(-690, 436) } },
	{ name = "Apple Row", kind = "Lane", width = 14, points = { v(26, 450), v(330, 436), v(822, 450) } },
	{ name = "Berry Row", kind = "Lane", width = 14, points = { v(-14, 680), v(-330, 700), v(-740, 660) } },
	{ name = "Pear Row", kind = "Lane", width = 14, points = { v(-14, 680), v(360, 664), v(826, 690) } },
	{
		name = "Chapel Path",
		kind = "Path",
		width = 8,
		points = { v(-284, -345), v(-330, -500), v(-352, -640), v(-560, -740), v(-620, -770) },
	},
	{
		name = "Ravine Path",
		kind = "Path",
		width = 6,
		points = { v(-722, -220), v(-790, -120), v(-815, 60), v(-815, 340), v(-690, 436) },
	},
	{
		name = "Bank Path",
		kind = "Path",
		width = 6,
		points = { v(-68, 80), v(130, 160), v(480, 158), v(700, 158), v(846, 100) },
	},
	{
		name = "Tower Path",
		kind = "Path",
		width = 8,
		points = { v(560, -316), v(520, -400), v(440, -470), v(424, -522) },
	},
	{
		name = "Old Beds",
		kind = "Path",
		width = 6,
		points = { v(-690, -350), v(-560, -232), v(-420, -226), v(-300, -220) },
	},
	{
		name = "Siding Path",
		kind = "Path",
		width = 8,
		points = { v(800, -141), v(862, -200), v(866, -400), v(828, -400) },
	},
} :: { Path }
SuburbsZone.CONVOY = "Farm Road"
SuburbsZone.CONVOY_AMBUSH = { v(88, -630), v(330, -778), v(118, -370) } -- the ford, the farm bend, the garage wall

SuburbsZone.FOOTBRIDGE = { from = v(-324, -536), to = v(-340, -612) }

-- Each landmark is this far from the next one: 400-900 studs (Tests/ZoneLayout.spec).
SuburbsZone.LANDMARKS = {
	{ name = "WaterTower", at = v(420, -540), height = 84, next = "Garages" }, -- the flag, on its own rise
	{ name = "Garages", at = v(490, -80), height = 14, next = "DachaGate" },
	{ name = "DachaGate", at = v(30, 344), height = 16, next = "GasPoint" },
	{ name = "GasPoint", at = v(60, -520), height = 15, next = "Chapel" },
	{ name = "Chapel", at = v(-640, -790), height = 52, next = "GasPoint" },
} :: { Landmark }

-- The cooperative: rows run east to west, ten of them, brick and metal mixed, one burned. The wide
-- alley in the middle is the boss's.
SuburbsZone.CELL = { wide = 10.7, deep = 21.4, tall = 9.5, workshop = 12 }
SuburbsZone.GARAGES = {
	low = v(172, -308),
	high = v(808, 146),
	rows = {
		{
			name = "Workshops",
			z = -300,
			double = false,
			kind = "Workshop",
			faces = 1,
			from = 200,
			to = 800,
			gaps = { 560 },
		},
		{
			name = "Second",
			z = -243,
			double = true,
			kind = "Brick",
			faces = 1,
			from = 200,
			to = 800,
			gaps = { 330, 640 },
		},
		{
			name = "Third",
			z = -164,
			double = true,
			kind = "Brick",
			faces = 1,
			from = 200,
			to = 800,
			gaps = { 300, 460, 720 },
		},
		{
			name = "WestBoxes",
			z = -92,
			double = false,
			kind = "Metal",
			faces = 1,
			from = 216,
			to = 366,
			gaps = {},
		},
		{
			name = "EastBoxes",
			z = -92,
			double = false,
			kind = "Metal",
			faces = -1,
			from = 634,
			to = 780,
			gaps = {},
		},
		{
			name = "Burned",
			z = -41,
			double = true,
			kind = "Brick",
			faces = 1,
			from = 200,
			to = 800,
			gaps = { 270, 540, 690 },
			burned = true,
		},
		{
			name = "Seventh",
			z = 38,
			double = true,
			kind = "Brick",
			faces = 1,
			from = 200,
			to = 800,
			gaps = { 400, 620 },
		},
		{
			name = "Tin",
			z = 117,
			double = false,
			kind = "Metal",
			faces = -1,
			from = 200,
			to = 800,
			gaps = { 330, 500, 730 },
		},
	} :: { Row },
	-- the wall round it, with six ways in
	gates = {
		v(172, -261),
		v(172, -182),
		v(172, -62),
		v(808, -141),
		v(808, 20),
		v(500, 146),
		v(330, 146),
		v(560, -308),
	},
}
SuburbsZone.ALLEY =
	{ low = v(380, -121), high = v(620, -41), ways = { v(380, -106), v(460, -121), v(540, -41) } }

-- Where the houses stand: both sides of a lane, `pitch` studs a plot, `deep` studs back.
SuburbsZone.PLOTS = {
	{ lane = "Garden Lane", pitch = 72, deep = 108, kind = "Log", empty = 0, seed = 3 },
	{ lane = "Field Lane", pitch = 80, deep = 100, kind = "Log", empty = 0.15, seed = 5 },
	{ lane = "Halt Lane", pitch = 78, deep = 96, kind = "Log", empty = 0, seed = 23 },
	{ lane = "Plum Row", pitch = 78, deep = 92, kind = "Dacha", empty = 0.3, seed = 7 },
	{ lane = "Apple Row", pitch = 84, deep = 92, kind = "Dacha", empty = 0.35, seed = 11 },
	{ lane = "Berry Row", pitch = 82, deep = 92, kind = "Dacha", empty = 0.35, seed = 13 },
	{ lane = "Pear Row", pitch = 86, deep = 92, kind = "Dacha", empty = 0.4, seed = 17 },
} -- `empty` is the share of plots that are only old beds and fruit trees

-- Belts of full-grown trees: they shut the long views and give the quiet ways their cover.
SuburbsZone.BELTS = {
	{ from = v(-780, 142), to = v(-330, 142), wide = 26 }, -- the railway's snow belt
	{ from = v(-1180, 268), to = v(-330, 268), wide = 30 },
	{ from = v(170, 270), to = v(780, 270), wide = 30 },
	{ from = v(-820, -330), to = v(-420, -470), wide = 34 }, -- along the ravine
	{ from = v(-190, -520), to = v(20, -560), wide = 26 },
	{ from = v(170, -600), to = v(320, -620), wide = 34 },
	{ from = v(560, -610), to = v(790, -590), wide = 44 },
	{ from = v(180, -400), to = v(380, -372), wide = 40 }, -- behind the workshops
	{ from = v(600, -372), to = v(780, -380), wide = 40 },
	{ from = v(150, -860), to = v(520, -840), wide = 24 }, -- the farm road's poplars
	{ from = v(1010, -560), to = v(1040, 90), wide = 60 }, -- past the siding
	{ from = v(960, 300), to = v(1010, 960), wide = 90 },
	{ from = v(-1100, -1000), to = v(-1000, -420), wide = 130 },
	{ from = v(-1090, -200), to = v(-960, 120), wide = 90 },
	{ from = v(-500, -1010), to = v(180, -960), wide = 90 },
	{ from = v(-1000, 860), to = v(780, 950), wide = 50 },
	{ from = v(-640, 560), to = v(-80, 580), wide = 22 }, -- between the dacha rows
	{ from = v(90, 556), to = v(760, 566), wide = 22 },
	{ from = v(-560, -226), to = v(-330, -240), wide = 40 }, -- the old orchard
	{ from = v(-180, -236), to = v(30, -286), wide = 34 },
}

SuburbsZone.POIS = {
	{
		name = "Garages",
		title = "Garage cooperative",
		size = "Mega",
		tier = 3,
		at = v(490, -80),
		radius = 330,
		loot = "car parts, fuel, weapon parts, hoards",
		hero = { "workshop safe", "toolbox in a pit", "car boot" },
		stash = "a tin box under the floor boards of a pit in the Tin row",
		heard = "a radio hissing in a sealed garage, Second row",
		locked = "the chop shop's store, Workshops row",
		scene = "a garage turned into a last stand: a mattress, tins, the door wedged from inside",
		ways = {
			"Garden Lane gate",
			"Farm Road gate",
			"gap by the rails (covered by scrub)",
			"Crossing Road gate",
		},
	},
	{
		name = "GasPoint",
		title = "Gas point crossing",
		size = "Major",
		tier = 3,
		at = v(75, -520),
		radius = 110,
		loot = "filters, gauges, tools",
		hero = { "fitter's locker", "van's tool drawer", "valve cabinet" },
		stash = "a bag wired inside the box's legs",
		heard = "gas hissing, and a phone receiver swinging in the hut",
		locked = "the regulator hut",
		scene = "the fitters' van with its doors open; they were shutting the valve when they left",
		ways = { "Farm Road over the ford", "Field Lane", "the ravine floor (covered)" },
	},
	{
		name = "Farm",
		title = "Collective farm",
		size = "Major",
		tier = 2,
		at = v(740, -880),
		radius = 230,
		loot = "tools, fuel, feed, medicine for animals",
		hero = { "vet's cabinet", "tractor's box", "office safe" },
		stash = "behind the milk tank",
		heard = "a loose sheet banging on the cowshed roof",
		locked = "the farm office",
		scene = "milk churns still lined up for the lorry",
		ways = { "Farm Road", "Crossing Road", "the ravine floor (covered)" },
	},
	{
		name = "Lanes",
		title = "Log-house lanes",
		size = "Major",
		tier = 2,
		at = v(-300, -230),
		radius = 330,
		loot = "clothes, food, tools",
		hero = { "cellar trunk", "wardrobe", "stove bench" },
		stash = "a jar in the well's roof",
		heard = "a clock ticking in a shut house",
		locked = "the village shop's back room",
		scene = "a family's car, packed to the roof, never driven off",
		ways = { "Halt Lane", "Field Lane", "the old beds (covered)", "the garages' gate" },
	},
	{
		name = "Dachas",
		title = "Dacha plots",
		size = "Major",
		tier = 1,
		at = v(20, 560),
		radius = 330,
		loot = "food, seeds, tools, clothes, junk for the wanderers",
		hero = { "seed cupboard", "veranda chest", "shed workbench" },
		stash = "under a rain barrel on Plum Row",
		heard = "a wind-up toy turning over in a greenhouse",
		locked = "the caretaker's hut",
		scene = "a table still laid on a veranda, chairs pushed back",
		ways = { "Dacha gate", "Crossing Road", "the culvert (covered)" },
	},
	{
		name = "Tower",
		title = "Water tower",
		size = "Minor",
		tier = 2,
		at = v(420, -540),
		radius = 60,
		loot = "a lookout's kit on the top floor",
		scene = "one chair by the gap in the boards, and a tally of trains",
	},
	{
		name = "Halt",
		title = "The dacha platform",
		size = "Minor",
		tier = 1,
		at = v(-140, 215),
		radius = 80,
		loot = "a half-looted car",
		scene = "bags left in a row where people queued",
	},
	{
		name = "Chapel",
		title = "Wooden chapel",
		size = "Minor",
		tier = 2,
		at = v(-640, -790),
		radius = 80,
		loot = "candles, icons, collectibles",
		scene = "a fresh grave among the old ones, still tended",
	},
	{
		name = "Shop",
		title = "Village shop",
		size = "Minor",
		tier = 2,
		at = v(-404, -296),
		radius = 40,
		loot = "food, bottles",
		scene = "a price list crossed out and rewritten higher each week",
	},
	{
		name = "Squat",
		title = "Squatters' house",
		size = "Minor",
		tier = 2,
		at = v(-610, -170),
		radius = 50,
		loot = "food, clothes, ammunition",
		scene = "a line of washing and a warm stove",
	},
	{
		name = "BurnedHouse",
		title = "Burned house",
		size = "Minor",
		tier = 1,
		at = v(-393, -370), -- Field Lane 7
		radius = 40,
		loot = "a trunk in the cellar",
		scene = "only the stove still stands; the bucket chain lies where it was dropped",
	},
	{
		name = "Siding",
		title = "Freight siding",
		size = "Minor",
		tier = 2,
		at = v(884, -400),
		radius = 60,
		loot = "crates in a goods wagon",
		scene = "a wagon chalked for a town that never answered",
	},
	{
		name = "Pond",
		title = "Pond and culvert",
		size = "Minor",
		tier = 1,
		at = v(-815, 560),
		radius = 90,
		loot = "a fisherman's box",
		scene = "a rod still propped on its fork",
	},
	{
		name = "CrossingHut",
		title = "Crossing keeper's hut",
		size = "Minor",
		tier = 2,
		at = v(880, 222),
		radius = 40,
		loot = "tools, a map",
		scene = "the last train is written in the log, then only dates",
	},
	{
		name = "BathHouse",
		title = "Bath house on Berry Row",
		size = "Minor",
		tier = 1,
		at = v(-520, 760),
		radius = 40,
		loot = "clothes, soap, vodka",
		scene = "a barricade of birch logs, broken in",
	},
	{
		name = "Greenhouses",
		title = "Greenhouses",
		size = "Minor",
		tier = 1,
		at = v(470, 800),
		radius = 60,
		loot = "seeds, glass, tools",
		scene = "one pane mended every way there is",
	},
	{
		name = "Bus",
		title = "Bus at the turning loop",
		size = "Minor",
		tier = 1,
		at = v(900, 900),
		radius = 50,
		loot = "luggage",
		scene = "the bus that came back empty",
	},
	{
		name = "Dump",
		title = "Village dump",
		size = "Minor",
		tier = 1,
		at = v(-1010, -330),
		radius = 60,
		loot = "scrap, junk",
		scene = "a piano, face up in the rain",
	},
	{
		name = "Hunters",
		title = "Hunters' hide",
		size = "Minor",
		tier = 1,
		at = v(-1060, 330),
		radius = 50,
		loot = "ammunition, traps",
		scene = "a tally of dogs, then of something else",
	},
	{
		name = "Barrier",
		title = "Road block on the highway bend",
		size = "Minor",
		tier = 2,
		at = v(1080, -905),
		radius = 50,
		loot = "army crates",
		scene = "shell cases facing the village, not the road",
	},
} :: { Poi }

SuburbsZone.CAMPS = {
	{
		name = "Chop shop",
		at = v(700, 100),
		count = 5,
		sign = "a hub cap wired to the wall",
		doing = "stripping a car, a fire in a drum, a lookout on the roof",
	},
	{
		name = "Cowshed",
		at = v(800, -930),
		count = 4,
		sign = "a hub cap wired to the wall",
		doing = "cooking, one asleep on a cot, a lookout in the loft",
	},
	{
		name = "Squatters",
		at = v(-610, -170),
		count = 3,
		sign = "white rag on the gate",
		doing = "splitting wood, smoke from the chimney",
	},
} :: { Camp }
SuburbsZone.PATROLS = {
	{ name = "Garages to farm", points = { v(808, -141), v(828, -400), v(838, -655), v(800, -870) } },
	{ name = "Garages to gas", points = { v(180, -261), v(124, -320), v(75, -480) } },
}

-- Wrecks: name, where, turn in degrees. A third can be searched.
type Wreck = { kind: string, at: Vector2, turn: number, search: boolean, jack: boolean? }
SuburbsZone.WRECKS = {
	{ kind = "Lada", at = v(-85, 264), turn = 70, search = true }, -- the hook: boot open, 60 studs from the doors
	{ kind = "Lada", at = v(-196, -108), turn = 14, search = true },
	{ kind = "Uaz", at = v(-14, -146), turn = -22, search = false },
	{ kind = "Moskvich", at = v(104, -164), turn = 100, search = true },
	{ kind = "Truck", at = v(500, -82), turn = 86, search = false }, -- splits the boss's alley in two
	{ kind = "Lada", at = v(420, -104), turn = 5, search = false, jack = true },
	{ kind = "Truck", at = v(-452, -128), turn = 8, search = true },
	{ kind = "Lada", at = v(-640, -106), turn = -170, search = true }, -- the family's
	{ kind = "Uaz", at = v(96, -478), turn = 64, search = true }, -- the fitters'
	{ kind = "Tractor", at = v(690, -800), turn = 30, search = true },
	{ kind = "Truck", at = v(330, -782), turn = 4, search = false },
	{ kind = "Lada", at = v(832, -300), turn = 92, search = false },
	{ kind = "Moskvich", at = v(840, 60), turn = 80, search = true },
	{ kind = "Lada", at = v(842, 300), turn = 110, search = false },
	{ kind = "Lada", at = v(30, 400), turn = 85, search = true },
	{ kind = "Moskvich", at = v(-220, 462), turn = 2, search = false },
	{ kind = "Lada", at = v(420, 440), turn = 175, search = true },
	{ kind = "Uaz", at = v(816, 560), turn = 78, search = false },
	{ kind = "Lada", at = v(-10, 780), turn = 95, search = true },
	{ kind = "Lada", at = v(-240, -365), turn = 170, search = false },
	{ kind = "Moskvich", at = v(-560, -338), turn = 6, search = true },
	{ kind = "Truck", at = v(1000, -880), turn = 20, search = true },
} :: { Wreck }

-- Lanes over 400 studs that are open on purpose; the check fails on any other.
SuburbsZone.LONG_VIEWS = {
	{
		name = "Along the rails",
		why = "the bank is the rifle ridge: whoever stands on it is seen from both sides",
	},
	{
		name = "Farm fields",
		why = "open ground round the tower is the price of its view; the ravine is the hidden way",
	},
}

return table.freeze(SuburbsZone)
