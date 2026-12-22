--!strict
-- The math behind a gun's weight (SHEET: GUNPLAY (TARKOV WEIGHT)): how hard to strike a spring so
-- the view punch or the kick in the hands peaks at the angle the config gives, how much of a kick
-- has died away by the next round, how fast to aim for a gun's ADS time, how the aimed view trails
-- the mouse with its turn capped by the gun's weight, and the breath sway that grows as stamina runs
-- out. All of it is time-based, so it reads the same at 60 and 240 fps. CameraController,
-- ViewmodelController and Util/Pose apply it.

local GunFeel = {}

-- A critically damped spring is 95% of the way there after 4.74 / frequency seconds.
local ADS_SETTLED = 4.74
local BREATH_PERIOD = 4 -- seconds for one breath, in and out
local SPENT_WIDTH = 4 -- the sway this many times wider with no stamina left

-- The velocity to give a spring at rest so it peaks at `peak` (Util/Spring: `frequency` is angular
-- speed, `damping` the ratio).
-- Kicks are tuned underdamped (damping under 1); a still spring (frequency 0) gets no impulse.
function GunFeel.impulseForPeak(peak: number, frequency: number, damping: number): number
	if frequency <= 0 then
		return 0
	end
	if damping >= 1 then
		-- critically damped (and, near enough, anything slower): x = v t e^(-w t), highest at t = 1 / w
		return peak * frequency * math.exp(1)
	end
	local decay = frequency * damping
	local ringing = frequency * math.sqrt(1 - damping * damping)
	local at = math.atan2(ringing, decay) / ringing
	local perUnit = math.exp(-decay * at) * math.sin(ringing * at) / ringing
	return peak / perUnit
end

-- How much of a kick has died away `seconds` after it (0..1), from the spring's envelope.
function GunFeel.settledShare(frequency: number, damping: number, seconds: number): number
	return 1 - math.exp(-frequency * math.min(damping, 1) * seconds)
end

-- The aim spring's frequency for a gun that comes up to the eye in `seconds`.
function GunFeel.adsFrequency(seconds: number): number
	return ADS_SETTLED / math.max(seconds, 1e-3)
end

-- One frame of the aimed view following where the player wants it: it trails by `lag` seconds
-- and turns no faster than `cap` radians a second.
function GunFeel.follow(current: number, wanted: number, dt: number, lag: number, cap: number): number
	local gap = wanted - current
	local step = if lag > 0 then gap * (1 - math.exp(-dt / lag)) else gap
	local most = cap * dt
	return current + math.clamp(step, -most, most)
end

-- The same for both look angles at once (x yaw, y pitch), with the cap on the turn's whole
-- length so a diagonal turn is no faster than a straight one.
function GunFeel.followAim(current: Vector2, wanted: Vector2, dt: number, lag: number, cap: number): Vector2
	local gap = wanted - current
	local step = if lag > 0 then gap * (1 - math.exp(-dt / lag)) else gap
	local most = cap * dt
	if step.Magnitude > most then
		step = step.Unit * most
	end
	return current + step
end

-- The aim's drift from breathing at `seconds` (x right, y up, degrees): a slow figure eight,
-- `amplitude` wide when rested and SPENT_WIDTH times that with no stamina (`staminaShare` 0..1).
function GunFeel.breath(seconds: number, staminaShare: number, amplitude: number): Vector2
	local width = amplitude * (1 + (SPENT_WIDTH - 1) * (1 - math.clamp(staminaShare, 0, 1)))
	local a = seconds * 2 * math.pi / BREATH_PERIOD
	return Vector2.new(math.sin(a), 0.5 * math.sin(2 * a)) * width
end

-- When the next round may fire after one fired at `now`, for a gun firing every `interval`
-- seconds. Shots run on a clock, so a long frame doesn't slow the fire rate; after an idle gap
-- the clock restarts from now instead of banking shots.
function GunFeel.nextShot(scheduled: number, now: number, interval: number): number
	local from = if scheduled < now - interval then now else scheduled
	return from + interval
end

return table.freeze(GunFeel)
