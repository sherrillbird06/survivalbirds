--!strict
-- What grows where, five years after people left (Util/ZonePlants places it; the pieces themselves are in
-- Config/ZonePlantPieces). Growth needs soil and water, starts at the edges people stopped tending, and
-- stays off ground that is walked. Ground names are Config/TerrainPalette's.

export type Kind = {
	pieces: { [string]: number }, -- how often each piece is picked
	scale: { number }, -- least and most
}
export type LineKind = {
	boost: number, -- growth added right beside it, gone by EDGE studs
	strips: number, -- share of its length with weeds in the joint
	leaves: number, -- share with dead leaves blown against it
	moss: number, -- share with moss along its foot
	water: boolean?, -- keeps the ground beside it damp
}

local ZonePlants = {}

-- How much grows on each ground away from any edge, 0 to 1. At 0 nothing roots at all: open ballast
-- drains dry, and sound paving only grows weeds in its joints (LINES).
ZonePlants.SOIL = table.freeze({
	RuderalMeadow = 1,
	DryMeadow = 0.75,
	ForestLitter = 0.55,
	SiltBank = 0.8,
	WetMud = 0.4,
	CrushedBrick = 0.28,
	DirtySand = 0.2,
	Trampled = 0.12,
	Cinder = 0.08,
	Ballast = 0,
	OldAsphalt = 0,
	ConcreteSlab = 0,
} :: { [string]: number })

ZonePlants.MARGIN = 1.5 -- studs a plant keeps from ground where nothing grows
ZonePlants.EDGE = 5 -- studs a kerb, fence, drain or wall helps growth
ZonePlants.WET = 0.25 -- growth added on wet ground
ZonePlants.TREAD = 9 -- studs from a path's edge until growth is full again
ZonePlants.PATCH = 16 -- studs across a patch of growth or of bare ground
ZonePlants.DRIFT = 22 -- studs across a drift of one kind of weed

ZonePlants.CELL = 3.3 -- studs between places tried for a weed
ZonePlants.GAP = 0.9 -- least studs between any two standing plants
ZonePlants.MOST_WEEDS = 2400 -- on 100 x 100 studs of the richest ground, low grass and all
-- Low grass between the weeds: the share of places, SWARD_CELL studs apart, where it comes up on ground that
-- is growing at its best. Bare patches keep some of it, and walked ground none.
ZonePlants.SWARD = table.freeze({ RuderalMeadow = 0.9, DryMeadow = 1 } :: { [string]: number })
ZonePlants.SWARD_CELL = 1.9
ZonePlants.SAPLING_CELL = 9
ZonePlants.SAPLINGS = 0.42 -- chance of one in a cell at full growth
ZonePlants.THICKET_CELL = 15
ZonePlants.THICKETS = 0.6
ZonePlants.TREE_GAP = 24
ZonePlants.TREE_CLEAR = 12 -- studs a full-grown tree keeps from lines and paths
ZonePlants.TREES = 0.45
ZonePlants.LITTER_CELL = 13 -- dead leaves lying in the open, under trees

ZonePlants.KINDS = table.freeze({
	Nettle = {
		pieces = { Weed_Nettle_01 = 3, Weed_Nettle_02 = 2, Weed_Nettle_03 = 3, Weed_Nettle_04 = 2 },
		scale = { 0.7, 1.05 },
	},
	Burdock = {
		pieces = { Weed_Burdock_01 = 2, Weed_Burdock_02 = 3, Weed_Burdock_03 = 3, Weed_Burdock_04 = 1 },
		scale = { 0.6, 1.1 },
	},
	OatGrass = {
		pieces = { Weed_OatGrass_01 = 2, Weed_OatGrass_02 = 3, Weed_OatGrass_03 = 4, Weed_OatGrass_04 = 2 },
		scale = { 0.6, 1.1 },
	},
	LowGrass = {
		pieces = { Weed_OatGrass_03 = 5, Weed_OatGrass_02 = 1 },
		scale = { 0.28, 0.58 },
	},
	Mugwort = {
		pieces = { Weed_Mugwort_01 = 3, Weed_Mugwort_02 = 1, Weed_Mugwort_03 = 3, Weed_Mugwort_04 = 3 },
		scale = { 0.7, 1.05 },
	},
	Goldenrod = {
		pieces = {
			Weed_Goldenrod_01 = 3,
			Weed_Goldenrod_02 = 2,
			Weed_Goldenrod_03 = 3,
			Weed_Goldenrod_04 = 3,
		},
		scale = { 0.65, 1.0 },
	},
	Birch = {
		pieces = { Sapling_Birch_01 = 3, Sapling_Birch_02 = 4, Sapling_Birch_03 = 4, Sapling_Birch_04 = 1 },
		scale = { 0.75, 1.15 },
	},
	Aspen = {
		pieces = { Sapling_Aspen_01 = 3, Sapling_Aspen_02 = 4, Sapling_Aspen_03 = 2, Sapling_Aspen_04 = 1 },
		scale = { 0.75, 1.05 },
	},
	BoxElder = {
		pieces = {
			Sapling_BoxElder_01 = 4,
			Sapling_BoxElder_02 = 4,
			Sapling_BoxElder_03 = 2,
			Sapling_BoxElder_04 = 1,
		},
		scale = { 0.75, 1.1 },
	},
	Pine = {
		pieces = { Sapling_Pine_01 = 3, Sapling_Pine_02 = 4, Sapling_Pine_03 = 4, Sapling_Pine_04 = 1 },
		scale = { 0.75, 1.1 },
	},
	Willow = {
		pieces = {
			Sapling_Willow_01 = 3,
			Sapling_Willow_02 = 3,
			Sapling_Willow_03 = 2,
			Sapling_Willow_04 = 1,
		},
		scale = { 0.8, 1.15 },
	},
	Poplar = {
		pieces = {
			Sapling_Poplar_01 = 3,
			Sapling_Poplar_02 = 4,
			Sapling_Poplar_03 = 2,
			Sapling_Poplar_04 = 1,
		},
		scale = { 0.75, 1.0 },
	},
	Thicket = {
		pieces = {
			Thicket_Willow_01 = 2,
			Thicket_Willow_02 = 3,
			Thicket_Poplar_01 = 1,
			Thicket_Poplar_02 = 2,
		},
		scale = { 0.8, 1.15 },
	},
	OldBirch = {
		pieces = { Tree_Birch_01 = 1, Tree_Birch_02 = 1, Tree_Birch_03 = 1, Tree_Birch_04 = 1 },
		scale = { 0.85, 1.08 },
	},
	OldPine = {
		pieces = { Tree_Pine_01 = 1, Tree_Pine_02 = 1, Tree_Pine_03 = 1, Tree_Pine_04 = 1 },
		scale = { 0.85, 1.08 },
	},
	OldLime = {
		pieces = { Tree_Lime_01 = 1, Tree_Lime_02 = 1, Tree_Lime_03 = 1, Tree_Lime_04 = 1 },
		scale = { 0.8, 1.05 },
	},
	OldPoplar = {
		pieces = { Tree_Poplar_01 = 1, Tree_Poplar_02 = 1, Tree_Poplar_03 = 1, Tree_Poplar_04 = 1 },
		scale = { 0.8, 1.05 },
	},
} :: { [string]: Kind })

-- Which weeds a ground suits: nettle and burdock where it is rich, mugwort and goldenrod on rubble and
-- neglected fields, oat-grass where it is dry.
ZonePlants.WEEDS = table.freeze({
	RuderalMeadow = { Nettle = 2, Burdock = 1.2, OatGrass = 3, Mugwort = 2, Goldenrod = 2 },
	DryMeadow = { OatGrass = 5, Mugwort = 1.2, Goldenrod = 2.2 },
	ForestLitter = { Nettle = 2, OatGrass = 1 },
	SiltBank = { Nettle = 3, Burdock = 1.5, OatGrass = 1 },
	WetMud = { Nettle = 2, Burdock = 2 },
	CrushedBrick = { Mugwort = 4, Goldenrod = 2, OatGrass = 1 },
	DirtySand = { OatGrass = 4, Mugwort = 1 },
	Trampled = { Burdock = 1.5, OatGrass = 2, Mugwort = 1.5, Nettle = 1 },
	Cinder = { Mugwort = 2, OatGrass = 2 },
} :: { [string]: { [string]: number } })

-- Damp, shaded or manured spots (a wall's foot, a drain) go to nettle first, burdock next.
ZonePlants.DAMP = table.freeze(
	{ Nettle = 3, Burdock = 1.8, OatGrass = 0.5, Goldenrod = 0.5, Mugwort = 0.8 } :: { [string]: number }
)

ZonePlants.YOUNG = table.freeze({
	RuderalMeadow = { Birch = 3, Aspen = 2, BoxElder = 2 },
	DryMeadow = { Birch = 3, Pine = 2, Aspen = 1 },
	ForestLitter = { Birch = 2, Pine = 3, Aspen = 2 },
	CrushedBrick = { Birch = 4, Aspen = 1, BoxElder = 2, Poplar = 1 },
	DirtySand = { Pine = 4, Birch = 2 },
	Cinder = { Birch = 3 },
	Trampled = { BoxElder = 3, Birch = 1 },
} :: { [string]: { [string]: number } })
ZonePlants.YOUNG_WET_SILT = table.freeze({ Willow = 4, Poplar = 2 } :: { [string]: number })

-- Trees that stood here before.
ZonePlants.OLD = table.freeze({
	RuderalMeadow = { OldBirch = 3, OldPoplar = 2, OldLime = 1 },
	DryMeadow = { OldBirch = 3, OldPine = 1 },
	ForestLitter = { OldPine = 4, OldBirch = 2 },
} :: { [string]: { [string]: number } })

ZonePlants.LINES = table.freeze({
	Kerb = { boost = 0.5, strips = 0.55, leaves = 0.3, moss = 0.25 },
	Fence = { boost = 0.65, strips = 0, leaves = 0.2, moss = 0 },
	Drain = { boost = 0.7, strips = 0.5, leaves = 0.3, moss = 0.5, water = true },
	Wall = { boost = 0.5, strips = 0.45, leaves = 0.35, moss = 0.45 },
	Joint = { boost = 0, strips = 0.6, leaves = 0, moss = 0 },
	Rail = { boost = 0, strips = 0.25, leaves = 0, moss = 0 }, -- rails set in a slab, not open track
	Roof = { boost = 0, strips = 0, leaves = 0, moss = 0.6 },
} :: { [string]: LineKind })

ZonePlants.STRIPS = table.freeze({ "WeedLine_8_01", "WeedLine_8_02", "WeedLine_4_01", "WeedLine_4_02" })
ZonePlants.HEAPS = table.freeze({ "Litter_Drift_01", "Litter_Drift_02" })
ZonePlants.SCATTER = table.freeze({ "Litter_Flat_01", "Litter_Flat_02", "Litter_Flat_03" })
ZonePlants.MOSS_EDGES = table.freeze({ "Moss_Edge_01", "Moss_Edge_02" })
ZonePlants.MOSS_PATCHES = table.freeze({ "Moss_Patch_01", "Moss_Patch_02", "Moss_Patch_03" })
ZonePlants.DRIPS = table.freeze({ "Moss_Drip_01", "Moss_Drip_02" })
ZonePlants.LICHENS = table.freeze({ "Lichen_01", "Lichen_02", "Lichen_03" })
ZonePlants.PER_WALL = table.freeze({ patch = 1 / 9, drip = 1 / 16, lichen = 1 / 11 }) -- on each stud of wall

-- Studs from the camera where a plant changes to its plain far version, by the first word of its name, or the
-- first two where one kind needs its own: a nettle's far version is the one that shows from nearer. Leaves are
-- most of what a view costs to draw, so these are as near as they can be without plants close by looking different.
ZonePlants.FAR = table.freeze(
	{ Weed = 20, Weed_Nettle = 30, Sapling = 35, Thicket = 35, Tree = 60 } :: { [string]: number }
)
ZonePlants.GONE = table.freeze({ WeedLine = 60, Moss = 80, Lichen = 60, Litter = 60 } :: { [string]: number }) -- not drawn past this
-- Weeds and saplings thin out with distance: each goes `past` studs beyond its own change to the far version
-- and up to `spread` more, so a field gets sparser instead of ending at a line. `power` over 1 has more of
-- them go early.
ZonePlants.THIN = table.freeze({
	Weed = { past = 6, spread = 84, power = 2 },
	Sapling = { past = 45, spread = 100, power = 1 },
} :: { [string]: { past: number, spread: number, power: number } })
ZonePlants.SMALL = 0.7 -- a plant under this scale changes and goes sooner, in step with its size
ZonePlants.CLOSE = 20 -- but none changes nearer than this many studs, so most weeds only go sooner
ZonePlants.HYSTERESIS = 6 -- studs of slack, so nothing flickers at the line
ZonePlants.STEP = 400 -- plants a client checks each frame, at least
ZonePlants.SWAPS = 12 -- full copies a client stands or takes away each frame, at most
ZonePlants.SWAP_MS = 2 -- and the milliseconds a frame it may spend on copies of any kind
-- Open ground grown on the client (Util/ZoneMeadow): the milliseconds a frame it may spend working out new
-- squares; more while the ground close by is still bare.
ZonePlants.MEADOW_MS = 1.5
ZonePlants.MEADOW_BARE_MS = 6
ZonePlants.MEADOW_BARE = 40 -- studs that count as close by

-- Invisible trunks for the full-grown trees: half their width and how tall, in studs.
ZonePlants.TRUNKS = table.freeze(
	{ Tree_Birch = 0.8, Tree_Pine = 0.95, Tree_Lime = 1.3, Tree_Poplar = 1.5 } :: { [string]: number }
)
ZonePlants.TRUNK_TALL = 14

ZonePlants.TAG = "ZonePlant" -- on every placed piece
ZonePlants.TEMPLATES = "ZonePlants" -- the folder of near versions in ReplicatedStorage
ZonePlants.MEADOW = "Meadow" -- its attribute: the zone whose open ground clients grow; it then holds far versions too
ZonePlants.GROUND = "ZoneGround" -- tag of the folders that hold the sculpted ground plants stand on

return table.freeze(ZonePlants)
