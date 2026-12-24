--!strict
-- Turns Config/SuburbsZone into ground heights, houses, garages and walking times. Pure: the grey
-- blockout, the terrain and the specs all read the zone through here, so they can't disagree.

local Zone = require(script.Parent.Parent.Config.SuburbsZone)

export type Path = Zone.Path

export type Lot = {
	name: string,
	kind: string, -- Log | Dacha
	at: Vector2, -- the middle of the house
	facing: Vector2, -- from the house to its lane
	size: Vector3, -- the house: along the lane, eaves height, back from it
	plot: Vector2, -- along the lane, back from it
	open: boolean, -- you can go in
	shed: Vector2,
}
export type Cell = {
	row: string,
	kind: string,
	at: Vector2,
	facing: number, -- 1 its door is on the south side, -1 on the north
	size: Vector3,
	open: boolean, -- open, with an inspection pit
	burned: boolean,
}

local ZoneLayout = {}

local function v(x: number, z: number): Vector2
	return Vector2.new(x, z)
end

-- How far a spot is from a line of points, and how far along it the nearest place is.
function ZoneLayout.toPath(points: { Vector2 }, spot: Vector2): (number, number)
	local best, along, walked = math.huge, 0, 0
	for i = 1, #points - 1 do
		local a, way = points[i], points[i + 1] - points[i]
		local long = way.Magnitude
		local t = math.clamp((spot - a):Dot(way) / (long * long), 0, 1)
		local off = (a + way * t - spot).Magnitude
		if off < best then
			best, along = off, walked + t * long
		end
		walked += long
	end
	return best, along
end

function ZoneLayout.length(points: { Vector2 }): number
	local sum = 0
	for i = 1, #points - 1 do
		sum += (points[i + 1] - points[i]).Magnitude
	end
	return sum
end

-- The place `along` studs down a line, and the way it runs there.
function ZoneLayout.pointAt(points: { Vector2 }, along: number): (Vector2, Vector2)
	local left = math.max(along, 0)
	for i = 1, #points - 1 do
		local way = points[i + 1] - points[i]
		if left <= way.Magnitude or i == #points - 1 then
			return points[i] + way.Unit * math.min(left, way.Magnitude), way.Unit
		end
		left -= way.Magnitude
	end
	return points[1], Vector2.xAxis
end

function ZoneLayout.path(name: string): Zone.Path
	for _, path in Zone.PATHS do
		if path.name == name then
			return path
		end
	end
	error(`the zone has no path called {name}`, 2)
end

local function smooth(t: number): number
	local c = math.clamp(t, 0, 1)
	return c * c * (3 - 2 * c)
end

local GARAGES = Zone.GARAGES
-- 1 on the levelled ground of the cooperative, fading out over 40 studs.
local function levelled(x: number, z: number): number
	local dx = math.max(GARAGES.low.X - x, 0, x - GARAGES.high.X)
	local dz = math.max(GARAGES.low.Y - z, 0, z - GARAGES.high.Y)
	return 1 - smooth(math.sqrt(dx * dx + dz * dz) / 40)
end

-- How far a spot is from the pond's middle, counted so that its shore comes out uneven.
function ZoneLayout.toPond(x: number, z: number): number
	local bend = math.noise(x / 44, z / 44, 71.7) * 22 + math.noise(x / 13, z / 13, 73.1) * 4
	return (v(x, z) - Zone.POND.at).Magnitude + bend
end

-- The ground's height before the freight spur's bed is cut into it.
local function before(x: number, z: number): number
	local spot = v(x, z)
	local y = math.noise(x / 210, z / 210, 4.7) * 3.4 + math.noise(x / 60, z / 60, 9.1) * 0.7
	for _, hill in Zone.HILLS do
		y += hill.height * smooth(1 - (spot - hill.at).Magnitude / hill.radius)
	end
	y *= 1 - levelled(x, z)
	local ravine = Zone.RAVINE
	local off = ZoneLayout.toPath(ravine.points, spot)
	y -= (ravine.depth + y) * (1 - smooth((off - ravine.floor) / ravine.side))
	local pond = Zone.POND
	y = math.min(
		y,
		y
			+ (-pond.depth - y)
				* (1 - smooth((ZoneLayout.toPond(x, z) - pond.radius * 0.55) / (pond.radius * 0.6)))
	)
	local rim = math.abs(ZoneLayout.toPond(x, z) - pond.radius * 1.2)
	if rim < 40 then
		y = math.max(y, pond.dam - math.max(rim - 4, 0) / 1.9)
	end
	for _, name in { "Farm Road", "Crossing Road" } do -- the two roads ford the stream on a low causeway
		local road = ZoneLayout.path(name)
		if off < ravine.floor + ravine.side then
			local across = ZoneLayout.toPath(road.points, spot)
			local ford = -5.5 * (1 - smooth((off - 4) / (ravine.side + 4)))
			local held = 1 - smooth((off - ravine.floor - ravine.side + 14) / 14) -- and meet the land with no step
			y += (ford - y) * (1 - smooth((across - road.width / 2 - 3) / 14)) * held
		end
	end
	local bank = Zone.BANK
	local half = bank.half
	for _, shoulder in bank.shoulders do
		if (z - Zone.RAIL_Z) * shoulder.side > 0 then
			local out = math.max(shoulder.from - x, 0, x - shoulder.to)
			half = math.max(half, bank.half + (shoulder.half - bank.half) * (1 - smooth(out / 24)))
		end
	end
	local up = bank.height - math.max(math.abs(z - Zone.RAIL_Z) - half, 0) / bank.slope
	for _, name in { "Halt Lane", "Crossing Road" } do -- the lanes climb to the rails on ramps
		local lane = ZoneLayout.path(name)
		local across = ZoneLayout.toPath(lane.points, spot)
		local ramp = bank.height - math.max(math.abs(z - Zone.RAIL_Z) - bank.half, 0) / 6
		up = math.max(up, ramp - math.max(across - lane.width / 2 - 2, 0) / bank.slope)
	end
	return math.max(y, up)
end

local SPUR, STEP, EVEN = ZoneLayout.path("Spur"), 10, 11
local offRavine = Zone.RAVINE.floor + Zone.RAVINE.side
local bed: { number } = {} -- the spur's height every STEP studs: the lie of the land, evened out
do
	local long = ZoneLayout.length(SPUR.points)
	local raw: { number | false } = {}
	for i = 0, math.ceil(long / STEP) do
		local at = ZoneLayout.pointAt(SPUR.points, i * STEP)
		local dip = ZoneLayout.toPath(Zone.RAVINE.points, at) < offRavine + 6
		raw[i + 1] = if dip then false else before(at.X, at.Y)
	end
	for i = 1, #raw do
		local sum, n = 0, 0
		for k = i - EVEN, i + EVEN do
			local y = raw[math.clamp(k, 1, #raw)]
			if typeof(y) == "number" then
				sum, n = sum + y, n + 1
			end
		end
		bed[i] = sum / n
	end
	for i = 1, 4 * EVEN do -- it leaves the bank level with the line
		bed[i] = Zone.BANK.height + (bed[i] - Zone.BANK.height) * smooth((i - 1) / (4 * EVEN))
	end
end

-- The freight spur's height, `along` studs down it.
function ZoneLayout.railHeight(along: number): number
	local at = math.clamp(along / STEP, 0, #bed - 1)
	local i = math.floor(at)
	return bed[i + 1] + ((bed[i + 2] or bed[i + 1]) - bed[i + 1]) * (at - i)
end

-- The ground's height, in studs.
function ZoneLayout.height(x: number, z: number): number
	local y = before(x, z)
	if x > 820 and z < Zone.RAIL_Z + 20 then
		local spot = v(x, z)
		local off, along = ZoneLayout.toPath(SPUR.points, spot)
		local gorge = ZoneLayout.toPath(Zone.RAVINE.points, spot)
		if off < 24 and gorge > offRavine - 8 then -- a bridge carries it over the ravine
			local near = (1 - smooth((off - 8) / 16)) * smooth((gorge - offRavine + 8) / 8)
			y += (ZoneLayout.railHeight(along) - y) * near
		end
	end
	return y
end

-- Is this point under the ground? The bank is open where the culvert goes through.
function ZoneLayout.solid(x: number, y: number, z: number): boolean
	local culvert, floor = Zone.CULVERT, -Zone.RAVINE.depth
	if math.abs(x - culvert.x) < culvert.half and y > floor and y < floor + culvert.height then
		return false
	end
	return y < ZoneLayout.height(x, z)
end

-- A house may not stand on another lane, in the ravine or on the bank.
local function clear(at: Vector2, half: number, lane: string): boolean
	for _, path in Zone.PATHS do
		local room = half + path.width / 2 + (if path.name == lane then 2 else 6)
		if ZoneLayout.toPath(path.points, at) < room then
			return false
		end
	end
	local ravine = Zone.RAVINE
	if ZoneLayout.toPath(ravine.points, at) < half + ravine.floor + ravine.side then
		return false
	end
	if math.abs(at.Y - Zone.RAIL_Z) < half + Zone.BANK.half + Zone.BANK.height * Zone.BANK.slope then
		return false
	end
	for _, name in { "GasPoint", "Halt", "Pond" } do
		for _, poi in Zone.POIS do
			if poi.name == name and (poi.at - at).Magnitude < 44 + half then
				return false
			end
		end
	end
	return levelled(at.X, at.Y) < 0.6
end

-- The houses down each lane, in the order you pass them. Two in three can be entered.
local function layLots(): { Lot }
	local lots: { Lot } = {}
	for _, plan in Zone.PLOTS do
		local lane = ZoneLayout.path(plan.lane)
		local random = Random.new(plan.seed)
		local long = ZoneLayout.length(lane.points)
		for side = -1, 1, 2 do
			local n = 0
			local along = plan.pitch * (if side == 1 then 0.6 else 0.85)
			while along < long - plan.pitch * 0.35 do
				local at, way = ZoneLayout.pointAt(lane.points, along + random:NextNumber(-5, 5))
				local out = v(-way.Y, way.X) * side
				local big = plan.kind == "Log"
				local size = if big
					then Vector3.new(random:NextInteger(22, 27), 12, random:NextInteger(31, 38))
					else Vector3.new(random:NextInteger(15, 20), 9, random:NextInteger(17, 23))
				local back = lane.width / 2
					+ size.Z / 2
					+ random:NextNumber(if big then 7 else 12, if big then 13 else 30)
				local house = at + out * back
				local shed = at + out * (lane.width / 2 + plan.deep - 14) + way * random:NextNumber(-18, 18)
				local fits = random:NextNumber() >= plan.empty
					and clear(house, math.max(size.X, size.Z) / 2, plan.lane)
				for _, other in lots do
					fits = fits and (other.at - house).Magnitude > 48
				end
				local low, high = math.huge, -math.huge
				for turn = 0, 3 do -- nobody builds on the side of the railway's bank
					local x, y = if turn % 2 == 0 then 0.5 else -0.5, if turn < 2 then 0.5 else -0.5
					local corner = house + way * size.X * x + out * size.Z * y
					local lie = ZoneLayout.height(corner.X, corner.Y)
					low, high = math.min(low, lie), math.max(high, lie)
				end
				fits = fits and high - low < 3.5
				if fits then
					n += 1
					table.insert(lots, {
						name = `{plan.lane} {if side == 1 then n * 2 else n * 2 - 1}`,
						kind = plan.kind,
						at = house,
						facing = -out,
						size = size,
						plot = v(plan.pitch - 4, plan.deep),
						open = n % 3 ~= 0,
						shed = shed,
					})
				end
				along += plan.pitch
			end
		end
	end
	return lots
end

local laidLots: { Lot }?
function ZoneLayout.lots(): { Lot } -- worked out once
	local lots = laidLots or table.freeze(layLots())
	laidLots = lots
	return lots
end

-- Full-grown trees in the belts, uneven in spacing and size, off every lane, house and the rails.
function ZoneLayout.trees(): { { at: Vector2, height: number } }
	local trees: { { at: Vector2, height: number } } = {}
	local random = Random.new(41)
	local lots = ZoneLayout.lots()
	for _, belt in Zone.BELTS do
		local way = belt.to - belt.from
		local out = v(-way.Y, way.X).Unit
		for _ = 1, math.floor(way.Magnitude * belt.wide / 700) + 3 do
			local at = belt.from + way * random:NextNumber() + out * random:NextNumber(-0.5, 0.5) * belt.wide
			local fits = levelled(at.X, at.Y) < 0.9 and math.abs(at.Y - Zone.RAIL_Z) > 38
			for _, path in Zone.PATHS do
				fits = fits and ZoneLayout.toPath(path.points, at) > path.width / 2 + 5
			end
			for _, lot in lots do
				fits = fits and (lot.at - at).Magnitude > 26
			end
			for _, mark in Zone.LANDMARKS do
				fits = fits and (mark.at - at).Magnitude > 40
			end
			for _, tree in trees do
				fits = fits and (tree.at - at).Magnitude > 9
			end
			if fits then
				table.insert(trees, { at = at, height = random:NextNumber(22, 42) })
			end
		end
	end
	return trees
end

-- Every garage. About one in eight stands open; the burned row's middle is a gap.
local function layCells(): { Cell }
	local cells: { Cell } = {}
	local cell = Zone.CELL
	local random = Random.new(29)
	for _, row in GARAGES.rows do
		for n = 0, math.floor((row.to - row.from) / cell.wide) - 1 do
			local x = row.from + (n + 0.5) * cell.wide
			local through = false
			for _, gap in row.gaps do
				through = through or math.abs(x - gap) < 13
			end
			if not through then
				for back = 0, if row.double then 1 else 0 do
					local facing = if row.double then (if back == 0 then -1 else 1) else row.faces
					local burned = row.burned == true and x > 400 and x < 640
					local tall = if row.kind == "Workshop"
						then cell.workshop
						elseif row.kind == "Metal" then cell.tall - 1.2 - random:NextInteger(0, 2) * 0.4
						else cell.tall + (if random:NextNumber() < 0.12 then 2 else 0)
					table.insert(cells, {
						row = row.name,
						kind = row.kind :: string,
						at = v(x, row.z + cell.deep * (back + 0.5)),
						facing = facing,
						size = Vector3.new(cell.wide, tall, cell.deep),
						open = burned or random:NextNumber() < 0.13,
						burned = burned,
					})
				end
			end
		end
	end
	return cells
end

local laidCells: { Cell }?
function ZoneLayout.cells(): { Cell } -- worked out once
	local cells = laidCells or table.freeze(layCells())
	laidCells = cells
	return cells
end

-- Everything a player can search, as spots on the map.
function ZoneLayout.searches(): { Vector2 }
	local spots: { Vector2 } = {}
	for _, lot in ZoneLayout.lots() do
		if lot.open then
			table.insert(spots, lot.at)
		end
	end
	for _, cell in ZoneLayout.cells() do
		if cell.open then
			table.insert(spots, cell.at)
		end
	end
	for _, wreck in Zone.WRECKS do
		if wreck.search then
			table.insert(spots, wreck.at)
		end
	end
	for _, poi in Zone.POIS do
		if poi.size == "Minor" then
			table.insert(spots, poi.at)
		end
	end
	return spots
end

return ZoneLayout
