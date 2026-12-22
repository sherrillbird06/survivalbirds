--!strict
-- The day/night clock (Config/Game.DAY_CYCLE). The server publishes when the current day began
-- (dawn), how long a day lasts and what the sky is doing as Workspace attributes; every client works
-- the hour out from server time, so two of them never disagree. A day's real seconds are shared out
-- between the phases, so the clock runs faster by night than by day.

local Workspace = game:GetService("Workspace")

local CYCLE = require(script.Parent.Parent.Config.Game).DAY_CYCLE

export type SkyState = "Clear" | "Overcast"

local DayCycle = {}

DayCycle.SECONDS = CYCLE.minutes * 60

local PHASES = CYCLE.phases
local DAWN = PHASES[1].from
local TOTAL = 0
for _, phase in PHASES do
	TOTAL += phase.share
end
-- the sun stands this high at noon: at midsummer, 23.5 degrees over the equator
local NOON = math.sin(math.rad(90 - CYCLE.latitude + 23.5))

-- Clock hours phase `index` lasts.
local function span(index: number): number
	return (PHASES[index % #PHASES + 1].from - PHASES[index].from) % 24
end

-- The clock hour (0-24) `elapsed` seconds after dawn, in a day of `seconds`.
function DayCycle.hourAt(elapsed: number, seconds: number): number
	local left = elapsed % seconds
	for index, phase in PHASES do
		local length = seconds * phase.share / TOTAL
		if left < length then
			return (phase.from + span(index) * left / length) % 24
		end
		left -= length
	end
	return DAWN
end

-- Seconds after dawn that the clock reads `hour`: hourAt backwards.
function DayCycle.elapsedAt(hour: number, seconds: number): number
	local after = (hour - DAWN) % 24
	local elapsed = 0
	for index, phase in PHASES do
		local length = seconds * phase.share / TOTAL
		local hours = span(index)
		if after < hours then
			return elapsed + length * after / hours
		end
		after -= hours
		elapsed += length
	end
	return elapsed
end

-- How many degrees the sun is over the horizon at an hour (below zero after sunset).
function DayCycle.sunAltitude(hour: number): number
	return math.deg(math.asin(-NOON * math.cos(hour / 12 * math.pi)))
end

-- The sky day number `day` gets, the same in every place.
function DayCycle.skyOf(day: number): SkyState
	local roll = Random.new(CYCLE.seed + day * 7919):NextNumber()
	return if roll < CYCLE.overcastShare then "Overcast" else "Clear"
end

-- How overcast the sky is, 0 to 1, `since` seconds after it began to turn from `from` (0 to 1) to a state.
function DayCycle.overcast(from: number, to: string?, since: number): number
	local target = if to == "Clear" then 0 else 1
	return from + (target - from) * math.clamp(since / CYCLE.skyBlend, 0, 1)
end

local function number(name: string, default: number): number
	local value = Workspace:GetAttribute(name)
	return if type(value) == "number" then value else default
end

-- The hour now, from what the server published.
function DayCycle.now(): number
	local seconds = math.max(1, number("CycleSeconds", DayCycle.SECONDS))
	return DayCycle.hourAt(Workspace:GetServerTimeNow() - number("CycleStartServerTime", 0), seconds)
end

-- How overcast it is now.
function DayCycle.overcastNow(): number
	local to = Workspace:GetAttribute("SkyState")
	return DayCycle.overcast(
		number("SkyOvercastFrom", 1),
		if type(to) == "string" then to else nil,
		Workspace:GetServerTimeNow() - number("SkyStateAt", 0)
	)
end

return table.freeze(DayCycle)
