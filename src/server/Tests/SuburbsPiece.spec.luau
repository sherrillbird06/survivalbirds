--!strict
-- The Suburbs' first street: every piece is in the kit, houses stand level and clear of the lane, rooms
-- are full but can be walked through, and nothing roots under the gas pipe.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage.Shared
local Spec = require(script.Parent.Spec)
local Kit = require(Shared.Config.SuburbsKit)
local ZoneKit = require(Shared.Config.ZoneKit)
local Zone = require(Shared.Config.SuburbsZone)
local Layout = require(Shared.Util.ZoneLayout)
local Palette = require(Shared.Util.TerrainPalette)
local Piece = require(Shared.Util.SuburbsPiece)
local SuburbsGround = require(script.Parent.Parent.Config.SuburbsGround)
local Rooms = require(Shared.Util.SuburbsRooms)
local Land = require(Shared.Util.SuburbsLand)
local Coop = require(Shared.Util.SuburbsCoop)
local Camps = require(Shared.Util.SuburbsCamps)

local SIZES: { Vector2 } = {}
for _, letter in { "A", "B", "C", "D", "E", "F", "G", "H" } do
	table.insert(SIZES, Land.KITS[letter].size)
end
local HALF = 1 -- half a player's width

-- Whether a player standing on the floor at `spot` would be inside an item.
local function blocks(item: Rooms.Item, spot: Vector3): boolean
	local solid = Kit.SOLID[item.piece] or Kit.PRECISE[item.piece]
	if not solid then
		return false
	end
	local piece = Kit.PIECES[item.piece]
	local at = (item.frame * CFrame.new(piece.middle)):PointToObjectSpace(spot + Vector3.new(0, 2.5, 0))
	return math.abs(at.X) < piece.size.X / 2 + HALF
		and math.abs(at.Z) < piece.size.Z / 2 + HALF
		and math.abs(at.Y) < piece.size.Y / 2 + 2
end

return function(t: Spec.T)
	local list, lines = Piece.build()

	t.test("every piece is one the kit has", function()
		for _, item in list do
			t.truthy(Kit.PIECES[item.piece] or ZoneKit.PIECES[item.piece], item.piece)
		end
	end)

	t.test("the piece comes out the same however often it is asked for", function()
		local again = Piece.build()
		t.equal(#again, #list)
		for i, item in list do
			t.equal(again[i].piece, item.piece)
			t.truthy(again[i].frame:FuzzyEq(item.frame, 0.001), item.piece)
			t.equal(again[i].search, item.search, item.piece)
		end
	end)

	t.test("the lanes have at least forty houses, two in three open", function()
		local open = 0
		for _, house in Piece.HOUSES do
			open += if house.open then 1 else 0
		end
		t.truthy(#Piece.HOUSES >= 40, `{#Piece.HOUSES} houses`)
		t.truthy(open / #Piece.HOUSES > 0.55, `{open} open`)
	end)

	t.test("no house stands on a lane or on another house, and its ground is level", function()
		for i, house in Piece.HOUSES do
			local w, d = house.size.X / 2, house.size.Y / 2
			for _, corner in
				{ Vector2.new(-w, -d), Vector2.new(w, -d), Vector2.new(w, d), Vector2.new(-w, d) }
			do
				local at = house.frame * Vector3.new(corner.X, 0, corner.Y)
				t.near(Piece.height(at.X, at.Z), house.frame.Y, 0.25, house.name)
				for _, path in Zone.PATHS do
					local off = Layout.toPath(path.points, Vector2.new(at.X, at.Z))
					t.truthy(off > path.width / 2 + 1, `{house.name} on {path.name}`)
				end
			end
			for j = i + 1, #Piece.HOUSES do
				local gap = (Piece.HOUSES[j].frame.Position - house.frame.Position).Magnitude
				t.truthy(gap > 34, `{house.name} and {Piece.HOUSES[j].name}: {gap}`)
			end
		end
	end)

	t.test("neighbours on a lane are never the same house", function()
		for i, house in Piece.HOUSES do
			for j = i + 1, #Piece.HOUSES do
				local other = Piece.HOUSES[j]
				local gap = (other.frame.Position - house.frame.Position).Magnitude
				if gap < 90 and not (house.first and other.first) then
					t.truthy(house.kit ~= other.kit, `{house.name} and {other.name} are both {house.kit}`)
				end
			end
		end
	end)

	t.test("every other building has level ground of its own, off the lanes", function()
		for _, pad in Land.PADS do
			for _, corner in
				{ Vector2.new(-1, -1), Vector2.new(1, -1), Vector2.new(1, 1), Vector2.new(-1, 1) }
			do
				local at = pad.frame * Vector3.new(corner.X * pad.size.X / 2, 0, corner.Y * pad.size.Y / 2)
				t.near(Land.height(at.X, at.Z), pad.frame.Y, 0.25, `the ground at {pad.frame.Position}`)
			end
		end
		for _, house in Land.SPECIAL do
			for _, other in Piece.HOUSES do
				local gap = (other.frame.Position - house.frame.Position).Magnitude
				t.truthy(gap > 34, `{house.name} and {other.name}: {gap}`)
			end
		end
		t.equal(#Land.SPECIAL, 2, "the burned house and the shop")
	end)

	-- How far `spot` is outside a box `size` across and deep about `frame`, seen from above.
	local function clear(frame: CFrame, size: Vector2, spot: Vector3): number
		local at = frame:PointToObjectSpace(spot)
		return math.max(math.abs(at.X) - size.X / 2, math.abs(at.Z) - size.Y / 2)
	end

	t.test("every wreck of a built kind stands on the ground, clear of the houses and garages", function()
		local cells = Layout.cells()
		for _, wreck in Zone.WRECKS do
			local pieces = Piece.WRECKS[wreck.kind]
			if not pieces then
				continue -- the farm's tractor is still to come
			end
			local on = Piece.rest(wreck.at, wreck.turn)
			local found = 0
			for _, item in list do
				if item.piece == pieces[1] and (item.frame.Position - on.Position).Magnitude < 0.01 then
					found += 1
					t.equal(item.search == true, wreck.search, `{wreck.kind} at {wreck.at}`)
				end
			end
			t.equal(found, 1, `{wreck.kind} at {wreck.at}`)
			local long = Kit.PIECES[pieces[1]].size.X / 2
			for _, along in { -long, -long / 2, 0, long / 2, long } do
				local spot = on * Vector3.new(along, 0, 0)
				t.near(spot.Y, Land.height(spot.X, spot.Z), 0.7, `{wreck.kind} at {wreck.at}`)
				for _, group in { Piece.HOUSES, Land.SPECIAL } do
					for _, house in group do
						local gap = clear(house.frame, house.size, spot)
						t.truthy(gap > 2.5, `{wreck.kind} at {wreck.at} is in {house.name}`)
					end
				end
				for _, cell in cells do
					local gap = clear(
						CFrame.new(cell.at.X, 0, cell.at.Y),
						Vector2.new(cell.size.X, cell.size.Z),
						Vector3.new(spot.X, 0, spot.Z)
					)
					t.truthy(gap > 2, `{wreck.kind} at {wreck.at} is in a garage`)
				end
			end
		end
	end)

	t.test("the shop and the burned house stand whole, with something to find in each", function()
		for _, house in Land.SPECIAL do
			for _, piece in Camps.PIECES[house.kit] do
				local found = 0
				for _, item in list do
					if
						item.piece == piece
						and (item.frame.Position - house.frame.Position).Magnitude < 0.01
					then
						found += 1
					end
				end
				t.equal(found, 1, piece)
			end
			local searches = 0
			for _, item in list do
				if item.search and clear(house.frame, house.size, item.frame.Position) < 0 then
					searches += 1
				end
			end
			t.truthy(searches >= 1, `nothing to find in {house.name}`)
		end
	end)

	t.test(
		"the squatters live in an open house, with their washing in its yard and a rag on its gate",
		function()
			local house = Piece.HOUSES[Camps.SQUAT]
			t.truthy(house.open, house.name)
			for _, piece in { "Camp_Washing_01", "Camp_ChopBlock_01", "Camp_Rag_01" } do
				local found = 0
				for _, item in list do
					if item.piece == piece then
						found += 1
						t.truthy((item.frame.Position - house.frame.Position).Magnitude < 50, piece)
					end
				end
				t.equal(found, 1, piece)
			end
		end
	)

	t.test("the chop shop leaves the alley past it open, and stands in no open doorway", function()
		local at: Vector2 = Zone.CAMPS[1].at
		local solids: { { piece: string, frame: CFrame, size: Vector2 } } = {}
		for _, item in list do
			local piece = Kit.PIECES[item.piece]
			local p = item.frame.Position
			if
				(Kit.SOLID[item.piece] or Kit.PRECISE[item.piece])
				and math.abs(p.X - at.X) < 80
				and math.abs(p.Z - at.Y) < 50
			then
				local frame = item.frame * CFrame.new(piece.middle)
				if frame.Y - piece.size.Y / 2 < item.frame.Y + 5 then -- not over a head
					table.insert(
						solids,
						{ piece = item.piece, frame = frame, size = Vector2.new(piece.size.X, piece.size.Z) }
					)
				end
			end
		end
		t.truthy(#solids > 10, `only {#solids} solid things there`)
		for _, cell in Layout.cells() do
			local door = cell.at + Vector2.new(0, cell.facing * (Zone.CELL.deep / 2 + 3))
			if cell.open and not cell.burned and (door - at).Magnitude < 60 then
				for _, item in solids do
					if string.match(item.piece, "^Garage") then
						continue -- its own walls and floor
					end
					local gap = clear(item.frame, item.size, Vector3.new(door.X, item.frame.Y, door.Y))
					t.truthy(gap > 2, `{item.piece} blocks a garage somebody can go into`)
				end
			end
		end
		-- a way 6 studs wide, walked from one end to the other along the tin row
		local function open(x: number, z: number): boolean
			for _, item in solids do
				if clear(item.frame, item.size, Vector3.new(x, item.frame.Y, z)) < 3 then
					return false
				end
			end
			return true
		end
		local first, last = at.X - 40, at.X + 40
		local seen: { [number]: boolean } = {}
		local queue: { Vector2 } = {}
		local function look(x: number, z: number)
			local key = x * 1000 + z
			if x >= first and x <= last and z >= 84 and z <= 113 and not seen[key] and open(x, z) then
				seen[key] = true
				table.insert(queue, Vector2.new(x, z))
			end
		end
		for z = 84, 113 do
			look(first, z)
		end
		local i, through = 1, false
		while i <= #queue and not through do
			local spot = queue[i]
			through = spot.X >= last
			look(spot.X + 1, spot.Y)
			look(spot.X - 1, spot.Y)
			look(spot.X, spot.Y + 1)
			look(spot.X, spot.Y - 1)
			i += 1
		end
		t.truthy(through, "nobody can walk past the chop shop")
	end)

	t.test("every stretch of lane is fenced on after its last gate", function()
		-- the stretch over the line once lost every bay past its gates
		local points = Layout.path("Halt Lane").points
		local last = Layout.length(points)
		local found: { [number]: number } = { [1] = 0, [-1] = 0 }
		for _, item in list do
			if string.match(item.piece, "^Yard_Fence") then
				local spot = Vector2.new(item.frame.X, item.frame.Z)
				local off, along = Layout.toPath(points, spot)
				if off < Land.FENCE + 1 and along > last - 60 then
					local on, way = Layout.pointAt(points, along)
					local side = if (spot - on):Dot(Vector2.new(way.Y, -way.X)) > 0 then 1 else -1
					found[side] += 1
				end
			end
		end
		t.truthy(found[1] >= 2 and found[-1] >= 2, `{found[1]} and {found[-1]} bays at the lane's end`)
	end)

	t.test("the garage fronts are still the ones the owner approved", function()
		-- they share dice with the first street's fences: if this fails, a change there has dealt them again
		local sum, count = 0, 0
		for _, item in list do
			local p = item.frame.Position
			if string.match(item.piece, "^Garage") and p.X < 480 then
				count += 1
				for i = 1, #item.piece do
					sum = (sum * 31 + string.byte(item.piece, i)) % 1000000007
				end
				sum = (sum * 31 + math.round(p.X * 10) + math.round(p.Z * 10) * 7) % 1000000007
			end
		end
		t.equal(count, 840)
		t.equal(sum, 885802600)
	end)

	t.test("no weeds grow up through a car in a meadow", function()
		local clears = Piece.meadow().clear
		assert(clears, "the meadow has its trees")
		for _, item in list do
			local piece = Kit.PIECES[item.piece]
			local left = false -- where it stopped, and not on the chop shop's hoist
			for _, wreck in Zone.WRECKS do
				left = left or (wreck.at - Vector2.new(item.frame.X, item.frame.Z)).Magnitude < 1
			end
			if left and string.match(item.piece, "^Wreck_[LMUT]") then
				for x = -piece.size.X / 2 + 1, piece.size.X / 2 - 1 do
					local spot = item.frame * CFrame.new(piece.middle) * Vector3.new(x, 0, 0)
					local covered = false
					for _, mark in clears do
						covered = covered or (mark.at - Vector2.new(spot.X, spot.Z)).Magnitude < mark.room
					end
					t.truthy(covered, `{item.piece} at {spot}`)
				end
			end
		end
	end)

	t.test("no stretch of gas pipe lies inside another", function()
		local pipes: { CFrame } = {}
		for _, item in list do
			if item.piece == "Gas_Run_01" or item.piece == "Gas_Rise_01" then
				for _, other in pipes do
					local gap = (other.Position - item.frame.Position).Magnitude
					t.truthy(gap > 11, `two pipes {gap} studs apart at {item.frame.Position}`) -- the short one is 12 long
				end
				table.insert(pipes, item.frame)
			end
		end
	end)

	t.test("no building stands on ground where each player's machine grows the weeds", function()
		local function held(frame: CFrame, size: Vector2, what: string)
			for _, corner in
				{ Vector2.new(-1, -1), Vector2.new(1, -1), Vector2.new(1, 1), Vector2.new(-1, 1) }
			do
				local spot = frame * Vector3.new(corner.X * size.X / 2, 0, corner.Y * size.Y / 2)
				local inside = false
				for _, box in Piece.PLANTED do
					inside = inside
						or spot.X > box.low.X - 0.5
							and spot.X < box.high.X + 0.5
							and spot.Z > box.low.Y - 0.5
							and spot.Z < box.high.Y + 0.5
				end
				t.truthy(inside, `{what} at {spot}`)
			end
		end
		for _, house in Land.SPECIAL do
			held(house.frame, house.size, house.name)
		end
		for _, house in Piece.HOUSES do
			held(house.frame, house.size, house.name)
		end
		for _, cell in Layout.cells() do
			held(CFrame.new(cell.at.X, 0, cell.at.Y), Vector2.new(cell.size.X, cell.size.Z), cell.row)
		end
		for _, item in list do
			if item.piece == "Yard_Shed_01" then
				local piece = Kit.PIECES[item.piece]
				held(
					item.frame * CFrame.new(piece.middle),
					Vector2.new(piece.size.X, piece.size.Z),
					item.piece
				)
			end
		end
	end)

	t.test("every garage has a front, a roof and, when it is shut, a door", function()
		local fronts, roofs, doors, pits = 0, 0, 0, 0
		for _, item in list do
			local name = item.piece
			fronts += if string.match(name, "^Garage_Front%u%l+_0") and name ~= "Garage_FrontStop_01"
					or string.match(name, "^Work_Front_")
					or string.match(name, "^Burn_Front_")
					or string.match(name, "^Tin_[SO]")
				then 1
				else 0
			roofs += if string.match(name, "^%a+_Roof_") and string.match(name, "^[GB]")
					or string.match(name, "^Tin_[SO]")
				then 1
				else 0
			doors += if string.match(name, "^Garage_Door")
					or string.match(name, "^Work_Door")
					or string.match(name, "^Tin_Shut")
				then 1
				else 0
			pits += if string.match(name, "^Garage_Inside_0")
					or string.match(name, "^Work_Inside_0")
					or string.match(name, "^Burn_Inside_0")
					or name == "Tin_Open_01"
				then 1
				else 0
		end
		local cells, open = Layout.cells(), 0
		for _, cell in cells do
			open += if cell.open then 1 else 0
		end
		t.equal(fronts, #cells, "fronts")
		t.equal(roofs, #cells, "roofs")
		t.equal(doors, #cells - open, "doors")
		t.equal(pits, open, "pits")
	end)

	t.test("the wall round the garages has a way through at each of its gates", function()
		for _, gate in Zone.GARAGES.gates do
			local near = math.huge
			local shut = math.huge
			for _, item in list do
				local at = Vector2.new(item.frame.X, item.frame.Z)
				if string.match(item.piece, "^Gate_Wall") then
					shut = math.min(shut, (at - gate).Magnitude)
				elseif
					string.match(item.piece, "^Coop_Wall")
					or item.piece == "Coop_Post_01"
					or item.piece == "Gate_Frame_01"
				then
					near = math.min(near, (at - gate).Magnitude)
				end
			end
			t.truthy(near < 18, `nothing marks the gate at {gate}: {near}`)
			t.truthy(shut > 7.6, `a whole panel {shut} studs from the gate at {gate}`)
		end
	end)

	t.test("there is a way up onto every stretch of roofs", function()
		local ups: { Vector3 } = {}
		for _, item in list do
			if string.match(item.piece, "^Coop_Ladder") or string.match(item.piece, "^Coop_Tyres") then
				table.insert(ups, item.frame.Position)
				for _, cell in Layout.cells() do -- and it stands outside every garage
					local foot = item.frame * Vector3.new(0, 0, -1.4)
					local dx, dz = math.abs(foot.X - cell.at.X), math.abs(foot.Z - cell.at.Y)
					t.truthy(dx > Zone.CELL.wide / 2 or dz > Zone.CELL.deep / 2, `{item.piece} at {foot}`)
				end
			end
		end
		for _, row in Zone.GARAGES.rows do
			if row.kind == "Metal" then
				continue
			end
			local from = row.from
			local ends = table.clone(row.gaps)
			table.insert(ends, row.to + 13)
			for _, gap in ends do
				local found = false
				for _, up in ups do
					local deep = Zone.CELL.deep * (if row.double then 2 else 1)
					found = found
						or up.Z > row.z and up.Z < row.z + deep and up.X > from - 12 and up.X < gap + 12
				end
				t.truthy(found, `{row.name} from {from} to {gap}`)
				from = gap + 13
			end
		end
	end)

	t.test("each way through the burned row opens on both sides", function()
		local count = 0
		for _, cell in Layout.cells() do
			if Coop.through(cell) then
				count += 1
				local other = false
				for _, back in Layout.cells() do
					other = other
						or Coop.through(back)
							and math.abs(back.at.X - cell.at.X) < 1
							and back.facing == -cell.facing
				end
				t.truthy(other, `{cell.at}`)
			end
		end
		t.equal(count, 6)
	end)

	t.test("each room holds 15 to 40 things, 1 to 3 of them to search", function()
		for _, size in SIZES do
			for seed = 1, 4 do -- the fourth is the squatters'
				local count: { [string]: number } = { living = 0, entry = 0 }
				local search: { [string]: number } = { living = 0, entry = 0 }
				for _, item in Rooms.plan(size, if seed % 2 == 0 then 1 else -1, seed, true, seed == 4) do
					count[item.room] += 1
					search[item.room] += if item.search then 1 else 0
				end
				for room, n in count do
					t.truthy(n >= 15 and n <= 40, `{room} {seed}: {n} things`)
					t.truthy(
						search[room] >= 1 and search[room] <= 3,
						`{room} {seed}: {search[room]} searches`
					)
				end
			end
		end
		for seed = 1, 4 do -- the fourth is the squatters'
			t.truthy(#Rooms.garage(seed) >= 15, `garage {seed}: {#Rooms.garage(seed)}`)
			t.truthy(#Rooms.workshop(seed) >= 15, `workshop {seed}: {#Rooms.workshop(seed)}`)
		end
	end)

	t.test("nothing in a house blocks the way from the porch to the middle of the room", function()
		for _, size in SIZES do
			for s = -1, 1, 2 do
				for seed = 1, 4 do -- the fourth is the squatters'
					local cross = -size.Y / 2 + Rooms.LIVING
					local porch = (cross + size.Y / 2) / 2
					local door = -s * (size.X / 2 - 4.6)
					local way = {
						Vector3.new(s * (size.X / 2 - 1), Rooms.FLOOR, porch),
						Vector3.new(door, Rooms.FLOOR, porch),
						Vector3.new(door, Rooms.FLOOR, cross - 4),
						Vector3.new(-s * 2.6, Rooms.FLOOR, cross - 9),
					}
					local items = Rooms.plan(size, s, seed, true, seed == 4)
					for leg = 1, #way - 1 do
						for step = 0, 10 do
							local spot = way[leg]:Lerp(way[leg + 1], step / 10)
							for _, item in items do
								t.truthy(not blocks(item, spot), `{item.piece} {seed} at {spot}`)
							end
						end
					end
				end
			end
		end
	end)

	t.test("every room thing stays inside its house", function()
		for seed = 1, 4 do -- the fourth is the squatters'
			local size = Vector2.new(22, 32)
			for _, item in Rooms.plan(size, 1, seed, true, seed == 4) do
				local at = item.frame * Kit.PIECES[item.piece].middle
				t.truthy(math.abs(at.X) < size.X / 2 and math.abs(at.Z) < size.Y / 2, item.piece)
				t.truthy(at.Y > Rooms.FLOOR and at.Y < 12.5, item.piece)
			end
		end
	end)

	t.test("no garage floor lies on lumpy ground", function()
		for _, cell in Layout.cells() do
			for dx = -4, 4, 4 do
				for dz = -9, 9, 6 do
					local name = Piece.ground(cell.at.X + dx, cell.at.Y + dz)
					t.truthy(name ~= "Cinder" and name ~= "Ballast", `{name} under {cell.row}`)
				end
			end
		end
	end)

	t.test("the ground is dug out under every open garage's pit", function()
		for _, cell in Layout.cells() do
			local at = cell.at - Vector2.new(0, cell.facing * 0.3)
			t.equal(Piece.height(at.X, at.Y) < -5, cell.open, cell.row)
		end
	end)

	t.test("weeds get an edge to root along every shut garage's apron", function()
		for _, cell in Layout.cells() do
			local edge = cell.at.Y + cell.facing * (Zone.CELL.deep / 2 + Piece.APRON)
			local found = false
			for _, line in lines do
				local middle = (line.from + line.to) / 2
				found = found
					or line.kind == "Kerb"
						and math.abs(middle.X - cell.at.X) < 1
						and math.abs(middle.Z - edge) < 0.5
			end
			t.equal(found, not cell.open, `{cell.row} at {cell.at.X}`)
			t.equal((Piece.ground(cell.at.X, edge - cell.facing * 0.5)), "OldAsphalt")
			t.truthy(Piece.ground(cell.at.X, edge + cell.facing * 0.5) ~= "OldAsphalt", "soil past the apron")
		end
	end)

	t.test("garages in line that open opposite ways each have paving at their own doors", function()
		for _, cell in Layout.cells() do
			local door = cell.at.Y + cell.facing * (Zone.CELL.deep / 2 + Piece.APRON - 2)
			t.equal((Piece.ground(cell.at.X, door)), "OldAsphalt", `{cell.row} at {cell.at.X}`)
		end
	end)

	t.test("the walk to every house goes through a gate", function()
		local posts: { Vector3 } = {}
		for _, item in list do
			if item.piece == "Yard_GatePost_01" then
				table.insert(posts, item.frame.Position)
			end
		end
		for n, house in Piece.HOUSES do
			local walk = house.porch * (house.size.X / 2 + 9)
			local through = false
			for i = 1, #posts, 2 do
				local a = house.frame:PointToObjectSpace(posts[i])
				local b = house.frame:PointToObjectSpace(posts[i + 1])
				through = through
					or a.Z < 0
						and a.Z > -60
						and math.min(a.X, b.X) < walk - 1.6
						and math.max(a.X, b.X) > walk + 1.6
			end
			t.truthy(through, `house {n} has no gate on its walk`)
		end
	end)

	t.test("nothing is put up twice in one place", function()
		local seen: { [string]: boolean } = {}
		for _, item in list do
			local p, look = item.frame.Position, item.frame.LookVector
			local key = string.format("%s %.1f %.1f %.1f %.1f", item.piece, p.X, p.Y, p.Z, look.X)
			t.truthy(not seen[key], `two of {key}`)
			seen[key] = true
		end
	end)

	t.test("no fence panel reaches into a gate", function()
		local posts: { Vector3 } = {}
		for _, item in list do
			if item.piece == "Yard_GatePost_01" then
				table.insert(posts, item.frame.Position)
			end
		end
		local flat = Vector3.new(1, 0, 1)
		for i = 1, #posts, 2 do
			local middle, span = (posts[i] + posts[i + 1]) / 2, (posts[i + 1] - posts[i]) * flat
			local way = span.Unit
			for _, item in list do
				if not string.match(item.piece, "^Yard_Fence") then
					continue
				end
				for _, ends in { -1, 1 } do
					local tip = item.frame * Vector3.new(ends * Kit.PIECES[item.piece].size.X / 2, 0, 0)
						- middle
					local across = math.abs(tip:Dot(Vector3.new(-way.Z, 0, way.X)))
					local into = span.Magnitude / 2 - math.abs(tip:Dot(way))
					t.truthy(across > 2 or into < 0.3, `{into} studs into gate {(i + 1) / 2}`)
				end
			end
		end
	end)

	t.test("the gas comes down outside each house's front wall, clear of its windows", function()
		local info, drops = Kit.PIECES.Gas_House_01, 0
		for _, item in list do
			if item.piece ~= "Gas_House_01" then
				continue
			end
			drops += 1
			for _, house in Piece.HOUSES do
				local at = house.frame:PointToObjectSpace(item.frame.Position)
				if at.Magnitude > 40 then
					continue
				end
				local front = -house.size.Y / 2
				local windows = (Kit.PIECES :: any)[`Izba_{house.kit}_WinFront`]
				t.truthy(
					at.Z + info.middle.Z + info.size.Z / 2 < front + 0.4,
					`{house.name}: a pipe in the room`
				)
				t.truthy(math.abs(at.X) - 0.15 > windows.size.X / 2, `{house.name}: a pipe across a window`)
			end
		end
		t.truthy(drops >= 5, `{drops} drops`)
	end)

	t.test("every house has a door in its doorway", function()
		local doors = 0
		for _, item in list do
			doors += if item.piece == "Izba_Door_01" then 1 else 0
		end
		t.equal(doors, #Piece.HOUSES)
	end)

	t.test("open house doors swing into the house, not across the porch", function()
		local leaf = Kit.PIECES.Izba_Door_01.middle * 2 -- from the hinge to the far edge
		for _, house in Piece.HOUSES do
			for _, item in list do
				local hinge = house.frame:PointToObjectSpace(item.frame.Position)
				if
					item.piece ~= "Izba_Door_01"
					or math.abs(hinge.X) > house.size.X / 2
					or math.abs(hinge.Z) > 20
				then
					continue
				end
				local tip = house.frame:PointToObjectSpace(item.frame * Vector3.new(leaf.X, 0, 0))
				local inside = math.abs(hinge.X) - math.abs(tip.X)
				if house.open then
					t.truthy(inside > 3, `{house.name}: {inside}`)
				else
					t.near(inside, 0, 0.1, house.name)
				end
			end
		end
	end)

	t.test("the halt stands on level ground, off the lane, with a way over the line", function()
		local crossing, slabs = 0, 0
		local halt = Layout.path("Halt Lane")
		for _, item in list do
			if not ZoneKit.PIECES[item.piece] or string.find(item.piece, "^Mark") then
				continue
			end
			local at = item.frame.Position
			local off = Layout.toPath(halt.points, Vector2.new(at.X, at.Z))
			if string.find(item.piece, "Crossing") then
				crossing += 1
				t.truthy(off < 8, `planks {off} off the lane`)
			elseif string.find(item.piece, "Slab") then
				slabs += 1
				t.near(Piece.height(at.X, at.Z), Zone.BANK.height, 0.05, "under the platform")
			elseif string.find(item.piece, "Kassa") then
				t.truthy(off > halt.width / 2 + 5, `the ticket office is {off} from the lane`)
				for dx = -5, 5, 5 do
					for dz = -5, 5, 5 do
						t.near(Piece.height(at.X + dx, at.Z + dz), Zone.BANK.height, 0.05, "under the office")
					end
				end
			elseif string.find(item.piece, "Low") then
				t.near(Piece.height(at.X, at.Z), Zone.BANK.height, 0.05, "under the low platform")
			end
		end
		t.equal(crossing, 3, "planks as wide as the lane")
		t.equal(slabs * 5, Zone.HALT.length, "the platform's length")
	end)

	t.test("the ground is only what the palette has", function()
		for x = Zone.LOW.X, Zone.HIGH.X, 37 do
			for z = Zone.LOW.Y, Zone.HIGH.Y, 31 do
				t.truthy(Palette.slotOf(Piece.ground(x, z)) > 0, "a slot")
			end
		end
	end)

	t.test("water, roads, tree lines and old beds each show in the ground", function()
		local stream = Zone.RAVINE.points[3]
		local wet = 0
		for z = -Zone.RAVINE.floor, Zone.RAVINE.floor do
			local name, soaked = Piece.ground(stream.X, stream.Y + z)
			wet += if name == "SiltBank" and soaked then 1 else 0
		end
		t.truthy(wet >= 4, `the stream's bed is {wet} studs across`)
		t.equal((Piece.ground(Zone.POND.at.X, Zone.POND.at.Y)), "SiltBank", "the pond's floor")
		for turn = 0, 350, 10 do -- the pond's rim holds its water in, all the way round
			local way = Vector2.new(math.cos(math.rad(turn)), math.sin(math.rad(turn)))
			local top = -math.huge
			for out = 60, 110, 2 do
				local at = Zone.POND.at + way * out
				top = math.max(top, Piece.height(at.X, at.Y))
			end
			t.truthy(top > Zone.POND.water + 1, `the rim at {turn} degrees`)
		end
		for _, point in Layout.path("Crossing Road").points do
			local rails = math.abs(point.Y - Zone.RAIL_Z) < 10 -- where the road goes over the track
			t.equal(
				(Piece.ground(point.X, point.Y)),
				if rails then "Ballast" else "OldAsphalt",
				"the crossing road"
			)
		end
		for _, bed in Piece.BEDS do
			for _, house in Piece.HOUSES do
				local off = Vector2.new(house.frame.X, house.frame.Z) - bed.at
				t.truthy(off.Magnitude > 30, `beds under {house.name}`)
			end
		end
		t.truthy(#Piece.BEDS > 20, `{#Piece.BEDS} plots have old beds`)
	end)

	t.test("the water tower's far copy stands where the tower does", function()
		local shaft
		for _, item in Piece.build() do
			if item.piece == "Tower_Shaft_01" then
				shaft = item.frame
			end
		end
		t.truthy(shaft, "the tower is in the piece")
		local function bounds(names: { string }): (Vector3, Vector3)
			local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
			for _, name in names do
				local info = Kit.PIECES[name]
				t.truthy(info, `{name} is in the kit`)
				low, high = low:Min(info.middle - info.size / 2), high:Max(info.middle + info.size / 2)
			end
			return low, high
		end
		local low, high = bounds({ "Tower_Shaft_01", "Tower_House_01", "Tower_Roof_01" })
		local farLow, farHigh = bounds(Piece.TOWER_FAR)
		t.truthy((low - farLow).Magnitude < 4, `foot: {low} and {farLow}`)
		t.truthy((high - farHigh).Magnitude < 4, `top: {high} and {farHigh}`)
	end)

	t.test("every sculpted ground tile fits one mesh and wears a ground of the palette", function()
		local count = 0
		for name, tile in SuburbsGround.TILES do
			count += 1
			t.truthy(tile.triangles < 20000, `{name} has {tile.triangles} triangles`)
			t.truthy(Palette.slotOf(tile.ground, tile.wet) > 0, name)
		end
		t.truthy(count > 0, "there is ground")
	end)
end
