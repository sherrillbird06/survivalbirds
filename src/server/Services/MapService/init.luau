--!strict
-- Builds the world greybox (brief §8, milestone 6) from Config.Map before any
-- other service starts: terrain, every district, landmarks, the metro and the
-- tagged sites the game reads as data. Generation is seeded, so the layout is
-- the same on every server. Zones go in a persistent model so clients always
-- have them (quest waypoints point at far-away zones). Skipped when the place
-- already has a Workspace.Map or Config.Map.WORLD is "DevRange".

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local MaterialService = game:GetService("MaterialService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local WorldLook = require(ReplicatedStorage.Shared.Config.WorldLook)
local ZoneService = require(script.Parent.ZoneService)
local InventoryService = require(script.Parent.InventoryService)
local Ground = require(script.Ground)
local City = require(script.City)
local Regions = require(script.Regions)
local Landmarks = require(script.Landmarks)
local BenchmarkStreet = require(script.BenchmarkStreet)
local WildSection = require(script.WildSection)
local Sites = require(script.Sites)

local MapService = { priority = -20 } -- before the dev range and every system that reads the map

local built = false

-- Config/WorldLook: light, air, cloud, grade and terrain colours.
local function applyLook()
	local light = WorldLook.LIGHTING
	Lighting.Brightness = light.brightness
	Lighting.Ambient = light.ambient
	Lighting.OutdoorAmbient = light.outdoorAmbient
	Lighting.EnvironmentDiffuseScale = light.diffuseScale
	Lighting.EnvironmentSpecularScale = light.specularScale
	Lighting.GeographicLatitude = light.latitude
	Lighting.ShadowSoftness = light.shadowSoftness

	-- Classic distance fog over a plain overcast sky: buildings really fade into grey down a
	-- street. An Atmosphere would turn this fog off, and never gets this thick at street range.
	local air = Lighting:FindFirstChildOfClass("Atmosphere")
	if air then
		air:Destroy()
	end
	local fog = WorldLook.FOG
	Lighting.FogStart = fog.start
	Lighting.FogEnd = fog.finish
	Lighting.FogColor = fog.color
	local sky = Lighting:FindFirstChildOfClass("Sky") or Instance.new("Sky")
	sky.SkyboxBk = fog.skySide
	sky.SkyboxDn = fog.skyBottom
	sky.SkyboxFt = fog.skySide
	sky.SkyboxLf = fog.skySide
	sky.SkyboxRt = fog.skySide
	sky.SkyboxUp = fog.skyTop
	sky.CelestialBodiesShown = false
	sky.StarCount = 0
	sky.Parent = Lighting

	local grade = Instance.new("ColorCorrectionEffect")
	grade.Name = "WorldGrade"
	grade.Saturation = WorldLook.GRADE.saturation
	grade.Contrast = WorldLook.GRADE.contrast
	grade.Brightness = WorldLook.GRADE.brightness
	grade.TintColor = WorldLook.GRADE.tint
	grade.Parent = Lighting

	local bloom = Instance.new("BloomEffect")
	bloom.Name = "WorldBloom"
	bloom.Intensity = WorldLook.BLOOM.intensity
	bloom.Size = WorldLook.BLOOM.size
	bloom.Threshold = WorldLook.BLOOM.threshold
	bloom.Parent = Lighting

	local rays = Instance.new("SunRaysEffect")
	rays.Name = "WorldRays"
	rays.Intensity = WorldLook.SUN_RAYS.intensity
	rays.Spread = WorldLook.SUN_RAYS.spread
	rays.Parent = Lighting

	if MaterialService:FindFirstChild("AG_ForestFloor") then
		MaterialService:SetBaseMaterialOverride(Enum.Material.Mud, "AG_ForestFloor")
	end
	local terrain = Workspace.Terrain
	for material, color in WorldLook.TERRAIN_COLORS do
		terrain:SetMaterialColor(material, color)
	end
end

-- Fog follows the clock: bright fog would glow against the night sky.
local function fogColor(hour: number): Color3
	local fog = WorldLook.FOG
	local day = math.clamp((hour - fog.dawn.from) / (fog.dawn.to - fog.dawn.from), 0, 1)
		* math.clamp((fog.dusk.to - hour) / (fog.dusk.to - fog.dusk.from), 0, 1)
	return fog.nightColor:Lerp(fog.color, day)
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
	-- The map goes live first and each stage joins it on its own, handing the server back in
	-- between: parenting it all at once runs past the script timeout on a slow machine.
	map.Parent = Workspace
	local function stage(name: string, build: (parent: Folder) -> ())
		task.wait()
		local parent = Instance.new("Folder")
		parent.Name = name
		build(parent)
		task.wait()
		parent.Parent = map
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
	task.wait()
	BenchmarkStreet.build(map)
	task.wait()
	zones.Parent = Workspace
	task.wait()
	WildSection.build(map)
	local parts = 0
	for _, descendant in map:GetDescendants() do
		if descendant:IsA("BasePart") then
			parts += 1
		end
	end
	applyLook()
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
	task.spawn(function()
		while true do
			Lighting.FogColor = fogColor(Lighting.ClockTime)
			task.wait(WorldLook.FOG.updateSeconds)
		end
	end)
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
