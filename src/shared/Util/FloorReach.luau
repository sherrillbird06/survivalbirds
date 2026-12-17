--!strict
-- Can a player walk round one floor of a building? Pure: a grid laid over the building's collider
-- boxes at one floor's height, flood-filled from where its stairs come up (HouseReach.spec holds
-- every upstairs search spot in the town houses to it).
--
-- A cell is walked when there's floor under it (a box whose top is at the floor's height, or up to
-- STEP over it) and a character's body fits there: no box between STEP and HEAD over the floor
-- within BODY of it. A point counts as reached when a walked cell within `within` of it sees it
-- with no such box in between, so a spot behind a wall isn't counted from the far side.
-- Boxes are axis-aligned, or pitched about their X like a stair's ramp (CFrame.Angles(pitch, 0, 0)).

local FloorReach = {}

export type Box = { position: Vector3, size: Vector3, pitch: number? }
export type Walk = {
	cells: number,
	reaches: (point: Vector3, within: number) -> boolean,
}

FloorReach.CELL = 0.25 -- the grid
FloorReach.BODY = 1 -- half a character's width: the room it needs either side
FloorReach.STEP = 1.4 -- what a walk steps up onto (Config/Movement's MIN_HEIGHT)
FloorReach.HEAD = 5 -- clear height a character needs over the floor
FloorReach.BELOW = 0.4 -- how far under the floor's height a box top still counts as floor

type Bounds = { x0: number, y0: number, z0: number, x1: number, y1: number, z1: number }

local function frameOf(box: Box): CFrame
	return CFrame.new(box.position) * CFrame.Angles(box.pitch or 0, 0, 0)
end

local function boundsOf(box: Box): Bounds
	local frame = frameOf(box)
	local half = box.size / 2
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
	return { x0 = lo.X, y0 = lo.Y, z0 = lo.Z, x1 = hi.X, y1 = hi.Y, z1 = hi.Z }
end

-- The height of a box's top face over (x, z), or nil when (x, z) isn't under it.
local function topAt(box: Box, x: number, z: number): number?
	local half = box.size / 2
	local p = box.position
	if math.abs(x - p.X) > half.X then
		return nil
	end
	local pitch = box.pitch or 0
	if pitch == 0 then
		if math.abs(z - p.Z) > half.Z then
			return nil
		end
		return p.Y + half.Y
	end
	local frame = frameOf(box)
	local up, along = frame.UpVector, frame.ZVector
	if math.abs(along.Z) < 0.1 then
		return nil
	end
	local local_ = (z - (p.Z + up.Z * half.Y)) / along.Z
	if math.abs(local_) > half.Z then
		return nil
	end
	return p.Y + up.Y * half.Y + along.Y * local_
end

-- The two ends of a box's top face along its Z (a ramp's foot and head), low one first.
function FloorReach.ends(box: Box): (Vector3, Vector3)
	local frame = frameOf(box)
	local half = box.size / 2
	local a = frame:PointToWorldSpace(Vector3.new(0, half.Y, -half.Z))
	local b = frame:PointToWorldSpace(Vector3.new(0, half.Y, half.Z))
	if a.Y <= b.Y then
		return a, b
	end
	return b, a
end

-- Does the segment from (ax, az) to (bx, bz) cross the box's footprint?
local function crosses(b: Bounds, ax: number, az: number, bx: number, bz: number): boolean
	local t0, t1 = 0, 1
	for _, axis in { { ax, bx - ax, b.x0, b.x1 }, { az, bz - az, b.z0, b.z1 } } do
		local from, delta, lo, hi = axis[1], axis[2], axis[3], axis[4]
		if math.abs(delta) < 1e-9 then
			if from <= lo or from >= hi then
				return false
			end
		else
			local u0, u1 = (lo - from) / delta, (hi - from) / delta
			if u0 > u1 then
				u0, u1 = u1, u0
			end
			t0, t1 = math.max(t0, u0), math.min(t1, u1)
			if t0 >= t1 then
				return false
			end
		end
	end
	return true
end

-- The floor at height `level` walked from `starts` (points on it).
function FloorReach.walk(boxes: { Box }, level: number, starts: { Vector3 }): Walk
	local cell, body = FloorReach.CELL, FloorReach.BODY
	local floors: { Box } = {}
	local walls: { Bounds } = {}
	local x0, z0, x1, z1 = math.huge, math.huge, -math.huge, -math.huge
	for _, box in boxes do
		local b = boundsOf(box)
		x0, z0, x1, z1 = math.min(x0, b.x0), math.min(z0, b.z0), math.max(x1, b.x1), math.max(z1, b.z1)
		if b.y1 >= level - FloorReach.BELOW and b.y0 <= level + FloorReach.STEP then
			table.insert(floors, box)
		end
		if b.y1 > level + FloorReach.STEP and b.y0 < level + FloorReach.HEAD then
			table.insert(walls, b)
		end
	end
	local nx = math.max(1, math.ceil((x1 - x0) / cell))
	local nz = math.max(1, math.ceil((z1 - z0) / cell))

	local function centre(i: number, k: number): (number, number)
		return x0 + (i + 0.5) * cell, z0 + (k + 0.5) * cell
	end

	local function standable(x: number, z: number): boolean
		local floored = false
		for _, box in floors do
			local top = topAt(box, x, z)
			if top and top >= level - FloorReach.BELOW and top <= level + FloorReach.STEP then
				floored = true
				break
			end
		end
		if not floored then
			return false
		end
		for _, b in walls do
			if x > b.x0 - body and x < b.x1 + body and z > b.z0 - body and z < b.z1 + body then
				return false
			end
		end
		return true
	end

	local walked: { [number]: boolean } = {}
	local seen: { [number]: boolean } = {}
	local frontier: { number } = {}
	local count = 0
	for _, at in starts do
		local i, k = math.floor((at.X - x0) / cell), math.floor((at.Z - z0) / cell)
		if i >= 0 and k >= 0 and i < nx and k < nz then
			local c = k * nx + i
			if not seen[c] then
				seen[c] = true
				local x, z = centre(i, k)
				if standable(x, z) then
					walked[c] = true
					count += 1
					table.insert(frontier, c)
				end
			end
		end
	end
	local dirs = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }
	while #frontier > 0 do
		local nextFrontier: { number } = {}
		for _, c in frontier do
			local i, k = c % nx, c // nx
			for _, d in dirs do
				local ni, nk = i + d[1], k + d[2]
				if ni >= 0 and nk >= 0 and ni < nx and nk < nz then
					local n = nk * nx + ni
					if not seen[n] then
						seen[n] = true
						local x, z = centre(ni, nk)
						if standable(x, z) then
							walked[n] = true
							count += 1
							table.insert(nextFrontier, n)
						end
					end
				end
			end
		end
		frontier = nextFrontier
	end

	local function reaches(point: Vector3, within: number): boolean
		local r = math.ceil(within / cell)
		local ci, ck = math.floor((point.X - x0) / cell), math.floor((point.Z - z0) / cell)
		for k = ck - r, ck + r do
			for i = ci - r, ci + r do
				if i >= 0 and k >= 0 and i < nx and k < nz and walked[k * nx + i] then
					local x, z = centre(i, k)
					if (x - point.X) ^ 2 + (z - point.Z) ^ 2 <= within * within then
						local clear = true
						for _, b in walls do
							if crosses(b, x, z, point.X, point.Z) then
								clear = false
								break
							end
						end
						if clear then
							return true
						end
					end
				end
			end
		end
		return false
	end

	return { cells = count, reaches = reaches }
end

return FloorReach
