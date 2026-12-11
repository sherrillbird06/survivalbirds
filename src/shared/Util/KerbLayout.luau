--!strict
-- The stone kerb round a block's sidewalk (docs/superpowers/specs/2026-12-09-environment-overhaul-
-- design.md §6.3, assets/blender/Road_Kit.md). Pure: where each kerb stone, corner stone and piece of
-- broken walk goes, and the slabs the sidewalk is laid as behind them. RoadDressing.kerbs lays them.
--
-- The ring round a block is DEPTH deep from the road's edge. Its outer WIDTH is the kerb: a corner
-- stone at each corner, straight runs between them, a stone broken out by the road's condition and
-- dropped where a house lot fronts the road. The slabs sit back behind the kerb, so a kicked or
-- tilted stone shows. Pieces follow RoadKitLayout's frame: a kerb's origin on the road's top with
-- its face at X = 0 and the sidewalk on +X; a corner's sidewalk is its +X, +Z quarter; walks sit on
-- the sidewalk's top.
--
-- The whole stones between corners and gaps are laid as one stone box per run (`runs`): a stone a
-- piece would cost a map hundreds of thousands of instances, a run costs one.

local KerbLayout = {}

export type Rect = { x0: number, z0: number, x1: number, z1: number }
export type Placement = { piece: string, cframe: CFrame, edge: number, along: number }
-- One box of whole kerb stones on edge `edge`, from `from` to `to` along it.
export type Run = { edge: number, from: number, to: number, cframe: CFrame, size: Vector3 }

KerbLayout.DEPTH = 6 -- the ring, from the road's edge to the block
KerbLayout.WIDTH = 0.9 -- the kerb stone's depth: the slabs sit back this far
KerbLayout.CORNER = 4 -- a corner stone's side
KerbLayout.RUN = 8 -- a straight stone's length
KerbLayout.WALK_EVERY = 80 -- studs of kerb run per lifted slab or tree grate at condition 1
KerbLayout.WALK_GAP = 12 -- the least distance between two of them
KerbLayout.BROKEN = 0.3 -- the chance a stone is broken out at condition 1 (by condition squared)
KerbLayout.GRATES = 0.35 -- the share of the walk's damage that's a tree grate
KerbLayout.SUNK = 0.12 -- how far a stone sits down in the road (KerbStraight's mesh)
KerbLayout.RISE = 0.53 -- and stands above it, just proud of the slabs

type Edge = { start: Vector3, dir: Vector3, inward: Vector3, length: number }

-- The ring's four edges, clockwise from the north-west corner: each starts at a corner, runs along
-- the road's edge, and has the block on its `inward` side.
local function edges(inner: Rect): { Edge }
	local d = KerbLayout.DEPTH
	local x0, z0, x1, z1 = inner.x0 - d, inner.z0 - d, inner.x1 + d, inner.z1 + d
	return {
		{ start = Vector3.new(x0, 0, z0), dir = Vector3.xAxis, inward = Vector3.zAxis, length = x1 - x0 },
		{ start = Vector3.new(x1, 0, z0), dir = Vector3.zAxis, inward = -Vector3.xAxis, length = z1 - z0 },
		{ start = Vector3.new(x1, 0, z1), dir = -Vector3.xAxis, inward = -Vector3.zAxis, length = x1 - x0 },
		{ start = Vector3.new(x0, 0, z1), dir = -Vector3.zAxis, inward = Vector3.xAxis, length = z1 - z0 },
	}
end

-- An edge's stones: a whole number spread evenly between its corner stones, and their spacing.
local function stones(length: number): (number, number)
	local span = length - 2 * KerbLayout.CORNER
	local count = math.max(1, math.ceil(span / KerbLayout.RUN - 1e-9))
	return count, span / count
end

-- The length of edge `edge` (1 north, 2 east, 3 south, 4 west), corner to corner.
function KerbLayout.edgeLength(inner: Rect, edge: number): number
	return edges(inner)[edge].length
end

-- The slabs behind the kerb: the north and south walks from kerb to kerb, the west and east
-- between them. A corner stone is an L of kerb, open inside: the walks run on into it.
function KerbLayout.walkRects(inner: Rect): { Rect }
	local d, w = KerbLayout.DEPTH, KerbLayout.WIDTH
	local x0, z0, x1, z1 = inner.x0 - d, inner.z0 - d, inner.x1 + d, inner.z1 + d
	return {
		{ x0 = x0 + w, z0 = z0 + w, x1 = x1 - w, z1 = inner.z0 },
		{ x0 = x0 + w, z0 = inner.z1, x1 = x1 - w, z1 = z1 - w },
		{ x0 = x0 + w, z0 = inner.z0, x1 = inner.x0, z1 = inner.z1 },
		{ x0 = inner.x1, z0 = inner.z0, x1 = x1 - w, z1 = inner.z1 },
	}
end

local function inside(rects: { Rect }, p: Vector3): boolean
	for _, r in rects do
		if p.X >= r.x0 and p.X <= r.x1 and p.Z >= r.z0 and p.Z <= r.z1 then
			return true
		end
	end
	return false
end

-- Whether the sidewalk was laid behind a placement: just behind a kerb stone, on both walks a corner
-- stone joins, under a piece of broken walk.
function KerbLayout.backed(placement: Placement, laid: { Rect }): boolean
	local frame = placement.cframe
	local back = KerbLayout.WIDTH + 0.5
	if placement.piece == "KerbCorner" then
		-- past the corner stone, on each walk it turns between
		local far = KerbLayout.DEPTH + 0.5
		return inside(laid, frame:PointToWorldSpace(Vector3.new(far, 0, back)))
			and inside(laid, frame:PointToWorldSpace(Vector3.new(back, 0, far)))
	elseif string.sub(placement.piece, 1, 4) == "Kerb" then
		-- along all its length, not just its middle: a run mustn't reach past where its walk ends
		local reach = KerbLayout.RUN / 2 - 0.5
		for _, z in { -reach, 0, reach } do
			if not inside(laid, frame:PointToWorldSpace(Vector3.new(back, 0, z))) then
				return false
			end
		end
		return true
	end
	return inside(laid, frame.Position)
end

-- The edge a driveway at `at` fronts: the nearest, measured across the road's edge.
local function frontage(list: { Edge }, at: Vector3): number
	local best, bestDistance = 1, math.huge
	for i, edge in list do
		local offset = at - edge.start
		local along = offset:Dot(edge.dir)
		local distance = math.abs(offset:Dot(edge.inward))
		if along >= 0 and along <= edge.length and distance < bestDistance then
			best, bestDistance = i, distance
		end
	end
	return best
end

-- Every kerb stone round the block and the walk's damage. `conditionAt` is the road's condition
-- (0 sound to 1 failing) at a point; `driveways` are the house lots fronting the road.
function KerbLayout.plan(
	inner: Rect,
	roadTop: number,
	walkTop: number,
	conditionAt: (x: number, z: number) -> number,
	driveways: { Vector3 },
	rng: Random
): { Placement }
	local out: { Placement } = {}
	local c, w, d = KerbLayout.CORNER, KerbLayout.WIDTH, KerbLayout.DEPTH
	local up = Vector3.yAxis
	local list = edges(inner)
	local walks: { Vector3 } = {}
	for i, edge in list do
		table.insert(out, {
			piece = "KerbCorner",
			cframe = CFrame.fromMatrix(edge.start + up * roadTop, edge.dir, up),
			edge = i,
			along = 0,
		})
		local span = edge.length - 2 * c
		local count, step = stones(edge.length)
		local dropped: { [number]: boolean } = {}
		for _, at in driveways do
			if frontage(list, at) == i then
				local along = (at - edge.start):Dot(edge.dir)
				dropped[math.clamp(math.floor((along - c) / step) + 1, 1, count)] = true
			end
		end
		for k = 1, count do
			local along = c + (k - 0.5) * step
			local at = edge.start + edge.dir * along
			local roll = rng:NextNumber()
			local piece = if dropped[k]
				then "KerbDropped"
				elseif roll < KerbLayout.BROKEN * conditionAt(at.X, at.Z) ^ 2 then "KerbBroken"
				else "KerbStraight"
			table.insert(out, {
				piece = piece,
				cframe = CFrame.fromMatrix(at + up * roadTop, edge.inward, up),
				edge = i,
				along = along,
			})
		end
		-- slabs lifted by roots and tree grates, down the middle of the walk
		local middle = edge.start + edge.dir * (edge.length / 2)
		local expected = span / KerbLayout.WALK_EVERY * conditionAt(middle.X, middle.Z)
		local wanted = math.floor(expected) + (if rng:NextNumber() < expected % 1 then 1 else 0)
		local laid, tries = 0, 0
		while laid < wanted and tries < wanted * 8 do
			tries += 1
			local along = rng:NextNumber(c + 4, edge.length - c - 4)
			local at = edge.start + edge.dir * along + edge.inward * (w + (d - w) / 2)
			local grate = rng:NextNumber() < KerbLayout.GRATES
			local turn = rng:NextInteger(0, 3)
			local clear = true
			for _, other in walks do
				if (other - at).Magnitude < KerbLayout.WALK_GAP then
					clear = false
					break
				end
			end
			if clear then
				laid += 1
				table.insert(walks, at)
				local base = at + up * walkTop
				table.insert(out, {
					piece = if grate then "WalkTreeGrate" else "WalkHeave",
					-- a grate any way round; a heave's long side down the walk, either way
					cframe = if grate
						then CFrame.fromMatrix(base, edge.inward, up) * CFrame.Angles(
							0,
							turn * math.pi / 2,
							0
						)
						else CFrame.fromMatrix(base, if turn % 2 == 0 then edge.dir else -edge.dir, up),
					edge = i,
					along = along,
				})
			end
		end
	end
	return out
end

-- The whole stones of `plan` that `keep` lets stand, as one box per unbroken run: a run ends at a
-- corner stone, at a broken or dropped stone (where that piece's own length begins), and at a stone
-- that isn't kept (where it would have begun).
function KerbLayout.runs(inner: Rect, plan: { Placement }, keep: (Placement) -> boolean): { Run }
	local out: { Run } = {}
	local c, half = KerbLayout.CORNER, KerbLayout.RUN / 2
	local up = Vector3.yAxis
	for i, edge in edges(inner) do
		local _, step = stones(edge.length)
		local line: { Placement } = {}
		for _, p in plan do
			if p.edge == i and p.piece ~= "KerbCorner" and string.sub(p.piece, 1, 4) == "Kerb" then
				table.insert(line, p)
			end
		end
		table.sort(line, function(a, b)
			return a.along < b.along
		end)
		local spans: { { number } } = {}
		local open: { number }? = nil
		local stop = c -- where the last piece laid ends
		for _, p in line do
			local kept = keep(p)
			if p.piece == "KerbStraight" and kept then
				if open then
					open[2] = p.along + step / 2
				else
					local made = { math.max(stop, p.along - step / 2), p.along + step / 2 }
					open = made
					table.insert(spans, made)
				end
			else
				open = nil
				if kept then
					-- the piece stands its own length: the run before it stops where it begins
					local last = spans[#spans]
					if last then
						last[2] = math.min(last[2], p.along - half)
					end
					stop = p.along + half
				else
					stop = p.along + step / 2
				end
			end
		end
		local roadTop = if line[1] then line[1].cframe.Position.Y else 0
		for _, span in spans do
			local from, to = math.max(span[1], c), math.min(span[2], edge.length - c)
			if to - from > 0.05 then
				local middle = edge.start + edge.dir * ((from + to) / 2) + up * roadTop
				local rise, sunk = KerbLayout.RISE, KerbLayout.SUNK
				table.insert(out, {
					edge = i,
					from = from,
					to = to,
					cframe = CFrame.fromMatrix(middle, edge.inward, up)
						* CFrame.new(KerbLayout.WIDTH / 2, (rise - sunk) / 2, 0),
					size = Vector3.new(KerbLayout.WIDTH, rise + sunk, to - from),
				})
			end
		end
	end
	return out
end

return table.freeze(KerbLayout)
