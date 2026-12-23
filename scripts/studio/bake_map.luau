-- Studio command-bar step for a release place: bakes the generated map into the place so live
-- servers start in seconds instead of building it (~35 s, longer on a slow machine).
--   1. rojo build -o build/release.rbxl   (binary: the baked map is too big for .rbxlx)
--   2. Open it in Studio (Edit mode) and run this file in the command bar.
--   3. Save, then publish from that file.
-- Rebake whenever Config/Map, Config/Wild or anything in Services/MapService changes:
-- MapService trusts a baked map and never rebuilds it.

local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")

local TestMode = require(ServerScriptService.Server.Config.TestMode) :: any
if TestMode.ENABLED then
	warn("[bake_map] TEST MODE IS ON (Config/TestMode): fine for a test build, never for a release")
end
local Build = require(ServerScriptService.Server.Services.MapService.Build) :: any

for _, name in { "Map", "MapZones" } do
	local old = Workspace:FindFirstChild(name)
	if old then
		old:Destroy()
	end
end
-- one area per place (Config/Areas): set Map.AREA in Config/Map before baking each area's file
local area = require(game:GetService("ReplicatedStorage").Shared.Config.Map).AREA
assert(area ~= "Hub", "[bake_map] the Undercroft's place has no surface to bake")
local report = Build.run(area)
local map = Workspace:FindFirstChild("Map")
assert(map, "the build made no Workspace.Map")
map:SetAttribute("Baked", true)
-- terrain grass: only Studio (or the Rojo project) can switch it on, never a game script
local WorldLook = require(game:GetService("ReplicatedStorage").Shared.Config.WorldLook) :: any
Workspace.Terrain.Decoration = true
Workspace.Terrain.GrassLength = WorldLook.GRASS_LENGTH
-- how far this area streams (Build.STREAM_RADIUS): only Studio can set it
Workspace.StreamingTargetRadius = Build.STREAM_RADIUS[area] or Build.STREAM_RADIUS_DEFAULT
print(report)
print(`[bake_map] {area} baked. Save the place as its area's file, then publish it to that place.`)
