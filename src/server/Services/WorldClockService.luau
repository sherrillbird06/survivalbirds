--!strict
-- Day/night cycle (brief §5.4): one in-game day every DAY_CYCLE.dayMinutes
-- real minutes, written to Lighting.ClockTime (which replicates). Everything
-- else reads the time through Util/WorldClock. QA can jump to an hour.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Workspace = game:GetService("Workspace")

local Travel = require(ReplicatedStorage.Shared.Util.Travel)

local TICK = 0.5

-- the hour runs on real (server) time, so every place in the game shows the same one; QA shifts it
local offset = 0

local WorldClockService = { priority = -15 }

function WorldClockService.hour(): number
	return Travel.hourAt(Workspace:GetServerTimeNow(), offset)
end

-- Jumps the clock to `hour` (QA, events).
function WorldClockService.setHour(hour: number)
	offset = (hour - Travel.hourAt(Workspace:GetServerTimeNow(), 0)) % 24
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
