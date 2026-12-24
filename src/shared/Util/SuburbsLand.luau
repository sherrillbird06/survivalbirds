--!strict
-- The Suburbs' ground: which houses stand on the log-house lanes, how high the ground is under everything, and
-- what it is made of. Pure; Util/SuburbsPiece puts the buildings on it, scripts/studio/export_ground.luau hands
-- it to Blender for sculpting. Change a height, a plot or a pad here and the ground must be sculpted again.

local Zone = require(script.Parent.Parent.Config.SuburbsZone)
local Layout = require(script.Parent.ZoneLayout)

export type House = {
	kit: string, -- A to H, one plan each; Burned and Shop stand only once
	name: string,
	lane: string,
	first: boolean, -- on the first street, as the owner approved it
	frame: CFrame, -- at the middle of its foot, looking at the lane
	size: Vector2,
	porch: number, -- the side its porch is on: 1 right of where it looks, -1 left
	open: boolean,
}
export type Pad = { frame: CFrame, size: Vector2, room: Vector2, ease: number }
-- level ground, `room` studs past the walls, sloping off over `ease` more

local SuburbsLand = {}

SuburbsLand.FIRST = 470 -- studs along Garden Lane where the first street starts: the corner by the well
SuburbsLand.FENCE = 14.5 -- studs from the middle of the lane
SuburbsLand.PIPE = 12.4 -- the gas pipe, on the north side, clear of the wheels
SuburbsLand.STRIP = 0.9 -- bare ground each side of the pipe
SuburbsLand.APRON = 4 -- studs of paving in front of a garage door

local KITS: { [string]: { size: Vector2, porch: number } } = {
	A = { size = Vector2.new(22, 32), porch = -1 },
	B = { size = Vector2.new(25, 35), porch = 1 },
	C = { size = Vector2.new(22, 34), porch = -1 },
	D = { size = Vector2.new(20, 32), porch = 1 },
	E = { size = Vector2.new(27, 36), porch = -1 },
	F = { size = Vector2.new(24, 33), porch = -1 },
	G = { size = Vector2.new(21, 35), porch = 1 },
	H = { size = Vector2.new(26, 34), porch = 1 },
	Burned = { size = Vector2.new(22, 32), porch = 1 },
	Shop = { size = Vector2.new(24, 30), porch = 1 },
}
SuburbsLand.KITS = table.freeze(KITS)
local FIRST_ORDER = { "A", "B", "C", "A", "C", "B" }
local ORDER = { "D", "F", "B", "E", "G", "A", "H", "C" }
SuburbsLand.BURNED = "Field Lane 7" -- the plot whose house burned down

local function flat(at: Vector2, y: number, way: Vector2): CFrame
	return CFrame.lookAlong(Vector3.new(at.X, y, at.Y), Vector3.new(way.X, 0, way.Y))
end

local function smooth(t: number): number
	local c = math.clamp(t, 0, 1)
	return c * c * (3 - 2 * c)
end

-- A house on its plot, back from the fence.
local function settle(lot: Layout.Lot, lane: Layout.Path, letter: string, first: boolean): House
	local kit = KITS[letter]
	local off = Layout.toPath(lane.points, lot.at)
	local back = math.max(off, SuburbsLand.FENCE + 3.5 + kit.size.Y / 2)
	local at = lot.at - lot.facing * (back - off)
	return {
		kit = letter,
		name = lot.name,
		lane = lane.name,
		first = first,
		frame = flat(at, Layout.height(at.X, at.Y), lot.facing),
		size = kit.size,
		porch = kit.porch,
		open = lot.open,
	}
end

local houses: { House } = {} -- the first street's come first: what stands in each goes by its place here
local special: { House } = {}
local dachas: { House } = {}
do
	local later: { House } = {}
	for _, lot in Layout.lots() do
		local lane = Layout.path(string.match(lot.name, "^(.+) %d+$") :: string)
		if lot.kind == "Dacha" then
			table.insert(dachas, {
				kit = "Dacha",
				name = lot.name,
				lane = lane.name,
				first = false,
				frame = flat(lot.at, Layout.height(lot.at.X, lot.at.Y), lot.facing),
				size = Vector2.new(lot.size.X, lot.size.Z),
				porch = 0,
				open = lot.open,
			})
			continue
		end
		local _, along = Layout.toPath(lane.points, lot.at)
		if lane.name == "Garden Lane" and along >= SuburbsLand.FIRST then
			table.insert(houses, settle(lot, lane, FIRST_ORDER[#houses % #FIRST_ORDER + 1], true))
		elseif lot.name == SuburbsLand.BURNED then
			table.insert(special, settle(lot, lane, "Burned", false))
		else
			table.insert(later, settle(lot, lane, ORDER[#later % #ORDER + 1], false))
		end
	end
	table.move(later, 1, #later, #houses + 1, houses)
	for _, poi in Zone.POIS do
		if poi.name == "Shop" then -- it opens straight onto Field Lane, with no fence
			local off, along = Layout.toPath(Layout.path("Field Lane").points, poi.at)
			local front = Layout.pointAt(Layout.path("Field Lane").points, along)
			local kit = KITS.Shop
			table.insert(special, {
				kit = "Shop",
				name = "Shop",
				lane = "Field Lane",
				first = false,
				frame = flat(poi.at, Layout.height(poi.at.X, poi.at.Y), (front - poi.at) / off),
				size = kit.size,
				porch = kit.porch,
				open = true,
			})
		end
	end
end
SuburbsLand.HOUSES = table.freeze(houses)
SuburbsLand.SPECIAL = table.freeze(special) -- the burned house and the shop
SuburbsLand.DACHAS = table.freeze(dachas)

-- Level ground: under every house, and where the zone's other buildings go.
local EASE = 9
local pads: { Pad } = {}
for _, list in { houses, special } do
	for _, house in list do -- the porch and its steps too
		table.insert(pads, { frame = house.frame, size = house.size, room = Vector2.new(9, 1), ease = EASE })
	end
end
for _, dacha in dachas do
	table.insert(pads, { frame = dacha.frame, size = dacha.size, room = Vector2.new(2, 5), ease = EASE })
end
local function pad(x: number, z: number, wide: number, deep: number, y: number?, ease: number?)
	table.insert(pads, {
		frame = CFrame.new(x, y or Layout.height(x, z), z),
		size = Vector2.new(wide, deep),
		room = Vector2.one * 2,
		ease = ease or EASE,
	})
end
pad(60, -520, 34, 28) -- the gas point
pad(-640, -790, 30, 44) -- the chapel
pad(880, 222, 16, 14, Zone.BANK.height, 20) -- the crossing keeper's hut, level with the rails
pad(-1060, 330, 14, 14) -- the hunters' hide
pad(-520, 760, 26, 22) -- the bath house
pad(470, 800, 88, 56) -- the greenhouses
pad(880, 900, 112, 72) -- the bus loop
pad(800, -930, 180, 120) -- the farm's yard
SuburbsLand.PADS = table.freeze(pads)

-- What stands near a spot, by 64-stud square, so that a lookup passes over the rest.
local SQUARE = 64
local function index<T>(list: { T }, shape: (T) -> (CFrame, Vector2, number)): (number, number) -> { T }
	local squares: { [number]: { T } } = {}
	for _, item in list do
		local frame, size, room = shape(item)
		local reach = size.Magnitude / 2 + room
		for ix = (frame.X - reach) // SQUARE, (frame.X + reach) // SQUARE do
			for iz = (frame.Z - reach) // SQUARE, (frame.Z + reach) // SQUARE do
				local key = ix * 4096 + iz
				squares[key] = squares[key] or {}
				table.insert(squares[key], item)
			end
		end
	end
	local none: { T } = {}
	return function(x, z)
		return squares[x // SQUARE * 4096 + z // SQUARE] or none
	end
end
local padsBy = index(pads, function(item: Pad)
	return item.frame, item.size, item.room.Magnitude + item.ease
end)

-- How far the ground is dug out under an open garage's inspection pit, and how far out from the pit's
-- middle: 3 studs past its walls, because ground cells are 4 studs wide and slope between.
SuburbsLand.PIT = 9
SuburbsLand.PIT_REACH = Vector2.new(4.8, 9.2)
local pits: { Vector2 } = {}
for _, cell in Layout.cells() do
	if cell.open then -- the pit's middle is 11 studs in from the door
		table.insert(pits, cell.at - Vector2.new(0, cell.facing * (11 - Zone.CELL.deep / 2)))
	end
end

-- The ground, levelled under each building so none hangs off a slope.
function SuburbsLand.height(x: number, z: number): number
	local y = Layout.height(x, z)
	if math.abs(z - Zone.RAIL_Z) < 4 then
		return y - 1 -- the track lies in a bed of stones of its own
	end
	for _, item in padsBy(x, z) do
		local spot = item.frame:PointToObjectSpace(Vector3.new(x, item.frame.Y, z))
		local dx = math.max(math.abs(spot.X) - item.size.X / 2 - item.room.X, 0)
		local dz = math.max(math.abs(spot.Z) - item.size.Y / 2 - item.room.Y, 0)
		local near = 1 - smooth(math.sqrt(dx * dx + dz * dz) / item.ease)
		y += (item.frame.Y - y) * near
	end
	if x > Zone.GARAGES.low.X and z < Zone.GARAGES.high.Y then
		for _, pit in pits do
			if
				math.abs(x - pit.X) < SuburbsLand.PIT_REACH.X
				and math.abs(z - pit.Y) < SuburbsLand.PIT_REACH.Y
			then
				return y - SuburbsLand.PIT
			end
		end
	end
	return y
end

-- Each garage's floor and step, on flat ground: cinder's base material stands up to 0.8 studs in lumps.
-- By row, then by place along it, so a lookup stays quick.
type Row = { low: number, high: number, from: number, cells: { [number]: boolean } }
local rows: { [string]: Row } = {}
for _, cell in Layout.cells() do
	local key = `{cell.at.Y},{cell.facing}` -- two rows may stand in line and open opposite ways
	local reach = Zone.CELL.deep / 2 + 1
	local step = cell.facing * (SuburbsLand.APRON - 1)
	local row = rows[key]
		or {
			low = cell.at.Y - reach + math.min(step, 0),
			high = cell.at.Y + reach + math.max(step, 0),
			from = cell.at.X,
			cells = {},
		}
	row.cells[math.round((cell.at.X - row.from) / Zone.CELL.wide)] = true
	rows[key] = row
end

-- Studs either side of a lane's middle that wheels and feet kept bare; weeds have closed in on the rest.
SuburbsLand.WORN = 5.6

-- The old vegetable beds behind the houses: long strips of dug soil, a step apart. The first street's grew over.
export type Beds = { at: Vector2, way: Vector2, size: Vector2 } -- `way` is the way the strips run
SuburbsLand.BED_PITCH = 5.2
local beds: { Beds } = {}
local dug = Random.new(37)
for i, lot in Layout.lots() do
	local fresh = Layout.toPath(Zone.RAVINE.points, lot.at) > 60 and math.abs(lot.at.Y - Zone.RAIL_Z) > 70
	local home: House?
	for _, list in { houses, special } do
		for _, house in list do
			home = if house.name == lot.name then house else home
		end
	end
	fresh = fresh and not (home and home.first)
	if fresh then
		local size = Vector2.new(
			lot.plot.X * dug:NextNumber(0.3, 0.7),
			(if lot.kind == "Log" then 22 else 28) * dug:NextNumber(0.6, 1.15)
		)
		local side = Vector2.new(-lot.facing.Y, lot.facing.X)
		local spare = (lot.plot.X * 0.75 - size.X) / 2
		local at = lot.at
			- lot.facing * (lot.size.Z / 2 + 7 + size.Y / 2)
			+ side * dug:NextNumber(-spare, spare)
		if home then -- the shed and its woodpile keep the corner behind the porch's other side
			size = size:Min(Vector2.new(24, 30))
			local spot = home.frame * Vector3.new(home.porch * 9, 0, home.size.Y / 2 + 12 + size.Y / 2)
			at = Vector2.new(spot.X, spot.Z)
		end
		for _, path in Zone.PATHS do
			fresh = fresh and Layout.toPath(path.points, at) > size.X / 2 + path.width / 2
		end
		for _, other in pads do
			local spot = Vector2.new(other.frame.X, other.frame.Z)
			fresh = fresh and (spot - at).Magnitude > other.size.Y / 2 + size.Y / 2 + 2
		end
		if fresh and i % 3 == 0 then -- some run along the lane instead
			table.insert(beds, { at = at, way = side, size = Vector2.new(size.Y, size.X) })
		elseif fresh then
			table.insert(beds, { at = at, way = lot.facing, size = size })
		end
	end
end
SuburbsLand.BEDS = table.freeze(beds)

-- Fields that were ploughed for years, by the way their furrows run.
export type Field = { low: Vector2, high: Vector2, way: Vector2 }
SuburbsLand.FIELDS = table.freeze({
	{ low = Vector2.new(140, -1080), high = Vector2.new(690, -880), way = Vector2.new(0.98, 0.2) },
	{ low = Vector2.new(-1200, 380), high = Vector2.new(-960, 1000), way = Vector2.new(0.1, 0.995) },
	{ low = Vector2.new(930, -660), high = Vector2.new(1200, 60), way = Vector2.new(0.16, 0.987) },
} :: { Field })

-- Ground worn or laid at the places the zone names, `reach` studs out from the middle.
local YARDS: { { at: Vector2, reach: Vector2, ground: string, patch: string? } } = {
	{ at = Vector2.new(800, -930), reach = Vector2.new(34, 26), ground = "ConcreteSlab" },
	{ at = Vector2.new(800, -930), reach = Vector2.new(96, 70), ground = "Trampled", patch = "WetMud" },
	{ at = Vector2.new(60, -520), reach = Vector2.new(17, 14), ground = "Cinder", patch = "Trampled" },
	{
		at = Vector2.new(-640, -790),
		reach = Vector2.new(30, 36),
		ground = "Trampled",
		patch = "RuderalMeadow",
	},
	{ at = Vector2.new(-393, -370), reach = Vector2.new(17, 20), ground = "Cinder", patch = "CrushedBrick" },
	{ at = Vector2.new(-1010, -330), reach = Vector2.new(50, 42), ground = "CrushedBrick", patch = "Cinder" },
	{ at = Vector2.new(880, 900), reach = Vector2.new(58, 38), ground = "OldAsphalt" },
	{
		at = Vector2.new(1080, -905),
		reach = Vector2.new(32, 26),
		ground = "Trampled",
		patch = "CrushedBrick",
	},
	{ at = Vector2.new(880, 222), reach = Vector2.new(14, 11), ground = "Cinder", patch = "Trampled" },
	{ at = Vector2.new(470, 800), reach = Vector2.new(46, 30), ground = "Trampled", patch = "RuderalMeadow" },
	{ at = Vector2.new(872, -400), reach = Vector2.new(9, 44), ground = "Cinder", patch = "Ballast" },
	{ at = Vector2.new(-520, 760), reach = Vector2.new(15, 13), ground = "Trampled" },
	{ at = Vector2.new(-610, -170), reach = Vector2.new(16, 18), ground = "Trampled", patch = "WetMud" },
	{
		at = Vector2.new(-404, -308),
		reach = Vector2.new(18, 22),
		ground = "Trampled",
		patch = "CrushedBrick",
	}, -- the shop
	{ at = Vector2.new(30, 344), reach = Vector2.new(20, 12), ground = "Trampled", patch = "CrushedBrick" },
}

local homes: { House } = table.clone(houses)
table.move(special, 1, #special, #homes + 1, homes)
table.move(dachas, 1, #dachas, #homes + 1, homes)
local homesBy = index(homes, function(house: House)
	return house.frame, house.size, 14
end)

-- A box round each path, so a lookup can pass over the far ones.
local boxes: { { path: Zone.Path, low: Vector2, high: Vector2 } } = {}
for _, path in Zone.PATHS do
	local low, high = path.points[1], path.points[1]
	for _, point in path.points do
		low, high = low:Min(point), high:Max(point)
	end
	local room = Vector2.one * (path.width / 2 + 8)
	table.insert(boxes, { path = path, low = low - room, high = high + room })
end

-- How far a spot is from the middle of the stream, which wanders from side to side of the ravine's floor.
function SuburbsLand.stream(x: number, z: number): number
	local bend = Vector2.new(math.noise(x / 34, z / 34, 61.3), math.noise(x / 34, z / 34, 67.9)) * 9
	return Layout.toPath(Zone.RAVINE.points, Vector2.new(x, z) + bend)
end

-- The stream's bed and banks, the pond's shore: nil away from the water.
local function wetland(spot: Vector2, ragged: number): (string?, boolean)
	local x, z = spot.X, spot.Y
	local pond = Zone.POND
	local out = Layout.toPond(x, z) / pond.radius
	if out < 1.25 then
		local above = Layout.height(x, z) - pond.water + ragged * 0.12
		if above < 0.15 then
			return "SiltBank", true
		elseif above < 0.9 then
			local beach = x > pond.at.X + 30 and z < pond.at.Y + 20 -- where people swam
			return if beach then "DirtySand" else "WetMud", above < 0.5
		elseif math.abs(out - 1.2) * pond.radius < 1.6 + ragged * 0.3 and z < pond.at.Y - 40 then
			return "Trampled", false -- the path along the top of the dam
		end
		return nil, false
	elseif math.abs(z - Zone.RAIL_Z) < 46 then
		return nil, false -- under the railway's bank
	end
	local off = Layout.toPath(Zone.RAVINE.points, spot)
	if off > Zone.RAVINE.floor + Zone.RAVINE.side then
		return nil, false
	elseif off < Zone.RAVINE.floor + 2 and SuburbsLand.stream(x, z) < 3.2 + ragged * 0.4 then
		return "SiltBank", true
	elseif off < Zone.RAVINE.floor + ragged then
		local pool = math.noise(x / 13, z / 13, 14.2) + math.noise(x / 4.4, z / 4.4, 15.9) * 0.3
		if pool > 0.02 then
			return "WetMud", pool > 0.2
		elseif pool < -0.34 then
			return "SiltBank", false -- dried out and cracked
		end
	elseif off > Zone.RAVINE.floor + Zone.RAVINE.side * 0.8 + ragged * 1.6 then
		return nil, false
	end
	local leaves = math.noise(x / 21, z / 21, 17.9) + math.noise(x / 6, z / 6, 22.4) * 0.3
	return if leaves > -0.12 then "ForestLitter" else "RuderalMeadow", false
end

-- What the ground is made of: its name in Config/TerrainPalette, and whether it is wet.
function SuburbsLand.ground(x: number, z: number): (string, boolean)
	local spot = Vector2.new(x, z)
	local ragged = math.noise(x / 7, z / 7, 3.1) * 2.6 + math.noise(x / 2.3, z / 2.3, 8.4) * 1.1
	local low, high = Zone.GARAGES.low, Zone.GARAGES.high
	if x > low.X + ragged * 0.4 and x < high.X and z > low.Y and z < high.Y then
		for _, row in rows do
			if z > row.low and z < row.high and row.cells[math.round((x - row.from) / Zone.CELL.wide)] then
				return "OldAsphalt", false
			end
		end
		local puddle = math.noise(x / 19, z / 13, 21.7)
		if puddle > 0.34 then
			return "WetMud", true
		elseif puddle < -0.3 then
			return "CrushedBrick", false
		end
		return "Cinder", puddle > 0.22
	end
	local halt = spot - Zone.HALT.at
	if math.abs(z - Zone.RAIL_Z) < 6 then
		return "Ballast", false
	elseif math.abs(halt.X) < 84 and math.abs(halt.Y) < 6.5 + ragged * 0.4 then
		return "Trampled", false -- under the platform and round its steps
	elseif halt.X > 48 and halt.X < 92 and halt.Y > 4 and halt.Y < 30 + ragged then
		return "Trampled", ragged > 2 -- where the queue for tickets stood
	end
	local water, soaked = wetland(spot, ragged)
	for _, box in boxes do
		local path = box.path
		if x < box.low.X or z < box.low.Y or x > box.high.X or z > box.high.Y then
			continue
		elseif water and path.kind ~= "Asphalt" and path.width < 24 then
			continue -- a footbridge or the rails' own bridge goes over it; the two roads go through
		end
		local off = Layout.toPath(path.points, spot)
		if path.kind == "Rail" then
			if off < 6 + ragged * 0.3 then
				return "Ballast", false
			end
			continue
		elseif path.kind == "Asphalt" then -- its edges have broken away onto a gravel shoulder
			if off < path.width / 2 - 0.8 + ragged * 0.35 then
				return "OldAsphalt", math.noise(x / 15, z / 15, 25.3) > 0.42
			elseif off < path.width / 2 + 2.6 + ragged * 0.7 then
				return if ragged > 0.5 then "CrushedBrick" else "Trampled", false
			end
			continue
		end
		if off < math.min(path.width / 2, SuburbsLand.WORN + 0.6) + ragged * 0.7 then
			local rut = math.abs(off - 3.2) < 1.5 -- wheels keep to the same two lines
			local wet = math.noise(x / 24, z / 24, 5.9)
			if path.width > 10 and rut and wet > -0.06 then
				return "WetMud", wet > 0.12
			elseif path.width > 10 and off < 1.2 + ragged * 0.4 then
				return "RuderalMeadow", false -- the crown between the wheels
			end
			return "Trampled", wet > 0.26
		end
	end
	for _, house in homesBy(x, z) do
		local at = house.frame:PointToObjectSpace(Vector3.new(x, house.frame.Y, z))
		local dx, dz = math.abs(at.X) - house.size.X / 2, math.abs(at.Z) - house.size.Y / 2
		if math.max(dx, dz) < 1.6 + ragged * 0.5 then
			return if house.kit == "Burned" then "Cinder" else "Trampled", false -- dry under the eaves
		end
		local door = house.porch * (house.size.X / 2 + 9) -- a dacha's and the shop's are in the middle of the front
		if house.porch == 0 or house.kit == "Shop" then
			door = 0
		end
		if math.abs(at.X - door) < 2 + ragged * 0.6 and at.Z < 8 and at.Z > -house.size.Y / 2 - 8 then
			return "Trampled", false -- from the porch to the gate
		end
	end
	if water then
		return water, soaked
	end
	for _, yard in YARDS do
		local out = (spot - yard.at) / yard.reach
		local far = if yard.ground == "ConcreteSlab"
			then math.max(math.abs(out.X), math.abs(out.Y))
			else out.Magnitude + ragged * 0.05 + math.noise(x / 13, z / 13, 3.7) * 0.25
		if far < 1 then
			local other = math.noise(x / 11, z / 11, 12.6)
			if yard.patch and other > 0.12 then
				return yard.patch, yard.patch == "WetMud" and other > 0.3
			end
			return yard.ground, false
		end
	end
	for _, bed in beds do
		local off = spot - bed.at
		local along, across = off:Dot(bed.way), off.X * bed.way.Y - off.Y * bed.way.X
		local short = math.noise(math.floor(across / SuburbsLand.BED_PITCH) * 3.7, bed.at.X, 6.3) * 9 -- no two strips end level
		if
			math.abs(along) < bed.size.Y / 2 + ragged * 0.6 - math.abs(short)
			and math.abs(across) < bed.size.X / 2
		then
			local strip = math.abs((across / SuburbsLand.BED_PITCH) % 1 - 0.5)
			local taken = math.noise(x / 8, z / 8, 31.4) > 0.16 -- by weeds, in five years
			return if strip < 0.32 and not taken then "WetMud" else "RuderalMeadow", false
		end
	end
	for _, belt in Zone.BELTS do
		local way = belt.to - belt.from
		local t = math.clamp((spot - belt.from):Dot(way) / way:Dot(way), 0, 1)
		local off = (belt.from + way * t - spot).Magnitude
		local loose = math.noise(x / 19, z / 19, 41.2) * 11 + ragged * 1.6
		if off < belt.wide / 2 + loose and math.noise(x / 29, z / 29, 19.6) > -0.3 then
			return "ForestLitter", false -- years of leaves under the old trees
		end
	end
	local patch = math.noise(x / 46, z / 46, 7.3)
		+ math.noise(x / 14, z / 14, 44.8) * 0.3
		+ math.noise(x / 4.6, z / 4.6, 51.3) * 0.22
	for _, field in SuburbsLand.FIELDS do
		if x > field.low.X and x < field.high.X and z > field.low.Y and z < field.high.Y then
			local rim = math.min(x - field.low.X, field.high.X - x, z - field.low.Y, field.high.Y - z)
			patch += 0.45 * smooth(rim / 26) -- gone to straw
		end
	end
	return if patch > 0.3 then "DryMeadow" else "RuderalMeadow", false
end

SuburbsLand.flat = flat

return table.freeze(SuburbsLand)
