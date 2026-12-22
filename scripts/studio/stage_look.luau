-- Studio command bar (edit mode): the game's light at an hour (Config/Sky, through SkyController's
-- own Writer, so it matches what players see) and a grass pad round the origin, so a kit piece can be
-- judged in edit mode beside the benchmark before anything is shown. Set CLOCK for the hour and
-- OVERCAST for the sky. Removes nothing but the old staging folder and spare Lighting effects.

local CLOCK = 12
local OVERCAST = 1 -- 0 a clear day, 1 an overcast one
local PAD = 220 -- half-size of the grass pad, studs

local MaterialService = game:GetService("MaterialService")
local Shared = game.ReplicatedStorage.Shared
local WorldLook = require(Shared.Config.WorldLook)
local Sky = require(Shared.Util.Sky)
local Writer = require(game.StarterPlayer.StarterPlayerScripts.Client.Controllers.SkyController.Writer)

local writer = Writer.new(true)
writer.write(Sky.at(CLOCK, OVERCAST), CLOCK, 0)
writer.stars(OVERCAST < 0.5)
if MaterialService:FindFirstChild("AG_ForestFloor") then
	MaterialService:SetBaseMaterialOverride(Enum.Material.Mud, "AG_ForestFloor")
end
for material, color in WorldLook.TERRAIN_COLORS do
	workspace.Terrain:SetMaterialColor(material, color)
end
workspace.GlobalWind = WorldLook.WIND

-- the pad: grass with a ground layer under it
local terrain = workspace.Terrain
terrain:FillBlock(CFrame.new(0, -6, 0), Vector3.new(PAD * 2, 12, PAD * 2), Enum.Material.Grass)
terrain:FillBlock(CFrame.new(0, -14, 0), Vector3.new(PAD * 2, 4, PAD * 2), Enum.Material.Ground)

local stage = workspace:FindFirstChild("Stage") or Instance.new("Folder")
stage.Name = "Stage"
stage.Parent = workspace
return "staged at " .. CLOCK
