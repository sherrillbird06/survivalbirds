--!strict
-- Day/night cycle (brief §5.4): one in-game day every DAY_CYCLE.dayMinutes
-- real minutes, written to Lighting.ClockTime (which replicates). Everything
-- else reads the time through Util/WorldClock. QA can jump to an hour.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage.Shared.Config.Game)

local TICK = 0.5

local cycle = GameConfig.DAY_CYCLE
local secondsPerHour = cycle.dayMinutes * 60 / 24
local startedAt = os.clock()
local startHour = cycle.startHour

local WorldClockService = { priority = -15 }

function WorldClockService.hour(): number
	return (startHour + (os.clock() - startedAt) / secondsPerHour) % 24
end

-- Jumps the clock to `hour` (QA, events).
function WorldClockService.setHour(hour: number)
	startHour = hour
	startedAt = os.clock()
	Lighting.ClockTime = WorldClockService.hour()
end

function WorldClockService.init()
	Lighting.ClockTime = WorldClockService.hour()
end

function WorldClockService.start()
	task.spawn(function()
		while true do
			Lighting.ClockTime = WorldClockService.hour()
			task.wait(TICK)
		end
	end)
end

return WorldClockService
