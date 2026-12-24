--!strict
-- The Suburbs' garage cooperative: its wall and eight ways in, all its cells by row (brick, tall workshops, metal
-- boxes, the burned stretch), the ways up onto its roofs, and what was dragged out into the alleys. Pure; part of
-- Util/SuburbsPiece, read from the same layout as the ground.

local Zone = require(script.Parent.Parent.Config.SuburbsZone)
local Layout = require(script.Parent.ZoneLayout)
local Land = require(script.Parent.SuburbsLand)
local Rooms = require(script.Parent.SuburbsRooms)

export type Put = (piece: string, frame: CFrame, search: boolean?) -> ()
export type Edge = (kind: string, from: Vector3, to: Vector3, height: number?) -> ()

local SuburbsCoop = {}

local GARAGES, CELL = Zone.GARAGES, Zone.CELL
SuburbsCoop.FIRST_TO = 460 -- the owner approved the Second and Third rows up to here: their dice stay as they were
SuburbsCoop.MOUTH = Vector2.new(GARAGES.low.X, -182) -- the gate at the end of Garden Lane
SuburbsCoop.PANEL = 15.1 -- studs from one wall panel to the next
SuburbsCoop.NORTH = -313.4 -- the back wall, clear of the workshops
SuburbsCoop.TALL = 12.15 -- the workshops' roofs; the rest are at 9.45
local ROOF = 9.45

-- The alleys between the rows, where people still walk: one behind each row of doors, and the ways across.
export type Alley = { from: Vector2, to: Vector2, half: number, tread: number }
local alleys: { Alley } = {
	{
		from = SuburbsCoop.MOUTH,
		to = Vector2.new(GARAGES.high.X - 4, SuburbsCoop.MOUTH.Y),
		half = 6.5,
		tread = 6,
	},
}
for _, z in { -261, -106, -56, 20, 99 } do
	local low, high = GARAGES.low.X, GARAGES.high.X
	table.insert(
		alleys,
		{ from = Vector2.new(low + 4, z), to = Vector2.new(high - 4, z), half = 5.5, tread = 5 }
	)
end
for _, row in GARAGES.rows do
	local deep = CELL.deep * (if row.double then 2 else 1)
	for _, gap in row.gaps do
		table.insert(alleys, {
			from = Vector2.new(gap, row.z - 12),
			to = Vector2.new(gap, row.z + deep + 12),
			half = 3.2,
			tread = 3,
		})
	end
end
SuburbsCoop.ALLEYS = table.freeze(alleys)

local FRONTS = { "White", "Red", "White", "Lime", "White", "White", "Red" }
local flat = Land.flat

-- Each cell by where it stands, so that it can ask after its neighbours.
local cells = Layout.cells()
local byPlace: { [string]: Layout.Cell } = {}
local function place(x: number, z: number): string
	return `{math.round(x)},{math.round(z)}`
end
for _, cell in cells do
	byPlace[place(cell.at.X, cell.at.Y)] = cell
end

local function first(cell: Layout.Cell): boolean
	return (cell.row == "Second" or cell.row == "Third") and cell.at.X <= SuburbsCoop.FIRST_TO
end

-- One brick cell in eight was raised for a van, and the workshops all are.
function SuburbsCoop.tall(cell: Layout.Cell): boolean
	return not first(cell)
		and not cell.burned
		and (cell.kind == "Workshop" or cell.kind == "Brick" and cell.size.Y > CELL.tall + 1)
end

-- Burned cells whose back walls fell, in pairs back to back: three ways through the row.
function SuburbsCoop.through(cell: Layout.Cell): boolean
	if not cell.burned then
		return false
	end
	local n = math.round((cell.at.X - 200) / CELL.wide - 0.5)
	return n == 21 or n == 28 or n == 38
end

-- The cell `along` places east of this one in its row, or the one behind it.
local function beside(cell: Layout.Cell, along: number): Layout.Cell?
	return byPlace[place(cell.at.X + along * CELL.wide, cell.at.Y)]
end
local function behind(cell: Layout.Cell): Layout.Cell?
	return byPlace[place(cell.at.X, cell.at.Y - cell.facing * CELL.deep)]
end

-- The first two rows' near end, just as the owner approved it. `random` carries on from the lane's fences.
local function firstCells(put: Put, random: Random)
	local number = 0
	for i, cell in cells do
		if not first(cell) then
			continue
		end
		local way = Vector2.new(0, cell.facing)
		local f = flat(cell.at + way * CELL.deep / 2, 0, way)
		put(`Garage_Front{FRONTS[random:NextInteger(1, #FRONTS)]}_0{i * 5 % 7 % 2 + 1}`, f)
		put("Garage_FrontStop_01", f)
		put(`Garage_Roof_0{i % 3 + 1}`, f)
		for side = -1, 1, 2 do -- an end wall where the row stops
			if not beside(cell, side) then
				put(if f.RightVector.X * side > 0 then "Garage_Side_01" else "Garage_Side_02", f)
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
	end
end

-- Two leaves hung `half` studs from the middle of a doorway, each let go at its own angle.
local function leaves(put: Put, f: CFrame, name: string, half: number, random: Random)
	put(
		`{name}_01`,
		f * CFrame.new(half, 0, 0.3) * CFrame.Angles(0, math.rad(-random:NextNumber(84, 122)), 0)
	)
	put(
		`{name}_02`,
		f * CFrame.new(-half, 0, 0.3) * CFrame.Angles(0, math.rad(random:NextNumber(84, 122)), 0)
	)
end

-- What people dragged out of a cell, or never got round to taking in, against its shut doors.
local function out(put: Put, f: CFrame, random: Random)
	local x = random:NextNumber(-2.6, 2.6)
	local function lay(piece: string, off: number, turn: number, up: number?, along: number?)
		put(piece, f * CFrame.new(x + (along or 0), up or 0, -off) * CFrame.Angles(0, math.rad(turn), 0))
	end
	local pick = random:NextInteger(1, 8)
	if pick == 1 then
		lay("Coop_Sofa_01", 2.4, random:NextNumber(-9, 9))
	elseif pick == 2 then
		lay("Coop_Fridge_01", 1.9, random:NextNumber(-24, 24))
	elseif pick == 3 then
		lay("Coop_Engine_01", 2.6, random:NextNumber(20, 160))
	elseif pick == 4 then
		lay("Coop_Drum_01", 2.0, random:NextNumber(0, 360))
		lay("Coop_Drum_02", 3.6, random:NextNumber(0, 360), 0, 3.1)
	elseif pick == 5 then
		lay("Coop_Bottles_01", 2.2, random:NextNumber(-20, 20))
	else
		for n = 0, random:NextInteger(1, 4) do
			lay("Yard_Tyre_01", 2.2, random:NextNumber(0, 360), n * 0.66, random:NextNumber(-0.15, 0.15))
		end
		if pick == 7 then
			lay("Room_Crate_01", 1.8, random:NextNumber(-14, 14), 0, 3.0)
		end
	end
end

local function restCells(put: Put)
	local random = Random.new(83)
	local number, last = 6, 0
	for i, cell in cells do
		if first(cell) then
			continue
		end
		local way = Vector2.new(0, cell.facing)
		local f = flat(cell.at + way * CELL.deep / 2, 0, way)
		local east = if f.RightVector.X > 0 then "01" else "02" -- a side wall's name goes by the way the cell looks
		local west = if east == "01" then "02" else "01"
		if cell.kind == "Metal" then -- each welded by its owner and set down by a crane: none quite in line
			f *= CFrame.Angles(0, math.rad(random:NextNumber(-1.1, 1.1)), 0) + Vector3.new(
				0,
				0,
				random:NextNumber(-0.5, 0.5)
			)
			if cell.open then
				put("Tin_Open_01", f)
				leaves(put, f, "Tin_Leaf", 4.05, random)
			else
				last = (last + random:NextInteger(1, 4) - 1) % 5 + 1
				put(`Tin_Shut_0{last}`, f)
			end
		elseif cell.burned then
			put(`Burn_Front_0{random:NextInteger(1, 3)}`, f)
			put("Garage_FrontStop_01", f)
			last = (last + random:NextInteger(1, 2) - 1) % 3 + 1
			local through = SuburbsCoop.through(cell)
			put(if through then "Burn_Roof_02" else `Burn_Roof_0{last}`, f)
			put(if through then "Burn_Inside_03" else `Burn_Inside_0{random:NextInteger(1, 2)}`, f)
			if random:NextNumber() < 0.55 then
				put(
					"Burn_Leaf_01",
					f * CFrame.new(4.32, 0, 0.3) * CFrame.Angles(0, math.rad(-random:NextNumber(50, 140)), 0)
				)
			end
			if random:NextNumber() < 0.45 then
				put(
					"Burn_Leaf_02",
					f * CFrame.new(-4.32, 0, 0.3) * CFrame.Angles(0, math.rad(random:NextNumber(50, 140)), 0)
				)
			end
		elseif SuburbsCoop.tall(cell) then
			put(`Work_Front_0{random:NextInteger(1, 2)}`, f)
			put("Work_FrontStop_01", f)
			put(`Garage_Roof_0{i % 3 + 1}`, f + Vector3.yAxis * (SuburbsCoop.TALL - ROOF))
			local back = behind(cell)
			if not (back and SuburbsCoop.tall(back)) then
				put("Work_Back_01", f)
			end
			for side = -1, 1, 2 do
				local next_ = beside(cell, side)
				if not (next_ and SuburbsCoop.tall(next_)) then
					put(`Work_Side_{if side > 0 then east else west}`, f)
				end
			end
			if cell.open then
				put("Work_Inside_01", f)
				leaves(put, f, "Work_Leaf", 4.32, random)
			else
				last = (last + random:NextInteger(1, 3) - 1) % 4 + 1
				put(`Work_Door_0{last}`, f)
			end
		else
			put(`Garage_Front{FRONTS[random:NextInteger(1, #FRONTS)]}_0{i * 5 % 7 % 2 + 1}`, f)
			put("Garage_FrontStop_01", f)
			put(`Garage_Roof_0{i % 3 + 1}`, f)
			if cell.open then
				put("Garage_Inside_01", f)
				leaves(put, f, "Garage_Leaf", 4.32, random)
			else
				last = (last + random:NextInteger(1, 9) - 1) % 10 + 1
				put(string.format("Garage_Door_%02d", last), f)
			end
		end
		if cell.kind == "Brick" and not SuburbsCoop.tall(cell) then
			for side = -1, 1, 2 do
				if not beside(cell, side) then
					put(`Garage_Side_{if side > 0 then east else west}`, f)
				end
			end
			if not cell.burned and random:NextNumber() < 0.6 then
				number = number % 12 + 1
				put(string.format("Garage_Number_%02d", number), f * CFrame.new(-3, 8.4, -0.03))
			end
		end
		if cell.open and not cell.burned then
			local things: { Rooms.Item } = if cell.kind == "Workshop"
				then Rooms.workshop(i)
				else Rooms.garage(i)
			for _, item in things do
				put(item.piece, f * item.frame, item.search)
			end
		elseif not cell.open and random:NextNumber() < 0.16 then
			out(put, f, random)
		end
	end
end

-- Ways up: a ladder or a stack of tyres against the end walls, at least one to every stretch of joined roofs.
local function climbs(put: Put)
	local n = 0
	for _, cell in cells do
		if cell.kind == "Metal" or cell.kind == "Brick" and cell.facing == 1 then
			continue
		end
		for side = -1, 1, 2 do
			-- the first cells have theirs only at a stretch's far end: the near one is as the owner approved it
			if beside(cell, side) or first(cell) and side == -1 then
				continue
			end
			local at = cell
			local back = behind(cell)
			if SuburbsCoop.tall(cell) then
				if back and not SuburbsCoop.tall(back) then
					at = back
				elseif cell.kind == "Brick" then
					continue
				end
			end
			local wall = at.at + Vector2.new(side * CELL.wide / 2, 0)
			n += 1
			if SuburbsCoop.tall(at) then -- a workshop's ladder stands on a crate's worth of bricks; its hoop is at the lip
				put("Coop_LadderTall_01", flat(wall, 0, Vector2.new(side, 0)))
			else
				put(
					if n % 2 == 0 then "Coop_Tyres_01" else "Coop_Ladder_01",
					flat(wall, 0, Vector2.new(side, 0))
				)
			end
		end
	end
end

type Gate = { at: Vector2, kind: string } -- Road has posts and a leaf, Path only posts, the others are damage
local GATES: { Gate } = {
	{ at = GARAGES.gates[1], kind = "Road" },
	{ at = GARAGES.gates[2], kind = "Main" },
	{ at = GARAGES.gates[3], kind = "Hole" },
	{ at = GARAGES.gates[4], kind = "Road" },
	{ at = GARAGES.gates[5], kind = "Down" },
	{ at = GARAGES.gates[6], kind = "Hole" },
	{ at = GARAGES.gates[7], kind = "Down" },
	{ at = GARAGES.gates[8], kind = "Path" },
}

-- The wall: panels from `from` towards `to`; the one nearest a gate is left out, or is broken.
local function wall(
	put: Put,
	edge: Edge,
	from: Vector2,
	to: Vector2,
	face: Vector2,
	skip: ((Vector2) -> boolean)?
)
	local way = (to - from).Unit
	local long = (to - from).Magnitude
	local pitch, count = SuburbsCoop.PANEL, math.ceil((to - from).Magnitude / SuburbsCoop.PANEL - 0.02)
	for n = 1, count do
		local last = n * pitch > long + 0.3 -- the end one laps over the one before it, a hand further out
		local at = from
			+ way * (if last then long - pitch / 2 else (n - 0.5) * pitch)
			+ face * (if last then 0.55 else 0)
		if skip and skip(at) then
			continue
		end
		local kind = "Wall"
		for _, gate in GATES do
			if
				(gate.at - at):Dot(face) < 8
				and (gate.at - at):Dot(face) > -8
				and math.abs((gate.at - at):Dot(way)) <= pitch / 2
			then
				kind = gate.kind
			end
		end
		local y = Land.height(at.X, at.Y)
		local f = flat(at, y, face)
		if kind == "Wall" then
			put("Gate_Wall_01", f)
			local a, b = at - way * pitch / 2, at + way * pitch / 2
			edge("Wall", Vector3.new(a.X, 0, a.Y), Vector3.new(b.X, 0, b.Y), 9)
		elseif kind == "Hole" then
			put("Coop_WallHole_01", f)
		elseif kind == "Down" then
			put("Coop_WallDown_01", f)
		else
			for side = -1, 1, 2 do
				put("Coop_Post_01", f * CFrame.new(side * (pitch / 2 - 0.5), 0, 0))
			end
			if kind == "Road" then
				put("Gate_Leaf_01", f * CFrame.new(pitch / 2 - 1.0, 0, 0) * CFrame.Angles(0, math.rad(68), 0))
			end
		end
	end
end

local function walls(put: Put, edge: Edge)
	local mouth, west = SuburbsCoop.MOUTH, -Vector2.xAxis
	put("Gate_Frame_01", flat(mouth, 0, west))
	put("Gate_Leaf_01", flat(mouth, 0, west) * CFrame.new(9.8, 0, 0) * CFrame.Angles(0, math.rad(62), 0))
	put("Gate_Leaf_01", flat(mouth, 0, west) * CFrame.new(-9.8, 0, 0) * CFrame.Angles(0, math.rad(172), 0))
	local half = 18.4 - SuburbsCoop.PANEL / 2
	local low, high = Vector2.new(GARAGES.low.X, SuburbsCoop.NORTH), GARAGES.high
	wall(put, edge, mouth - Vector2.yAxis * half, low, west)
	wall(put, edge, mouth + Vector2.yAxis * half, Vector2.new(low.X, high.Y), west)
	wall(put, edge, low, Vector2.new(high.X, low.Y), -Vector2.yAxis)
	wall(put, edge, Vector2.new(low.X, high.Y), high, Vector2.yAxis)
	wall(put, edge, Vector2.new(high.X, low.Y), high, Vector2.xAxis)
	for _, corner in { low, Vector2.new(high.X, low.Y), high, Vector2.new(low.X, high.Y) } do
		put("Coop_Post_01", flat(corner, Land.height(corner.X, corner.Y), west))
	end
end

function SuburbsCoop.build(put: Put, edge: Edge, random: Random)
	walls(put, edge)
	firstCells(put, random)
	restCells(put)
	climbs(put)
	for _, cell in cells do
		local way = Vector2.new(0, cell.facing)
		local f = flat(cell.at + way * CELL.deep / 2, 0, way)
		edge("Wall", f * Vector3.new(-5.35, 0, 0), f * Vector3.new(5.35, 0, 0))
		if not cell.open then -- nothing roots in the paving, so weeds take its outer edge where nobody goes in
			edge("Kerb", f * Vector3.new(-5.35, 0, -Land.APRON), f * Vector3.new(5.35, 0, -Land.APRON))
		end
	end
end

return table.freeze(SuburbsCoop)
