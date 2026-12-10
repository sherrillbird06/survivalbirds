--!strict
-- The combat HUD's maths (docs/superpowers/specs/2026-12-10-combat-ui-design.md, Part 1): how
-- visible the armed layer is, how many of an arc's ticks are lit, and how ammo reads. The HUD
-- shows only with a weapon out: it fades in on a draw, out on a holster, and dims when you've
-- been armed and idle a while.

local CombatHud = {}

CombatHud.FADE_IN = 0.2 -- seconds, on a draw
CombatHud.FADE_OUT = 0.6 -- seconds, on a holster
CombatHud.IDLE_AFTER = 6 -- seconds armed with no shot, reload, swing or damage
CombatHud.IDLE_EASE = 0.5 -- seconds the dim takes
CombatHud.IDLE_ALPHA = 0.4

-- 0..1: `armed` with a weapon out, `sinceChange` seconds since the last draw or holster,
-- `sinceActivity` seconds since the last shot, reload, swing or hit taken.
function CombatHud.alpha(armed: boolean, sinceChange: number, sinceActivity: number): number
	if not armed then
		return 1 - math.clamp(sinceChange / CombatHud.FADE_OUT, 0, 1)
	end
	local fade = math.clamp(sinceChange / CombatHud.FADE_IN, 0, 1)
	local idle = math.clamp((sinceActivity - CombatHud.IDLE_AFTER) / CombatHud.IDLE_EASE, 0, 1)
	return fade * (1 - idle * (1 - CombatHud.IDLE_ALPHA))
end

-- Of `count` ticks showing `value` (0..1): how many are whole, and how full the next one is.
function CombatHud.ticks(value: number, count: number): (number, number)
	local lit = math.clamp(value, 0, 1) * count
	local whole = math.floor(lit + 1e-9)
	if whole >= count then
		return count, 0
	end
	return whole, lit - whole
end

-- The magazine count and the reserve, as the cluster shows them.
function CombatHud.ammoText(mag: number, reserve: number): (string, string)
	return tostring(mag), "/ " .. tostring(reserve)
end

return CombatHud
