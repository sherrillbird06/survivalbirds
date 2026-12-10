--!strict
-- Roads: their classes, how old each district's are, the surfaces they wear through, how much
-- they've lost, and the names on their signs
-- (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §6.1-6.2).

local Roads = {}

export type Class = "Arterial" | "City" | "Residential" | "Service" | "Track"
export type Wear = "Crisp" | "Faded" | "Gone"
export type Marks = {
	centre: string,
	dashed: string,
	edge: string,
	stop: string,
	zebra: string,
	arrow: string,
}

-- The class a city style's grid is laid as.
Roads.CLASS_BY_STYLE = {
	Financial = "Arterial",
	Industrial = "Arterial",
	Downtown = "City",
	Hospital = "City",
	Contested = "City",
	Suburbs = "Residential",
} :: { [string]: Class }

-- How far gone a district's roads are, 0 new to 1 ruined.
Roads.AGE = {
	Financial = 0.45,
	Hospital = 0.5,
	Suburbs = 0.55,
	Downtown = 0.6,
	Industrial = 0.7,
	Reservoir = 0.75,
	Contested = 0.85,
	Forest = 0.9,
} :: { [string]: number }

Roads.SEGMENT = 128 -- studs: the longest bed piece
Roads.SEED_OFFSET = 9100 -- Random.new(Map.SEED + SEED_OFFSET): roads draw from no one else's Random

-- Each class's four surfaces, from sound to failing (RoadCondition.surface bins them at 0.3, 0.55
-- and 0.8). The names are MaterialVariants.
Roads.SURFACES = {
	Arterial = { "AG_RoadSound", "AG_RoadWorn", "AG_RoadCracked", "AG_RoadFailing" },
	City = { "AG_RoadSound", "AG_RoadWorn", "AG_RoadCracked", "AG_RoadFailing" },
	Residential = { "AG_RoadSound", "AG_RoadWorn", "AG_RoadCracked", "AG_RoadFailing" },
	Service = { "AG_RoadSlab", "AG_RoadSlab", "AG_RoadSlabPatched", "AG_RoadSlabPatched" },
	Track = { "AG_RoadGravel", "AG_RoadGravel", "AG_RoadDirt", "AG_RoadDirt" },
} :: { [Class]: { string } }

-- Marking decals by wear (texture ids). Empty until the markings are uploaded; a bed skips an
-- empty one.
local function marks(): Marks
	return { centre = "", dashed = "", edge = "", stop = "", zebra = "", arrow = "" }
end
Roads.MARKS = {
	Crisp = marks(),
	Faded = marks(),
	Gone = marks(),
} :: { [Wear]: Marks }

-- What a road sheds, per 1,000 square studs at condition 1 (fewer as condition falls).
Roads.DETAIL_RATES = {
	Pothole = 0.5,
	Broken = 0.15,
	Patch = 0.7,
	Crack = 1.4,
	Tyre = 0.4,
	Oil = 0.3,
} :: { [string]: number }
Roads.DETAIL_ORDER = { "Pothole", "Broken", "Patch", "Crack", "Tyre", "Oil" } -- draw order, for stable layouts
Roads.POTHOLE_SIZES = { 2.5, 4, 6 } -- RoadPotholeS, M and L
Roads.BROKEN_SIZE = 12 -- RoadBroken's length along the road (8 across)
Roads.MANHOLE_EVERY = 120 -- studs along the centre band
Roads.DRAIN_EVERY = 60 -- studs along each edge
Roads.DRIFT_EVERY = 40 -- studs of gutter a drift of leaves and grit, at condition 1

-- Plain, invented street names for the blades at junctions.
Roads.STREET_NAMES = {
	"Alder Street",
	"Mercer Avenue",
	"Ashford Road",
	"Cole Street",
	"Harlow Avenue",
	"Pell Street",
	"Kestrel Road",
	"Brannock Street",
	"Larch Avenue",
	"Dunmore Road",
	"Fenwick Street",
	"Garrow Avenue",
	"Hollis Street",
	"Iver Road",
	"Juniper Avenue",
	"Kemble Street",
	"Lowther Road",
	"Marsh Street",
	"Northgate Avenue",
	"Orrin Street",
	"Pryor Road",
	"Quarry Street",
	"Rendell Avenue",
	"Sallow Road",
	"Tanner Street",
	"Umber Avenue",
	"Vale Road",
	"Wexley Street",
	"Yarrow Avenue",
	"Bracken Road",
	"Castor Street",
	"Dalby Avenue",
	"Elm Row",
	"Fairholt Road",
	"Gilder Street",
	"Hatch Avenue",
	"Ironside Road",
	"Kilburn Street",
	"Linnet Avenue",
	"Morrow Road",
}

return Roads
