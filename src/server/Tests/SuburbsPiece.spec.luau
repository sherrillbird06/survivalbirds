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
			t.truthy((again[i].frame.Position - item.frame.Position).Magnitude < 0.001, item.piece)
		end
	end)

	t.test("the street has at least ten houses, two in three open", function()
		local open = 0
		for _, house in Piece.HOUSES do
			open += if house.open then 1 else 0
		end
		t.truthy(#Piece.HOUSES >= 10, `{#Piece.HOUSES} houses`)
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

	t.test("each room holds 15 to 40 things, 1 to 3 of them to search", function()
		for _, size in { Vector2.new(22, 32), Vector2.new(25, 35), Vector2.new(22, 34) } do
			for seed = 1, 3 do
				local count: { [string]: number } = { living = 0, entry = 0 }
				local search: { [string]: number } = { living = 0, entry = 0 }
				for _, item in Rooms.plan(size, if seed % 2 == 0 then 1 else -1, seed, true) do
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
		for seed = 1, 3 do
			t.truthy(#Rooms.garage(seed) >= 15, `garage {seed}: {#Rooms.garage(seed)}`)
		end
	end)

	t.test("nothing in a house blocks the way from the porch to the middle of the room", function()
		for _, size in { Vector2.new(22, 32), Vector2.new(25, 35), Vector2.new(22, 34) } do
			for s = -1, 1, 2 do
				for seed = 1, 3 do
					local cross = -size.Y / 2 + Rooms.LIVING
					local porch = (cross + size.Y / 2) / 2
					local door = -s * (size.X / 2 - 4.6)
					local way = {
						Vector3.new(s * (size.X / 2 - 1), Rooms.FLOOR, porch),
						Vector3.new(door, Rooms.FLOOR, porch),
						Vector3.new(door, Rooms.FLOOR, cross - 4),
						Vector3.new(-s * 2.6, Rooms.FLOOR, cross - 9),
					}
					local items = Rooms.plan(size, s, seed, true)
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
		for seed = 1, 3 do
			local size = Vector2.new(22, 32)
			for _, item in Rooms.plan(size, 1, seed, true) do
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
			t.equal(Piece.height(at.X, at.Y) < -5, cell.open and Piece.stands(cell), cell.row)
		end
	end)

	t.test("weeds get an edge to root along every shut garage's apron", function()
		for _, cell in Layout.cells() do
			if (cell.row ~= "Second" and cell.row ~= "Third") or cell.at.X > Piece.CELLS_TO then
				continue
			end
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
