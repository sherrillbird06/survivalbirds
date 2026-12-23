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
local Capture = require(script.Parent.Capture)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local HouseInteriors = require(ReplicatedStorage.Shared.Config.HouseInteriors)

local Build = {}

-- Areas whose map models stream whole (Atomic). A Default-mode model reaches every client as an
-- empty shell wherever its parts are, and the render thread walks every shell each frame: the
-- Suburbs held 82,426 of them, the biggest cost in its frame (job 2,
-- docs/superpowers/plans/2026-12-16-suburbs-frame-time.md). Road pieces already stream whole
-- everywhere (RoadDressing); the North and SouthEast follow here once the owner says so.
Build.WHOLE = table.freeze({ Suburbs = true } :: { [Areas.AreaId]: true })

-- Sets every Default-mode model under `root` (not `root` itself) to stream whole. Models already
-- given a mode (Persistent zones, Atomic road pieces) keep it. Returns how many changed.
function Build.streamWhole(root: Instance): number
	local changed = 0
	for i, descendant in root:GetDescendants() do
		if descendant:IsA("Model") and descendant.ModelStreamingMode == Enum.ModelStreamingMode.Default then
			descendant.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
			changed += 1
		end
		if i % 100000 == 0 then
			task.wait() -- a live build hands the server back, as its stages do
		end
	end
	return changed
end

-- Areas whose houses are tagged so clients draw their furniture only near the camera
-- (InteriorController, Config/HouseInteriors): furniture nobody sees from the street was about a
-- sixth of the Suburbs' draw calls (docs/superpowers/plans/2026-12-17-suburbs-house-drawing.md).
Build.INTERIORS = table.freeze({ Suburbs = true } :: { [Areas.AreaId]: true })

-- Areas whose plants, litter, road dressing and wall grime are drawn by the clients, not held by
-- the server (MapService/Capture, Config/Dressing; the one-map plan, job W0.2). Zone by zone,
-- the Suburbs first.
Build.CLIENT_DRESSING = table.freeze({ Suburbs = true } :: { [Areas.AreaId]: true })

-- RenderFidelity can only be set with plugin capability: the bake (scripts/studio/bake_map.luau) has
-- it, a fresh Rojo build generating its map live does not, so there the trim leaves it to the bake.
-- `fidelityWritable` caches the answer (a spec sets it to stand in for a live build).
Build.fidelityWritable = nil :: boolean?

function Build.canSetFidelity(): boolean
	if Build.fidelityWritable == nil then
		local probe = Instance.new("MeshPart")
		Build.fidelityWritable = pcall(function()
			probe.RenderFidelity = Enum.RenderFidelity.Performance
		end)
		probe:Destroy()
	end
	return Build.fidelityWritable == true
end

-- What CLAUDE.md's performance budget asks of a house's dressing: its foliage (ivy, the yard's
-- bushes and ivy hedge) at RenderFidelity Performance, its furniture casting no shadow. Layout,
-- colliders and every other mesh are left as they are. Returns how many foliage and furniture
-- meshes it set.
function Build.lightenHouse(house: Model): (number, number)
	local foliage, furniture = 0, 0
	local fidelity = Build.canSetFidelity()
	for _, child in house:GetChildren() do
		if child:IsA("MeshPart") then
			if HouseInteriors.FOLIAGE[child.Name] then
				if not fidelity then
					continue
				end
				child.RenderFidelity = Enum.RenderFidelity.Performance
				foliage += 1
			elseif HouseInteriors.NAMES[child.Name] then
				child.CastShadow = false
				furniture += 1
			end
		elseif fidelity and child:IsA("Model") and HouseInteriors.YARD_FOLIAGE[child.Name] then
			for _, part in child:GetDescendants() do
				if part:IsA("MeshPart") then
					part.RenderFidelity = Enum.RenderFidelity.Performance
					foliage += 1
				end
			end
		end
	end
	return foliage, furniture
end

-- Tags every house under `root` (a Model named "House" with a Kind, as TownSection places them)
-- for InteriorController, and lightens each one (Build.lightenHouse). Returns how many were tagged.
function Build.tagHouses(root: Instance): number
	local tagged = 0
	for i, descendant in root:GetDescendants() do
		if
			descendant:IsA("Model")
			and descendant.Name == "House"
			and descendant:GetAttribute("Kind") ~= nil
		then
			descendant:AddTag(HouseInteriors.TAG)
			Build.lightenHouse(descendant)
			tagged += 1
		end
		if i % 100000 == 0 then
			task.wait()
		end
	end
	return tagged
end

-- Areas whose baked map is trimmed for the frame (docs/superpowers/plans/2026-12-21-suburbs-60fps.md):
-- bushes outside the houses at Performance too, and plain wrapper models taken apart.
Build.TRIM = table.freeze({ Suburbs = true } :: { [Areas.AreaId]: true })

-- How far an area's place streams its map to a client, in studs; the bake sets it
-- (scripts/studio/bake_map.luau: no game script can). Drawing out to 640 was a third of the frame;
-- at 512 the clear midday air (Config/Sky's CLEAR_NOON, the clearest) is thick enough to hide the edge.
-- Areas not listed use STREAM_RADIUS_DEFAULT.
Build.STREAM_RADIUS = table.freeze({ Suburbs = 512 } :: { [Areas.AreaId]: number })
Build.STREAM_RADIUS_DEFAULT = 640 -- default.project.json's StreamingTargetRadius

-- Draws every bush under `root` (Config/HouseInteriors.BUSHES, by model name) at RenderFidelity
-- Performance. Returns how many meshes it set.
function Build.lightenBushes(root: Instance): number
	local set = 0
	if not Build.canSetFidelity() then
		return set
	end
	for i, descendant in root:GetDescendants() do
		if descendant:IsA("Model") and HouseInteriors.BUSHES[descendant.Name] then
			for _, part in descendant:GetDescendants() do
				if part:IsA("MeshPart") then
					part.RenderFidelity = Enum.RenderFidelity.Performance
					set += 1
				end
			end
		end
		if i % 100000 == 0 then
			task.wait()
		end
	end
	return set
end

-- What a wrapper model may hold and still be taken apart: anything else in it (a light, an
-- attachment, a sign, a script, another model that stays) means something may look the model up.
local PLAIN: { [string]: true } =
	{ MeshPart = true, Part = true, SurfaceAppearance = true, Texture = true, Decal = true }

local function plain(model: Model): boolean
	local mode = model.ModelStreamingMode
	if
		#model:GetTags() > 0
		or next(model:GetAttributes()) ~= nil
		or not (mode == Enum.ModelStreamingMode.Default or mode == Enum.ModelStreamingMode.Atomic)
	then
		return false
	end
	for _, descendant in model:GetDescendants() do
		if not PLAIN[descendant.ClassName] then
			return false
		end
	end
	return true
end

-- Takes plain wrapper models apart: their parts move up to the model's parent where they stand, a
-- mesh taking the model's name, and the model goes. The Suburbs held 87,774 of them, one round
-- nearly every fence panel, bush and bin. Trees stay whole (check_trees.luau reads them as models).
-- Runs last: the steps before it find things by their models, and a gate to be tagged (AG_Gate) must
-- be tagged before it, or its model goes too. Returns how many it removed.
function Build.flatten(root: Instance): number
	local fill = root:FindFirstChild("Fill")
	local trees = fill and fill:FindFirstChild("Trees")
	local models: { Model } = {}
	for _, descendant in root:GetDescendants() do
		if descendant:IsA("Model") and not (trees and descendant:IsDescendantOf(trees)) then
			table.insert(models, descendant)
		end
	end
	local removed = 0
	-- the innermost first (descendants list parents before children), so a wrapper round wrappers goes
	for i = #models, 1, -1 do
		local model = models[i]
		if plain(model) then
			for _, child in model:GetChildren() do
				if child:IsA("MeshPart") then
					child.Name = model.Name
				end
				child.Parent = model.Parent
			end
			model:Destroy()
			removed += 1
		end
		if i % 2000 == 0 then
			task.wait()
		end
	end
	return removed
end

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
	if Build.WHOLE[area] then
		timed("Whole", function()
			Build.streamWhole(map)
		end)
	end
	if Build.INTERIORS[area] then
		timed("Interiors", function()
			Build.tagHouses(map)
		end)
	end
	-- bushes go to Performance before the dressing is captured, so the clients' templates carry it
	if Build.TRIM[area] then
		timed("Bushes", function()
			Build.lightenBushes(map)
		end)
	end
	if Build.CLIENT_DRESSING[area] then
		timed("Dressing", function()
			local report = Capture.run(map)
			table.insert(
				timings,
				string.format(
					"%d pieces to %d cells (fullest %d), %d kinds, %d emptied, %d unreadable kept",
					report.pieces,
					report.cells,
					report.largest,
					report.templates,
					report.emptied,
					report.unreadable
				)
			)
		end)
	else
		-- an area that keeps its dressing must not ship an earlier bake's templates
		local stale = ReplicatedStorage:FindFirstChild(Capture.TEMPLATES)
		if stale then
			stale:Destroy()
		end
	end
	-- wrappers come apart last: the dressing capture reads pieces by their models (Capture)
	if Build.TRIM[area] then
		timed("Flatten", function()
			Build.flatten(map)
		end)
	end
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
