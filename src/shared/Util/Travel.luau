--!strict
-- Travel between the places (pure): where an arriving player is put, who leaves together, the
-- nearest station (docs/superpowers/specs/2026-11-27-world-split-design.md). TravelService and the
-- arriving server act on these.

local Areas = require(script.Parent.Parent.Config.Areas)
local Hub = require(script.Parent.Parent.Config.Hub)
local Map = require(script.Parent.Parent.Config.Map)
local Types = require(script.Parent.Parent.Types)

type AreaId = Types.AreaId

export type Arrival = { kind: "Gate" | "Logout" | "Main", at: Vector3 }

local Travel = {}

-- How long a travel record (written by the server before a teleport) stays good: a teleport that
-- lands later than this was a different trip.
Travel.RECORD_SECONDS = 300
-- How long a train waits on the platform after its first rider boards, and a gate after its first.
Travel.DEPART_SECONDS = 10
Travel.GATE_SECONDS = 4

-- Where a player arriving in `area` goes: the gate their fresh travel record names, else the spot
-- they logged out at if it's in this area (a trip with no gate is a rejoin going back there), else
-- the area's main station.
function Travel.arrival(
	area: AreaId,
	record: Types.TravelRecord?,
	logout: Types.Logout?,
	now: number
): Arrival
	local def = Areas.LIST[area]
	local main = def.gates[1]
	local mainAt = if main then main.at else (def.shelter or Vector3.zero)
	if record and record.area == area and record.gate and now - record.at <= Travel.RECORD_SECONDS then
		for _, gate in def.gates do
			if gate.id == record.gate then
				return { kind = "Gate", at = gate.at }
			end
		end
	end
	if logout then
		local at = Vector3.new(logout.x, logout.y, logout.z)
		-- a spot saved before areas existed carries none: read it from where it is
		if (logout.area or Areas.areaAt(at)) == area then
			return { kind = "Logout", at = at }
		end
	end
	return { kind = "Main", at = mainAt }
end

-- Who leaves together: everyone boarding the same area's train, one group per area, leaving out
-- anyone `stillThere` says has walked off (or died) since boarding.
function Travel.depart(
	boarders: { [Player]: AreaId },
	stillThere: ((Player) -> boolean)?
): { [AreaId]: { Player } }
	local groups: { [AreaId]: { Player } } = {}
	for player, area in boarders do
		if stillThere and not stillThere(player) then
			continue
		end
		local group = groups[area]
		if group == nil then
			group = {}
			groups[area] = group
		end
		table.insert(group, player)
	end
	return groups
end

-- Whether a player spawning in `area` with this travel record has just come home on a train.
function Travel.cameHome(area: AreaId, record: Types.TravelRecord?): boolean
	return area == "Hub" and record ~= nil and record.area == "Hub"
end

-- What a player leaving the server is doing: travelling (a train or a gate) is never a combat-log.
function Travel.leaveKind(travelling: boolean, inCombat: boolean): "Travel" | "CombatLog" | "Quit"
	if travelling then
		return "Travel"
	end
	return if inCombat then "CombatLog" else "Quit"
end

-- Whether a trip can really teleport: always on a live server; in Studio only in a test of one of
-- the game's own published places (Roblox runs the destination as a new test server), never from
-- a local file.
function Travel.canTeleport(isStudio: boolean, gameId: number): boolean
	return not isStudio or gameId == Areas.UNIVERSE_ID
end

export type Departures = { title: string, stops: { string } }

-- What the station's departures board lists: each surface area and every stop the board's menu
-- offers there, in the menu's order.
function Travel.departures(): { Departures }
	local rows = {}
	for _, area in Areas.SURFACE do
		local def = Areas.LIST[area]
		local stops = {}
		for _, gate in def.gates do
			table.insert(stops, gate.name)
		end
		table.insert(rows, { title = string.upper(def.displayName), stops = stops })
	end
	return rows
end

-- Whether a client's choice on the platform's board is a real trip: up to a surface area, to one
-- of its own gates (or its main station when none is named).
function Travel.validBoard(area: string, gate: string?): boolean
	local def = Areas.LIST[area]
	if def == nil or def.rect == nil then
		return false
	end
	if gate == nil then
		return true
	end
	for _, g in def.gates do
		if g.id == gate then
			return true
		end
	end
	return false
end

-- Where a marker for `target` points from `me` in `current`, and what it says: straight at it in
-- the same area; else the train board (from the Undercroft) or the nearest station (from an area),
-- naming where it leads. `targetArea` when the target's area isn't its position's (a giver: the hub).
function Travel.waypoint(
	current: AreaId,
	me: Vector3,
	target: Vector3,
	targetArea: AreaId?
): (Vector3, string?)
	local area = targetArea or Areas.areaAt(target)
	if area == nil or area == current then
		return target, nil
	end
	local name = string.upper(Areas.LIST[area].displayName)
	if current == "Hub" then
		return Hub.ORIGIN + Hub.BOARD, `TRAIN TO {name}`
	end
	local gate = Travel.nearestStation(current, me)
	if gate == nil then
		return target, nil
	end
	local via = if area == "Hub" then `TRAIN TO {name}` else `VIA THE UNDERCROFT TO {name}`
	return gate.at, `{string.upper(gate.name)} · {via}`
end

-- Whether a teleport that failed this way (Enum.TeleportResult name) is worth trying again: a busy
-- or full server may clear; not being allowed, a missing place or one already under way won't.
function Travel.retryable(result: string): boolean
	return result == "Failure" or result == "Flooded" or result == "GameFull" or result == "GameEnded"
end

-- Quest zones that sit inside a bigger site (MapService/Sites names them apart).
local ZONE_SITES: { [string]: string } = { ScavCamp = "FuelDepot", HospitalAnnex = "HospitalMain" }

-- Where a quest zone is, from anywhere in the game: its site, the site it's part of, or the middle
-- of the district it names (quest markers across places, where the zone itself isn't built).
function Travel.zoneTarget(zone: string): Vector3?
	local site = Map.SITES[zone] or Map.SITES[ZONE_SITES[zone] or ""]
	if site then
		return site.position
	end
	for _, district in Map.DISTRICTS do
		if district.id == zone then
			local r = district.rect
			return Vector3.new((r.x0 + r.x1) / 2, 0, (r.z0 + r.z1) / 2)
		end
	end
	return nil
end

-- The station closest to `position` in `area` (along the ground), or nil for the hub. Hatches bring
-- players in, but only a station has a train home.
function Travel.nearestStation(area: AreaId, position: Vector3): Areas.Gate?
	local best: Areas.Gate? = nil
	local bestDistance = math.huge
	for _, gate in Areas.LIST[area].gates do
		if gate.kind ~= "Station" then
			continue
		end
		local offset = gate.at - position
		local distance = offset.X * offset.X + offset.Z * offset.Z
		if distance < bestDistance then
			best, bestDistance = gate, distance
		end
	end
	return best
end

-- Whether quitting keeps your place out there. Only the Undercroft lets go of it: a safehouse in a
-- zone is still in the zone, or quitting inside one would be a free way home (trains only).
function Travel.quitKeepsPlace(area: AreaId?, safe: boolean): boolean
	return not safe or (area ~= nil and area ~= "Hub")
end

return table.freeze(Travel)
