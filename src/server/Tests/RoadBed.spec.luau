--!strict
-- How a road is laid: pieces that age along it, cut round junctions and holes
-- (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §6.1-6.3).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)
local RoadCondition = require(ReplicatedStorage.Shared.Util.RoadCondition)

-- `require` caches by instance: a fresh copy tests the module as it is now
local RoadBed = require((script.Parent.Parent.Services.MapService.RoadBed :: ModuleScript):Clone()) :: any

type Rect2 = RoadCondition.Rect2

local LENGTH, WIDTH = 420, 36
local SKIP: { Rect2 } =
	{ { a0 = -18, b0 = -18, a1 = 18, b1 = 18 }, { a0 = 160, b0 = -18, a1 = 196, b1 = 18 } }

local function inside(r: Rect2, a: number, b: number): boolean
	return a > r.a0 and a < r.a1 and b > r.b0 and b < r.b1
end

local function overlaps(p: Rect2, q: Rect2): boolean
	return math.min(p.a1, q.a1) - math.max(p.a0, q.a0) > 1e-6
		and math.min(p.b1, q.b1) - math.max(p.b0, q.b0) > 1e-6
end

local function plan(class: Roads.Class, seed: number)
	return RoadBed.plan(CFrame.new(600, 0.6, -900), LENGTH, WIDTH, class, 0.9, SKIP, seed)
end

return function(t: Spec.T)
	t.test("beds, holes and junctions cover the road once", function()
		for seed = 1, 12 do
			local laid = plan("City", seed)
			local beds, holes = {}, table.clone(SKIP)
			for _, piece in laid.pieces do
				for _, r in piece.rects do
					table.insert(beds, r)
				end
				for _, h in piece.holes do
					table.insert(holes, h)
				end
			end
			for i, p in beds do
				for j = i + 1, #beds do
					t.truthy(not overlaps(p, beds[j]), `seed {seed}: beds {i} and {j} overlap`)
				end
				for _, h in holes do
					t.truthy(not overlaps(p, h), `seed {seed}: bed {i} covers a hole`)
				end
			end
			for a = -LENGTH / 2 + 0.37, LENGTH / 2, 1.9 do
				for b = -WIDTH / 2 + 0.29, WIDTH / 2, 1.7 do
					local covered = false
					for _, r in beds do
						covered = covered or inside(r, a, b)
					end
					for _, h in holes do
						covered = covered or inside(h, a, b)
					end
					t.truthy(covered, `seed {seed}: nothing at {a}, {b}`)
				end
			end
		end
	end)

	t.test("nothing is placed on a junction the crossing road lays", function()
		for seed = 1, 12 do
			for _, piece in plan("City", seed).pieces do
				for _, detail in piece.details do
					for _, s in SKIP do
						t.truthy(not inside(s, detail.along, detail.across), `{detail.kind} on a junction`)
					end
				end
				for _, h in piece.holes do
					for _, s in SKIP do
						t.truthy(not overlaps(h, s), "a hole runs into a junction")
					end
				end
			end
		end
	end)

	t.test("covers cut holes too, holes never overlap, and nothing lies over a hole", function()
		local kinds = {}
		for seed = 1, 12 do
			local holes: { Rect2 } = {}
			for _, piece in plan("City", seed).pieces do
				local cutting = 0
				for _, detail in piece.details do
					kinds[detail.kind] = true
					if RoadBed.hole(detail) then
						cutting += 1
					end
				end
				t.equal(cutting, #piece.holes, `seed {seed}: one hole per hole-cutting detail`)
				for _, h in piece.holes do
					table.insert(holes, h)
				end
			end
			for i, p in holes do
				for j = i + 1, #holes do
					t.truthy(not overlaps(p, holes[j]), `seed {seed}: holes {i} and {j} overlap`)
				end
			end
			for _, piece in plan("City", seed).pieces do
				for _, detail in piece.details do
					if not RoadBed.hole(detail) then
						local foot = RoadBed.footprint(detail)
						for _, h in holes do
							t.truthy(not overlaps(foot, h), `seed {seed}: {detail.kind} lies over a hole`)
						end
					end
				end
			end
		end
		t.truthy(kinds.Manhole and kinds.Drain, "manholes and drains are laid")
		t.truthy(
			RoadBed.hole({ kind = "Manhole", along = 0, across = 9, size = 3, yaw = 0 }),
			"a manhole cuts"
		)
		t.truthy(RoadBed.hole({ kind = "Drain", along = 0, across = 18, size = 3, yaw = 0 }), "a drain cuts")
	end)

	t.test("a bed carries only the markings whose lines cross it", function()
		local function same(got: { string }, want: { string }, label: string)
			table.sort(got)
			t.equal(table.concat(got, ","), table.concat(want, ","), label)
		end
		same(RoadBed.lines("City", -18, 18, 36), { "centre", "edge" }, "a whole city road")
		same(RoadBed.lines("City", -18, -15, 36), { "edge" }, "the strip at the kerb, the line 2 in")
		same(RoadBed.lines("City", -18, -17, 36), {}, "a hair at the kerb, short of the line")
		same(RoadBed.lines("City", -5, 5, 36), { "centre" }, "the middle")
		same(RoadBed.lines("City", 2, 10, 36), {}, "a lane's middle")
		same(RoadBed.lines("Arterial", -10, -8, 36), { "dashed" }, "on the lane line")
		same(RoadBed.lines("Residential", -18, 18, 36), { "edge" }, "a residential road")
	end)

	t.test("slab roads break at whole pairs of slabs", function()
		for seed = 1, 12 do
			local pieces = plan("Service", seed).pieces
			for i = 2, #pieces do
				local from = pieces[i].from + LENGTH / 2
				t.near(from % 64, 0, 1e-6, `piece {i} starts at {from}`)
			end
			for _, piece in pieces do
				t.truthy(piece.to - piece.from <= Roads.SEGMENT + 1e-6, "piece too long")
			end
		end
	end)

	t.test("dirt tracks shed nothing made of asphalt or iron", function()
		local banned = (Roads.NOT_ON :: any).Track :: { [string]: boolean }
		for seed = 1, 12 do
			for _, piece in plan("Track", seed).pieces do
				for _, detail in piece.details do
					t.truthy(not banned[detail.kind], `{detail.kind} on a track`)
				end
			end
		end
	end)

	t.test("each piece wears its class's surface for its condition", function()
		for _, piece in plan("Arterial", 3).pieces do
			t.equal(piece.variant, RoadCondition.surface("Arterial", piece.condition))
			t.equal(piece.wear, RoadCondition.wear(piece.condition))
		end
	end)
end
