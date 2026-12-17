--!strict
-- The sky, on the client: the only writer of Lighting once the game is running. Ten times a second
-- (every frame while something is blending) it works out the look (Util/Sky) from the hour
-- (Lighting.ClockTime, from WorldClockService), the weather (Util/Weather, from server time, so
-- everyone sees the same), the forest's air where the camera is (WorldLook.FOREST_AIR) and how far
-- underground you are (UndergroundController), and writes it to Lighting, the server's WorldGrade,
-- WorldBloom and WorldRays effects, the clouds and the forest's haze. WeatherController's lightning
-- goes through flash() so nothing else touches the light.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local WorldLook = require(ReplicatedStorage.Shared.Config.WorldLook)
local Sky = require(ReplicatedStorage.Shared.Util.Sky)
local Weather = require(ReplicatedStorage.Shared.Util.Weather)
local UndergroundController = require(script.Parent.UndergroundController)

local TICK = 0.1
local DISTRICT_CHECK = 0.5
local FLASH_FADE = 0.35 -- seconds a lightning flash takes to die away

local SkyController = { priority = 95 }

local surface: Sky.Look? = nil
local flash = 0

-- The look last written (before any lightning flash).
function SkyController.surface(): Sky.Look?
	return surface
end

-- A lightning flash lighting the scene up for a moment (1 is a near strike).
function SkyController.flash(strength: number)
	flash = math.max(flash, strength)
end

local function write(look: Sky.Look)
	Lighting.Ambient = look.ambient
	Lighting.OutdoorAmbient = look.outdoorAmbient
	Lighting.ColorShift_Top = look.colorShiftTop
	Lighting.Brightness = look.brightness + flash * 4
	Lighting.ExposureCompensation = look.exposure + flash * 0.9
	Lighting.EnvironmentSpecularScale = look.specular
	Lighting.EnvironmentDiffuseScale = look.diffuse
	Lighting.FogColor = look.fogColor
	Lighting.FogStart = look.fogStart
	Lighting.FogEnd = look.fogEnd
	local grade = Lighting:FindFirstChild("WorldGrade")
	if grade and grade:IsA("ColorCorrectionEffect") then
		grade.TintColor = look.gradeTint
		grade.Saturation = look.saturation
		grade.Contrast = look.contrast
		grade.Brightness = look.gradeBrightness
	end
	local bloom = Lighting:FindFirstChild("WorldBloom")
	if bloom and bloom:IsA("BloomEffect") then
		bloom.Intensity = look.bloom
	end
	local rays = Lighting:FindFirstChild("WorldRays")
	if rays and rays:IsA("SunRaysEffect") then
		rays.Intensity = look.sunRays
	end
	local clouds = Workspace.Terrain:FindFirstChildOfClass("Clouds")
	if clouds then
		clouds.Cover = math.clamp(look.cloudCover, 0, 1)
		clouds.Density = math.clamp(look.cloudDensity, 0, 1)
		clouds.Color = look.cloudColor
	end
	local air = Lighting:FindFirstChild("SkyAir")
	local haze = look.atmosphere
	if haze then
		local atmosphere: Atmosphere
		if air and air:IsA("Atmosphere") then
			atmosphere = air
		else
			atmosphere = Instance.new("Atmosphere")
			atmosphere.Name = "SkyAir"
			atmosphere.Parent = Lighting
		end
		atmosphere.Density = haze.density
		atmosphere.Offset = haze.offset
		atmosphere.Haze = haze.haze
		atmosphere.Glare = haze.glare
		atmosphere.Color = haze.color
		atmosphere.Decay = haze.decay
	elseif air then
		air:Destroy()
	end
end

function SkyController.start()
	if Map.WORLD ~= "Greybox" then
		return
	end
	local forest, forestTarget = 0, 0
	local nextTick, nextDistrict = 0, 0
	local function profiledSky(dt: number)
		local now = os.clock()
		if now >= nextDistrict then
			nextDistrict = now + DISTRICT_CHECK
			local camera = Workspace.CurrentCamera
			if camera then
				local at = camera.CFrame.Position
				local district = Map.districtAt(at.X, at.Z)
				forestTarget = if district and WorldLook.FOREST_AIR.styles[district.style] then 1 else 0
			end
		end
		local moving = forest ~= forestTarget
		if moving then
			local step = dt / WorldLook.FOREST_AIR.seconds
			forest = if forestTarget > forest
				then math.min(forestTarget, forest + step)
				else math.max(forestTarget, forest - step)
		end
		local under = UndergroundController.blend()
		local blending = moving or (under > 0 and under < 1) or flash > 0
		if not blending and now < nextTick then
			return
		end
		nextTick = now + TICK
		local weather = Weather.current()
		local look =
			Sky.compose(Lighting.ClockTime, weather.state, weather.nextState, weather.blend, forest, under)
		surface = look
		write(look)
		if flash > 0 then
			flash = math.max(0, flash - dt / FLASH_FADE)
		end
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Sky")
		profiledSky(dt)
		debug.profileend()
	end)
end

return SkyController
