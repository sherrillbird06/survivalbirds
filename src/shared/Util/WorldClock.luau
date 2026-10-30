--!strict
-- Time of day (brief §5.4: creatures dominate the night, humans the day). The
-- server's WorldClockService drives Lighting.ClockTime; everything else reads
-- it here, so server and clients agree on what counts as night.

local Lighting = game:GetService("Lighting")

local GameConfig = require(script.Parent.Parent.Config.Game)

local WorldClock = {}

function WorldClock.hour(): number
	return Lighting.ClockTime
end

function WorldClock.isNight(hour: number?): boolean
	local h = hour or Lighting.ClockTime
	local cycle = GameConfig.DAY_CYCLE
	return h >= cycle.nightFrom or h < cycle.nightTo
end

-- Whether a spawn timed "Day", "Night" or "Any" (nil) may be out now.
function WorldClock.allows(time: string?): boolean
	if time == "Day" then
		return not WorldClock.isNight()
	elseif time == "Night" then
		return WorldClock.isNight()
	end
	return true
end

return WorldClock
