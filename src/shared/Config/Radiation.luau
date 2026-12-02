--!strict
-- The fallout (owner's call, 2026-11-16; zoned after the first testers, 2026-12-02): the air
-- goes from clean to deadly by district (DISTRICT_LEVEL). In irradiated air you breathe through a
-- gas mask (any item in the Mask slot), and a mask only works while it has a filter in it. Filters burn down while you're out; when one runs out
-- the next in your pack goes in by itself. With no mask, or no filter left, the dose climbs and
-- it starts to kill you. Back underground the dose bleeds away. RadiationService runs it;
-- HudController/Radiation draws it.

local Map = require(script.Parent.Map)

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
	-- the shelters are clean air wherever they stand (zone ids: Services/MapService/Sites)
	SHELTERED_ZONES = table.freeze({ "Safehouse", "Clinic", "Shelter" }),
}

local WORDS = { [0] = "CLEAN AIR", [1] = "LIGHT", [2] = "HOT", [3] = "DEADLY", [4] = "DEADLY" }

-- The air at a surface position, by its district (1 off the districts).
function Radiation.levelAt(position: Vector3): number
	local district = Map.districtAt(position.X, position.Z)
	local level = if district then Radiation.DISTRICT_LEVEL[district.id] else nil
	return level or 1
end

-- The board's word for a level.
function Radiation.describe(level: number): string
	return WORDS[math.clamp(math.floor(level), 0, 4)]
end

return table.freeze(Radiation)
