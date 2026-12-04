--!strict
-- The weather schedule (docs/superpowers/specs/2026-12-04-sky-weather-design.md): worked out from
-- server time alone, so every place shows the same weather at the same moment.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local SkyConfig = require(ReplicatedStorage.Shared.Config.Sky)
local Weather = require(ReplicatedStorage.Shared.Util.Weather)

local START = 1_795_000_000 -- a December 2026 server time
local WEEK = 7 * 24 * 3600

-- Each period's start and state over a week, found by stepping through it a second at a time
-- around each change.
local function periods(): { { start: number, state: string } }
	local list = {}
	local t = START
	local now = Weather.at(t)
	while t < START + WEEK do
		local change = t + now.untilChange
		local after = Weather.at(change + 0.001)
		table.insert(list, { start = change, state = after.state })
		t = change + 0.001
		now = after
	end
	return list
end

return function(t: Spec.T)
	t.test("the same time gives the same weather", function()
		for i = 0, 50 do
			local time = START + i * 997.3
			local a, b = Weather.at(time), Weather.at(time)
			t.equal(a.state, b.state, `state at {time}`)
			t.equal(a.nextState, b.nextState, `next at {time}`)
			t.equal(a.blend, b.blend, `blend at {time}`)
		end
	end)

	t.test("every state is one the sky knows", function()
		for _, period in periods() do
			t.truthy(SkyConfig.WEATHER[period.state] ~= nil, period.state)
		end
	end)

	t.test("holds last 6 to 14 minutes", function()
		local list = periods()
		t.truthy(#list > 500, `{#list} periods in a week`)
		for i = 2, #list do
			local length = list[i].start - list[i - 1].start
			t.truthy(length >= 360 - 1e-3 and length <= 840 + 1e-3, `period {i} lasted {length} s`)
		end
	end)

	t.test("the blend runs from 0 to 1 over the last minute, without jumps", function()
		local before = Weather.at(START)
		for s = 1, 3 * 3600 do
			local now = Weather.at(START + s)
			if now.untilChange > before.untilChange then -- a change: the state coming took over
				t.equal(now.state, before.nextState, `changed to the announced state at {s}`)
				t.truthy(before.blend > 0.95 and now.blend < 0.05, `handover at {s}`)
			else
				t.equal(now.state, before.state, `no change mid-period at {s}`)
				t.truthy(math.abs(now.blend - before.blend) <= 1 / 60 + 1e-6, `blend jumped at {s}`)
			end
			if now.untilChange > 60 then
				t.equal(now.blend, 0, `no blend before the last minute at {s}`)
			end
			before = now
		end
	end)

	t.test("fallout is rare and never twice in a row", function()
		local list = periods()
		local fallout = 0
		for i, period in list do
			if period.state == "Fallout" then
				fallout += 1
				if i > 1 then
					t.truthy(list[i - 1].state ~= "Fallout", `fallout twice at period {i}`)
				end
			end
		end
		t.truthy(fallout > 0, "fallout happens in a week")
		t.truthy(fallout / #list < 0.1, `fallout share {fallout / #list}`)
	end)

	t.test("a forced state holds, and clearing it goes back to the schedule", function()
		local forced = Weather.at(START, "Rain")
		t.equal(forced.state, "Rain")
		t.equal(forced.nextState, "Rain")
		t.equal(forced.blend, 0)
		t.equal(Weather.at(START, nil).state, Weather.at(START).state)
		t.equal(Weather.at(START, "NoSuchWeather").state, Weather.at(START).state, "unknown force ignored")
	end)

	t.test("the state that counts is the one more than half blended in", function()
		local w = { state = "Clear", nextState = "Fallout", blend = 0.4, untilChange = 24 }
		t.equal(Weather.effective(w), "Clear")
		w.blend = 0.6
		t.equal(Weather.effective(w), "Fallout")
	end)

	t.test("lightning only in a storm, the same for everyone", function()
		local time = START + 1234.5
		t.equal(#Weather.strikes(time, "Rain"), 0, "no lightning in rain")
		local a, b = Weather.strikes(time, "Storm"), Weather.strikes(time, "Storm")
		t.equal(#a, #b)
		local slot = math.floor(time / 10) * 10
		for i, at in a do
			t.equal(at, b[i])
			t.truthy(at >= slot and at < slot + 10, "inside its slot")
		end
		local total = 0
		for s = 0, 59 do
			total += #Weather.strikes(START + s * 10, "Storm")
		end
		t.truthy(total >= 10 and total <= 90, `{total} strikes in ten minutes of storm`)
	end)

	t.test("what falls and blows comes from the state, blended into the next", function()
		local storm = Weather.amounts(Weather.at(START, "Storm"))
		t.equal(storm.rain, SkyConfig.EFFECTS.Storm.rain)
		t.equal(storm.wind, SkyConfig.EFFECTS.Storm.wind)
		local clear = Weather.amounts(Weather.at(START, "Clear"))
		t.equal(clear.rain, 0)
		local half = Weather.amounts({ state = "Clear", nextState = "Rain", blend = 0.5, untilChange = 30 })
		t.near(half.rain, SkyConfig.EFFECTS.Rain.rain * 0.5, 1e-6)
		for _, state in SkyConfig.STATES do
			local amounts = Weather.amounts(Weather.at(START, state))
			for _, key in { "rain", "ash", "dust", "motes", "wind" } do
				local value = (amounts :: any)[key]
				t.truthy(type(value) == "number" and value >= 0 and value <= 1, `{state} {key} = {value}`)
			end
		end
		t.truthy(Weather.amounts(Weather.at(START, "Dust")).dust > 0.5, "dust in a dust storm")
		t.truthy(Weather.amounts(Weather.at(START, "Ash")).ash > 0.5, "ash in an ash fall")
		t.truthy(Weather.amounts(Weather.at(START, "Fallout")).motes > 0.5, "motes in fallout")
	end)

	t.test("the siren warns of fallout once it is coming, and not before", function()
		-- the radiation starts half way through the blend (Weather.effective)
		local lead = SkyConfig.FALLOUT_WARNING + SkyConfig.SCHEDULE.blend / 2
		local coming = { state = "Clear", nextState = "Fallout", blend = 0, untilChange = lead - 1 }
		t.truthy(Weather.warnsOfFallout(coming), "inside the warning")
		coming.untilChange = lead + 1
		t.truthy(not Weather.warnsOfFallout(coming), "too early")
		local other = { state = "Clear", nextState = "Rain", blend = 0, untilChange = 10 }
		t.truthy(not Weather.warnsOfFallout(other), "not for rain")
		t.truthy(not Weather.warnsOfFallout(Weather.at(START, "Fallout")), "not once it is here")
	end)

	t.test("the siren sounds a full warning before the fallout's radiation starts", function()
		local blend = SkyConfig.SCHEDULE.blend
		local sirenAt, radiationAt = nil :: number?, nil :: number?
		for tenths = 3000, 0, -1 do
			local u = tenths / 10
			local now = {
				state = "Clear",
				nextState = "Fallout",
				blend = math.clamp((blend - u) / blend, 0, 1),
				untilChange = u,
			}
			if sirenAt == nil and Weather.warnsOfFallout(now) then
				sirenAt = u
			end
			if radiationAt == nil and Weather.effective(now) == "Fallout" then
				radiationAt = u
			end
		end
		t.truthy(sirenAt ~= nil and radiationAt ~= nil, "both happen")
		local lead = (sirenAt :: number) - (radiationAt :: number)
		t.truthy(lead >= SkyConfig.FALLOUT_WARNING, `the siren comes {lead} s before the radiation`)
	end)

	t.test("thunder follows a strike, sooner and louder the nearer it is", function()
		local lastDelay, lastStrength = math.huge, -1
		local samples = {}
		for i = 0, 199 do
			local strength, delay = Weather.thunder(START + i * 3.7)
			local again, againDelay = Weather.thunder(START + i * 3.7)
			t.equal(strength, again, "the same for everyone")
			t.equal(delay, againDelay, "the same for everyone")
			t.truthy(strength >= 0.5 and strength <= 1, `strength {strength}`)
			t.truthy(delay >= 1 and delay <= 4, `delay {delay}`)
			table.insert(samples, { strength = strength, delay = delay })
		end
		table.sort(samples, function(a, b)
			return a.strength < b.strength
		end)
		for _, sample in samples do
			t.truthy(sample.delay <= lastDelay + 1e-9, "a nearer strike is never heard later")
			t.truthy(sample.strength >= lastStrength, "sorted")
			lastDelay, lastStrength = sample.delay, sample.strength
		end
	end)
end
