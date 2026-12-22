--!strict
-- How a melee hit feels, worked out from the move that landed it (Config/Melee): the hit-stop's
-- clock, which way the blow travels, the camera's nudge along it, how much it throws off, which
-- sound it makes and when a swing's whoosh starts. HitStopController, MeleeController,
-- VfxController and SoundController apply it.

local MeleeConfig = require(script.Parent.Parent.Config.Melee)
local SwingTiming = require(script.Parent.SwingTiming)

local MeleeFeel = {}

MeleeFeel.CRITICAL = 5 -- the critical's kind; 1.. are the combo's swings
MeleeFeel.NUDGE_TIME = 0.12 -- seconds for the camera to come back
local NUDGE_MIN, NUDGE_MAX = 0.5, 1 -- degrees
local LIGHT, HEAVY = 0.033, 0.1 -- the hit-stops those go with

export type Clock = { from: number, till: number, total: number }
export type Blow = { hitStop: number, trauma: number, trail: boolean, sweep: Vector3 }

function MeleeFeel.newClock(): Clock
	return { from = 0, till = 0, total = 0 }
end

-- Holds from `now`. Overlapping holds run to the later end; they never add up.
function MeleeFeel.hold(clock: Clock, now: number, seconds: number)
	if now < clock.till then
		clock.till = math.max(clock.till, now + seconds)
		return
	end
	clock.total += clock.till - clock.from
	clock.from = now
	clock.till = now + seconds
end

-- How long to set the clock for so a hold shows for the whole number of frames nearest `seconds`,
-- one at least: it's let go on the first frame past its end, so ends half a frame early.
function MeleeFeel.framed(seconds: number, frame: number): number
	return math.max(seconds - frame / 2, frame / 2)
end

function MeleeFeel.frozen(clock: Clock, now: number): boolean
	return now < clock.till
end

-- Seconds held so far, the hold under way included.
function MeleeFeel.lost(clock: Clock, now: number): number
	return clock.total + math.clamp(now, clock.from, clock.till) - clock.from
end

-- What a move does when it lands. `sweep` is the way the blow travels, in the body's space
-- (x right, y up, -z forward): from the wind-up's key to the strike's.
function MeleeFeel.blow(weaponId: string?, kind: number): Blow
	local set = MeleeConfig.setFor(weaponId)
	local move: MeleeConfig.Landing & { keys: { MeleeConfig.Key } } = if kind == MeleeFeel.CRITICAL
		then set.crit
		else set.combo[kind] or set.combo[1]
	local keys = move.keys
	local travel = keys[#keys - 1].at - keys[#keys - 2].at
	return {
		hitStop = move.hitStop,
		trauma = move.trauma,
		trail = move.trail == true,
		sweep = if travel.Magnitude > 1e-3 then travel.Unit else -Vector3.zAxis,
	}
end

-- 0 for the lightest hit .. 1 for the heaviest.
local function weight(hitStop: number): number
	return math.clamp((hitStop - LIGHT) / (HEAVY - LIGHT), 0, 1)
end

-- The camera's nudge at the moment of the hit, in degrees: x to the right, y up.
function MeleeFeel.nudge(blow: Blow): Vector2
	local across = Vector2.new(blow.sweep.X, blow.sweep.Y)
	local way = if across.Magnitude > 1e-3 then across.Unit else Vector2.yAxis
	return way * (NUDGE_MIN + (NUDGE_MAX - NUDGE_MIN) * weight(blow.hitStop))
end

-- How much of the nudge is left `age` seconds after it: 1 .. 0.
function MeleeFeel.nudgeLeft(age: number): number
	local left = 1 - math.clamp(age / MeleeFeel.NUDGE_TIME, 0, 1)
	return left * left
end

-- Sparks off metal, and drops off a body.
function MeleeFeel.sparks(hitStop: number): number
	return math.round(4 + 6 * weight(hitStop))
end
function MeleeFeel.drops(hitStop: number): number
	return math.round(4 + 4 * weight(hitStop))
end

-- Which of a weapon's sounds (Audio.MELEE) a hit makes; nil for what it has none of its own for.
function MeleeFeel.soundFor(surface: string?, hitBody: boolean, head: boolean): string?
	if hitBody then
		return if head then "Head" else "Flesh"
	elseif surface == "Concrete" then
		return "Hard"
	elseif surface == "Metal" or surface == "Wood" then
		return surface
	end
	return nil
end

-- Seconds from a move starting to its blade moving off the chamber, where the whoosh starts, so it
-- runs into the hit rather than starting on it.
function MeleeFeel.whooshAt(weaponId: string, clipSeconds: number, kind: number): number
	if kind == MeleeFeel.CRITICAL then
		return MeleeConfig.setFor(weaponId).crit.windup
	end
	local segments = SwingTiming.segments(weaponId, clipSeconds)
	return segments[1].seconds + segments[2].seconds
end

-- One of `count` variants for a roll in 0..1, never the `last` one again while there's another.
function MeleeFeel.variant(count: number, last: number?, roll: number): number
	if count <= 1 or last == nil or last > count then
		return math.clamp(math.floor(roll * count) + 1, 1, math.max(1, count))
	end
	local pick = math.clamp(math.floor(roll * (count - 1)) + 1, 1, count - 1)
	return if pick >= last then pick + 1 else pick
end

return table.freeze(MeleeFeel)
