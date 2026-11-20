-- Studio command bar (edit mode): the game's light, air and grade (Config/WorldLook, as MapService
-- applies them) and a grass pad round the origin, so a kit piece can be judged in edit mode beside
-- the benchmark before anything is shown. Set CLOCK for the hour. Removes nothing but the old
-- staging folder and the Lighting effects it adds.

local CLOCK = 15.5
local PAD = 220 -- half-size of the grass pad, studs

local Lighting = game:GetService("Lighting")
local MaterialService = game:GetService("MaterialService")
local WorldLook = require(game.ReplicatedStorage.Shared.Config.WorldLook)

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
Lighting.ClockTime = CLOCK
for _, c in Lighting:GetChildren() do
	if c:IsA("Atmosphere") or c:IsA("Sky") or c:IsA("PostEffect") then
		c:Destroy()
	end
end
local fog = WorldLook.FOG
Lighting.FogStart = fog.start
Lighting.FogEnd = fog.finish
Lighting.FogColor = fog.color
local sky = Instance.new("Sky")
sky.StarCount = fog.stars
sky.Parent = Lighting
local clouds = workspace.Terrain:FindFirstChildOfClass("Clouds") or Instance.new("Clouds")
clouds.Cover = WorldLook.CLOUDS.cover
clouds.Density = WorldLook.CLOUDS.density
clouds.Color = WorldLook.CLOUDS.color
clouds.Parent = workspace.Terrain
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
