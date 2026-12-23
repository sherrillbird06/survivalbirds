--!strict
-- Util/ZoneMeadow: open ground grown a square at a time round the camera, the same for every player.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Piece = require(ReplicatedStorage.Shared.Util.SuburbsPiece)
local Spec = require(script.Parent.Spec)
local ZoneMeadow = require(ReplicatedStorage.Shared.Util.ZoneMeadow)
local ZonePlants = require(ReplicatedStorage.Shared.Util.ZonePlants)

local function field(name: string, more: any?): ZoneMeadow.Field
	local extra = more or {}
	return {
		seed = 7,
		low = Vector2.new(-320, -320),
		high = Vector2.new(320, 320),
		ground = function()
			return name, false
		end,
		height = function()
			return 0
		end,
		paths = extra.paths or {},
		planted = extra.planted or {},
	}
end

return function(t: Spec.T)
	t.test("a square always grows the same plants, and its neighbour different ones", function()
		local meadow = field("RuderalMeadow")
		local first, again, other =
			ZoneMeadow.plan(meadow, 3, 4), ZoneMeadow.plan(meadow, 3, 4), ZoneMeadow.plan(meadow, 4, 4)
		t.truthy(#first > 300, `a full meadow, not {#first} plants`)
		t.equal(#first, #again, "same count")
		for n, item in first do
			t.equal(item.piece, again[n].piece, "same piece")
			t.truthy(item.frame == again[n].frame, "same place")
		end
		local size = Vector3.xAxis * ZoneMeadow.SQUARE
		t.truthy((first[1].frame.Position + size - other[1].frame.Position).Magnitude > 0.01, "not a copy")
	end)

	t.test("a square holds only weeds and low grass, inside its own edges", function()
		local meadow = field("RuderalMeadow")
		local box = ZoneMeadow.box(meadow, 2, 5)
		for _, item in ZoneMeadow.plan(meadow, 2, 5) do
			local at = item.frame.Position
			t.equal(string.match(item.piece, "^%a+"), "Weed", item.piece)
			t.truthy(at.X >= box.low.X and at.X <= box.high.X, "x inside")
			t.truthy(at.Z >= box.low.Y and at.Z <= box.high.Y, "z inside")
		end
	end)

	t.test("nothing grows where the place holds its own plants, on a path or on ballast", function()
		local planted = { { low = Vector2.new(-400, -400), high = Vector2.new(0, 400) } }
		for _, item in ZoneMeadow.plan(field("DryMeadow", { planted = planted }), 4, 5) do
			t.truthy(item.frame.Position.X >= 0, "outside the planted box")
		end
		local path = { from = Vector2.new(-320, 32), to = Vector2.new(320, 32), half = 3 }
		for _, item in ZoneMeadow.plan(field("DryMeadow", { paths = { path } }), 5, 5) do
			t.truthy(math.abs(item.frame.Position.Z - 32) > 3, "off the path")
		end
		t.equal(#ZoneMeadow.plan(field("Ballast"), 5, 5), 0, "ballast")
	end)

	t.test("the squares round a spot cover every weed that can be drawn from it", function()
		local furthest = 0
		for x = 0, 400 do -- the limit differs from plant to plant
			local reach = ZonePlants.limit("Weed_Nettle_01", Vector3.new(x * 1.37, 0, x * 2.11), 1)
			furthest = math.max(furthest, reach or 0)
		end
		t.truthy(furthest <= ZoneMeadow.LOOK, `nettles go {furthest} studs`)
		local meadow = field("RuderalMeadow")
		local squares = ZoneMeadow.round(meadow, Vector2.new(10, -20))
		local last = -1
		for _, square in squares do
			t.truthy(square.away >= last and square.away <= ZoneMeadow.LOOK, "nearest first, none too far")
			last = square.away
		end
		t.equal(squares[1].away, 0, "the one stood in comes first")
		t.equal(#ZoneMeadow.round(meadow, Vector2.new(900, 900)), 0, "none outside the zone")
	end)

	t.test("work can be spread: a plan rests often", function()
		local rests = 0
		ZoneMeadow.plan(field("RuderalMeadow"), 1, 1)
		local meadow = field("RuderalMeadow")
		ZoneMeadow.plan(meadow, 1, 1, function()
			rests += 1
		end)
		t.truthy(rests > 300, `{rests} rests`)
	end)

	t.test("the ground under a square is looked up once a spot, not once a plant", function()
		local meadow, asked = field("RuderalMeadow"), 0
		meadow.ground = function()
			asked += 1
			return "RuderalMeadow", false
		end
		ZoneMeadow.plan(meadow, 1, 1)
		local across = ZoneMeadow.SQUARE / ZoneMeadow.GRID + 4
		t.truthy(asked <= across * across, `{asked} lookups`)
	end)

	t.test("squares meet with no bare strip between them", function()
		local meadow = field("RuderalMeadow")
		local strip = 0
		for j = 0, 3 do
			for _, item in ZoneMeadow.plan(meadow, 1, j) do
				strip += if item.frame.X > ZoneMeadow.box(meadow, 1, j).high.X - 1.2 then 1 else 0
			end
		end
		t.truthy(strip > 5, `{strip} plants in the last 1.2 studs`)
	end)

	t.test("nothing grows in the trunk of a tree the place holds", function()
		local meadow = field("RuderalMeadow")
		local box = ZoneMeadow.box(meadow, 1, 1)
		local tree = (box.low + box.high) / 2
		meadow.clear = { { at = tree, room = 6 } }
		for _, item in ZoneMeadow.plan(meadow, 1, 1) do
			local off = (Vector2.new(item.frame.X, item.frame.Z) - tree).Magnitude
			t.truthy(off >= 6, `{item.piece} {off} studs from the tree`)
		end
	end)

	t.test("the Suburbs' open ground grows, its roads, rails and water don't", function()
		local meadow = Piece.meadow()
		local grown = 0
		for _, spot in { Vector2.new(-668, 332), Vector2.new(632, -868), Vector2.new(732, 532) } do
			local at = (spot - meadow.low) // ZoneMeadow.SQUARE
			grown += #ZoneMeadow.plan(meadow, at.X, at.Y)
		end
		t.truthy(grown > 900, `{grown} plants on three squares of meadow`)
		-- the crossing road, the stream, the pond's shore
		for _, spot in { Vector2.new(834, -610), Vector2.new(620, -676), Vector2.new(-790, 590) } do
			local at = (spot - meadow.low) // ZoneMeadow.SQUARE
			for _, item in ZoneMeadow.plan(meadow, at.X, at.Y) do
				local x, z = item.frame.X, item.frame.Z
				local name, wet = Piece.ground(x, z)
				t.truthy(name ~= "OldAsphalt" and name ~= "Ballast", `{item.piece} on {name}`)
				-- the planner knows the ground to the nearest 2 studs
				local edge = false
				for _, by in { Vector2.new(2, 0), Vector2.new(-2, 0), Vector2.new(0, 2), Vector2.new(0, -2) } do
					local beside, damp = Piece.ground(x + by.X, z + by.Y)
					edge = edge or not (beside == "SiltBank" and damp)
				end
				t.truthy(
					edge or not (name == "SiltBank" and wet),
					`{item.piece} stands in the water at {x}, {z}`
				)
			end
		end
	end)
end
