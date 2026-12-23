-- Edit mode, in a baked surface place: checks Fill's trees (docs/superpowers/plans/2026-12-04-overgrowth.md,
-- Task 3). Counts them, and finds any standing on a road, in water, on a reserved site, floating
-- or sunk, or with a building's wall in its crown. Returns the counts and the problems.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Map = require(ReplicatedStorage.Shared.Config.Map)
local map = workspace:FindFirstChild("Map")
local trees = map and map:FindFirstChild("Fill") and map.Fill:FindFirstChild("Trees")
if not trees then
	return "no Map.Fill.Trees"
end
local ROADS = { Road = true, ValleyRoad = true, DamRoad = true }
local rays = RaycastParams.new()
rays.FilterType = Enum.RaycastFilterType.Exclude
rays.FilterDescendantsInstances = { trees }
rays.IgnoreWater = false
local counts, kinds, problems = { trees = 0, colliders = 0, onWalk = 0 }, {}, {}
local function fail(text)
	if #problems < 25 then
		table.insert(problems, text)
	end
end
for _, child in trees:GetChildren() do
	if not child:IsA("Model") then
		counts.colliders += 1
		continue
	end
	counts.trees += 1
	kinds[child.Name] = (kinds[child.Name] or 0) + 1
	local at = child:GetPivot().Position
	local where = `{child.Name} at {math.floor(at.X)}, {math.floor(at.Z)}`
	-- the first solid thing under the pivot, from just above it (not the tree's own crown)
	local hit = workspace:Raycast(at + Vector3.new(0, 3, 0), Vector3.new(0, -12, 0), rays)
	if hit == nil then
		fail(`{where}: nothing under it`)
	elseif hit.Material == Enum.Material.Water then
		fail(`{where}: in water`)
	elseif ROADS[hit.Instance.Name] then
		fail(`{where}: on a road`)
	elseif math.abs(hit.Position.Y - at.Y) > 1.5 then
		fail(`{where}: {math.floor(hit.Position.Y - at.Y)} studs off the ground`)
	elseif hit.Instance.Name == "Sidewalk" then
		counts.onWalk += 1
	elseif hit.Instance ~= workspace.Terrain then
		fail(`{where}: stands on {hit.Instance:GetFullName()}`)
	end
	if Map.isReserved(at.X, at.Z, 0) then
		fail(`{where}: on a reserved site`)
	end
	if Map.isWater(at.X, at.Z, 0) then
		fail(`{where}: in the water's outline`)
	end
end
local list = {}
for name, n in kinds do
	table.insert(list, `{name} {n}`)
end
table.sort(list)
return `{counts.trees} trees ({counts.onWalk} on sidewalks), {counts.colliders} trunk colliders; {table.concat(
	list,
	", "
)}` .. (if #problems == 0 then "\nok" else "\n" .. table.concat(problems, "\n"))
