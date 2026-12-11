--!strict
-- How worn a road is, where, and what it's lost
-- (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §6.1-6.2).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local RoadCondition = require(ReplicatedStorage.Shared.Util.RoadCondition)
local RoadGrowth = require(ReplicatedStorage.Shared.Util.RoadGrowth)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)
local RoadKitLayout = require(ReplicatedStorage.Shared.Config.RoadKitLayout)

type Rect2 = RoadCondition.Rect2

local function area(r: Rect2): number
	return (r.a1 - r.a0) * (r.b1 - r.b0)
end

local function overlap(p: Rect2, q: Rect2): number
	local a = math.min(p.a1, q.a1) - math.max(p.a0, q.a0)
	local b = math.min(p.b1, q.b1) - math.max(p.b0, q.b0)
	return math.max(a, 0) * math.max(b, 0)
end

local function mean(age: number): number
	local sum, n = 0, 0
	for x = -1000, 1000, 40 do
		for z = -1000, 1000, 40 do
			sum += RoadCondition.at(x, z, age)
			n += 1
		end
	end
	return sum / n
end

return function(t: Spec.T)
	t.test("condition stays in 0..1 and repeats", function()
		for x = -900, 900, 61 do
			for z = -900, 900, 67 do
				for _, age in { 0, 0.5, 1 } do
					local c = RoadCondition.at(x, z, age)
					t.truthy(c >= 0 and c <= 1, `condition {c} at {x}, {z}`)
					t.equal(RoadCondition.at(x, z, age), c, `the same condition at {x}, {z}`)
				end
			end
		end
	end)

	t.test("older districts are worse", function()
		local old, young = mean(0.9), mean(0.3)
		t.truthy(old > young + 0.3, `mean {old} at age 0.9 against {young} at 0.3`)
	end)

	t.test("a long road varies", function()
		local seen, kinds = {}, 0
		for x = -1024, 1024, 16 do
			local surface = RoadCondition.surface("City", RoadCondition.at(x, 3000, 0.6))
			if not seen[surface] then
				seen[surface] = true
				kinds += 1
			end
		end
		t.truthy(kinds >= 3, `{kinds} surfaces along 2,048 studs`)
	end)

	t.test("pieces tile the road", function()
		for seed = 1, 5 do
			local pieces = RoadCondition.pieces(2048, 128, seed)
			t.near(pieces[1].from, -1024, 1e-6, `seed {seed} starts at the road's end`)
			t.near(pieces[#pieces].to, 1024, 1e-6, `seed {seed} ends at the road's end`)
			for i, piece in pieces do
				local length = piece.to - piece.from
				t.truthy(length <= 128 + 1e-6, `seed {seed} piece {i} is {length} long`)
				if i < #pieces then
					t.truthy(length >= 76.8 - 1e-6, `seed {seed} piece {i} is only {length} long`)
					t.near(pieces[i + 1].from, piece.to, 1e-6, `seed {seed} piece {i} meets the next`)
				end
			end
		end
	end)

	t.test("cut leaves no overlap and loses no area", function()
		local rect = { a0 = -64, b0 = -22, a1 = 64, b1 = 22 }
		local holes = {
			{ a0 = -10, b0 = -4, a1 = -2, b1 = 4 },
			{ a0 = 20, b0 = -22, a1 = 30, b1 = 22 },
		}
		local pieces = RoadCondition.cut(rect, holes)
		local total = 0
		for _, piece in pieces do
			total += area(piece)
			for _, hole in holes do
				t.near(overlap(piece, hole), 0, 1e-6, "a piece over a hole")
			end
		end
		for _, hole in holes do
			total += area(hole)
		end
		t.near(total, area(rect), 1e-6, "pieces and holes make the rect")
		for i = 1, #pieces do
			for j = i + 1, #pieces do
				t.near(overlap(pieces[i], pieces[j]), 0, 1e-6, `pieces {i} and {j} overlap`)
			end
		end
	end)

	t.test("potholes keep off piece ends", function()
		for seed = 1, 60 do
			local details = RoadCondition.details(0.95, -64, 64, 44, Random.new(seed))
			for _, detail in details do
				if detail.kind == "Pothole" or detail.kind == "Broken" then
					local margin = 1.5 + detail.size / 2
					t.truthy(
						detail.along >= -64 + margin - 1e-6,
						`{detail.kind} at {detail.along} by the start`
					)
					t.truthy(detail.along <= 64 - margin + 1e-6, `{detail.kind} at {detail.along} by the end`)
					t.truthy(
						math.abs(detail.across) + detail.size / 2 <= 22,
						`{detail.kind} off the carriageway`
					)
				end
			end
		end
	end)

	t.test("every hole the kit cuts stays on the carriageway", function()
		local POTHOLES = { "RoadPotholeS", "RoadPotholeM", "RoadPotholeL" }
		local OTHERS = { Broken = "RoadBroken", Manhole = "RoadManhole", Drain = "RoadDrain" }
		local function piece(detail: RoadCondition.Detail): string
			return OTHERS[detail.kind] or POTHOLES[table.find(Roads.POTHOLE_SIZES, detail.size) :: number]
		end
		for seed = 1, 60 do
			local details = RoadCondition.details(0.95, -64, 64, 44, Random.new(seed))
			for _, detail in details do
				if detail.kind == "Pothole" or OTHERS[detail.kind] then
					local hole = RoadKitLayout.PIECES[piece(detail)].hole :: Rect2
					local c, s = math.cos(detail.yaw), math.sin(detail.yaw)
					local a0, a1, b0, b1 = math.huge, -math.huge, math.huge, -math.huge
					for _, corner in
						{
							{ hole.a0, hole.b0 },
							{ hole.a0, hole.b1 },
							{ hole.a1, hole.b0 },
							{ hole.a1, hole.b1 },
						}
					do
						local a = detail.along + corner[1] * c - corner[2] * s
						local b = detail.across + corner[1] * s + corner[2] * c
						a0, a1, b0, b1 = math.min(a0, a), math.max(a1, a), math.min(b0, b), math.max(b1, b)
					end
					t.truthy(
						a0 >= -64 - 1e-6 and a1 <= 64 + 1e-6,
						`{piece(detail)} at {detail.along} past an end`
					)
					t.truthy(
						b0 >= -22 - 1e-6 and b1 <= 22 + 1e-6,
						`{piece(detail)} at {detail.across} into the kerb`
					)
				end
			end
		end
	end)

	t.test("drains and drifts sit against the kerb, facing the road", function()
		local found = 0
		for seed = 1, 30 do
			for _, detail in RoadCondition.details(0.95, -128, 128, 44, Random.new(seed)) do
				if detail.kind == "Drain" or detail.kind == "Drift" then
					found += 1
					-- an edge piece's kerb face is its X = 0, the road on its -X
					t.near(math.abs(detail.across), 22, 1e-6, `{detail.kind} at {detail.across}`)
					local inward = -math.cos(detail.yaw) -- the road side's direction across, in road X
					t.truthy(inward * detail.across < 0, `{detail.kind} at {detail.across} faces the kerb`)
				end
			end
		end
		t.truthy(found > 0, "drains and drifts were laid")
		-- gullies alternate sides down the road, never facing each other
		local sides = {}
		for _, detail in RoadCondition.details(0.5, -600, 600, 44, Random.new(4)) do
			if detail.kind == "Drain" then
				local key = math.floor(detail.along + 0.5)
				t.truthy(sides[key] == nil, `two drains face each other at {key}`)
				sides[key] = detail.across
			end
		end
	end)

	t.test("failing roads shed more detail", function()
		local worn, sound = 0, 0
		for seed = 1, 50 do
			worn += #RoadCondition.details(0.9, -64, 64, 44, Random.new(seed))
			sound += #RoadCondition.details(0.1, -64, 64, 44, Random.new(seed))
		end
		t.truthy(worn > sound * 2, `{worn} details at 0.9 against {sound} at 0.1`)
	end)

	t.test("failing roads grow more", function()
		t.truthy(RoadGrowth.scaled(0.5, 0.9) > RoadGrowth.scaled(0.5, 0.1), "more growth on a worse road")
		t.near(RoadGrowth.scaled(1, 1), 1, 1e-9, "clamped at 1")
		t.near(RoadGrowth.scaled(0, 1), 0, 1e-9, "nothing from nothing")
	end)

	t.test("every class has four surfaces, and each starts with AG_Road", function()
		local surfaces = (Roads.SURFACES :: any) :: { [string]: { string } }
		for _, class in { "Arterial", "City", "Residential", "Service", "Track" } do
			local list: { string } = surfaces[class] or {}
			t.equal(#list, 4, `{class} has four`)
			for _, name in list do
				t.equal(string.sub(name, 1, 7), "AG_Road", `{class} {name}`)
			end
		end
	end)

	t.test("wear follows the condition", function()
		t.equal(RoadCondition.wear(0.2), "Crisp", "0.2")
		t.equal(RoadCondition.wear(0.5), "Faded", "0.5")
		t.equal(RoadCondition.wear(0.9), "Gone", "0.9")
		t.equal(RoadCondition.surface("City", 0.1), "AG_RoadSound", "sound at 0.1")
		t.equal(RoadCondition.surface("City", 0.95), "AG_RoadFailing", "failing at 0.95")
	end)
	t.test("every wear has all seven markings, each its own image", function()
		local seen: { [string]: string } = {}
		for _, wear in { "Crisp", "Faded", "Gone" } do
			local set = (Roads.MARKS :: any)[wear] :: { [string]: string }
			t.truthy(set ~= nil, `marks for {wear}`)
			for _, kind in { "centre", "dashed", "edge", "stop", "zebra", "arrow", "box" } do
				local id = set[kind]
				t.truthy(string.match(id, "^rbxassetid://%d+$") ~= nil, `{wear} {kind} is {id}`)
				t.truthy(seen[id] == nil, `{wear} {kind} repeats {seen[id]}`)
				seen[id] = `{wear} {kind}`
			end
		end
		t.truthy(Roads.MARK_TILE > 0 and Roads.ZEBRA.depth > 0, "mark tile and zebra depth")
	end)
	t.test("street names are stable and differ", function()
		t.equal(Roads.streetName("X", 3), Roads.streetName("X", 3), "the same street twice")
		local seen: { [string]: boolean } = {}
		for index = 1, 10 do
			local name = Roads.streetName("X", index)
			t.truthy(not seen[name], `X {index} repeats {name}`)
			seen[name] = true
			t.truthy(name ~= Roads.streetName("Z", index), `X and Z {index} share {name}`)
		end
	end)
	t.test("a few lamps still burn on sound city streets", function()
		local lit, n = 0, 0
		for x = -3000, 3000, 97 do
			for z = -2000, 2000, 89 do
				n += 1
				local burns = RoadCondition.lampBurns(x, z, "City", 0.2)
				t.equal(burns, RoadCondition.lampBurns(x, z, "City", 0.2), "the same lamp twice")
				if burns then
					lit += 1
				end
				t.equal(
					RoadCondition.lampBurns(x, z, "City", Roads.LIT_LAMPS.below),
					false,
					"on a worn street"
				)
				t.equal(RoadCondition.lampBurns(x, z, "Residential", 0.2), false, "off the city's grid")
			end
		end
		t.near(lit / n, Roads.LIT_LAMPS.share, 0.04, `{lit} of {n} lit`)
		t.truthy(Roads.LIT_LAMPS.max == 40, "no more than 40 in an area")
	end)

	t.test("every road surface has a wet twin", function()
		local wet = (Roads :: any).WET :: { [string]: string }
		t.truthy(wet ~= nil, "Roads.WET")
		local materials = game:GetService("MaterialService")
		local names: { string } = { "AG_Sidewalk" }
		for _, list in (Roads.SURFACES :: any) :: { [string]: { string } } do
			table.move(list, 1, #list, #names + 1, names)
		end
		for _, name in names do
			local twin = wet[name]
			t.equal(twin, name .. "Wet", name)
			local dry = materials:FindFirstChild(name)
			local variant = twin and materials:FindFirstChild(twin)
			t.truthy(variant ~= nil and variant:IsA("MaterialVariant"), `{twin} is a MaterialVariant`)
			if dry and variant and dry:IsA("MaterialVariant") and variant:IsA("MaterialVariant") then
				t.equal(variant.BaseMaterial, dry.BaseMaterial, `{twin} on {name}'s material`)
				t.equal(variant.StudsPerTile, dry.StudsPerTile, `{twin} tiles as {name}`)
			end
		end
	end)

	t.test("a surface turns wet in the rain and dry after", function()
		local surface = (Roads :: any).surface :: (string, boolean) -> string
		t.equal(surface("AG_RoadWorn", true), "AG_RoadWornWet")
		t.equal(surface("AG_RoadWornWet", true), "AG_RoadWornWet", "stays wet")
		t.equal(surface("AG_RoadWornWet", false), "AG_RoadWorn")
		t.equal(surface("AG_RoadWorn", false), "AG_RoadWorn", "stays dry")
		t.equal(surface("AG_KerbStone", true), "AG_KerbStone", "no twin, no change")
		t.equal(surface("", true), "", "no variant")
	end)
end
