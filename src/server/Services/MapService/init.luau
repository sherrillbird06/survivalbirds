--!strict
-- The world greybox (brief §8, milestone 6), ready before any other service starts.
-- A release place has the map baked in (scripts/studio/bake_map.luau), so it only
-- applies the look. A fresh Rojo build has none, so it generates it here (Build,
-- ~35 s) and holds the other services until it's done. Zones go in a persistent
-- model so clients always have them (quest waypoints point at far-away zones).
-- Skipped when Config.Map.WORLD is "DevRange" or the place has its own unbaked Map.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local MaterialService = game:GetService("MaterialService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local WorldLook = require(ReplicatedStorage.Shared.Config.WorldLook)
local ZoneService = require(script.Parent.ZoneService)
local InventoryService = require(script.Parent.InventoryService)
local Build = require(script.Build)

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

	Lighting.ColorShift_Top = light.colorShiftTop
	Lighting.ExposureCompensation = light.exposure

	-- Classic distance fog under the engine's sky and broken cloud: buildings fade to blue down
	-- a street. An Atmosphere would turn this fog off, and never gets this thick at street range.
	local air = Lighting:FindFirstChildOfClass("Atmosphere")
	if air then
		air:Destroy()
	end
	local fog = WorldLook.FOG
	Lighting.FogStart = fog.start
	Lighting.FogEnd = fog.finish
	Lighting.FogColor = fog.color
	local oldSky = Lighting:FindFirstChildOfClass("Sky")
	if oldSky then
		oldSky:Destroy()
	end
	local sky = Instance.new("Sky")
	sky.StarCount = fog.stars
	sky.Parent = Lighting
	local clouds = Workspace.Terrain:FindFirstChildOfClass("Clouds") or Instance.new("Clouds")
	clouds.Cover = WorldLook.CLOUDS.cover
	clouds.Density = WorldLook.CLOUDS.density
	clouds.Color = WorldLook.CLOUDS.color
	clouds.Parent = Workspace.Terrain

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
	-- real grass: the engine's own blades grow on every Grass voxel and sway in the wind. Game
	-- scripts can't switch Terrain.Decoration (GrassLength) on, so the place carries it: the Rojo
	-- project sets both on Workspace.Terrain. Writing them here stopped the server starting.
	Workspace.GlobalWind = WorldLook.WIND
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
	if Map.WORLD ~= "Greybox" then
		return
	end
	local area = Areas.current()
	if Areas.LIST[area].rect == nil then
		-- the Undercroft's place has no surface: only the light and air
		applyLook()
		built = true
		return
	end
	local existing = Workspace:FindFirstChild("Map")
	if existing then
		-- baked into the place by scripts/studio/bake_map.luau: it loads with the place
		if existing:GetAttribute("Baked") then
			local baked = existing:GetAttribute("Area")
			if baked ~= area then
				warn(
					`[MapService] this place holds {area} but its baked map is {baked}: republish the right file`
				)
			end
			applyLook()
			built = true
			print(`[MapService] using the {baked} map baked into the place`)
		end
		return
	end
	print(Build.run(area))
	applyLook()
	built = true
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
