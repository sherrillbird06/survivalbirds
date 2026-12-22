--!strict
-- An M1's timing. The swing clips are authored at 60 / rpm seconds with the hit at
-- Config/Melee.STRIKE_AT, which for the knife left 0.18 s to see it coming: nobody could react to
-- it. So the swing is played over a longer wind-up (WINDUP, start to hit) as four segments of
-- the clip: the draw back to the chamber (CHAMBER, where the clip's wind-up peaks; at most half
-- speed), a hold there (the tell), the cut through to the strike at the clip's own speed, and
-- the follow-through as authored. Times are seconds from the swing's start; phases are the
-- clip's (0..1), which is what the clips, the pose layer's keys and the markers are in.

local MeleeConfig = require(script.Parent.Parent.Config.Melee)

local SwingTiming = {}

-- seconds from the swing starting to the blade landing, heavier blades later
SwingTiming.WINDUP =
	table.freeze({ Knife = 0.38, ScrapMachete = 0.44, PipeClub = 0.52 }) :: { [string]: number }
-- the clip phase where the wind-up peaks (assets/blender/scripts/combat_clips.py STYLE wind)
SwingTiming.CHAMBER =
	table.freeze({ Knife = 0.22, ScrapMachete = 0.24, PipeClub = 0.32 }) :: { [string]: number }
SwingTiming.DEFAULT_WINDUP = 0.4
SwingTiming.DEFAULT_CHAMBER = 0.22
SwingTiming.MIN_HOLD = 0.06 -- the chamber held at least this long
SwingTiming.SLACK = 0.1 -- a hit may reach the server this early (the network)
SwingTiming.LATE = 0.5 -- or this long after the swing should have ended

export type Segment = { from: number, to: number, seconds: number }
-- a swing the server saw announced: when (os.clock) and whether its blow has landed
export type Swing = { at: number, hit: boolean }

local function chamberOf(weaponId: string): number
	return SwingTiming.CHAMBER[weaponId] or SwingTiming.DEFAULT_CHAMBER
end

-- Seconds from the swing starting to the hit; never sooner than the clip's own strike.
function SwingTiming.windup(weaponId: string, clipSeconds: number): number
	local wanted = SwingTiming.WINDUP[weaponId] or SwingTiming.DEFAULT_WINDUP
	return math.max(wanted, clipSeconds * MeleeConfig.STRIKE_AT)
end

-- The whole swing: the wind-up, then the follow-through as authored.
function SwingTiming.duration(weaponId: string, clipSeconds: number): number
	return SwingTiming.windup(weaponId, clipSeconds) + (1 - MeleeConfig.STRIKE_AT) * clipSeconds
end

-- Draw, hold, cut and follow-through, each a stretch of the clip played over `seconds`.
function SwingTiming.segments(weaponId: string, clipSeconds: number): { Segment }
	local strike = MeleeConfig.STRIKE_AT
	local chamber = chamberOf(weaponId)
	local cut = (strike - chamber) * clipSeconds
	local spare = SwingTiming.windup(weaponId, clipSeconds) - cut -- for the draw and the hold
	local natural = chamber * clipSeconds
	local draw = math.clamp(spare - SwingTiming.MIN_HOLD, natural, 2 * natural)
	draw = math.min(draw, spare)
	return {
		{ from = 0, to = chamber, seconds = draw },
		{ from = chamber, to = chamber, seconds = spare - draw },
		{ from = chamber, to = strike, seconds = cut },
		{ from = strike, to = 1, seconds = (1 - strike) * clipSeconds },
	}
end

-- The clip phase `elapsed` seconds into the swing, or nil once it's over.
function SwingTiming.phase(weaponId: string, clipSeconds: number, elapsed: number): number?
	if elapsed < 0 then
		return 0
	end
	local t = elapsed
	for _, segment in SwingTiming.segments(weaponId, clipSeconds) do
		if t <= segment.seconds then
			local u = if segment.seconds > 0 then t / segment.seconds else 1
			return segment.from + (segment.to - segment.from) * u
		end
		t -= segment.seconds
	end
	return nil
end

-- Whether a hit `elapsed` seconds after the server saw the swing start can be its blow: not
-- before the wind-up is through (less the network's slack), not long after the swing is over.
function SwingTiming.hitInTime(weaponId: string, clipSeconds: number, elapsed: number): boolean
	return elapsed >= SwingTiming.windup(weaponId, clipSeconds) - SwingTiming.SLACK
		and elapsed <= SwingTiming.duration(weaponId, clipSeconds) + SwingTiming.LATE
end

-- How long after a swing starts the next one still carries the combo on: Config/Melee's
-- COMBO_WINDOW, stretched by what the wind-up added, so the grace after the swing is unchanged.
function SwingTiming.comboWindow(weaponId: string, clipSeconds: number): number
	return MeleeConfig.COMBO_WINDOW + SwingTiming.duration(weaponId, clipSeconds) - clipSeconds
end

-- The server's gate on a melee hit arriving at `now`: it needs an announced swing whose blow
-- hasn't landed yet, in time (hitInTime). A hit that passes uses the swing up.
function SwingTiming.claim(
	swing: Swing?,
	weaponId: string,
	clipSeconds: number,
	now: number
): (boolean, string?)
	if swing == nil then
		return false, "no swing announced"
	end
	if swing.hit then
		return false, "swing already landed"
	end
	if not SwingTiming.hitInTime(weaponId, clipSeconds, now - swing.at) then
		return false, "hit out of time with its swing"
	end
	swing.hit = true
	return true, nil
end

return table.freeze(SwingTiming)
