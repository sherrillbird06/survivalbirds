-- Edit mode, in a baked surface place: checks the road beds RoadBed laid
-- (docs/superpowers/plans/2026-12-09-roads-m0-m1.md, Task 10). Road colliders are hidden (bridge
-- and dam decks stay seen), beds are inert and sit on their roads, beds plus holes plus the
-- crossing road's junctions cover every road, no two beds overlap, nothing is laid inside the
-- benchmark street, city districts use several surfaces, and the map stays under its budget.
-- Returns the counts and "ok", or the first 25 problems.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local HttpService = game:GetService("HttpService")
local Benchmark = require(ReplicatedStorage.Shared.Config.Benchmark)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local RoadBed = require(ServerScriptService.Server.Services.MapService.RoadBed) :: any

local MAX_DESCENDANTS = 420000
local STEP = 3 -- studs between coverage samples
local CELL = 32 -- studs: the grid beds are hashed into

local map = workspace:FindFirstChild("Map")
if not map then
	return "no Workspace.Map"
end

local problems = {}
local function fail(text: string)
	if #problems < 25 then
		table.insert(problems, text)
	end
end

local HIDDEN = { Road = true, ValleyRoad = true }
local SEEN = { DamRoad = true, Bridge = true }
local roads: { BasePart } = {}
local beds: { BasePart } = {}
for _, d in map:GetDescendants() do
	if d:IsA("BasePart") then
		if HIDDEN[d.Name] or SEEN[d.Name] then
			table.insert(roads, d)
		elseif d.Name == "RoadBed" then
			table.insert(beds, d)
		end
	end
end

local function top(part: BasePart): number
	return part.Position.Y + part.Size.Y / 2
end

-- plan rect of a part turned by quarter turns about Y
local function rect(part: BasePart): (number, number, number, number)
	local hx, hz = part.Size.X / 2, part.Size.Z / 2
	if math.abs(part.CFrame:VectorToWorldSpace(Vector3.xAxis).Z) > 0.5 then
		hx, hz = hz, hx
	end
	return part.Position.X - hx, part.Position.X + hx, part.Position.Z - hz, part.Position.Z + hz
end

-- roads
for _, road in roads do
	if HIDDEN[road.Name] and road.Transparency < 1 then
		fail(
			`{road:GetFullName()} at {math.floor(road.Position.X)}, {math.floor(road.Position.Z)} is still seen`
		)
	end
	if not (road.CanCollide and road.CanQuery) then
		fail(`{road:GetFullName()} doesn't collide or can't be hit`)
	end
end

-- beds: inert, on their road, hashed for the sweeps
local grid: { [string]: { number } } = {}
local boxes = {}
local roadParams = RaycastParams.new()
roadParams.FilterType = Enum.RaycastFilterType.Include
roadParams.FilterDescendantsInstances = roads
local holes = {}
for i, bed in beds do
	if bed.CanCollide or bed.CanQuery or bed.CanTouch then
		fail(`bed at {math.floor(bed.Position.X)}, {math.floor(bed.Position.Z)} collides, queries or touches`)
	end
	local x0, x1, z0, z1 = rect(bed)
	boxes[i] = { x0 = x0, x1 = x1, z0 = z0, z1 = z1, y = top(bed) }
	local hit = workspace:Raycast(
		Vector3.new(bed.Position.X, top(bed) + 2, bed.Position.Z),
		Vector3.new(0, -6, 0),
		roadParams
	)
	if not hit then
		fail(`bed at {math.floor(bed.Position.X)}, {math.floor(bed.Position.Z)} has no road under it`)
	elseif math.abs(top(bed) - hit.Position.Y) > 0.05 then
		fail(
			`bed at {math.floor(bed.Position.X)}, {math.floor(bed.Position.Z)} sits {top(bed) - hit.Position.Y} off its road`
		)
	end
	for cx = math.floor(x0 / CELL), math.floor(x1 / CELL) do
		for cz = math.floor(z0 / CELL), math.floor(z1 / CELL) do
			local key = cx .. "," .. cz
			grid[key] = grid[key] or {}
			table.insert(grid[key], i)
		end
	end
	local details = bed:GetAttribute("Details")
	if type(details) == "string" then
		local frame = RoadBed.frame(bed)
		for _, d in HttpService:JSONDecode(details) do
			local hole = RoadBed.hole(d)
			if hole then
				-- the hole's corners into the world (frame: Z along, X across)
				local hx0, hx1, hz0, hz1 = math.huge, -math.huge, math.huge, -math.huge
				for _, c in
					{ { hole.a0, hole.b0 }, { hole.a0, hole.b1 }, { hole.a1, hole.b0 }, { hole.a1, hole.b1 } }
				do
					local p = frame:PointToWorldSpace(Vector3.new(c[2], 0, c[1]))
					hx0, hx1, hz0, hz1 =
						math.min(hx0, p.X), math.max(hx1, p.X), math.min(hz0, p.Z), math.max(hz1, p.Z)
				end
				table.insert(holes, { x0 = hx0, x1 = hx1, z0 = hz0, z1 = hz1, y = frame.Position.Y })
			end
		end
	end
end
local holeGrid: { [string]: { number } } = {}
for i, h in holes do
	for cx = math.floor(h.x0 / CELL), math.floor(h.x1 / CELL) do
		for cz = math.floor(h.z0 / CELL), math.floor(h.z1 / CELL) do
			local key = cx .. "," .. cz
			holeGrid[key] = holeGrid[key] or {}
			table.insert(holeGrid[key], i)
		end
	end
end

-- no two beds overlap
local overlaps = 0
for _, list in grid do
	for m = 1, #list do
		for n = m + 1, #list do
			local p, q = boxes[list[m]], boxes[list[n]]
			if math.abs(p.y - q.y) < 1 then
				local w = math.min(p.x1, q.x1) - math.max(p.x0, q.x0)
				local h = math.min(p.z1, q.z1) - math.max(p.z0, q.z0)
				if w > 0 and h > 0 and w * h > 0.05 then
					overlaps += 1
					fail(
						`beds overlap by {math.floor(w * h * 100) / 100} at {math.floor(p.x0)}, {math.floor(
							p.z0
						)}`
					)
				end
			end
		end
	end
end

-- nothing inside the benchmark street, where it was built
local bench = map:FindFirstChild("BenchmarkStreet")
if bench then
	local c = Benchmark.CLEAR
	local bx0, bx1 = Benchmark.CENTER.X + c.x0, Benchmark.CENTER.X + c.x1
	local bz0, bz1 = Benchmark.CENTER.Z + c.z0, Benchmark.CENTER.Z + c.z1
	for _, b in boxes do
		local w = math.min(b.x1, bx1) - math.max(b.x0, bx0)
		local h = math.min(b.z1, bz1) - math.max(b.z0, bz0)
		if w > 0.05 and h > 0.05 then
			fail(`a bed at {math.floor(b.x0)}, {math.floor(b.z0)} is inside the benchmark street`)
		end
	end
end

-- coverage: every sample on a road's top is under a bed or in a hole (or the benchmark's)
local function covered(x: number, z: number, y: number): boolean
	local key = math.floor(x / CELL) .. "," .. math.floor(z / CELL)
	for _, i in grid[key] or {} do
		local b = boxes[i]
		if x >= b.x0 and x <= b.x1 and z >= b.z0 and z <= b.z1 and math.abs(b.y - y) < 0.1 then
			return true
		end
	end
	for _, i in holeGrid[key] or {} do
		local h = holes[i]
		if x >= h.x0 and x <= h.x1 and z >= h.z0 and z <= h.z1 and math.abs(h.y - y) < 0.1 then
			return true
		end
	end
	if bench then
		local c = Benchmark.CLEAR
		local dx, dz = x - Benchmark.CENTER.X, z - Benchmark.CENTER.Z
		return dx > c.x0 and dx < c.x1 and dz > c.z0 and dz < c.z1
	end
	return false
end
-- only the place's own area is sampled: past its border the crop takes beds by their middles, and
-- the ridge and wall hide what's left
local area = map:GetAttribute("Area")
local bounds = if type(area) == "string" then (Areas.LIST :: any)[area].rect else nil
local function inArea(x: number, z: number): boolean
	return bounds == nil or (x >= bounds.x0 and x < bounds.x1 and z >= bounds.z0 and z < bounds.z1)
end
local samples, missed = 0, 0
for n, road in roads do
	if n % 20 == 0 then
		task.wait()
	end
	local x0, x1, z0, z1 = rect(road)
	local y = top(road) + (if SEEN[road.Name] then 0.02 else 0)
	local own, gaps = 0, 0
	for x = x0 + STEP / 2, x1, STEP do
		for z = z0 + STEP / 2, z1, STEP do
			if not inArea(x, z) then
				continue
			end
			own += 1
			if not covered(x, z, y) then
				gaps += 1
			end
		end
	end
	samples += own
	missed += gaps
	if own > 0 and gaps / own > 0.01 then
		fail(
			`{road.Name} at {math.floor(road.Position.X)}, {math.floor(road.Position.Z)} is {math.floor(
				gaps / own * 1000
			) / 10}% bare`
		)
	end
end

-- city districts use several surfaces
local districts = 0
for _, district in map:GetChildren() do
	local variants, count, hasRoad = {}, 0, false
	for _, child in district:GetChildren() do
		if child.Name == "Road" then
			hasRoad = true
		elseif child.Name == "RoadBed" and child:IsA("BasePart") and not variants[child.MaterialVariant] then
			variants[child.MaterialVariant] = true
			count += 1
		end
	end
	if hasRoad then
		districts += 1
		if count < 3 then
			fail(`{district.Name} uses {count} road surfaces`)
		end
	end
end

local descendants = #map:GetDescendants()
if descendants > MAX_DESCENDANTS then
	fail(`the map has {descendants} descendants (budget {MAX_DESCENDANTS})`)
end

local counts =
	`roads {#roads}, beds {#beds}, holes {#holes}, city districts {districts}, overlaps {overlaps}, samples {samples} ({missed} bare), descendants {descendants}`
if #problems == 0 then
	return counts .. "\nok"
end
return counts .. "\n" .. table.concat(problems, "\n")
