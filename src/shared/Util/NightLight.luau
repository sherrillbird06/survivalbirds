--!strict
-- Which lamps burn, and when (Config/NightLights). Pure.

local NightLights = require(script.Parent.Parent.Config.NightLights)
local Map = require(script.Parent.Parent.Config.Map)
local DayCycle = require(script.Parent.DayCycle)

local NightLight = {}

-- The clock hours the sun passes `degrees`, down in the evening and up in the morning.
local function crossings(degrees: number): (number, number)
	local low, high = 12, 24
	for _ = 1, 40 do
		local mid = (low + high) / 2
		if DayCycle.sunAltitude(mid) > degrees then
			low = mid
		else
			high = mid
		end
	end
	return low, 24 - low
end
local DUSK, DAWN = crossings(NightLights.SWITCH.from)

-- A lamp's turn, 0 to 1, always the same for one standing at (x, z).
function NightLight.turn(x: number, z: number): number
	return Random.new(math.floor(x * 13 + z * 31 + 0.5)):NextNumber()
end

-- Whether a lamp with this turn burns at an hour of a day `seconds` long.
function NightLight.isOn(hour: number, turn: number, seconds: number): boolean
	local stagger = NightLights.SWITCH.stagger
	local now = DayCycle.elapsedAt(hour, seconds)
	-- the day is counted from dawn, so a morning switch-off is at its start and dusk near its end
	local off = DayCycle.elapsedAt(DAWN, seconds) - stagger * (1 - turn)
	local on = DayCycle.elapsedAt(DUSK, seconds) + stagger * turn
	return now >= on or now < off
end

-- Whether people live at (x, z), or near enough to keep the street lit.
function NightLight.inSettlement(x: number, z: number): boolean
	for _, name in NightLights.SETTLEMENTS do
		local site = Map.SITES[name]
		local dx, dz = x - site.position.X, z - site.position.Z
		if dx * dx + dz * dz <= (site.radius + NightLights.MARGIN) ^ 2 then
			return true
		end
	end
	return false
end

return table.freeze(NightLight)
