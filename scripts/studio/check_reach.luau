-- Edit mode, in a baked surface place: can a player walk to every loot crate and extraction point?
-- (docs/superpowers/plans/2026-12-09-roads-m0-m1.md, Task 15; spec §7 "the roads leave nothing a
-- player can't reach"). A walk grid flood-filled by raycasts from the area's shelter, gates and
-- spawns at the game's own heights: a walk steps up STEP studs (Config/Movement's MIN_HEIGHT), a
-- jump or mantle climbs CLIMB, a drop of up to DROP is taken, and a running jump crosses a gap of
-- up to GAP studs while rising up to HOP. Only collidable parts count (RespectCanCollide).
--
-- The whole area is filled on a COARSE grid. A target no walked cell comes within REACH of gets a
-- second look on a FINE grid round it, seeded from the coarse cells walked there, which sees
-- railings, ramps and doorways the coarse grid steps over. When that misses too, the fine pass runs
-- again with the road furniture in that patch ignored (beds, marks, kerbs, walks, signs, stops,
-- signals): a target only that run reaches is one the roads cut off. Returns the counts, then "ok" or the
-- problems: every extraction point must be reached, and no target may be cut off by the roads.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local Map = require(ReplicatedStorage.Shared.Config.Map)

local COARSE = 4
local FINE = 1
local AROUND = 60 -- studs round a missed target that the fine pass covers
local STEP = 1.4
local CLIMB = 7.2
local DROP = 40
local GAP = 6
local HOP = 4
local REACH = 8
local HEAD = 4.5 -- clear headroom a cell needs above its floor
local BATCH = 4000 -- cells between yields

type Rect = { x0: number, z0: number, x1: number, z1: number }
type Grid = {
	grid: number,
	rect: Rect,
	nx: number,
	nz: number,
	levels: (number, number) -> (number?, number?),
}

local area = Areas.LIST[Map.AREA]
local map = workspace:FindFirstChild("Map")
if not (area and area.rect and map) then
	return `no surface map for area {Map.AREA}`
end
local bounds = area.rect :: Rect

local function isRoadName(name: string): boolean
	local head = string.sub(name, 1, 4)
	return head == "Road" or head == "Kerb" or head == "Walk" or head == "Sign"
end

local function roadParts(): { Instance }
	local list = {}
	for _, d in map:GetDescendants() do
		if d:IsA("BasePart") and d.CanCollide then
			local hit = isRoadName(d.Name)
			-- folders count too (Kerbs, Junctions, RoadDetail): the Suburbs bake takes plain kerb and
			-- sign models apart (Build.flatten), leaving their boxes in those
			local above = d.Parent
			while not hit and above and above ~= map do
				hit = isRoadName(above.Name) or above.Name == "Junctions"
				above = above.Parent
			end
			if hit then
				table.insert(list, d)
			end
		end
	end
	return list
end

local function fill(ignore: { Instance }, grid: number, rect: Rect, seeds: { Vector3 }): (Grid, number)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	params.IgnoreWater = true
	local x0, z0 = rect.x0, rect.z0
	local nx = math.max(1, math.floor((rect.x1 - rect.x0) / grid))
	local nz = math.max(1, math.floor((rect.z1 - rect.z0) / grid))
	-- two floor levels per cell, as height*8 + 16384 (0: none)
	local first = buffer.create(nx * nz * 2)
	local second = buffer.create(nx * nz * 2)
	local function get(b: buffer, c: number): number?
		local v = buffer.readu16(b, c * 2)
		return if v == 0 then nil else (v - 16384) / 8
	end
	local function put(c: number, y: number): boolean
		local v = math.clamp(math.round(y * 8) + 16384, 1, 65535)
		local a, b = get(first, c), get(second, c)
		if a and math.abs(a - y) < 2 or b and math.abs(b - y) < 2 then
			return false
		end
		if not a then
			buffer.writeu16(first, c * 2, v)
		elseif not b then
			buffer.writeu16(second, c * 2, v)
		else
			return false
		end
		return true
	end
	local function floor(px: number, top: number, pz: number, depth: number): number?
		local hit = workspace:Raycast(Vector3.new(px, top, pz), Vector3.new(0, -depth, 0), params)
		if not hit then
			return nil
		end
		local y = hit.Position.Y
		if workspace:Raycast(Vector3.new(px, y + 0.2, pz), Vector3.new(0, HEAD, 0), params) then
			return nil
		end
		return y
	end
	local frontier: { number } = {}
	for _, at in seeds do
		local i = math.floor((at.X - x0) / grid)
		local k = math.floor((at.Z - z0) / grid)
		if i >= 0 and k >= 0 and i < nx and k < nz then
			local px, pz = x0 + (i + 0.5) * grid, z0 + (k + 0.5) * grid
			local y = floor(px, at.Y + 6, pz, 60)
			if y and put(k * nx + i, y) then
				table.insert(frontier, k * nx + i)
				table.insert(frontier, y)
			end
		end
	end
	-- the floor a move from (fromX, fromZ) at height y lands on in cell (ni, nk), if it can be made
	local function try(fromX: number, fromZ: number, y: number, ni: number, nk: number, hop: boolean): number?
		local qx, qz = x0 + (ni + 0.5) * grid, z0 + (nk + 0.5) * grid
		local ny = floor(qx, y + CLIMB + 0.5, qz, CLIMB + 0.5 + DROP)
		if not ny then
			return nil
		end
		local rise = ny - y
		local span = Vector3.new(qx - fromX, 0, qz - fromZ)
		local ok = false
		if hop then
			ok = rise <= HOP
				and workspace:Raycast(Vector3.new(fromX, y + HOP + 0.5, fromZ), span, params) == nil
		else
			if rise <= STEP then
				ok = workspace:Raycast(Vector3.new(fromX, y + STEP + 0.3, fromZ), span, params) == nil
			end
			if not ok and rise <= CLIMB then
				ok = workspace:Raycast(Vector3.new(fromX, y + CLIMB + 0.3, fromZ), span, params) == nil
			end
		end
		if ok and put(nk * nx + ni, ny) then
			return ny
		end
		return nil
	end
	local dirs = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }
	local hops = math.max(1, math.floor(GAP / grid))
	local count, since = 0, 0
	while #frontier > 0 do
		local nextFrontier: { number } = {}
		for f = 1, #frontier, 2 do
			local c, y = frontier[f], frontier[f + 1]
			local i, k = c % nx, c // nx
			local px, pz = x0 + (i + 0.5) * grid, z0 + (k + 0.5) * grid
			count += 1
			since += 1
			if since >= BATCH then
				since = 0
				task.wait()
			end
			for _, d in dirs do
				for step = 1, hops do
					local ni, nk = i + d[1] * step, k + d[2] * step
					if ni < 0 or nk < 0 or ni >= nx or nk >= nz then
						break
					end
					local ny = try(px, pz, y, ni, nk, step > 1)
					if ny then
						table.insert(nextFrontier, nk * nx + ni)
						table.insert(nextFrontier, ny)
					end
				end
			end
		end
		frontier = nextFrontier
	end
	local grid_: Grid = {
		grid = grid,
		rect = rect,
		nx = nx,
		nz = nz,
		levels = function(i: number, k: number): (number?, number?)
			local c = k * nx + i
			return get(first, c), get(second, c)
		end,
	}
	return grid_, count
end

-- a walked cell within REACH of the target, at a height to use it, that sees it unblocked (so a
-- crate behind a wall or under a hill isn't counted from the far side)
local function reached(g: Grid, at: Vector3, target: Instance, ignore: { Instance }): boolean
	local sight = RaycastParams.new()
	sight.FilterType = Enum.RaycastFilterType.Exclude
	sight.FilterDescendantsInstances = ignore
	sight.RespectCanCollide = true
	sight.IgnoreWater = true
	local ci = math.floor((at.X - g.rect.x0) / g.grid)
	local ck = math.floor((at.Z - g.rect.z0) / g.grid)
	local r = math.ceil(REACH / g.grid)
	for k = ck - r, ck + r do
		for i = ci - r, ci + r do
			if i >= 0 and k >= 0 and i < g.nx and k < g.nz then
				local a, b = g.levels(i, k)
				for _, y in { a, b } do
					if y and y >= at.Y - REACH and y <= at.Y + 3 then
						local eye = Vector3.new(
							g.rect.x0 + (i + 0.5) * g.grid,
							y + 2.5,
							g.rect.z0 + (k + 0.5) * g.grid
						)
						local hit = workspace:Raycast(eye, at - eye, sight)
						if
							not hit
							or hit.Instance:IsDescendantOf(target)
							or (hit.Position - at).Magnitude <= 3
						then
							return true
						end
					end
				end
			end
		end
	end
	return false
end

-- the coarse cells walked inside rect, as seeds for a fine pass there
local function seedsIn(g: Grid, rect: Rect): { Vector3 }
	local list = {}
	local k0 = math.max(0, math.floor((rect.z0 - g.rect.z0) / g.grid))
	local k1 = math.min(g.nz - 1, math.floor((rect.z1 - g.rect.z0) / g.grid))
	local i0 = math.max(0, math.floor((rect.x0 - g.rect.x0) / g.grid))
	local i1 = math.min(g.nx - 1, math.floor((rect.x1 - g.rect.x0) / g.grid))
	for k = k0, k1 do
		for i = i0, i1 do
			local a, b = g.levels(i, k)
			for _, y in { a, b } do
				if y then
					table.insert(
						list,
						Vector3.new(g.rect.x0 + (i + 0.5) * g.grid, y, g.rect.z0 + (k + 0.5) * g.grid)
					)
				end
			end
		end
	end
	return list
end

local function around(at: Vector3): Rect
	return { x0 = at.X - AROUND, z0 = at.Z - AROUND, x1 = at.X + AROUND, z1 = at.Z + AROUND }
end

-- coarse, then fine round the target: is it walked to, with these parts ignored?
local function check(ignore: { Instance }, coarse: Grid, at: Vector3, target: Instance): boolean
	if #ignore == 0 and reached(coarse, at, target, ignore) then
		return true
	end
	local rect = around(at)
	local fine = fill(ignore, FINE, rect, seedsIn(coarse, rect))
	return reached(fine, at, target, ignore)
end

local function targets(): { { kind: string, at: Vector3, target: Instance } }
	local list = {}
	for _, kind in { "ExtractionPoint", "LootCrate" } do
		for _, t in CollectionService:GetTagged(kind) do
			if t:IsDescendantOf(workspace) then
				local at = if t:IsA("BasePart")
					then t.Position
					elseif t:IsA("Model") then t:GetPivot().Position
					else nil
				if at then
					table.insert(list, { kind = kind, at = at :: Vector3, target = t })
				end
			end
		end
	end
	return list
end

local seeds: { Vector3 } = {}
if area.shelter then
	table.insert(seeds, area.shelter)
end
for _, gate in area.gates do
	table.insert(seeds, gate.at)
end
for _, d in map:GetDescendants() do
	if d:IsA("SpawnLocation") then
		table.insert(seeds, d.Position)
	end
end

local t0 = os.clock()
local coarse, cells = fill({}, COARSE, bounds, seeds)
local missed = {}
local counts = { ExtractionPoint = 0, LootCrate = 0 }
local totals = { ExtractionPoint = 0, LootCrate = 0 }
for _, t in targets() do
	totals[t.kind] += 1
	if check({}, coarse, t.at, t.target) then
		counts[t.kind] += 1
	else
		table.insert(missed, t)
	end
end
local lines = {
	string.format(
		"area %s: %d cells walked (grid %d, fine %d round misses) in %.0fs; extraction %d/%d, loot %d/%d",
		Map.AREA,
		cells,
		COARSE,
		FINE,
		os.clock() - t0,
		counts.ExtractionPoint,
		totals.ExtractionPoint,
		counts.LootCrate,
		totals.LootCrate
	),
}
local problems = {}
if #missed > 0 then
	local roads = roadParts()
	local byRoads = 0
	for _, t in missed do
		local where = string.format("%s at (%.0f, %.1f, %.0f)", t.kind, t.at.X, t.at.Y, t.at.Z)
		local rect = around(t.at)
		local near = {}
		for _, part in roads do
			local p = (part :: BasePart).Position
			if
				p.X >= rect.x0 - 40
				and p.X <= rect.x1 + 40
				and p.Z >= rect.z0 - 40
				and p.Z <= rect.z1 + 40
			then
				table.insert(near, part)
			end
		end
		if #near > 0 and check(near, coarse, t.at, t.target) then
			byRoads += 1
			table.insert(problems, where .. " cut off by the roads")
		else
			if t.kind == "ExtractionPoint" then
				table.insert(problems, where .. " unreached")
			end
			if #lines < 40 then
				table.insert(lines, "unreached " .. where .. ", not by the roads")
			end
		end
	end
	table.insert(lines, `{#missed} unreached, {byRoads} of them by the roads`)
end
table.insert(lines, if #problems == 0 then "ok" else table.concat(problems, "\n"))
return table.concat(lines, "\n")
