--!strict
-- KerbLayout: the stone kerb round a block's sidewalk, its corners, the kerbs condition breaks and
-- house lots drop, and the slabs roots have lifted (docs/superpowers/plans/2026-12-09-roads-m0-m1.md,
-- Task 12).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local KerbLayout = require(ReplicatedStorage.Shared.Util.KerbLayout)

local ROAD_TOP, WALK_TOP = 0.6, 1.1
local INNER = { x0 = 1000, z0 = 2000, x1 = 1300, z1 = 2244 } -- not a whole number of stones
local D, W, C = KerbLayout.DEPTH, KerbLayout.WIDTH, KerbLayout.CORNER

local function sound(_x: number, _z: number): number
	return 0
end

local function failing(_x: number, _z: number): number
	return 1
end

local function plan(conditionAt: (number, number) -> number, driveways: { Vector3 }?, seed: number?)
	return KerbLayout.plan(INNER, ROAD_TOP, WALK_TOP, conditionAt, driveways or {}, Random.new(seed or 7))
end

local function area(r: KerbLayout.Rect): number
	return (r.x1 - r.x0) * (r.z1 - r.z0)
end

local function overlap(a: KerbLayout.Rect, b: KerbLayout.Rect): number
	local w = math.min(a.x1, b.x1) - math.max(a.x0, b.x0)
	local h = math.min(a.z1, b.z1) - math.max(a.z0, b.z0)
	return if w > 0 and h > 0 then w * h else 0
end

local function inRing(p: Vector3): boolean
	local inOuter = p.X > INNER.x0 - D and p.X < INNER.x1 + D and p.Z > INNER.z0 - D and p.Z < INNER.z1 + D
	local inInner = p.X > INNER.x0 and p.X < INNER.x1 and p.Z > INNER.z0 and p.Z < INNER.z1
	return inOuter and not inInner
end

-- A box's world bounds.
local function bounds(frame: CFrame, size: Vector3): (Vector3, Vector3)
	local half = size / 2
	local lo = Vector3.one * math.huge
	local hi = -lo
	for _, sx in { -1, 1 } do
		for _, sy in { -1, 1 } do
			for _, sz in { -1, 1 } do
				local p = frame:PointToWorldSpace(half * Vector3.new(sx, sy, sz))
				lo, hi = lo:Min(p), hi:Max(p)
			end
		end
	end
	return lo, hi
end

local function only(placements: { KerbLayout.Placement }, prefix: string): { KerbLayout.Placement }
	local out = {}
	for _, p in placements do
		if string.sub(p.piece, 1, #prefix) == prefix then
			table.insert(out, p)
		end
	end
	return out
end

return function(t: Spec.T)
	t.test("the walk's slabs and the kerb tile the ring round a block, corner squares too", function()
		local rects = KerbLayout.walkRects(INNER)
		local outer = (INNER.x1 - INNER.x0 + 2 * D) * (INNER.z1 - INNER.z0 + 2 * D)
		local ring = outer - area(INNER)
		local sideX, sideZ = INNER.x1 - INNER.x0 + 2 * D, INNER.z1 - INNER.z0 + 2 * D
		-- the kerb is the ring's outer WIDTH all round: a corner stone is an L, open inside
		local kerb = 2 * W * sideX + 2 * W * sideZ - 4 * W * W
		local total = 0
		for i, r in rects do
			total += area(r)
			for j = i + 1, #rects do
				t.near(overlap(r, rects[j]), 0, 1e-6, `slabs {i} and {j} overlap`)
			end
			t.truthy(
				r.x0 >= INNER.x0 - D + W - 1e-6
					and r.x1 <= INNER.x1 + D - W + 1e-6
					and r.z0 >= INNER.z0 - D + W - 1e-6
					and r.z1 <= INNER.z1 + D - W + 1e-6,
				`slab {i} behind the kerb`
			)
			t.near(overlap(r, INNER), 0, 1e-6, `slab {i} off the block`)
		end
		t.near(total, ring - kerb, 1e-3, "the slabs fill the ring but for the kerb")
		-- inside a corner stone's L: a slab
		local inside = Vector3.new(INNER.x0 - D + 2.5, 0, INNER.z0 - D + 2.5)
		local covered = false
		for _, r in rects do
			covered = covered or (inside.X > r.x0 and inside.X < r.x1 and inside.Z > r.z0 and inside.Z < r.z1)
		end
		t.truthy(covered, "a slab inside the north-west corner stone")
	end)

	t.test("each kerb run is continuous from corner stone to corner stone", function()
		local runs: { [number]: { KerbLayout.Placement } } = {}
		for _, p in only(plan(sound), "Kerb") do
			if p.piece ~= "KerbCorner" then
				runs[p.edge] = runs[p.edge] or {}
				table.insert(runs[p.edge], p)
			end
		end
		for edge = 1, 4 do
			local run = runs[edge]
			t.truthy(run and #run > 0, `edge {edge} has a run`)
			if not run then
				continue
			end
			table.sort(run, function(a, b)
				return a.along < b.along
			end)
			local length = KerbLayout.edgeLength(INNER, edge)
			t.truthy(run[1].along - KerbLayout.RUN / 2 <= C + 1e-6, `edge {edge} starts at its corner`)
			t.truthy(
				run[#run].along + KerbLayout.RUN / 2 >= length - C - 1e-6,
				`edge {edge} ends at its corner`
			)
			for k = 2, #run do
				t.truthy(run[k].along - run[k - 1].along <= KerbLayout.RUN + 1e-6, `edge {edge} gap at {k}`)
			end
		end
	end)

	t.test("kerbs stand on the road's top, face on the road's edge, sidewalk side inward", function()
		local corners = 0
		for _, p in only(plan(sound), "Kerb") do
			t.near(p.cframe.Position.Y, ROAD_TOP, 0.02, `{p.piece} on the road's top`)
			if p.piece == "KerbCorner" then
				corners += 1
				t.truthy(inRing(p.cframe:PointToWorldSpace(Vector3.new(2, 0, 2))), "corner quarter inward")
				t.truthy(
					not inRing(p.cframe:PointToWorldSpace(Vector3.new(-1, 0, 2))),
					"corner's road side out"
				)
			else
				t.truthy(
					inRing(p.cframe:PointToWorldSpace(Vector3.new(0.45, 0, 0))),
					`{p.piece} stone inward`
				)
				t.truthy(
					not inRing(p.cframe:PointToWorldSpace(Vector3.new(-0.5, 0, 0))),
					`{p.piece} face on the road`
				)
			end
		end
		t.equal(corners, 4)
	end)

	t.test("sound streets keep their kerbs whole; failing ones have lost some", function()
		t.equal(#only(plan(sound), "KerbBroken"), 0)
		local kerbs, broken = 0, 0
		for seed = 1, 5 do
			for _, p in only(plan(failing, nil, seed), "Kerb") do
				if p.piece ~= "KerbCorner" then
					kerbs += 1
					broken += if p.piece == "KerbBroken" then 1 else 0
				end
			end
		end
		t.truthy(broken / kerbs > 0.1 and broken / kerbs < 0.5, `{broken} of {kerbs} broken`)
	end)

	t.test("a house lot gets one dropped kerb, on its own frontage, never broken", function()
		local north = Vector3.new(1120, 0, INNER.z0 + 22)
		local south = Vector3.new(1210, 0, INNER.z1 - 22)
		local dropped = only(plan(failing, { north, south }), "KerbDropped")
		t.equal(#dropped, 2)
		local onNorth, onSouth = false, false
		for _, p in dropped do
			local at = p.cframe.Position
			if math.abs(at.Z - (INNER.z0 - D)) < 0.01 then
				onNorth = math.abs(at.X - north.X) <= KerbLayout.RUN / 2 + 1e-6
			elseif math.abs(at.Z - (INNER.z1 + D)) < 0.01 then
				onSouth = math.abs(at.X - south.X) <= KerbLayout.RUN / 2 + 1e-6
			end
		end
		t.truthy(onNorth, "the north lot's drop in front of it")
		t.truthy(onSouth, "the south lot's drop in front of it")
	end)

	t.test(
		"lifted slabs and tree grates: none on a sound street, about one per 80 studs on a failing one",
		function()
			t.equal(#only(plan(sound), "Walk"), 0)
			local walks = only(plan(failing), "Walk")
			local run = 0
			for edge = 1, 4 do
				run += KerbLayout.edgeLength(INNER, edge) - 2 * C
			end
			local expected = run / KerbLayout.WALK_EVERY
			t.truthy(#walks >= expected * 0.6 and #walks <= expected * 1.4, `{#walks} for about {expected}`)
			for i, p in walks do
				local at = p.cframe.Position
				t.near(at.Y, WALK_TOP, 1e-6, `{p.piece} on the sidewalk's top`)
				t.truthy(inRing(at), `{p.piece} on the ring`)
				for j = i + 1, #walks do
					t.truthy(
						(walks[j].cframe.Position - at).Magnitude >= KerbLayout.WALK_GAP - 1e-6,
						`walks {i}, {j} apart`
					)
				end
			end
		end
	)

	t.test("a whole kerb run is one stone box from corner stone to corner stone", function()
		local runs = KerbLayout.runs(INNER, plan(sound), function()
			return true
		end)
		t.equal(#runs, 4)
		local X0, Z0 = INNER.x0 - D, INNER.z0 - D
		local X1 = INNER.x1 + D
		for _, run in runs do
			local length = KerbLayout.edgeLength(INNER, run.edge)
			t.near(run.from, C, 1e-6, `edge {run.edge} from its corner`)
			t.near(run.to, length - C, 1e-6, `edge {run.edge} to its corner`)
			t.near(run.size.Z, length - 2 * C, 1e-6, `edge {run.edge} length`)
			t.near(run.size.X, W, 1e-6, `edge {run.edge} width`)
			if run.edge == 1 then
				local lo, hi = bounds(run.cframe, run.size)
				t.near(lo.X, X0 + C, 1e-4, "north run's west end")
				t.near(hi.X, X1 - C, 1e-4, "north run's east end")
				t.near(lo.Z, Z0, 1e-4, "north run's face on the road's edge")
				t.near(hi.Z, Z0 + W, 1e-4, "north run's back on the slabs")
				t.near(lo.Y, ROAD_TOP - KerbLayout.SUNK, 1e-4, "north run sunk in the road")
				t.near(hi.Y, ROAD_TOP + KerbLayout.RISE, 1e-4, "north run's top")
			end
		end
	end)

	t.test("broken and dropped stones split their run, which stops where they begin", function()
		local placements = plan(failing, { Vector3.new(1120, 0, INNER.z0 + 22) }, 3)
		local runs = KerbLayout.runs(INNER, placements, function()
			return true
		end)
		for edge = 1, 4 do
			local length = KerbLayout.edgeLength(INNER, edge)
			local spans: { { number } } = {}
			for _, run in runs do
				if run.edge == edge then
					table.insert(spans, { run.from, run.to, 1 })
				end
			end
			for _, p in placements do
				if p.edge == edge and (p.piece == "KerbBroken" or p.piece == "KerbDropped") then
					table.insert(spans, { p.along - KerbLayout.RUN / 2, p.along + KerbLayout.RUN / 2, 0 })
				end
			end
			table.sort(spans, function(a, b)
				return a[1] < b[1]
			end)
			local reach = C
			for i, span in spans do
				t.truthy(span[1] <= reach + 1e-6, `edge {edge}: a gap before span {i}`)
				if span[3] == 1 then
					t.truthy(span[1] >= reach - 1e-6, `edge {edge}: run {i} overlaps the stone before it`)
				end
				reach = math.max(reach, span[2])
			end
			t.truthy(reach >= length - C - 1e-6, `edge {edge} reaches its far corner`)
		end
	end)

	t.test("a stone the walk doesn't back leaves a gap one stone long", function()
		local placements = plan(sound)
		local gone: KerbLayout.Placement? = nil
		for _, p in placements do
			if p.edge == 1 and p.piece == "KerbStraight" and p.along > 100 and not gone then
				gone = p
			end
		end
		assert(gone, "a north stone past 100 studs")
		local runs = KerbLayout.runs(INNER, placements, function(p)
			return p ~= gone
		end)
		local north = {}
		for _, run in runs do
			if run.edge == 1 then
				table.insert(north, run)
			end
		end
		t.equal(#north, 2)
		table.sort(north, function(a, b)
			return a.from < b.from
		end)
		t.truthy(north[1].to < gone.along and north[2].from > gone.along, "the gap is where the stone was")
		t.truthy(north[2].from - north[1].to <= KerbLayout.RUN + 1e-6, "and no longer than a stone")
	end)

	t.test("no kerb stands where its sidewalk wasn't laid", function()
		local rects = KerbLayout.walkRects(INNER)
		local placements = plan(sound)
		for _, p in placements do
			t.truthy(KerbLayout.backed(p, rects), `{p.piece} at {p.cframe.Position} backed`)
		end
		-- leave the north slab out: the north run and both its corners go
		local without = {}
		for _, r in rects do
			if not (r.z1 <= INNER.z0 + 1e-6 and r.x1 - r.x0 > 20) then
				table.insert(without, r)
			end
		end
		for _, p in placements do
			local at = p.cframe.Position
			local onNorth = math.abs(at.Z - (INNER.z0 - D)) < 0.01
			if string.sub(p.piece, 1, 4) == "Kerb" and onNorth then
				t.truthy(not KerbLayout.backed(p, without), `{p.piece} at {at} with no slab behind`)
			end
		end
	end)

	t.test("a kerb stone stands only where its walk is laid along all its length", function()
		-- leave the south walk out: the east run stops where the east walk does
		local without = {}
		for _, r in KerbLayout.walkRects(INNER) do
			if not (r.z0 >= INNER.z1 - 1e-6 and r.x1 - r.x0 > 20) then
				table.insert(without, r)
			end
		end
		local placements = plan(sound)
		local function keep(p: KerbLayout.Placement): boolean
			return KerbLayout.backed(p, without)
		end
		for _, p in placements do
			if p.edge == 2 and p.piece == "KerbStraight" and keep(p) then
				local reach = p.cframe.Position.Z + KerbLayout.RUN / 2 - 0.5
				t.truthy(reach <= INNER.z1 + 1e-6, `stone at {p.cframe.Position} past its walk`)
			end
		end
		for _, run in KerbLayout.runs(INNER, placements, keep) do
			if run.edge == 2 then
				local reach = INNER.z0 - D + run.to
				t.truthy(reach <= INNER.z1 + 0.5, `east run to {reach}, its walk ends at {INNER.z1}`)
			end
		end
	end)

	t.test("a corner stone turns only where both its walks were laid", function()
		-- leave the east walk out: its two corners go
		local without = {}
		for _, r in KerbLayout.walkRects(INNER) do
			if not (r.x0 >= INNER.x1 - 1e-6 and r.z1 - r.z0 > 20) then
				table.insert(without, r)
			end
		end
		for _, p in plan(sound) do
			if p.piece == "KerbCorner" then
				local east = math.abs(p.cframe.Position.X - (INNER.x1 + D)) < 0.01
				t.equal(KerbLayout.backed(p, without), not east, `corner at {p.cframe.Position}`)
			end
		end
	end)
end
