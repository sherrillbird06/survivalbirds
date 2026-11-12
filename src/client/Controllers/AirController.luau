--!strict
-- The air per district, on the client (Config/WorldLook.FOREST_AIR): the streets keep the
-- server's thick grey fog; in the forest the air clears and warms, the sun comes through a haze
-- (an Atmosphere), and the light comes up. Crossing over it blends in two halves, because
-- Lighting's fog and an Atmosphere can't both show: the fog thins right out, then the haze
-- comes up; going back, the haze goes, then the fog closes in.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local WorldLook = require(ReplicatedStorage.Shared.Config.WorldLook)

local AirController = { priority = 95 }

local CHECK_SECONDS = 0.5

local function lerp(a: number, b: number, t: number): number
	return a + (b - a) * t
end

function AirController.start()
	if Map.WORLD ~= "Greybox" then
		return
	end
	local forest = WorldLook.FOREST_AIR
	local fog = WorldLook.FOG
	local light = WorldLook.LIGHTING
	local blend, target = 0, 0
	local air: Atmosphere? = nil
	local nextCheck = 0

	local function apply(t: number)
		local thin = math.clamp(t * 2, 0, 1)
		local haze = math.clamp(t * 2 - 1, 0, 1)
		Lighting.FogStart = lerp(fog.start, forest.fogStart, thin)
		Lighting.FogEnd = fog.finish * (forest.fogEnd / fog.finish) ^ thin
		if haze > 0 then
			if air == nil then
				local made = Instance.new("Atmosphere")
				made.Name = "ForestAir"
				made.Parent = Lighting
				air = made
			end
			local a = air :: Atmosphere
			a.Density = forest.density * haze
			a.Offset = forest.offset
			a.Haze = forest.haze * haze
			a.Glare = forest.glare * haze
			a.Color = forest.color
			a.Decay = forest.decay
		elseif air then
			air:Destroy()
			air = nil
		end
		Lighting.Brightness = lerp(light.brightness, forest.brightness, t)
		Lighting.OutdoorAmbient = light.outdoorAmbient:Lerp(forest.outdoorAmbient, t)
		local rays = Lighting:FindFirstChild("WorldRays")
		if rays and rays:IsA("SunRaysEffect") then
			rays.Intensity = lerp(WorldLook.SUN_RAYS.intensity, forest.sunRays, t)
		end
		local grade = Lighting:FindFirstChild("WorldGrade")
		if grade and grade:IsA("ColorCorrectionEffect") then
			grade.Saturation = lerp(WorldLook.GRADE.saturation, forest.saturation, t)
		end
	end

	RunService.Heartbeat:Connect(function(dt: number)
		local now = os.clock()
		if now >= nextCheck then
			nextCheck = now + CHECK_SECONDS
			local camera = Workspace.CurrentCamera
			if camera then
				local at = camera.CFrame.Position
				local district = Map.districtAt(at.X, at.Z)
				target = if district and forest.styles[district.style] then 1 else 0
			end
		end
		if blend ~= target then
			local step = dt / forest.seconds
			blend = if target > blend then math.min(target, blend + step) else math.max(target, blend - step)
			apply(blend)
		end
	end)
end

return AirController
