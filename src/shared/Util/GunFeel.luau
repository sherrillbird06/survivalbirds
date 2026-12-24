--!strict
-- The math behind a gun's weight (SHEET: GUNPLAY (TARKOV WEIGHT)): how hard to strike a spring so
-- the view punch or the kick in the hands peaks at the angle the config gives, how much of a kick
-- has died away by the next round, how fast to aim for a gun's ADS time, how the aimed view trails
-- the mouse with its turn capped by the gun's weight, how the sights drift the way a gun is swung and
-- come back to centre, and the breath sway that grows as stamina runs out. All of it is time-based, so it reads the same at 60 and 240 fps. CameraController,
-- ViewmodelController and Util/Pose apply it.

local GunFeel = {}

-- A critically damped spring is 95% of the way there after 4.74 / frequency seconds.
local ADS_SETTLED = 4.74
local BREATH_PERIOD = 4 -- seconds for one breath, in and out
local SPENT_WIDTH = 4 -- the sway this many times wider with no stamina left
local HEAD_CLOSE = 2 -- studs
local HEAD_CLEAR = 2.25 -- once hidden, how far off the camera must get: no blinking at the edge
local HEAD_WIDE = 0.95 -- half a helmeted head, with a little to spare
local FADED = 0.75
local SLICE = 1 / 240 -- the longest step the aim recoil is worked out in

local Spring = require(script.Parent.Spring)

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

-- Where the player is steering, held within `seconds` of turning at `cap` from where the view is: a
-- flick faster than the gun's weight allows is cut short, so the view stops when the hand does
-- instead of catching up afterwards.
function GunFeel.holdBack(current: Vector2, wanted: Vector2, cap: number, seconds: number): Vector2
	local gap = wanted - current
	local most = cap * seconds
	return if gap.Magnitude > most then current + gap.Unit * most else wanted
end

-- One frame of the sights drifting off centre (Arma 3's weapon inertia): `turned` is how far the view
-- turned this frame, and the sights lead that way by `gain` seconds of it, then come back by the
-- spring. The spring stays linear and only what's shown is limited (`shown`), so the drift is the
-- same at any frame rate.
function GunFeel.stepDrift(drift: Spring.Spring3, turned: Vector2, gain: number, dt: number)
	if dt <= 0 then
		return
	end
	local rate = turned / dt
	drift.target = Vector3.new(rate.X, rate.Y, 0) * gain
	drift:step(dt)
end

-- The drift to show and shoot by: as it is when small, easing up to `most` and never past it.
function GunFeel.shown(drift: Vector3, most: number): Vector2
	local flat = Vector2.new(drift.X, drift.Y)
	local size = flat.Magnitude
	if size < 1e-9 or most <= 0 then
		return Vector2.zero
	end
	return flat / size * most * math.tanh(size / most)
end

-- The aim recoil's spring chasing a kick that dies away at `recovery` a second, in short slices so a
-- 60 fps frame peaks where a 240 fps one does. Returns what's left of the kick.
function GunFeel.stepRecoil(recoil: Spring.Spring3, kick: Vector3, recovery: number, dt: number): Vector3
	local slices = math.max(1, math.ceil(dt / SLICE - 1e-6))
	local slice = dt / slices
	local fade = math.exp(-recovery * slice)
	for _ = 1, slices do
		kick *= fade
		recoil.target = kick
		recoil:step(slice)
	end
	return kick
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

-- How far back a gun's slide or bolt is, 0 shut to 1 fully open, `seconds` after a round.
function GunFeel.cycled(seconds: number, open: number, shut: number): number
	if seconds < 0 or seconds >= shut then
		return 0
	elseif seconds < open then
		return seconds / open
	end
	local closing = (seconds - open) / (shut - open)
	return 1 - closing * closing
end

-- How faded your own body is so it never covers the aim: `toHead` from the camera, `look` where it
-- faces. 1 with the camera up against the head (going into a scope, or a wall behind), FADED with
-- the head in front of the crosshair (a wall beside the shoulder), else 0.
function GunFeel.bodyFade(toHead: Vector3, look: Vector3, hidden: boolean?): number
	if toHead.Magnitude < (if hidden then HEAD_CLEAR else HEAD_CLOSE) then
		return 1
	end
	local ahead = toHead:Dot(look)
	return if ahead > 0 and (toHead - look * ahead).Magnitude < HEAD_WIDE then FADED else 0
end

return table.freeze(GunFeel)
