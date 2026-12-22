--!strict
-- Puts a look (Util/Sky) on the screen: the one place that writes Lighting, the Sky, the Atmosphere,
-- the Clouds and the world's own bloom, sun rays and colour grade. It keeps one of each, whatever the
-- place was saved with. scripts/studio/stage_look.luau uses it too, so a staged piece is lit exactly
-- as the game lights it.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local GameConfig = require(ReplicatedStorage.Shared.Config.Game)
local SkyConfig = require(ReplicatedStorage.Shared.Config.Sky)
local Effect = require(ReplicatedStorage.Shared.Util.Effect)

export type Writer = {
	-- `flash` is lightning: 0 none, 1 overhead
	write: (look: SkyConfig.Look, hour: number, flash: number) -> (),
	stars: (shown: boolean) -> (),
}

local Writer = {}

local function color(c: Vector3): Color3
	return Color3.new(c.X / 255, c.Y / 255, c.Z / 255)
end

-- `shadows`: whether the sun and moon cast them (the Undercroft's place keeps its own setting).
function Writer.new(shadows: boolean): Writer
	local sky = Effect.only(Lighting, "Sky", "WorldSky") :: Sky
	for side: string, image: string in pairs(SkyConfig.SKYBOX :: any) do
		(sky :: any)["Skybox" .. side] = image
	end
	local air = Effect.only(Lighting, "Atmosphere", "WorldAir") :: Atmosphere
	local clouds = Effect.only(Workspace.Terrain, "Clouds", "Clouds") :: Clouds
	local grade = Effect.only(Lighting, "ColorCorrectionEffect", "WorldGrade") :: ColorCorrectionEffect
	local bloom = Effect.only(Lighting, "BloomEffect", "WorldBloom") :: BloomEffect
	local rays = Effect.only(Lighting, "SunRaysEffect", "WorldRays") :: SunRaysEffect
	rays.Spread = SkyConfig.RAYS_SPREAD
	if shadows then
		Lighting.GlobalShadows = true
	end

	local function write(look: SkyConfig.Look, hour: number, flash: number)
		Lighting.GeographicLatitude = GameConfig.DAY_CYCLE.latitude
		Lighting.ClockTime = hour
		Lighting.Brightness = look.brightness + flash * 4
		Lighting.ExposureCompensation = look.exposure + flash * 0.9
		Lighting.ColorShift_Top = color(look.shift)
		Lighting.OutdoorAmbient = color(look.outdoorAmbient)
		Lighting.Ambient = color(look.ambient)
		Lighting.EnvironmentDiffuseScale = look.diffuse
		Lighting.EnvironmentSpecularScale = look.specular
		Lighting.ShadowSoftness = look.shadowSoftness
		Lighting.FogColor = color(look.fogColor)
		Lighting.FogStart = look.fogStart
		Lighting.FogEnd = look.fogEnd

		-- fog only shows with no Atmosphere at all
		air.Parent = if look.airDensity > 0 then Lighting else nil
		air.Density = look.airDensity
		air.Offset = look.airOffset
		air.Haze = look.airHaze
		air.Glare = look.airGlare
		air.Color = color(look.airColor)
		air.Decay = color(look.airDecay)

		clouds.Cover = look.cloudCover
		clouds.Density = look.cloudDensity
		clouds.Color = color(look.cloudColor)

		sky.SunAngularSize = SkyConfig.SUN_SIZE * look.disc
		sky.MoonAngularSize = SkyConfig.MOON_SIZE * look.disc

		grade.Saturation = look.saturation
		grade.Contrast = look.contrast
		grade.Brightness = look.gradeBrightness
		grade.TintColor = color(look.tint)
		bloom.Intensity = look.bloom
		bloom.Size = look.bloomSize
		bloom.Threshold = look.bloomThreshold
		rays.Intensity = look.sunRays
	end

	return {
		write = write,
		stars = function(shown: boolean)
			sky.StarCount = if shown then SkyConfig.STARS else 0
		end,
	}
end

return Writer
