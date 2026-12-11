--!strict
-- Generates the world from Config.Map: terrain, every district, landmarks, the metro, the tagged
-- sites, the Ridge forest and the world fill (Fill). Seeded, so every run makes the same map. Then
-- cuts it down to one area (Config/Areas, Edges): each place holds one. Runs at server start when
-- the place has no map, or once in Studio edit mode to bake the map into the place
-- (scripts/studio/bake_map.luau), so live servers skip the build.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Ground = require(script.Parent.Ground)
local City = require(script.Parent.City)
local RoadDressing = require(script.Parent.RoadDressing)
local Regions = require(script.Parent.Regions)
local Landmarks = require(script.Parent.Landmarks)
local BenchmarkStreet = require(script.Parent.BenchmarkStreet)
local WildSection = require(script.Parent.WildSection)
local Sites = require(script.Parent.Sites)
local Fill = require(script.Parent.Fill)
local Edges = require(script.Parent.Edges)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)

local Build = {}

-- Builds Workspace.Map and Workspace.MapZones for `area`. Returns a one-line timing report.
function Build.run(area: Areas.AreaId): string
	assert(Areas.LIST[area] and Areas.LIST[area].rect, `[MapService] {area} has no surface to build`)
	local started = os.clock()
	local rng = Random.new(Map.SEED)
	RoadDressing.reset()
	local map = Instance.new("Model")
	map.Name = "Map"
	local zones = Instance.new("Model")
	zones.Name = "MapZones"
	zones.ModelStreamingMode = Enum.ModelStreamingMode.Persistent

	Ground.build(rng)
	local terrainSeconds = os.clock() - started
	-- The map goes live first and each stage joins it on its own, handing the server back in
	-- between: parenting it all at once runs past the script timeout on a slow machine.
	map.Parent = Workspace
	local timings = { string.format("Terrain %.1f", terrainSeconds) }
	local function stage(name: string, build: (parent: Folder) -> ())
		task.wait()
		local stageStarted = os.clock()
		local parent = Instance.new("Folder")
		parent.Name = name
		build(parent)
		task.wait()
		parent.Parent = map
		table.insert(timings, string.format("%s %.1f", name, os.clock() - stageStarted))
	end
	for _, district in Map.DISTRICTS do
		stage(district.id, function(parent: Folder)
			local city = Map.CITY[district.style]
			if city then
				City.build(parent, district, city, rng)
			elseif district.style == "Forest" then
				Regions.forest(parent, district, rng)
			elseif district.style == "Reservoir" then
				Regions.reservoir(parent, district, rng)
			elseif district.style == "RailYard" then
				Regions.railYard(parent, district, rng)
			elseif district.style == "Port" then
				Regions.port(parent, district, rng)
			end
		end)
	end
	stage("Landmarks", function(parent: Folder)
		Landmarks.overpass(parent)
		Landmarks.collapsedTower(parent, rng)
		Landmarks.stadium(parent)
		Landmarks.contestedWall(parent)
	end)
	local volumes, halls
	stage("Metro", function(parent: Folder)
		volumes, halls = Landmarks.metro(parent)
	end)
	stage("Sites", function(parent: Folder)
		Sites.build(parent, zones, rng, volumes, halls)
	end)
	-- these two rework districts already in the map, so they get the map itself
	local function timed(name: string, build: () -> ())
		task.wait()
		local stageStarted = os.clock()
		build()
		table.insert(timings, string.format("%s %.1f", name, os.clock() - stageStarted))
	end
	timed("BenchmarkStreet", function()
		BenchmarkStreet.build(map)
	end)
	task.wait()
	zones.Parent = Workspace
	timed("Wild", function()
		WildSection.build(map)
	end)
	timed("Fill", function()
		Fill.build(map)
	end)
	-- the world is whole: keep this place's area and close its borders
	timed("Crop", function()
		Edges.cropTo(area, map, zones)
		-- the border's ridge would bury the verge and lot trees along it
		local fill = map:FindFirstChild("Fill")
		local trees = fill and fill:FindFirstChild("Trees")
		if trees then
			local under = Edges.underRidge(area)
			Edges.crop(trees, function(position: Vector3): boolean
				return not under(position)
			end)
		end
		local edges = Instance.new("Folder")
		edges.Name = "Edges"
		Edges.close(area, edges, Random.new(Map.SEED + 1))
		edges.Parent = map
	end)
	map:SetAttribute("Area", area)
	local parts = 0
	for _, descendant in map:GetDescendants() do
		if descendant:IsA("BasePart") then
			parts += 1
		end
	end
	return string.format(
		"[MapService] %s built in %.1fs, %d parts (%s)",
		area,
		os.clock() - started,
		parts,
		table.concat(timings, ", ")
	)
end

return Build
