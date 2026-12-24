--!strict
-- Where every Blender piece of the Suburbs stands: the log-house lanes, the garage cooperative (Util/SuburbsCoop),
-- the water tower on its rise and the dacha platform on its line. Pure, and read from the same layout as the
-- ground (Util/SuburbsLand), so nothing here can drift from what was walked.
-- scripts/studio/build_suburbs_piece.luau puts it in a place.

local Zone = require(script.Parent.Parent.Config.SuburbsZone)
local Layout = require(script.Parent.ZoneLayout)
local Land = require(script.Parent.SuburbsLand)
local Meadow = require(script.Parent.SuburbsMeadow)
local Camps = require(script.Parent.SuburbsCamps)
local Coop = require(script.Parent.SuburbsCoop)
local Rooms = require(script.Parent.SuburbsRooms)
local HaltLayout = require(script.Parent.HaltLayout)

export type Placement = { piece: string, frame: CFrame, search: boolean? }

local SuburbsPiece = {}

SuburbsPiece.LINE = Vector2.new(-640, 1000) -- how much of the railway is laid
SuburbsPiece.WRECKS =
	table.freeze({ -- every piece of one stands at the same frame; the farm's tractor is still to come
		Lada = { "Wreck_Lada_01" },
		Uaz = { "Wreck_Uaz_01" },
		Moskvich = { "Wreck_Moskvich_01" },
		Truck = { "Wreck_Truck_01", "Wreck_TruckBed_01" },
	} :: { [string]: { string } })
SuburbsPiece.HOUSES = Land.HOUSES
SuburbsPiece.BEDS = Land.BEDS
SuburbsPiece.STRIP = Land.STRIP
SuburbsPiece.APRON = Land.APRON
SuburbsPiece.height = Land.height
SuburbsPiece.ground = Land.ground
local flat, height = Land.flat, Land.height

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

-- One stretch of a lane, fenced down both sides. The first is the street the owner approved, dice and all.
type Street = {
	lane: string,
	from: number,
	to: number,
	houses: { Land.House },
	first: boolean,
	pipe: boolean,
	seed: number,
}

local function living(lane: string, first: boolean): { Land.House }
	local list = {}
	for _, house in Land.HOUSES do
		if house.lane == lane and house.first == first then
			table.insert(list, house)
		end
	end
	return list
end

local function lengthOf(lane: string): number
	return Layout.length(Layout.path(lane).points)
end

local STREETS: { Street } = {
	{
		lane = "Garden Lane",
		from = Land.FIRST,
		to = lengthOf("Garden Lane") - 10,
		houses = living("Garden Lane", true),
		first = true,
		pipe = true,
		seed = 71,
	},
	{
		lane = "Garden Lane",
		from = 16,
		to = Land.FIRST,
		houses = living("Garden Lane", false),
		first = false,
		pipe = true,
		seed = 72,
	},
	{
		lane = "Field Lane",
		from = 16,
		to = lengthOf("Field Lane") - 20,
		houses = living("Field Lane", false),
		first = false,
		pipe = true,
		seed = 73,
	},
	{ -- from the corner to the foot of the bank, and on the other side of the line
		lane = "Halt Lane",
		from = 30,
		to = 262,
		houses = living("Halt Lane", false),
		first = false,
		pipe = true,
		seed = 74,
	},
	{
		lane = "Halt Lane",
		from = 404,
		to = lengthOf("Halt Lane") - 12,
		houses = living("Halt Lane", false),
		first = false,
		pipe = false,
		seed = 75,
	},
}

local function free(spot: Vector2, room: number, lane: string): boolean -- off every other lane
	for _, path in Zone.PATHS do
		if path.name ~= lane and Layout.toPath(path.points, spot) < path.width / 2 + room then
			return false
		end
	end
	return true
end

-- Clear of the burned house, whose fence went with it, and of the shop, which never had one.
local function fenced(spot: Vector2): boolean
	for _, house in Land.SPECIAL do
		local at = house.frame:PointToObjectSpace(Vector3.new(spot.X, house.frame.Y, spot.Y))
		if math.abs(at.X) < house.size.X / 2 + 9 and at.Z < 0 and at.Z > -50 then
			return false
		end
	end
	return true
end

-- A line `off` studs to one side of a lane (1 is north), from one place along it to another.
local function besideLane(points: { Vector2 }, along: number, off: number, side: number): Vector2
	local at, way = Layout.pointAt(points, along)
	return at + Vector2.new(way.Y, -way.X) * off * side
end

local function walkOf(house: Land.House): Vector2 -- where the way from its porch meets the fence line
	local walk = house.frame * Vector3.new(house.porch * (house.size.X / 2 + 9), 0, -house.size.Y / 2)
	return Vector2.new(walk.X, walk.Z)
end

-- A car where it stopped: its wheels on the ground, whichever way that falls.
function SuburbsPiece.rest(spot: Vector2, turn: number): CFrame
	local on = CFrame.new(spot.X, 0, spot.Y) * CFrame.Angles(0, math.rad(turn), 0)
	local function under(x: number, z: number): Vector3
		local at = on * Vector3.new(x, 0, z)
		return Vector3.new(at.X, height(at.X, at.Z), at.Z)
	end
	local nose, tail, left, right = under(5, 0), under(-5, 0), under(0, -2.5), under(0, 2.5)
	local ahead, across = (nose - tail).Unit, (right - left).Unit
	return CFrame.fromMatrix((nose + tail + left + right) / 4, ahead, across:Cross(ahead).Unit)
end

SuburbsPiece.GATE = 10.7 -- studs between a gate's posts
-- Where each house's gate is, as studs along the lane, by the side it is on.
local function gatesOf(street: Street): { [number]: { number } }
	local gates: { [number]: { number } } = { [1] = {}, [-1] = {} }
	local points = Layout.path(street.lane).points
	for _, house in street.houses do
		local _, along = Layout.toPath(points, walkOf(house))
		if street.first or along > street.from and along < street.to + 20 then
			local at, way = Layout.pointAt(points, along)
			local out = Vector2.new(house.frame.X, house.frame.Z) - at
			table.insert(gates[if out:Dot(Vector2.new(way.Y, -way.X)) > 0 then 1 else -1], along)
		end
	end
	return gates
end

-- Where the water tower stands, and the plain copy of it that stays when the zone round it hasn't loaded.
local tower = Zone.LANDMARKS[1].at
SuburbsPiece.TOWER = CFrame.new(tower.X, SuburbsPiece.height(tower.X, tower.Y) - 0.3, tower.Y)
	* CFrame.Angles(0, math.pi, 0)
SuburbsPiece.TOWER_FAR = table.freeze({ "Tower_LowBrick_01", "Tower_LowTimber_01" })

-- Every straight stretch the plants must know about: { kind, from, to, side, height }.
export type Line = { kind: string, from: Vector3, to: Vector3, side: number, height: number? }

local function build(): ({ Placement }, { Line }, { { from: Vector2, to: Vector2 } })
	local list: { Placement } = {}
	local lines: { Line } = {}
	local pipes: { { from: Vector2, to: Vector2 } } = {}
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
	for i, house in Land.HOUSES do
		local f = house.frame
		for _, piece in SuburbsPiece.SHELL do
			put(`Izba_{house.kit}_{piece}`, f)
		end
		for _, piece in SuburbsPiece.COLLIDERS do
			put(`House_{house.kit}_{piece}`, f)
		end
		local w, d = house.size.X / 2, house.size.Y / 2
		for _, item in Rooms.plan(house.size, house.porch, i, house.open, i == Camps.SQUAT) do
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
		if free(spot, 12, house.lane) and (Zone.GARAGES.low.X - spot.X) > 14 then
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

	local starts: { [string]: { [number]: number } } = {} -- where each lane's fences already begin
	local function street(plan: Street): Random
		local random = Random.new(plan.seed)
		local points, houses, gates = Layout.path(plan.lane).points, plan.houses, gatesOf(plan)
		local reach = lengthOf(plan.lane)
		local begun = starts[plan.lane]
		local ahead = if begun and begun[1] > plan.from then begun else nil
		local begins: { [number]: number } = {}
		local spans: { { side: number, from: number, to: number } } = {} -- the gates, as they stand
		local function beside(along: number, off: number, side: number): Vector2
			return besideLane(points, along, off, side)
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
					local off = Land.FENCE + (if bays > 1 and pitch < 9.3 then bayed % 2 * 0.15 else 0)
					local middle = if bays > 1 then from + 9.35 / 2 + (bayed - 1) * pitch else (from + to) / 2
					local a = beside(middle - 4.5, off, side)
					local b = beside(middle + 4.5, off, side)
					if
						free(a, 3, plan.lane)
						and free(b, 3, plan.lane)
						and fenced(a)
						and fenced(b)
						and random:NextNumber() > 0.05
					then
						local out = (beside(middle - 4.5, 0, side) - a).Unit
						bay(`Yard_Fence_0{random:NextInteger(1, 6)}`, a, b, out)
					end
				end
			end
			local walks = table.clone(gates[side])
			table.sort(walks)
			local along = plan.from
			if plan.first and walks[1] then
				along = math.min(along, walks[1] - SuburbsPiece.GATE / 2) -- the first gate may come before
			end
			begins[side] = along
			for _, at in walks do
				if at + 2 < along then
					continue -- it shares the gate before it
				end
				local start = math.max(at - SuburbsPiece.GATE / 2, along)
				fence(along, start)
				along = start + SuburbsPiece.GATE
				table.insert(spans, { side = side, from = start, to = along })
				local a, b = beside(start, Land.FENCE, side), beside(along, Land.FENCE, side)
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
			-- up to where the lane's earlier stretch begins, if that lies ahead
			fence(along, if ahead then math.min(ahead[side], plan.to) else plan.to)
		end
		-- between the plots, back from the lane
		for i, house in houses do
			local _, here = Layout.toPath(points, Vector2.new(house.frame.X, house.frame.Z))
			local _, run = Layout.pointAt(points, here)
			local east = Vector3.new(run.X, 0, run.Y) -- on down the lane
			for _, other in houses do
				local gap = other.frame.Position - house.frame.Position
				if
					gap:Dot(east) > 0
					and gap.Magnitude < 100
					and house.frame.LookVector:Dot(other.frame.LookVector) > 0.5
				then
					local middle = Vector2.new(house.frame.X + gap.X / 2, house.frame.Z + gap.Z / 2)
					local off, along = Layout.toPath(points, middle)
					if not plan.first and (along <= plan.from or along > plan.to) then
						break -- the lane's other stretch puts it up
					end
					local front, heading = Layout.pointAt(points, along)
					local back = (middle - front).Unit
					local side = if back:Dot(Vector2.new(heading.Y, -heading.X)) > 0 then 1 else -1
					for _, span in spans do -- it meets the lane's fence at a gatepost, never in the gateway
						if span.side == side and along > span.from and along < span.to then
							along = if along - span.from < span.to - along then span.from else span.to
							front = Layout.pointAt(points, along)
							break
						end
					end
					for step = 0, 4 do
						local a = front + back * (Land.FENCE + step * 9)
						local b = front + back * (Land.FENCE + (step + 1) * 9)
						if
							off > 8
							and free(a, 4, plan.lane)
							and free(b, 4, plan.lane)
							and (step + i) % 5 ~= 3
						then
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
		-- How far along the lane a pipe `long` studs long reaches: inside a bend that is further than its length.
		-- The approved street keeps the plain steps it was approved with.
		local function reached(from: number, long: number, way: number): number
			if plan.first then
				return long
			end
			local a = beside(from, Land.PIPE, 1)
			for step = long * 0.6, long * 1.8, 0.1 do
				if (beside(from + way * step, Land.PIPE, 1) - a).Magnitude >= long then
					return step
				end
			end
			return long
		end
		-- a stretch that runs into an earlier one is laid back from there, so that the two meet end to end
		local along = if ahead then plan.to else plan.from
		while
			plan.pipe and (if ahead then along > plan.from + 12 else along < math.min(plan.to, reach - 22))
		do
			local low = if ahead then along - 18 else along
			local rise = false
			for _, house in houses do
				local walk = walkOf(house)
				local off, at = Layout.toPath(points, walk)
				local on = beside(at, off, 1)
				if (on - walk).Magnitude < 3 and at > low + 4 and at < low + 14 then
					rise = true
				end
			end
			rise = rise or not free(beside(low + 9, Land.PIPE, 1), 2, plan.lane)
			local long = if rise then 18 else 12
			local step = reached(along, long, if ahead then -1 else 1)
			local from = if ahead then along - step else along
			local a, b = beside(from, Land.PIPE, 1), beside(from + step, Land.PIPE, 1)
			local p = Vector3.new(a.X, height(a.X, a.Y), a.Y)
			local q = Vector3.new(b.X, height(b.X, b.Y), b.Y)
			local way = (q - p).Unit
			put(
				if rise then "Gas_Rise_01" else "Gas_Run_01",
				CFrame.fromMatrix((p + q) / 2, way, (way:Cross(Vector3.yAxis)):Cross(way).Unit)
			)
			table.insert(pipes, { from = a, to = b })
			along += if ahead then -step else step
		end
		for _, house in houses do
			-- between the last shutter and the corner; the riser stands off the logs and only its end goes in
			local on = house.frame
				* CFrame.new(-house.porch * (house.size.X / 2 - 0.95), 0, -house.size.Y / 2 - 2.25)
			local spot = Vector2.new(on.X, on.Z)
			local off, at = Layout.toPath(points, spot)
			if
				plan.pipe
				and at > plan.from - 6
				and at < plan.to + 6
				and (beside(at, off, 1) - spot).Magnitude < 3
			then
				put("Gas_House_01", on)
			end
		end

		starts[plan.lane] = starts[plan.lane] or begins
		return random
	end
	local dice = street(STREETS[1])
	for n = 2, #STREETS do
		street(STREETS[n])
	end

	Coop.build(put, function(kind: string, from: Vector3, to: Vector3, tall: number?)
		table.insert(lines, { kind = kind, from = from, to = to, side = 1, height = tall })
	end, dice)
	for _, wreck in Zone.WRECKS do
		local on = SuburbsPiece.rest(wreck.at, wreck.turn)
		for i, piece in SuburbsPiece.WRECKS[wreck.kind] or ({} :: { string }) do
			put(piece, on, wreck.search and i == 1)
		end
		if wreck.jack then -- under the corner whose wheel is off
			put("Wreck_Jack_01", on * CFrame.new(-4.3, 0, 2.1))
		elseif wreck.kind == "Lada" then -- its spare, rolled off
			local x, z = wreck.at.X + 9, wreck.at.Y + 5
			put("Yard_Tyre_01", CFrame.new(x, height(x, z), z))
		end
	end

	local posts: { CFrame } = {}
	for _, item in list do
		if item.piece == "Yard_GatePost_01" then
			table.insert(posts, item.frame)
		end
	end
	Camps.build(put, posts)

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
	put("Mark_Train_Right_01", flat(Coop.MOUTH + Vector2.new(-0.62, 22), 5.6, -Vector2.xAxis))

	put("Tower_Door_01", foot * CFrame.new(2.1, 0, 0.5 - 10.65) * CFrame.Angles(0, math.rad(100), 0))
	return list, lines, pipes
end

SuburbsPiece.build = build

SuburbsPiece.PLANTED = Meadow.PLANTED
SuburbsPiece.trodden = Meadow.trodden
SuburbsPiece.meadow = Meadow.field

return table.freeze(SuburbsPiece)
