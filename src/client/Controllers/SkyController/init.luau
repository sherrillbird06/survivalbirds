--!strict
-- The light: the only writer of Lighting on a client. Every frame it works out the hour and the day's
-- sky from server time (Util/DayCycle), lays the weather's offsets (Util/Weather) and the
-- Undercroft's dark (UndergroundController) over them (Util/Sky) and puts the result on the screen
-- (Writer). The Undercroft's own place is outside the cycle: one fixed look, one fixed clock.
-- WeatherController's lightning goes through flash(). What happens to the player's own eyes (hurt,
-- irradiated) is PlayerGrade's, a separate colour correction on the camera.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local SkyConfig = require(ReplicatedStorage.Shared.Config.Sky)
local DayCycle = require(ReplicatedStorage.Shared.Util.DayCycle)
local Sky = require(ReplicatedStorage.Shared.Util.Sky)
local Weather = require(ReplicatedStorage.Shared.Util.Weather)
local UndergroundController = require(script.Parent.UndergroundController)
local Writer = require(script.Writer)

local FLASH_FADE = 0.35 -- seconds a lightning flash takes to die away

local SkyController = { priority = 95 }

local flash = 0

-- A lightning flash lighting the scene up for a moment (1 is a near strike).
function SkyController.flash(strength: number)
	flash = math.max(flash, strength)
end

function SkyController.start()
	if Map.WORLD ~= "Greybox" then
		return
	end
	if Areas.LIST[Areas.current()].rect == nil then
		Writer.new(false).write(SkyConfig.UNDER, SkyConfig.UNDER_HOUR, 0)
		return
	end
	local writer = Writer.new(true)
	local starry: boolean? = nil
	RunService.PreRender:Connect(function(dt: number)
		debug.profilebegin("AG_Sky")
		local hour = DayCycle.now()
		local overcast = DayCycle.overcastNow()
		local weather = Weather.current()
		local look = Sky.compose(hour, overcast, weather.state, weather.nextState, weather.blend)
		writer.write(Sky.withUnder(look, UndergroundController.blend()), hour, flash)
		-- the stars come and go behind nearly full cloud, where it hardly shows
		local clear = look.disc > 0.15
		if starry ~= clear then
			starry = clear
			writer.stars(clear)
		end
		flash = math.max(0, flash - dt / FLASH_FADE)
		debug.profileend()
	end)
end

return SkyController
