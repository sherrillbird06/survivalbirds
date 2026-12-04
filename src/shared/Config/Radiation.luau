--!strict
-- The fallout (owner's call, 2026-11-16; zoned after the first testers, 2026-12-02): the air
-- goes from clean to deadly by district (DISTRICT_LEVEL). In irradiated air you breathe through a
-- gas mask (any item in the Mask slot), and a mask only works while it has a filter in it. Filters burn down while you're out; when one runs out
-- the next in your pack goes in by itself. With no mask, or no filter left, the dose climbs and
-- it starts to kill you. Back underground the dose bleeds away. RadiationService runs it;
-- HudController/Radiation draws it.

local Map = require(script.Parent.Map)
local Areas = require(script.Parent.Areas)
local Pvp = require(script.Parent.Pvp)

-- every safe zone up on the surface (the Undercroft is underground: CLEAN_ZONES)
local sheltered = {}
for _, zone in Pvp.SAFE_ZONES do
	if zone ~= "Undercroft" then
		table.insert(sheltered, zone)
	end
end

local Radiation = {
	-- the item a mask breathes through
	FILTER_ITEM = "Filter",
	-- how long one filter lasts, in seconds outside
	FILTER_SECONDS = 300,

	-- dose, 0..MAX_DOSE: how fast it climbs unprotected, and falls once protected or underground
	MAX_DOSE = 100,
	DOSE_PER_SECOND = 6,
	DECAY_PROTECTED = 1.5,
	DECAY_SAFE = 8,
	-- damage per second once the dose passes SICK_AT, rising to MAX_DAMAGE at a full dose
	SICK_AT = 25,
	MAX_DAMAGE = 9,

	-- places with clean air (zone ids): the Undercroft (and its stand-in on the dev range)
	CLEAN_ZONES = table.freeze({ "Undercroft" }),

	-- How hot the air is where you stand, 0..4: 0 clean (underground, a shelter, a clean district),
	-- then the district's level (DISTRICT_LEVEL: 1 light, 2 hot, 3 deadly), 4 inside the vault. Hotter air
	-- burns a filter faster and doses an open face faster; the Geiger counter and the watch read it.
	LEVEL_SCALE = table.freeze({ [0] = 0, [1] = 1, [2] = 1.6, [3] = 2.5, [4] = 4 }) :: { [number]: number },
	HOT_ZONES = table.freeze({ Bunker = 4 }) :: { [string]: number },

	-- Each district's air (testers, 2026-12-02: "a good portion of the map shouldn't be
	-- radiated"): a clean district in every area, a third of the surface in all, and worse in
	-- steps toward the Contested Zone. Loot pays for the air (Config/Loot LEVELS).
	DISTRICT_LEVEL = table.freeze({
		Suburbs = 0,
		Hospital = 0,
		Ridge = 0,
		Reservoir = 1,
		RailYard = 1,
		Downtown = 1,
		Port = 1,
		Financial = 2,
		Industrial = 2,
		Contested = 3,
	}) :: { [string]: number },
	-- the shelters are clean air wherever they stand: every PvP safe zone on the surface
	SHELTERED_ZONES = table.freeze(sheltered),
	-- the air by a way down (a station's stairs, a hatch) is drawn up from below: clean this far
	-- round it, so nobody comes up into radiation (testers, 2026-12-02). For breathing only: loot
	-- rolls by the district (lootLevelAt), so a station's lair still pays for its air.
	GATE_CLEAN_RADIUS = 50,
	-- a station's street entrance stands off its hall's centre (MapService/Landmarks: the stair
	-- strip runs x -60..-16, z -60..-34 from the centre); it's clean this far round too
	STATION_ENTRANCE = Vector3.new(-38, 0, -47),
	STATION_ENTRANCE_RADIUS = 40,
}

local WORDS = { [0] = "CLEAN AIR", [1] = "LIGHT", [2] = "HOT", [3] = "DEADLY", [4] = "DEADLY" }

-- The district's air at a surface position (1 off the districts): what the board shows for a stop.
function Radiation.districtLevelAt(position: Vector3): number
	local district = Map.districtAt(position.X, position.Z)
	local level = if district then Radiation.DISTRICT_LEVEL[district.id] else nil
	return level or 1
end

local function within(position: Vector3, centre: Vector3, radius: number): boolean
	local dx, dz = centre.X - position.X, centre.Z - position.Z
	return dx * dx + dz * dz <= radius * radius
end

-- The air you breathe at a surface position: clean by a way down (GATE_CLEAN_RADIUS round it, and
-- round a station's street entrance), else the district's. The shelters' clean air is the server's
-- to add (they're zones: RadiationService).
-- Whether a surface position is in a way down's clean yard (GATE_CLEAN_RADIUS round it, and round a
-- station's street entrance).
function Radiation.byWayUp(position: Vector3): boolean
	for _, area in Areas.LIST do
		for _, gate in area.gates do
			if
				within(position, gate.at, Radiation.GATE_CLEAN_RADIUS)
				or (
					gate.kind == "Station"
					and within(
						position,
						gate.at + Radiation.STATION_ENTRANCE,
						Radiation.STATION_ENTRANCE_RADIUS
					)
				)
			then
				return true
			end
		end
	end
	return false
end

function Radiation.levelAt(position: Vector3): number
	if Radiation.byWayUp(position) then
		return 0
	end
	return Radiation.districtLevelAt(position)
end

-- The weather on top (Config/Sky, Util/Weather): a fallout storm makes the open air one level
-- hotter, up to deadly. Under a roof, in a shelter or by a way up (`covered`) nothing changes.
function Radiation.withWeather(level: number, state: string, covered: boolean): number
	if state ~= "Fallout" or covered then
		return level
	end
	return math.max(level, math.min(3, level + 1))
end

-- The air loot rolls by (Config/Loot): the district's, never a way up's clean yard, so the lair
-- under a hot-zone station still drops hot-zone finds.
function Radiation.lootLevelAt(position: Vector3): number
	return Radiation.districtLevelAt(position)
end

-- The board's word for a level.
function Radiation.describe(level: number): string
	return WORDS[math.clamp(math.floor(level), 0, 4)]
end

return table.freeze(Radiation)
