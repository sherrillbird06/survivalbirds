--!strict
-- Builds the world greybox (brief §8, milestone 6) from Config.Map before any
-- other service starts: terrain, every district, landmarks, the metro and the
-- tagged sites the game reads as data. Generation is seeded, so the layout is
-- the same on every server. Zones go in a persistent model so clients always
-- have them (quest waypoints point at far-away zones). Skipped when the place
-- already has a Workspace.Map or Config.Map.WORLD is "DevRange".

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local ZoneService = require(script.Parent.ZoneService)
local InventoryService = require(script.Parent.InventoryService)
local Ground = require(script.Ground)
local City = require(script.City)
local Regions = require(script.Regions)
local Landmarks = require(script.Landmarks)
local Sites = require(script.Sites)

local MapService = { priority = -20 } -- before the dev range and every system that reads the map

local built = false

local function folder(parent: Instance, name: string): Model
	local model = Instance.new("Model")
	model.Name = name
	model.Parent = parent
	return model
end

local function atmosphere()
	if Lighting:FindFirstChildOfClass("Atmosphere") then
		return
	end
	local air = Instance.new("Atmosphere")
	air.Density = 0.32
	air.Offset = 0.12
	air.Haze = 1.6
	air.Glare = 0.2
	air.Color = Color3.fromRGB(199, 199, 188)
	air.Decay = Color3.fromRGB(106, 112, 125)
	air.Parent = Lighting
end

-- Whether the generated map exists (other services can check before placing things).
function MapService.isBuilt(): boolean
	return built
end

function MapService.init()
	if Map.WORLD ~= "Greybox" or Workspace:FindFirstChild("Map") then
		return
	end
	local started = os.clock()
	local rng = Random.new(Map.SEED)
	local map = Instance.new("Model")
	map.Name = "Map"
	local zones = Instance.new("Model")
	zones.Name = "MapZones"
	zones.ModelStreamingMode = Enum.ModelStreamingMode.Persistent

	Ground.build(rng)
	local terrainSeconds = os.clock() - started
	for _, district in Map.DISTRICTS do
		local parent = folder(map, district.id)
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
	end
	local landmarks = folder(map, "Landmarks")
	Landmarks.overpass(landmarks)
	Landmarks.collapsedTower(landmarks, rng)
	Landmarks.stadium(landmarks)
	Landmarks.contestedWall(landmarks)
	local volumes, halls = Landmarks.metro(folder(map, "Metro"))
	Sites.build(folder(map, "Sites"), zones, rng, volumes, halls)

	local parts = 0
	for _, descendant in map:GetDescendants() do
		if descendant:IsA("BasePart") then
			parts += 1
		end
	end
	zones.Parent = Workspace
	map.Parent = Workspace
	atmosphere()
	built = true
	print(
		string.format(
			"[MapService] greybox built in %.2fs (terrain %.2fs), %d parts",
			os.clock() - started,
			terrainSeconds,
			parts
		)
	)
end

function MapService.start()
	if not built then
		return
	end
	-- district name toast when crossing into a new district
	ZoneService.Entered:Connect(function(player: Player, zoneId: string)
		local district = Map.district(zoneId)
		if district then
			InventoryService.notify(player, string.upper(district.displayName), "Info")
		elseif zoneId == "Metro" then
			InventoryService.notify(player, "METRO UNDERGROUND", "Info")
		end
	end)
end

return MapService
