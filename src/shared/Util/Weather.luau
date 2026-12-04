--!strict
-- The weather (Config/Sky.SCHEDULE), worked out from server time alone like the clock, so every
-- place in the game, server and client, shows the same weather at the same moment and nothing is
-- stored. Time is cut into frames with one change in each; the period starting at frame n's change
-- has a state picked from the weights by a seeded roll of n. QA can force a state with the
-- Workspace attribute WeatherForce.

local Workspace = game:GetService("Workspace")

local SkyConfig = require(script.Parent.Parent.Config.Sky)

export type Now = {
	state: string, -- the weather now
	nextState: string, -- the weather coming
	blend: number, -- how far into the change to it (0 until its last minute, then up to 1)
	untilChange: number, -- seconds until it takes over
}

local Weather = {}

local SCHEDULE = SkyConfig.SCHEDULE
local ORDER = SkyConfig.STATES

local function roll(index: number, salt: number): number
	return Random.new(SCHEDULE.seed + index * 7919 + salt * 104729):NextNumber()
end

local function pick(r: number, skipFallout: boolean): string
	local total = 0
	for _, state in ORDER do
		if not (skipFallout and state == "Fallout") then
			total += SCHEDULE.weights[state] or 0
		end
	end
	local left = r * total
	for _, state in ORDER do
		if not (skipFallout and state == "Fallout") then
			left -= SCHEDULE.weights[state] or 0
			if left < 0 then
				return state
			end
		end
	end
	return ORDER[1]
end

local function raw(index: number): string
	return pick(roll(index, 1), false)
end

-- A period's weather: fallout is picked again if the one before rolled it too.
local function stateOf(index: number): string
	local state = raw(index)
	if state == "Fallout" and raw(index - 1) == "Fallout" then
		return pick(roll(index, 2), true)
	end
	return state
end

-- When period `index` begins.
local function changeAt(index: number): number
	return index * SCHEDULE.frame + SCHEDULE.firstChange + roll(index, 3) * SCHEDULE.spread
end

function Weather.at(serverTime: number, force: string?): Now
	if force and SkyConfig.WEATHER[force] then
		return { state = force, nextState = force, blend = 0, untilChange = math.huge }
	end
	local index = math.floor(serverTime / SCHEDULE.frame)
	if serverTime < changeAt(index) then
		index -= 1
	end
	local untilChange = changeAt(index + 1) - serverTime
	return {
		state = stateOf(index),
		nextState = stateOf(index + 1),
		blend = math.clamp((SCHEDULE.blend - untilChange) / SCHEDULE.blend, 0, 1),
		untilChange = untilChange,
	}
end

-- The weather here and now, the QA force included.
function Weather.current(): Now
	local force = Workspace:GetAttribute("WeatherForce")
	return Weather.at(Workspace:GetServerTimeNow(), if type(force) == "string" then force else nil)
end

-- The state that counts for rules (radiation, lightning): the one more than half blended in.
function Weather.effective(now: Now): string
	return if now.blend >= 0.5 then now.nextState else now.state
end

-- What falls and blows now (Config/Sky.EFFECTS), the state coming blended in over the last minute.
function Weather.amounts(now: Now): SkyConfig.Effects
	local none = SkyConfig.EFFECTS.Clear
	local a = SkyConfig.EFFECTS[now.state] or none
	local b = SkyConfig.EFFECTS[now.nextState] or none
	local t = now.blend
	return {
		rain = a.rain + (b.rain - a.rain) * t,
		ash = a.ash + (b.ash - a.ash) * t,
		dust = a.dust + (b.dust - a.dust) * t,
		motes = a.motes + (b.motes - a.motes) * t,
		wind = a.wind + (b.wind - a.wind) * t,
	}
end

-- A fallout is coming within the warning (Config/Sky.FALLOUT_WARNING): time for the siren.
function Weather.warnsOfFallout(now: Now): boolean
	return now.nextState == "Fallout"
		and now.state ~= "Fallout"
		-- the radiation starts half way through the blend (Weather.effective), so the warning runs
		-- from a full FALLOUT_WARNING before that
		and now.untilChange <= SkyConfig.FALLOUT_WARNING + SCHEDULE.blend / 2
end

-- How near a strike was (0.5 far to 1 overhead) and how many seconds its thunder takes to arrive:
-- 1 s overhead, 4 s far off. The same for everyone.
function Weather.thunder(strikeTime: number): (number, number)
	local random = Random.new(SCHEDULE.seed + math.floor(strikeTime * 1000))
	local strength = 0.5 + 0.5 * random:NextNumber()
	return strength, 1 + 3 * (1 - strength) / 0.5
end

-- Lightning in a storm: the strike times in the 10 s slot holding `serverTime`, the same for
-- everyone.
function Weather.strikes(serverTime: number, state: string): { number }
	if state ~= "Storm" then
		return {}
	end
	local slot = math.floor(serverTime / 10)
	local random = Random.new(SCHEDULE.seed + slot * 131 + 17)
	if random:NextNumber() > SCHEDULE.strikeChance then
		return {}
	end
	local times = {}
	for _ = 1, random:NextInteger(1, SCHEDULE.strikesPerSlot) do
		table.insert(times, slot * 10 + random:NextNumber() * 10)
	end
	table.sort(times)
	return times
end

return table.freeze(Weather)
