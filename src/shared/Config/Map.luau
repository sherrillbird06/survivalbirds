--!strict
-- World map greybox (brief §8). The map is generated from this data by the
-- server at startup (Services/MapService), so the whole layout lives in source
-- control and can be tuned here. It is a 4 x 4 km square (14,336 studs at
-- 0.28 m per stud; ~11 min to sprint across), split into 11 districts on a
-- 7 x 7 grid of 2,048-stud cells, plus a metro tunnel network underneath.
--
--          x: -7168 ................................................ 7168
--   z -7168   Ridge  Ridge  Reserv Reserv Reserv  Rail   Rail
--             Ridge  Ridge  Financ Financ Financ  Rail   Rail
--             Ridge  Ridge  Financ Financ Financ  Rail   Rail
--             Suburb Suburb Downtn Downtn Downtn  Indust Indust
--             Suburb Suburb Downtn Downtn Downtn  Indust Indust
--             Suburb Suburb Hospit Hospit Contst  Contst Port
--   z  7168   Suburb Suburb Hospit Hospit Contst  Contst Port
--
-- The river runs south from the dam (north) through the city core, then east
-- to the sea along the east coast. Coordinates are studs; y = 0 is ground level.

export type Rect = { x0: number, z0: number, x1: number, z1: number }

export type Style =
	"Forest"
	| "Reservoir"
	| "Financial"
	| "RailYard"
	| "Suburbs"
	| "Downtown"
	| "Industrial"
	| "Hospital"
	| "Contested"
	| "Port"
	| "Metro"

export type District = {
	id: string,
	displayName: string,
	style: Style,
	rect: Rect,
	tier: number, -- difficulty / loot tier, 1 (start) to 3 (endgame)
}

-- How a city style fills its blocks. Studs.
export type CityStyle = {
	block: number, -- distance between road centers
	road: number, -- road width
	lot: { min: number, max: number }, -- building footprint side
	height: { min: number, max: number },
	gap: number, -- space between buildings in a block
	hollowChance: number, -- enterable shell with a doorway and an upper floor
	collapsedChance: number, -- tilted, half-sunk ruin
	ladderChance: number, -- truss ladder up the side (rooftop routes)
	carsPerBlock: number, -- wrecks along the block's road edge (cover)
	treesPerBlock: number, -- overgrowth
	material: Enum.Material,
	colors: { Color3 },
}

local CELL = 2048
local HALF = 7168

local function cells(c0: number, r0: number, c1: number, r1: number): Rect
	return {
		x0 = -HALF + c0 * CELL,
		z0 = -HALF + r0 * CELL,
		x1 = -HALF + (c1 + 1) * CELL,
		z1 = -HALF + (r1 + 1) * CELL,
	}
end

local DISTRICTS: { District } = {
	{
		id = "Ridge",
		displayName = "Forest Outskirts & Ridge",
		style = "Forest",
		rect = cells(0, 0, 1, 2),
		tier = 2,
	},
	{
		id = "Reservoir",
		displayName = "Reservoir & Dam",
		style = "Reservoir",
		rect = cells(2, 0, 4, 0),
		tier = 2,
	},
	{
		id = "Financial",
		displayName = "Financial Ruins",
		style = "Financial",
		rect = cells(2, 1, 4, 2),
		tier = 3,
	},
	{ id = "RailYard", displayName = "Rail Yard", style = "RailYard", rect = cells(5, 0, 6, 2), tier = 2 },
	{ id = "Suburbs", displayName = "Suburbs", style = "Suburbs", rect = cells(0, 3, 1, 6), tier = 1 },
	{
		id = "Downtown",
		displayName = "Flooded Downtown",
		style = "Downtown",
		rect = cells(2, 3, 4, 4),
		tier = 2,
	},
	{
		id = "Industrial",
		displayName = "Industrial & Fuel Depot",
		style = "Industrial",
		rect = cells(5, 3, 6, 4),
		tier = 2,
	},
	{
		id = "Hospital",
		displayName = "Hospital Complex",
		style = "Hospital",
		rect = cells(2, 5, 3, 6),
		tier = 1,
	},
	{
		id = "Contested",
		displayName = "Contested Zone",
		style = "Contested",
		rect = cells(4, 5, 5, 6),
		tier = 3,
	},
	{ id = "Port", displayName = "Container Port", style = "Port", rect = cells(6, 5, 6, 6), tier = 2 },
}

local CITY: { [string]: CityStyle } = {
	Downtown = {
		block = 288,
		road = 36,
		lot = { min = 56, max = 96 },
		height = { min = 30, max = 150 },
		gap = 14,
		hollowChance = 0.08,
		collapsedChance = 0.08,
		ladderChance = 0.08,
		carsPerBlock = 3,
		treesPerBlock = 2,
		material = Enum.Material.Concrete,
		colors = {
			Color3.fromRGB(128, 124, 116),
			Color3.fromRGB(110, 104, 98),
			Color3.fromRGB(142, 132, 118),
		},
	},
	Financial = {
		block = 384,
		road = 44,
		lot = { min = 110, max = 150 },
		height = { min = 140, max = 460 },
		gap = 40,
		hollowChance = 0,
		collapsedChance = 0.1,
		ladderChance = 0,
		carsPerBlock = 3,
		treesPerBlock = 1,
		material = Enum.Material.Glass,
		colors = { Color3.fromRGB(96, 112, 126), Color3.fromRGB(84, 96, 108), Color3.fromRGB(120, 130, 138) },
	},
	Hospital = {
		block = 352,
		road = 36,
		lot = { min = 80, max = 130 },
		height = { min = 24, max = 60 },
		gap = 24,
		hollowChance = 0.3,
		collapsedChance = 0.04,
		ladderChance = 0.05,
		carsPerBlock = 2,
		treesPerBlock = 3,
		material = Enum.Material.SmoothPlastic,
		colors = {
			Color3.fromRGB(196, 196, 186),
			Color3.fromRGB(176, 180, 176),
			Color3.fromRGB(160, 166, 170),
		},
	},
	Contested = {
		block = 256,
		road = 32,
		lot = { min = 48, max = 84 },
		height = { min = 24, max = 110 },
		gap = 12,
		hollowChance = 0.15,
		collapsedChance = 0.15,
		ladderChance = 0.1,
		carsPerBlock = 3,
		treesPerBlock = 1,
		material = Enum.Material.Slate,
		colors = { Color3.fromRGB(88, 84, 92), Color3.fromRGB(74, 70, 78), Color3.fromRGB(102, 94, 98) },
	},
	Suburbs = {
		block = 384,
		road = 30,
		lot = { min = 24, max = 32 },
		height = { min = 12, max = 18 },
		gap = 30,
		hollowChance = 0.1,
		collapsedChance = 0.03,
		ladderChance = 0,
		carsPerBlock = 2,
		treesPerBlock = 3,
		material = Enum.Material.WoodPlanks,
		colors = {
			Color3.fromRGB(170, 150, 120),
			Color3.fromRGB(150, 160, 150),
			Color3.fromRGB(180, 170, 160),
			Color3.fromRGB(140, 120, 110),
		},
	},
	Industrial = {
		block = 448,
		road = 40,
		lot = { min = 90, max = 160 },
		height = { min = 28, max = 46 },
		gap = 40,
		hollowChance = 0.2,
		collapsedChance = 0.03,
		ladderChance = 0.15,
		carsPerBlock = 2,
		treesPerBlock = 1,
		material = Enum.Material.CorrodedMetal,
		colors = { Color3.fromRGB(120, 108, 96), Color3.fromRGB(98, 104, 108), Color3.fromRGB(130, 120, 100) },
	},
}

local Map = {}

Map.SIZE = 2 * HALF
Map.HALF = HALF
Map.SEED = 20261029
-- "Greybox" builds this map; "DevRange" keeps the small M1–M5 test range (Studio only).
Map.WORLD = "Greybox" :: "Greybox" | "DevRange"
-- Studio only (live servers know their place, Config/Areas): which area a Studio session builds and
-- runs, as if it were that place. "Hub" is the Undercroft alone.
Map.AREA = "SouthEast" :: "Hub" | "North" | "Suburbs" | "SouthEast"
Map.GROUND_DEPTH = 8 -- terrain slab thickness under y = 0
Map.DISTRICTS = DISTRICTS
Map.CITY = CITY

-- River and sea (axis-aligned rects; water surface at y = -3).
Map.RIVER = {
	{ x0 = -110, z0 = -5730, x1 = 110, z1 = 2710 }, -- south from the dam through the core
	{ x0 = -110, z0 = 2490, x1 = HALF, z1 = 2710 }, -- east to the sea
} :: { Rect }
Map.SEA = { x0 = 6300, z0 = 1500, x1 = HALF, z1 = HALF } :: Rect
Map.RESERVOIR = { x0 = -1000, z0 = -7100, x1 = 1000, z1 = -5760, level = 40 }
Map.WATER_LEVEL = -3
Map.RIVER_DEPTH = 16

-- Underground metro (brief §8: a tunnel network connecting districts).
Map.METRO = {
	floorY = -64,
	height = 20,
	width = 26,
	stations = {
		Haven = Vector3.new(-3840, 0, 1024),
		Central = Vector3.new(-1536, 0, 1024),
		Eastside = Vector3.new(4608, 0, 1024),
		Uptown = Vector3.new(-1536, 0, -3072),
		Medical = Vector3.new(-1536, 0, 5120),
	} :: { [string]: Vector3 },
	lines = {
		{ "Haven", "Central" },
		{ "Central", "Eastside" },
		{ "Central", "Uptown" },
		{ "Central", "Medical" },
	},
}

-- Fixed places (ground positions). Generated buildings keep out of each one's radius.
Map.SITES = {
	Haven = { position = Vector3.new(-3500, 0, 260), radius = 120 }, -- main safehouse, player spawn, Quartermaster
	Clinic = { position = Vector3.new(-1700, 0, 1700), radius = 80 }, -- Dr. Brandt's safehouse
	Shelter = { position = Vector3.new(-1700, 0, -3300), radius = 60 }, -- the North's shelter by Uptown station
	RadioTower = { position = Vector3.new(-5600, 0, -4200), radius = 380 }, -- on the ridge
	Purifier = { position = Vector3.new(420, 0, -300), radius = 110 }, -- water treatment on the east bank
	FuelDepot = { position = Vector3.new(4300, 0, -200), radius = 190 }, -- control point (ScavCamp)
	RustYard = { position = Vector3.new(5200, 0, -4200), radius = 150 }, -- Rust's hideout in the rail yard
	HospitalMain = { position = Vector3.new(-1000, 0, 5000), radius = 230 }, -- hospital and its annex
	Stadium = { position = Vector3.new(6100, 0, -500), radius = 320 },
	Collapsed = { position = Vector3.new(0, 0, 800), radius = 260 }, -- skyscraper lying across the river
	MilitiaPost = { position = Vector3.new(1600, 0, -3300), radius = 170 }, -- Colonel Hask's outpost (Financial)
	Mall = { position = Vector3.new(-1500, 0, -2900), radius = 110 }, -- the overgrown mall atrium (Financial)
	CultShrine = { position = Vector3.new(-4300, 0, -5300), radius = 140 }, -- the Lantern Mother's pyre (Ridge)
	RaiderDen = { position = Vector3.new(5700, 0, 5300), radius = 150 }, -- Nightjar's den (Port)
	ExtractWest = { position = Vector3.new(1700, 0, 5000), radius = 60 }, -- Contested Zone helipads
	ExtractEast = { position = Vector3.new(4400, 0, 4300), radius = 60 },
	-- Vault 7's clearing (Config/Bunker.ENTRANCE; BunkerService builds it): kept free of city lots so
	-- its approach routes, cover and fence fit round the door
	Vault7 = { position = Vector3.new(3300, 0, 6250), radius = 120 },
} :: { [string]: { position: Vector3, radius: number } }

-- The Skyharrow's roosts (ApexService): it perches on whatever stands highest at
-- each point (towers, the stadium, roofs) and roams between them.
Map.APEX_ROOSTS = {
	Vector3.new(-200, 0, 1150), -- downtown
	Vector3.new(1200, 0, -2400), -- the financial towers
	Vector3.new(6100, 0, -500), -- the stadium
	Vector3.new(-1000, 0, 5000), -- the hospital
	Vector3.new(3000, 0, 4300), -- the Contested Zone
	Vector3.new(0, 0, 800), -- the fallen tower over the river
} :: { Vector3 }
Map.APEX_FIRST_SPAWN = 60 -- seconds after the server starts
Map.APEX_RESPAWN = 1200 -- seconds after it's killed

-- Helicopter extraction landings in the Contested Zone (brief §6); `site` is a SITES key.
Map.EXTRACTIONS = {
	{ id = "ExtractWest", name = "West Landing", site = "ExtractWest" },
	{ id = "ExtractEast", name = "East Landing", site = "ExtractEast" },
} :: { { id: string, name: string, site: string } }

-- Enemy spawns (brief §8: spawn zones are tagged parts the server reads as data).
-- Squads: human faction groups, optionally patrolling a loop of `patrol` studs.
-- Packs: creatures; `station` puts one in a metro station hall.
export type Spawn = {
	kind: "Squad" | "Pack",
	position: Vector3?,
	station: string?,
	faction: string?,
	roles: { string }?,
	creature: string?,
	patrol: number?,
	respawn: number, -- seconds after the group is wiped
	time: ("Day" | "Night")?, -- only out at this time of day (nil: any time)
}

local SQUAD3 = { "Rusher", "Suppressor", "Flanker" }
local SQUAD4 = { "Rusher", "Suppressor", "Flanker", "Sniper" }
local SQUAD5 = { "Rusher", "Suppressor", "Flanker", "Sniper", "Medic" }

local MILITIA = { "Suppressor", "Flanker", "Sniper", "Medic" }
local CULT = { "Zealot", "Zealot", "Zealot", "Flanker" }
local RAIDERS = { "Rusher", "Flanker", "Suppressor", "Sniper" }

local function squad(x: number, z: number, roles: { string }, patrol: number?, faction: string?): Spawn
	return {
		kind = "Squad",
		position = Vector3.new(x, 0, z),
		faction = faction or "Scavengers",
		roles = roles,
		patrol = patrol,
		respawn = 150,
	}
end

-- Raiders only come out at night.
local function raiders(x: number, z: number, patrol: number?): Spawn
	local spawn = squad(x, z, RAIDERS, patrol, "Raiders")
	spawn.time = "Night"
	return spawn
end

local function pack(x: number, z: number, creature: string?, time: ("Day" | "Night")?): Spawn
	return {
		kind = "Pack",
		position = Vector3.new(x, 0, z),
		creature = creature or "PackHunter",
		respawn = 180,
		time = time,
	}
end

-- Burrowers lying in a metro tunnel, under its floor.
local function tunnel(x: number, z: number): Spawn
	return {
		kind = "Pack",
		position = Vector3.new(x, Map.METRO.floorY, z),
		creature = "Burrower",
		respawn = 200,
	}
end

local HORDE = { "Horde", "Horde", "Horde", "Horde", "Horde", "Horde" }

-- Feral hordes (mutated humans) roam everywhere; more come out at night.
local function horde(x: number, z: number, time: ("Day" | "Night")?): Spawn
	local spawn = squad(x, z, HORDE, 60, "Ferals")
	spawn.respawn = 120
	spawn.time = time
	return spawn
end

Map.SPAWNS = {
	-- Downtown
	squad(-2200, -200, SQUAD3, 90),
	squad(1300, 1300, SQUAD4),
	squad(-900, 2300, SQUAD3, 70),
	squad(2400, 400, SQUAD4),
	-- Suburbs (starting area: lighter)
	squad(-5200, 1500, SQUAD3, 80),
	squad(-4600, 4800, SQUAD3),
	squad(-6200, 3200, SQUAD3, 80),
	-- Financial Ruins: Militia country
	squad(-1800, -3800, MILITIA, nil, "Militia"),
	squad(1600, -2400, MILITIA, 90, "Militia"),
	squad(600, -4600, MILITIA, nil, "Militia"),
	squad(2400, -3700, MILITIA, nil, "Militia"),
	-- Rail Yard, Port, Industrial
	squad(4200, -6000, SQUAD4, 100),
	squad(6200, -2600, SQUAD3),
	squad(5600, 4300, SQUAD4),
	squad(5800, 6400, SQUAD3, 80),
	squad(3600, 2000, SQUAD3, 90),
	squad(5400, 1900, SQUAD4),
	{
		kind = "Squad",
		position = Vector3.new(4300, 0, -200),
		faction = "Scavengers",
		roles = SQUAD5,
		respawn = 120,
	}, -- the Fuel Depot camp (control point)
	-- Hospital, Contested Zone, Reservoir, Ridge
	squad(-2400, 3800, SQUAD3, 70),
	squad(300, 6400, SQUAD3),
	squad(2400, 4200, SQUAD5),
	squad(3800, 6000, SQUAD5, 90),
	squad(2000, 6600, SQUAD4),
	squad(2200, -6400, MILITIA, 100, "Militia"),
	-- the Ridge woods and the hospital grounds belong to the cult
	squad(-4200, -6200, CULT, nil, "Cultists"),
	squad(-5200, -4800, CULT, nil, "Cultists"),
	squad(-1800, 4300, CULT, nil, "Cultists"),
	-- Raiders at night: downtown, the financial edge, the docks
	raiders(-1300, 1500, 90),
	raiders(1900, -1300, 90),
	raiders(4800, -1800),
	raiders(5300, 4700, 80),
	raiders(-4300, 3400, 80),
	-- Ashjaw packs: the ridge valley and woods, overgrown backyards, the reservoir, the metro
	pack(-6000, -2600),
	pack(-4200, -2600),
	pack(-6500, -6500),
	pack(-6500, 6200),
	pack(-2500, -6600),
	pack(1800, 2000),
	{ kind = "Pack", station = "Central", creature = "PackHunter", respawn = 180 },
	{ kind = "Pack", station = "Uptown", creature = "PackHunter", respawn = 180 },
	-- Longshanks stalk the dark metro and, at night, the downtown streets
	{ kind = "Pack", station = "Eastside", creature = "Stalker", respawn = 240 },
	pack(-2600, 2600, "Stalker", "Night"),
	pack(2600, -2000, "Stalker", "Night"),
	-- Shellbacks keep to the riverbanks and the shore
	pack(-450, -1900, "Brute"),
	pack(450, 1900, "Brute"),
	pack(3200, 2380, "Brute"),
	pack(6100, 3600, "Brute"),
	-- Gloamcrawlers only in the dark: a metro station and the hospital's shell
	{ kind = "Pack", station = "Medical", creature = "Crawler", respawn = 180 },
	pack(-1000, 4960, "Crawler"),
	-- Delvers under the metro tunnels (between stations) and the fallen tower's rubble
	tunnel(-1536, -1024),
	tunnel(-1536, 3072),
	tunnel(1536, 1024),
	pack(300, 700, "Burrower"),
	-- feral hordes
	horde(-5600, 4200),
	horde(-1300, 3400),
	horde(5600, 6600),
	horde(-3000, -200, "Night"),
	horde(2800, -1200, "Night"),
	horde(-4700, 1800, "Night"),
} :: { Spawn }

-- Elevated highway with a collapsed span over the river (landmark).
Map.OVERPASS = { z = -620, x0 = -2900, x1 = 5000, height = 34, width = 44, gap = { x0 = -160, x1 = 240 } }

function Map.district(id: string): District?
	for _, district in DISTRICTS do
		if district.id == id then
			return district
		end
	end
	return nil
end

-- District containing a ground point, if any.
function Map.districtAt(x: number, z: number): District?
	for _, district in DISTRICTS do
		local rect = district.rect
		if x >= rect.x0 and x < rect.x1 and z >= rect.z0 and z < rect.z1 then
			return district
		end
	end
	return nil
end

local function inRect(rect: Rect, x: number, z: number, margin: number): boolean
	return x >= rect.x0 - margin and x <= rect.x1 + margin and z >= rect.z0 - margin and z <= rect.z1 + margin
end

-- True when a ground point is in (or within `margin` of) the river or the sea.
function Map.isWater(x: number, z: number, margin: number): boolean
	for _, rect in Map.RIVER do
		if inRect(rect, x, z, margin) then
			return true
		end
	end
	return inRect(Map.SEA, x, z, margin)
end

-- True when a ground point is inside a site's keep-out radius (plus `margin`).
function Map.isReserved(x: number, z: number, margin: number): boolean
	for _, site in Map.SITES do
		local dx, dz = x - site.position.X, z - site.position.Z
		if dx * dx + dz * dz < (site.radius + margin) ^ 2 then
			return true
		end
	end
	for _, spawn in Map.SPAWNS do
		local position = spawn.position
		if position then
			local dx, dz = x - position.X, z - position.Z
			if dx * dx + dz * dz < (36 + (spawn.patrol or 0) * 0.3 + margin) ^ 2 then
				return true -- keep spawn points on open ground
			end
		end
	end
	local o = Map.OVERPASS
	if math.abs(z - o.z) < o.width / 2 + margin + 10 and x > o.x0 - 260 and x < o.x1 + 260 then
		return true -- under the elevated highway or its ramps
	end
	for _, station in Map.METRO.stations do
		local dx, dz = x - station.X, z - station.Z
		if dx * dx + dz * dz < (70 + margin) ^ 2 then
			return true
		end
	end
	return false
end

return table.freeze(Map)
