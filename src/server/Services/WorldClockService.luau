--!strict
-- The day/night clock's server half (Config/Game.DAY_CYCLE, Util/DayCycle). Publishes on Workspace
-- when today began, how long a day lasts and the sky's state; clients work the hour out from those.
-- Days are counted from real time, so every place in the game shows the same hour. At dawn the day's
-- sky is picked. Lighting.TimeOfDay is written every FALLBACK seconds for anything that still reads
-- it, except in the Undercroft, which is outside the cycle. QA can jump to an hour or a sky.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local GameConfig = require(ReplicatedStorage.Shared.Config.Game)
local DayCycle = require(ReplicatedStorage.Shared.Util.DayCycle)

local TICK = 1
local FALLBACK = 30

local shift = 0 -- seconds QA has moved the clock on
local today: number? = nil

local WorldClockService = { priority = -15 }

function WorldClockService.hour(): number
	return DayCycle.now()
end

-- Turns the sky to `state` over the usual blend, or at once. A weather system can call this too.
function WorldClockService.setSky(state: DayCycle.SkyState, atOnce: boolean?)
	-- from the sky as it is now, which may still be turning
	local settled = if state == "Clear" then 0 else 1
	local first = Workspace:GetAttribute("SkyState") == nil
	Workspace:SetAttribute("SkyOvercastFrom", if atOnce or first then settled else DayCycle.overcastNow())
	Workspace:SetAttribute("SkyStateAt", Workspace:GetServerTimeNow())
	Workspace:SetAttribute("SkyState", state)
end

local function publish()
	local seconds = DayCycle.SECONDS
	local now = Workspace:GetServerTimeNow()
	local day = math.floor((now + shift) / seconds)
	Workspace:SetAttribute("CycleSeconds", seconds)
	Workspace:SetAttribute("CycleStartServerTime", day * seconds - shift)
	if day ~= today then
		local first = today == nil
		today = day
		WorldClockService.setSky(DayCycle.skyOf(day), first)
	end
end

local function writeFallback()
	if Areas.LIST[Areas.current()].rect == nil then
		return
	end
	local minutes = math.floor(DayCycle.now() * 60)
	Lighting.TimeOfDay = string.format("%02d:%02d:00", minutes // 60, minutes % 60)
end

-- Jumps the clock to `hour` (QA, events), keeping today's sky.
function WorldClockService.setHour(hour: number)
	local seconds = DayCycle.SECONDS
	shift = DayCycle.elapsedAt(hour, seconds) - Workspace:GetServerTimeNow() % seconds
	today = math.floor((Workspace:GetServerTimeNow() + shift) / seconds)
	publish()
	writeFallback()
end

function WorldClockService.init()
	if Areas.LIST[Areas.current()].rect ~= nil then
		Lighting.GeographicLatitude = GameConfig.DAY_CYCLE.latitude
	end
	publish()
	writeFallback()
end

function WorldClockService.start()
	local nextFallback = 0
	while true do
		publish()
		if os.clock() >= nextFallback then
			nextFallback = os.clock() + FALLBACK
			writeFallback()
		end
		task.wait(TICK)
	end
end

return WorldClockService
