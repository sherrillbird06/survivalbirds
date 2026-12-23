--!strict
-- Where every Blender piece of the Suburbs' first street stands: the water tower on its rise, and Garden
-- Lane from the well corner to the garage cooperative's gate and the first alley behind it, and the dacha
-- platform on its line. Pure, and read
-- from the same layout as the blockout (Util/ZoneLayout), so nothing here can drift from what was walked.
-- scripts/studio/build_suburbs_piece.luau puts it in a place.

local Zone = require(script.Parent.Parent.Config.SuburbsZone)
local Layout = require(script.Parent.ZoneLayout)
local Rooms = require(script.Parent.SuburbsRooms)
local HaltLayout = require(script.Parent.HaltLayout)
local ZoneMeadow = require(script.Parent.ZoneMeadow)
local ZonePlants = require(script.Parent.ZonePlants)

export type Placement = { piece: string, frame: CFrame, search: boolean? }
export type House = {
	kit: string, -- A | B | C
	name: string,
	frame: CFrame, -- at the middle of its foot, looking at the lane
	size: Vector2,
	porch: number, -- the side its porch is on: 1 right of where it looks, -1 left
	open: boolean,
}
export type Bay = { from: Vector2, to: Vector2, side: number }

local SuburbsPiece = {}

local LANE = "Garden Lane"
SuburbsPiece.FROM = 470 -- studs along the lane where the piece starts: the corner by the well
SuburbsPiece.FENCE = 14.5 -- studs from the middle of the lane
SuburbsPiece.PIPE = 12.4 -- the gas pipe, on the north side, clear of the wheels
SuburbsPiece.STRIP = 0.9 -- bare ground each side of the pipe
SuburbsPiece.APRON = 4 -- studs of paving in front of a garage door
SuburbsPiece.LINE = Vector2.new(-640, 1000) -- how much of the railway is laid
SuburbsPiece.CELLS_TO = 460 -- the garages built so far end at the first cross alley

-- A house's sculpted pieces, and the plain ones that stand in them unseen for feet and bullets.
SuburbsPiece.SHELL = table.freeze({
	"Front",
	"Right",
	"Back",
	"Left",
	"EndsLong",
	"EndsSide",
	"Joints",
	"Cross",
	"Floor",
	"Ceil",
	"WinFront",
	"WinRight",
	"WinLeft",
	"Gables",
	"Frame",
	"RoofLeft",
	"RoofRight",
	"Base",
	"Porch",
})
SuburbsPiece.COLLIDERS = table.freeze({ "Walls", "Inside", "Base" })

local KITS = {
	A = { size = Vector2.new(22, 32), porch = -1 },
	B = { size = Vector2.new(25, 35), porch = 1 },
	C = { size = Vector2.new(22, 34), porch = -1 },
}
local ORDER = { "A", "B", "C", "A", "C", "B" }

local function flat(at: Vector2, y: number, way: Vector2): CFrame
	return CFrame.lookAlong(Vector3.new(at.X, y, at.Y), Vector3.new(way.X, 0, way.Y))
end

local function smooth(t: number): number
	local c = math.clamp(t, 0, 1)
	return c * c * (3 - 2 * c)
end

local lane = Layout.path(LANE)
local laneLong = Layout.length(lane.points)

local houses: { House } = {}
for _, lot in Layout.lots() do
	local _, along = Layout.toPath(lane.points, lot.at)
	if string.sub(lot.name, 1, #LANE) ~= LANE or along < SuburbsPiece.FROM then
		continue
	end
	local letter = ORDER[#houses % #ORDER + 1]
	local kit = KITS[letter]
	local off = Layout.toPath(lane.points, lot.at)
	local back = math.max(off, SuburbsPiece.FENCE + 3.5 + kit.size.Y / 2)
	local at = lot.at - lot.facing * (back - off)
	table.insert(houses, {
		kit = letter,
		name = lot.name,
		frame = flat(at, Layout.height(at.X, at.Y), lot.facing),
		size = kit.size,
		porch = kit.porch,
		open = lot.open,
	})
end
SuburbsPiece.HOUSES = table.freeze(houses)

-- How far the ground is dug out under an open garage's inspection pit, and how far out from the pit's
-- middle: 3 studs past its walls, because ground cells are 4 studs wide and slope between.
SuburbsPiece.PIT = 9
SuburbsPiece.PIT_REACH = Vector2.new(4.8, 9.2)
-- Only garages that stand yet have their pit dug: anywhere else it would be a hole in a field.
function SuburbsPiece.stands(cell: Layout.Cell): boolean
	return (cell.row == "Second" or cell.row == "Third") and cell.at.X <= SuburbsPiece.CELLS_TO
end
local pits: { Vector2 } = {}
for _, cell in Layout.cells() do
	if cell.open and SuburbsPiece.stands(cell) then -- the pit's middle is 11 studs in from the door
		table.insert(pits, cell.at - Vector2.new(0, cell.facing * (11 - Zone.CELL.deep / 2)))
	end
end

-- The ground, levelled under each house so none hangs off a slope.
function SuburbsPiece.height(x: number, z: number): number
	local y = Layout.height(x, z)
	if math.abs(z - Zone.RAIL_Z) < 4 then
		return y - 1 -- the track lies in a bed of stones of its own
	end
	for _, house in houses do
		local spot = house.frame:PointToObjectSpace(Vector3.new(x, house.frame.Y, z))
		local dx = math.max(math.abs(spot.X) - house.size.X / 2 - 9, 0) -- the porch and its steps too
		local dz = math.max(math.abs(spot.Z) - house.size.Y / 2 - 1, 0)
		local near = 1 - smooth(math.sqrt(dx * dx + dz * dz) / 9)
		y += (house.frame.Y - y) * near
	end
	if x > Zone.GARAGES.low.X and z < Zone.GARAGES.high.Y then
		for _, pit in pits do
			if
				math.abs(x - pit.X) < SuburbsPiece.PIT_REACH.X
				and math.abs(z - pit.Y) < SuburbsPiece.PIT_REACH.Y
			then
				return y - SuburbsPiece.PIT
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
	local step = cell.facing * (SuburbsPiece.APRON - 1)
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
SuburbsPiece.WORN = 5.6

-- The old vegetable beds behind the houses that don't stand yet: long strips of dug soil, a step apart.
export type Beds = { at: Vector2, way: Vector2, size: Vector2 } -- `way` is the way the strips run
SuburbsPiece.BED_PITCH = 5.2
local beds: { Beds } = {}
local dug = Random.new(37)
for i, lot in Layout.lots() do
	local fresh = Layout.toPath(Zone.RAVINE.points, lot.at) > 60 and math.abs(lot.at.Y - Zone.RAIL_Z) > 70
	for _, house in houses do
		fresh = fresh and house.name ~= lot.name
	end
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
		for _, path in Zone.PATHS do
			fresh = fresh and Layout.toPath(path.points, at) > size.X / 2 + path.width / 2
		end
		if fresh and i % 3 == 0 then -- some run along the lane instead
			table.insert(beds, { at = at, way = side, size = Vector2.new(size.Y, size.X) })
		elseif fresh then
			table.insert(beds, { at = at, way = lot.facing, size = size })
		end
	end
end
SuburbsPiece.BEDS = table.freeze(beds)

-- Fields that were ploughed for years, by the way their furrows run.
export type Field = { low: Vector2, high: Vector2, way: Vector2 }
SuburbsPiece.FIELDS = table.freeze({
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
	{ at = Vector2.new(-420, -400), reach = Vector2.new(17, 20), ground = "Cinder", patch = "CrushedBrick" },
	{ at = Vector2.new(-1010, -330), reach = Vector2.new(50, 42), ground = "CrushedBrick", patch = "Cinder" },
	{ at = Vector2.new(880, 900), reach = Vector2.new(58, 38), ground = "OldAsphalt" },
	{
		at = Vector2.new(1080, -905),
		reach = Vector2.new(32, 26),
		ground = "Trampled",
		patch = "CrushedBrick",
	},
	{ at = Vector2.new(884, 238), reach = Vector2.new(18, 14), ground = "Cinder", patch = "Trampled" },
	{ at = Vector2.new(470, 800), reach = Vector2.new(46, 30), ground = "Trampled", patch = "RuderalMeadow" },
	{ at = Vector2.new(872, -400), reach = Vector2.new(9, 44), ground = "Cinder", patch = "Ballast" },
	{ at = Vector2.new(-520, 760), reach = Vector2.new(15, 13), ground = "Trampled" },
	{ at = Vector2.new(-610, -170), reach = Vector2.new(16, 18), ground = "Trampled", patch = "WetMud" },
	{ at = Vector2.new(30, 344), reach = Vector2.new(20, 12), ground = "Trampled", patch = "CrushedBrick" },
}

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
function SuburbsPiece.stream(x: number, z: number): number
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
	elseif off < Zone.RAVINE.floor + 2 and SuburbsPiece.stream(x, z) < 3.2 + ragged * 0.4 then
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
function SuburbsPiece.ground(x: number, z: number): (string, boolean)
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
		if off < math.min(path.width / 2, SuburbsPiece.WORN + 0.6) + ragged * 0.7 then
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
	for _, house in houses do
		local at = house.frame:PointToObjectSpace(Vector3.new(x, house.frame.Y, z))
		local dx, dz = math.abs(at.X) - house.size.X / 2, math.abs(at.Z) - house.size.Y / 2
		if math.max(dx, dz) < 1.6 + ragged * 0.5 then
			return "Trampled", false -- dry under the eaves
		end
		local door = house.porch * (house.size.X / 2 + 9)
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
		local short = math.noise(math.floor(across / SuburbsPiece.BED_PITCH) * 3.7, bed.at.X, 6.3) * 9 -- no two strips end level
		if
			math.abs(along) < bed.size.Y / 2 + ragged * 0.6 - math.abs(short)
			and math.abs(across) < bed.size.X / 2
		then
			local strip = math.abs((across / SuburbsPiece.BED_PITCH) % 1 - 0.5)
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
	for _, field in SuburbsPiece.FIELDS do
		if x > field.low.X and x < field.high.X and z > field.low.Y and z < field.high.Y then
			local rim = math.min(x - field.low.X, field.high.X - x, z - field.low.Y, field.high.Y - z)
			patch += 0.45 * smooth(rim / 26) -- gone to straw
		end
	end
	return if patch > 0.3 then "DryMeadow" else "RuderalMeadow", false
end

local function free(spot: Vector2, room: number): boolean -- off every other lane
	for _, path in Zone.PATHS do
		if path.name ~= LANE and Layout.toPath(path.points, spot) < path.width / 2 + room then
			return false
		end
	end
	return true
end

-- A line `off` studs to one side of the lane (1 is north), from one place along it to another.
local function beside(along: number, off: number, side: number): Vector2
	local at, way = Layout.pointAt(lane.points, along)
	return at + Vector2.new(way.Y, -way.X) * off * side
end

SuburbsPiece.GATE = 10.7 -- studs between a gate's posts
-- Where each house's gate is, as studs along the lane, by the side its porch is on.
local gates: { [number]: { number } } = { [1] = {}, [-1] = {} }
for _, house in houses do
	local walk = house.frame * Vector3.new(house.porch * (house.size.X / 2 + 9), 0, -house.size.Y / 2)
	local _, along = Layout.toPath(lane.points, Vector2.new(walk.X, walk.Z))
	local at, way = Layout.pointAt(lane.points, along)
	local out = Vector2.new(house.frame.X, house.frame.Z) - at
	local side = if out:Dot(Vector2.new(way.Y, -way.X)) > 0 then 1 else -1
	table.insert(gates[side], along)
end

-- Where the water tower stands, and the plain copy of it that stays when the zone round it hasn't loaded.
local tower = Zone.LANDMARKS[1].at
SuburbsPiece.TOWER = CFrame.new(tower.X, SuburbsPiece.height(tower.X, tower.Y) - 0.3, tower.Y)
	* CFrame.Angles(0, math.pi, 0)
SuburbsPiece.TOWER_FAR = table.freeze({ "Tower_LowBrick_01", "Tower_LowTimber_01" })

-- Every straight stretch the plants must know about: { kind, from, to, side, height }.
export type Line = { kind: string, from: Vector3, to: Vector3, side: number, height: number? }

local function build(): ({ Placement }, { Line }, { { from: Vector2, to: Vector2 } })
	local random = Random.new(71)
	local list: { Placement } = {}
	local lines: { Line } = {}
	local pipes: { { from: Vector2, to: Vector2 } } = {}
	local height = SuburbsPiece.height
	local function put(piece: string, frame: CFrame, search: boolean?)
		table.insert(list, { piece = piece, frame = frame, search = search })
	end
	local function stand(piece: string, at: Vector2, way: Vector2, lift: number?)
		put(piece, flat(at, height(at.X, at.Y) + (lift or 0), way))
	end
	-- one bay between two points, sheared to the ground at both ends; `out` is the way its face looks
	local function bay(piece: string, a: Vector2, b: Vector2, out: Vector2)
		local ya, yb = height(a.X, a.Y), height(b.X, b.Y)
		local p, q = Vector3.new(a.X, ya, a.Y), Vector3.new(b.X, yb, b.Y)
		local along = (q - p).Unit
		local face = Vector3.new(out.X, 0, out.Y)
		if along:Cross(face).Y < 0 then
			along = -along
		end
		local back = -(face - along * face:Dot(along)).Unit
		put(piece, CFrame.fromMatrix((p + q) / 2, along, back:Cross(along), back))
		table.insert(lines, { kind = "Fence", from = p, to = q, side = 1 })
	end

	-- the houses
	for i, house in houses do
		local f = house.frame
		for _, piece in SuburbsPiece.SHELL do
			put(`Izba_{house.kit}_{piece}`, f)
		end
		for _, piece in SuburbsPiece.COLLIDERS do
			put(`House_{house.kit}_{piece}`, f)
		end
		local w, d = house.size.X / 2, house.size.Y / 2
		for _, item in Rooms.plan(house.size, house.porch, i, house.open) do
			put(item.piece, f * item.frame, item.search)
		end
		-- hung on the porch side's back jamb, opening in; shut on the houses nobody gets into
		local s, middle = house.porch, (-d + Rooms.LIVING + d) / 2
		local swing = if house.open then 76 + (i * 29) % 13 else 0 -- wide enough to walk past
		put(
			"Izba_Door_01",
			f
				* CFrame.new(s * (w - 0.15), Rooms.FLOOR, middle + s * 1.72)
				* CFrame.Angles(0, math.rad(swing - s * 90), 0)
		)
		local corner = {
			f * Vector3.new(-w, 0, -d),
			f * Vector3.new(w, 0, -d),
			f * Vector3.new(w, 0, d),
			f * Vector3.new(-w, 0, d),
		}
		for n = 1, 4 do
			table.insert(
				lines,
				{ kind = "Wall", from = corner[n], to = corner[n % 4 + 1], side = 1, height = 3 }
			)
		end
		local shed = f * CFrame.new(-house.porch * (w + 1), 0, d + 13)
		local out = f.LookVector
		local spot = Vector2.new(shed.X, shed.Z)
		if free(spot, 12) and (Zone.GARAGES.low.X - spot.X) > 14 then
			stand("Yard_Shed_01", spot, Vector2.new(out.X, out.Z), -0.1)
			local pile = shed * CFrame.new(house.porch * 11, 0, 1)
			if i % 3 ~= 0 then
				stand("Yard_Woodpile_01", Vector2.new(pile.X, pile.Z), Vector2.new(out.X, out.Z))
			end
		end
		if i % 2 == 0 then -- the bench where neighbours sat, under the front windows
			local bench = f * Vector3.new(0, 0, -d - 1.6)
			stand("Yard_Bench_01", Vector2.new(bench.X, bench.Z), Vector2.new(out.X, out.Z))
		end
	end

	-- fences down both sides, a gate across each house's walk, bays that fell left out where the story wants a gap
	for side = -1, 1, 2 do
		local n = 0
		local function fence(from: number, to: number)
			-- the end bays stop at the posts, and the rest share what is left: old fences have thin gaps
			local long = to - from
			local bays = if long < 9 then 0 else math.max(math.ceil((long - 2) / 9.35), 1)
			local pitch = if bays > 1 then (long - 9.35) / (bays - 1) else 0
			for bayed = 1, bays do
				n += 1
				-- bays closer than their length overlap, so every other one stands a little further out
				local off = SuburbsPiece.FENCE + (if bays > 1 and pitch < 9.3 then bayed % 2 * 0.15 else 0)
				local middle = if bays > 1 then from + 9.35 / 2 + (bayed - 1) * pitch else (from + to) / 2
				local a = beside(middle - 4.5, off, side)
				local b = beside(middle + 4.5, off, side)
				if free(a, 3) and free(b, 3) and random:NextNumber() > 0.05 then
					local out = (beside(middle - 4.5, 0, side) - a).Unit
					bay(`Yard_Fence_0{random:NextInteger(1, 6)}`, a, b, out)
				end
			end
		end
		local walks = table.clone(gates[side])
		table.sort(walks)
		local along = SuburbsPiece.FROM
		if walks[1] then
			along = math.min(along, walks[1] - SuburbsPiece.GATE / 2) -- the first gate may come before
		end
		for _, at in walks do
			if at + 2 < along then
				continue -- it shares the gate before it
			end
			local start = math.max(at - SuburbsPiece.GATE / 2, along)
			fence(along, start)
			along = start + SuburbsPiece.GATE
			local a, b = beside(start, SuburbsPiece.FENCE, side), beside(along, SuburbsPiece.FENCE, side)
			local way = (beside(start, 0, side) - a).Unit
			local across = Vector2.new(-way.Y, way.X)
			local first, last = a, b
			if (b - a):Dot(across) < 0 then
				first, last = b, a
			end
			stand("Yard_GatePost_01", first, way)
			stand("Yard_GatePost_01", last, way)
			local swing = random:NextNumber(20, 70)
			-- hung on x = 0 of each leaf; the model's x runs against Studio's
			local left = flat(last, height(last.X, last.Y), way) * CFrame.new(-0.35, 0, 0)
			local right = flat(first, height(first.X, first.Y), way) * CFrame.new(0.35, 0, 0)
			put(
				"Yard_Gate_01",
				right * CFrame.Angles(0, math.rad(180 - swing), 0) * CFrame.Angles(0, math.pi, 0)
			)
			put("Yard_Gate_02", left * CFrame.Angles(0, math.rad(random:NextNumber(-6, 4)), 0))
		end
		fence(along, laneLong - 10)
	end
	-- between the plots, back from the lane
	for i, house in houses do
		for _, other in houses do
			local gap = other.frame.Position - house.frame.Position
			if
				gap.X > 0
				and gap.Magnitude < 100
				and house.frame.LookVector:Dot(other.frame.LookVector) > 0.5
			then
				local middle = Vector2.new(house.frame.X + gap.X / 2, house.frame.Z + gap.Z / 2)
				local off, along = Layout.toPath(lane.points, middle)
				local front = Layout.pointAt(lane.points, along)
				local back = (middle - front).Unit
				for step = 0, 4 do
					local a = front + back * (SuburbsPiece.FENCE + step * 9)
					local b = front + back * (SuburbsPiece.FENCE + (step + 1) * 9)
					if off > 8 and free(a, 4) and free(b, 4) and (step + i) % 5 ~= 3 then
						bay(
							`Yard_Fence_0{(step + i) % 6 + 1}`,
							a,
							b,
							Vector2.new(-back.Y, back.X) * (if i % 2 == 0 then 1 else -1)
						)
					end
				end
				break
			end
		end
	end

	-- the gas pipe down the north side, over each gate and lane, with a drop to every house on that side
	local along = SuburbsPiece.FROM
	while along < laneLong - 22 do
		local rise = false
		for _, house in houses do
			local walk = house.frame * Vector3.new(house.porch * (house.size.X / 2 + 9), 0, -house.size.Y / 2)
			local off, at = Layout.toPath(lane.points, Vector2.new(walk.X, walk.Z))
			local on = beside(at, off, 1)
			if (on - Vector2.new(walk.X, walk.Z)).Magnitude < 3 and at > along + 4 and at < along + 14 then
				rise = true
			end
		end
		rise = rise or not free(beside(along + 9, SuburbsPiece.PIPE, 1), 2)
		local long = if rise then 18 else 12
		local a, b = beside(along, SuburbsPiece.PIPE, 1), beside(along + long, SuburbsPiece.PIPE, 1)
		local p = Vector3.new(a.X, height(a.X, a.Y), a.Y)
		local q = Vector3.new(b.X, height(b.X, b.Y), b.Y)
		local way = (q - p).Unit
		put(
			if rise then "Gas_Rise_01" else "Gas_Run_01",
			CFrame.fromMatrix((p + q) / 2, way, (way:Cross(Vector3.yAxis)):Cross(way).Unit)
		)
		table.insert(pipes, { from = a, to = b })
		along += long
	end
	for _, house in houses do
		-- between the last shutter and the corner; the riser stands off the logs and only its end goes in
		local on = house.frame
			* CFrame.new(-house.porch * (house.size.X / 2 - 0.95), 0, -house.size.Y / 2 - 2.25)
		local spot = Vector2.new(on.X, on.Z)
		local off, at = Layout.toPath(lane.points, spot)
		if (beside(at, off, 1) - spot).Magnitude < 3 then
			put("Gas_House_01", on)
		end
	end

	-- what was left on the lane
	for _, wreck in Zone.WRECKS do
		local off, at = Layout.toPath(lane.points, wreck.at)
		if wreck.kind == "Lada" and off < 14 and at > SuburbsPiece.FROM then
			local y = height(wreck.at.X, wreck.at.Y)
			put(
				"Wreck_Lada_01",
				CFrame.new(wreck.at.X, y, wreck.at.Y) * CFrame.Angles(0, math.rad(wreck.turn), 0),
				wreck.search
			)
			put("Yard_Tyre_01", CFrame.new(wreck.at.X + 9, y, wreck.at.Y + 5))
		end
	end

	-- the cooperative: its gate across the end of the lane, its wall, and the first alley
	local mouth = Vector2.new(Zone.GARAGES.low.X, -182)
	local west = -Vector2.xAxis
	put("Gate_Frame_01", flat(mouth, 0, west))
	put("Gate_Leaf_01", flat(mouth, 0, west) * CFrame.new(9.8, 0, 0) * CFrame.Angles(0, math.rad(62), 0))
	put("Gate_Leaf_01", flat(mouth, 0, west) * CFrame.new(-9.8, 0, 0) * CFrame.Angles(0, math.rad(172), 0))
	for side = -1, 1, 2 do
		for n = 0, 6 do
			local z = mouth.Y + side * (18.4 + n * 15.1)
			local shut = true
			for _, gate in Zone.GARAGES.gates do
				shut = shut and (math.abs(gate.X - mouth.X) > 1 or gate == mouth or math.abs(gate.Y - z) > 19)
			end
			if shut and z > Zone.GARAGES.low.Y - 4 and z < -60 then
				local at = Vector2.new(mouth.X, z)
				put("Gate_Wall_01", flat(at, height(at.X, at.Y), west))
				table.insert(lines, {
					kind = "Wall",
					from = Vector3.new(at.X, 0, z - 7.5),
					to = Vector3.new(at.X, 0, z + 7.5),
					side = 1,
					height = 9,
				})
			end
		end
	end
	local fronts = { "White", "Red", "White", "Lime", "White", "White", "Red" }
	local number = 0
	for i, cell in Layout.cells() do
		if (cell.row ~= "Second" and cell.row ~= "Third") or cell.at.X > SuburbsPiece.CELLS_TO then
			continue
		end
		local way = Vector2.new(0, cell.facing)
		local f = flat(cell.at + way * Zone.CELL.deep / 2, 0, way)
		put(`Garage_Front{fronts[random:NextInteger(1, #fronts)]}_0{i * 5 % 7 % 2 + 1}`, f)
		put("Garage_FrontStop_01", f)
		put(`Garage_Roof_0{i % 3 + 1}`, f)
		for side = -1, 1, 2 do -- an end wall where the row stops
			local alone = true
			for _, other in Layout.cells() do
				local gap = other.at - cell.at
				alone = alone and not (math.abs(gap.Y) < 1 and math.abs(gap.X - side * Zone.CELL.wide) < 1)
			end
			if alone then
				local right = f.RightVector.X * side > 0
				put(if right then "Garage_Side_01" else "Garage_Side_02", f)
			end
		end
		if random:NextNumber() < 0.6 then
			number = number % 12 + 1
			put(string.format("Garage_Number_%02d", number), f * CFrame.new(-3, 8.4, -0.03))
		end
		if cell.open then
			put("Garage_Inside_01", f)
			put("Garage_Leaf_01", f * CFrame.new(4.32, 0, 0.3) * CFrame.Angles(0, math.rad(-105), 0))
			put("Garage_Leaf_02", f * CFrame.new(-4.32, 0, 0.3) * CFrame.Angles(0, math.rad(95), 0))
			for _, item in Rooms.garage(i) do
				put(item.piece, f * item.frame, item.search)
			end
		else
			put(string.format("Garage_Door_%02d", random:NextInteger(1, 10)), f)
		end
		table.insert(lines, {
			kind = "Wall",
			from = f * Vector3.new(-5.35, 0, 0),
			to = f * Vector3.new(5.35, 0, 0),
			side = 1,
		})
		if not cell.open then -- nothing roots in the paving, so weeds take its outer edge where nobody goes in
			table.insert(lines, {
				kind = "Kerb",
				from = f * Vector3.new(-5.35, 0, -SuburbsPiece.APRON),
				to = f * Vector3.new(5.35, 0, -SuburbsPiece.APRON),
				side = 1,
			})
		end
	end

	-- the flag: the tower on its rise, its door to the path
	local foot = SuburbsPiece.TOWER
	for _, piece in { "Shaft", "Inner", "House", "Roof", "Floor", "Stair" } do
		put(`Tower_{piece}_01`, foot)
	end
	for i = 1, 8 do -- its lowest ring, brick by brick; and full height, the plain column that stops feet and bullets
		put(`Tower_Foot_0{i}`, foot)
		put(`Tower_Ring_0{i}`, foot)
	end
	-- the halt and its line, out of the zone kit
	local origin = CFrame.new(Zone.HALT.at.X, Zone.BANK.height, Zone.RAIL_Z)
	for _, row in HaltLayout.build(origin) do
		put(row.piece, row.frame)
	end
	for _, row in
		HaltLayout.track(
			CFrame.new(0, Zone.BANK.height, Zone.RAIL_Z),
			SuburbsPiece.LINE.X,
			SuburbsPiece.LINE.Y
		)
	do
		put(row.piece, row.frame)
	end
	-- the way to the trains, painted on the cooperative's wall for whoever comes up the lane
	put("Mark_Train_Right_01", flat(mouth + Vector2.new(-0.62, 22), 5.6, west))

	put("Tower_Door_01", foot * CFrame.new(2.1, 0, 0.5 - 10.65) * CFrame.Angles(0, math.rad(100), 0))
	return list, lines, pipes
end

SuburbsPiece.build = build

-- Where the place holds every plant itself: round the houses, the first garages, the tower and the halt.
SuburbsPiece.PLANTED = table.freeze({
	{ low = Vector2.new(-300, -330), high = Vector2.new(480, -20) },
	{ low = Vector2.new(300, -660), high = Vector2.new(540, -420) },
	{ low = Vector2.new(-240, -20), high = Vector2.new(40, 290) },
})

-- The ways people still walk or drive, where nothing grows, and the railway.
function SuburbsPiece.trodden(): { ZonePlants.Path }
	local walks: { ZonePlants.Path } = {}
	for _, path in Zone.PATHS do
		if path.kind == "Lane" or path.kind == "Path" then
			for i = 1, #path.points - 1 do
				table.insert(walks, {
					from = path.points[i],
					to = path.points[i + 1],
					half = math.min(path.width / 2 - 1.5, SuburbsPiece.WORN),
					tread = 3.5,
				})
			end
		end
	end
	for _, row in { { Zone.LOW.X, Zone.HIGH.X, 0, 4.5 }, { -224, -56, 11, 7 } } do -- the line; under the platform
		local z = Zone.RAIL_Z + row[3]
		table.insert(
			walks,
			{ from = Vector2.new(row[1], z), to = Vector2.new(row[2], z), half = row[4], tread = 1.5 }
		)
	end
	return walks
end

-- The zone's open ground, for Util/ZoneMeadow to grow round each player.
function SuburbsPiece.meadow(): ZoneMeadow.Field
	local clear = {}
	for _, tree in Layout.trees() do
		table.insert(clear, { at = tree.at, room = 2.5 })
	end
	return {
		clear = clear,
		seed = 23,
		low = Zone.LOW,
		high = Zone.HIGH,
		ground = function(x: number, z: number): (string?, boolean)
			local name, wet = SuburbsPiece.ground(x, z)
			return if wet and name == "SiltBank" then nil else name, wet -- that lies under the water
		end,
		height = SuburbsPiece.height,
		paths = SuburbsPiece.trodden(),
		planted = SuburbsPiece.PLANTED,
	}
end

return table.freeze(SuburbsPiece)
