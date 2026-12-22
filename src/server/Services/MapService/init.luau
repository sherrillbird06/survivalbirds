--!strict
-- The world greybox (brief §8, milestone 6), ready before any other service starts.
-- A release place has the map baked in (scripts/studio/bake_map.luau), so it only
-- applies the look. A fresh Rojo build has none, so it generates it here (Build,
-- ~35 s) and holds the other services until it's done. Zones go in a persistent
-- model so clients always have them (quest waypoints point at far-away zones).
-- Skipped when Config.Map.WORLD is "DevRange" or the place has its own unbaked Map.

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

-- Config/WorldLook: the ground's materials and colours, and the wind. The light is SkyController's.
local function applyLook()
	for material, variant in WorldLook.GROUND_VARIANTS do
		if MaterialService:FindFirstChild(variant) then
			MaterialService:SetBaseMaterialOverride(material, variant)
		end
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
		-- the Undercroft's place has no surface: only the wind and materials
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
