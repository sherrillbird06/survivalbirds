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
	box: string,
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

-- Marking Textures by wear (assets/textures/build_road_tex.py). centre, dashed and edge span the
-- road's whole width (V) and repeat every MARK_TILE studs along it (U); stop spans half the road,
-- zebra the whole crossing, arrow a lane pair (U across, V along, pointing toward V = 0, the left
-- turn in the lane at U = 0), box a whole junction. On an unrotated part's Top face V = 0 is its
-- +Z end and U = 0 its +X side, so an unrotated arrow piece serves traffic heading +Z.
Roads.MARKS = {
	Crisp = {
		centre = "rbxassetid://93233168638740",
		dashed = "rbxassetid://133352237621232",
		edge = "rbxassetid://116641791950847",
		stop = "rbxassetid://88721654194967",
		zebra = "rbxassetid://83299120261528",
		arrow = "rbxassetid://111215834013154",
		box = "rbxassetid://106745132567576",
	},
	Faded = {
		centre = "rbxassetid://129139345889288",
		dashed = "rbxassetid://88028199593109",
		edge = "rbxassetid://71221134587341",
		stop = "rbxassetid://101103974385645",
		zebra = "rbxassetid://72031727287708",
		arrow = "rbxassetid://117197936244336",
		box = "rbxassetid://70641125555080",
	},
	Gone = {
		centre = "rbxassetid://117936408497617",
		dashed = "rbxassetid://100284721949727",
		edge = "rbxassetid://82639246033226",
		stop = "rbxassetid://108313480096436",
		zebra = "rbxassetid://105481310724085",
		arrow = "rbxassetid://83499450492545",
		box = "rbxassetid://112977401980284",
	},
} :: { [Wear]: Marks }
-- Where each line kind is painted, as shares of the road's width from its -across edge
-- (build_road_tex.py), and how far either side of that a line's paint reaches.
Roads.MARK_LINES = {
	centre = { 0.4875, 0.5125 },
	dashed = { 0.25, 0.75 },
	edge = { 0.055, 0.945 },
} :: { [string]: { number } }
Roads.MARK_REACH = 0.008
Roads.MARK_TILE = 40 -- studs of road one centre, dashed or edge tile covers (12 of paint a dash)
Roads.ZEBRA = { depth = 9 } -- studs along the road a crossing's bars run
-- The street lamps still burning (RoadCondition.lampBurns): this share of them, on streets in
-- better condition than `below`, and no more than `max` in an area.
Roads.LIT_LAMPS = table.freeze({ share = 1 / 6, below = 0.5, max = 40 })

-- Wet roads (design §6.10): each road surface and the sidewalk slab has a wet twin, darker and
-- shining (assets/textures/build_materials.py wet()). While it rains (Weather.amounts' rain at
-- `from` or more) WeatherController wears the twins on what's tagged `tag` within `reach` studs,
-- looking again every `every` seconds, and pools the potholes and rings the puddles tagged
-- `puddles` within `puddleReach`, `rings` rings a second on each at full rain.
Roads.WET = table.freeze({
	AG_RoadSound = "AG_RoadSoundWet",
	AG_RoadWorn = "AG_RoadWornWet",
	AG_RoadCracked = "AG_RoadCrackedWet",
	AG_RoadFailing = "AG_RoadFailingWet",
	AG_RoadSlab = "AG_RoadSlabWet",
	AG_RoadSlabPatched = "AG_RoadSlabPatchedWet",
	AG_RoadGravel = "AG_RoadGravelWet",
	AG_RoadDirt = "AG_RoadDirtWet",
	AG_Sidewalk = "AG_SidewalkWet",
} :: { [string]: string })
Roads.RAIN = table.freeze({
	from = 0.15,
	reach = 220,
	every = 2,
	tag = "AG_Wets",
	puddles = "AG_Puddle",
	puddleReach = 120,
	rings = 6,
	ring = "rbxassetid://111147024079519",
})

local DRY: { [string]: string } = {}
for dry, wet in Roads.WET do
	DRY[wet] = dry
end

-- The variant a surface wearing `name` should wear, `wet` or not: its twin, or back to itself.
-- A variant with no twin (or none) stays as it is.
function Roads.surface(name: string, wet: boolean): string
	if wet then
		return Roads.WET[name] or name
	end
	return DRY[name] or name
end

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
Roads.DRAIN_EVERY = 180 -- studs along each edge; the two sides alternate, half this apart
Roads.DRIFT_EVERY = 40 -- studs of gutter a drift of leaves and grit, at condition 1
-- What a class never sheds: a dirt or gravel track has no asphalt to patch, crack or break up,
-- and no covers or gullies.
Roads.NOT_ON = {
	Track = { Broken = true, Patch = true, Crack = true, Manhole = true, Drain = true },
} :: { [Class]: { [string]: boolean } }
Roads.SLAB_RUN = 64 -- studs: slab roads break their beds at whole pairs of slabs (AG_RoadSlab tiles at 32)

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

-- The name of the `index`th road of a grid running along `axis`: the roads along X take the odd
-- names, those along Z the even, so the two at a junction never share one; past twenty they repeat.
function Roads.streetName(axis: "X" | "Z", index: number): string
	local names = Roads.STREET_NAMES
	local half = math.floor(#names / 2)
	local slot = (index - 1) % half
	return names[slot * 2 + (if axis == "X" then 1 else 2)]
end

return Roads
