--!strict
-- The world split into places (docs/superpowers/specs/2026-11-27-world-split-design.md): one game,
-- four places sharing one save. The Undercroft is the hub everyone joins; the surface is cut into
-- three areas along the district edges, each its own place, small enough for one server. Trains
-- from the hub's platform go up to an area's gates; only a train from a station comes back.
--   gates    the ways between the hub and an area: metro stations (Map.METRO) and hatches; the
--            first is the area's main station, where anyone with nowhere better to be arrives
--   shelter  where you come round after a death in the area, in the same server
--   placeId  the place in the "Aftergrowth test" game that holds the area (Studio uses Map.AREA)

local RunService = game:GetService("RunService")

local Map = require(script.Parent.Map)
local Hub = require(script.Parent.Hub)
local Types = require(script.Parent.Parent.Types)

export type AreaId = Types.AreaId
export type Gate = { id: string, name: string, kind: "Station" | "Hatch", at: Vector3 }
export type Area = {
	id: AreaId,
	displayName: string,
	districts: { string },
	rect: Map.Rect?,
	gates: { Gate },
	shelter: Vector3?,
	placeId: number?,
}

local function station(id: string): Gate
	return { id = id, name = `{id} station`, kind = "Station", at = Map.METRO.stations[id] }
end

local function hatch(id: string, name: string, at: Vector3): Gate
	return { id = id, name = name, kind = "Hatch", at = at }
end

local LIST: { [AreaId]: Area } = {
	Hub = {
		id = "Hub",
		displayName = "The Undercroft",
		districts = {},
		gates = {},
		placeId = 108937878322735, -- the game's root place: everyone joins here
	},
	North = {
		id = "North",
		displayName = "The North",
		districts = { "Ridge", "Reservoir", "Financial", "RailYard" },
		rect = { x0 = -7168, z0 = -7168, x1 = 7168, z1 = -1024 },
		gates = {
			station("Uptown"),
			-- the North is 4 km across: hatches at its far ends so nobody walks it twice
			hatch("RailYardHatch", "Rail Yard hatch", Vector3.new(5000, 0, -3600)),
			hatch("RadioTowerHatch", "Radio Tower hatch", Vector3.new(-5300, 0, -3900)),
		},
		shelter = Map.SITES.Shelter.position, -- by Uptown station, clear of the mall
		placeId = 140179572641435,
	},
	Suburbs = {
		id = "Suburbs",
		displayName = "The Suburbs",
		districts = { "Suburbs" },
		rect = { x0 = -7168, z0 = -1024, x1 = -3072, z1 = 7168 },
		gates = {
			station("Haven"),
			hatch("HavenHatch", "Haven hatch", Map.SITES.Haven.position + Hub.SURFACE_HATCH),
		},
		shelter = Map.SITES.Haven.position,
		placeId = 98189781351839,
	},
	SouthEast = {
		id = "SouthEast",
		displayName = "The South-east",
		districts = { "Downtown", "Hospital", "Contested", "Industrial", "Port" },
		rect = { x0 = -3072, z0 = -1024, x1 = 7168, z1 = 7168 },
		gates = { station("Central"), station("Eastside"), station("Medical") },
		shelter = Map.SITES.Clinic.position,
		placeId = 122622400293596,
	},
}

local BY_DISTRICT: { [string]: AreaId } = {}
local BY_PLACE: { [number]: AreaId } = {}
for id, area in LIST do
	for _, district in area.districts do
		BY_DISTRICT[district] = id
	end
	if area.placeId then
		BY_PLACE[area.placeId] = id
	end
end

local Areas = {}

Areas.LIST = LIST
-- The "Aftergrowth test" game every place belongs to: Studio tests of its published places can
-- teleport between them (Util/Travel.canTeleport); a local file can't.
Areas.UNIVERSE_ID = 10774291668
Areas.SURFACE = table.freeze({ "North", "Suburbs", "SouthEast" } :: { AreaId })

-- The area a surface position is in (by its district), or nil off the districts.
function Areas.areaAt(position: Vector3): AreaId?
	local district = Map.districtAt(position.X, position.Z)
	return if district then BY_DISTRICT[district.id] else nil
end

function Areas.contains(area: AreaId, position: Vector3): boolean
	return Areas.areaAt(position) == area
end

-- The area this server holds: the place it runs in, or in Studio (no real places) Map.AREA.
function Areas.current(): AreaId
	if RunService:IsStudio() then
		return Map.AREA
	end
	return BY_PLACE[game.PlaceId] or "Hub"
end

-- How far past its border an area keeps what was built: things standing on the line stay (the
-- border's berm hides them), and nothing is cut in half right at the edge.
Areas.CROP_MARGIN = 100

-- Whether a built thing at `position` belongs in `area`'s place (MapService crops the world to it).
function Areas.keeps(area: AreaId): (position: Vector3) -> boolean
	local rect = LIST[area].rect
	local m = Areas.CROP_MARGIN
	return function(position: Vector3): boolean
		return rect ~= nil
			and position.X >= rect.x0 - m
			and position.X < rect.x1 + m
			and position.Z >= rect.z0 - m
			and position.Z < rect.z1 + m
	end
end

-- Whether something at `position` runs in this server: the dev range runs everything it has; the
-- world's places run only what's in their own area.
function Areas.isHere(position: Vector3): boolean
	return Map.WORLD ~= "Greybox" or Areas.contains(Areas.current(), position)
end

function Areas.placeIdOf(area: AreaId): number?
	return LIST[area].placeId
end

return table.freeze(Areas)
