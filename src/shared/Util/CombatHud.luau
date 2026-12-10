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

-- 0..1: `armed` with a weapon out, `sinceChange` seconds since the last draw, holster or death,
-- `sinceActivity` seconds since the last shot, reload, swing or hit taken, and `from` the alpha
-- shown at that change, so a fade carries on from where the layer was (default: a draw fades in
-- from nothing, a holster out from full).
function CombatHud.alpha(armed: boolean, sinceChange: number, sinceActivity: number, from: number?): number
	if not armed then
		return (from or 1) * (1 - math.clamp(sinceChange / CombatHud.FADE_OUT, 0, 1))
	end
	local start = from or 0
	local fade = start + (1 - start) * math.clamp(sinceChange / CombatHud.FADE_IN, 0, 1)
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

-- How far a held prompt has filled, 0..1, from how long it has been held (nil: not held) and its
-- HoldDuration. A tap prompt (duration 0) never fills.
function CombatHud.holdFill(heldFor: number?, duration: number): number
	if heldFor == nil or duration <= 0 then
		return 0
	end
	return math.clamp(heldFor / duration, 0, 1)
end

-- A dark backing's transparency as its widget fades: its own see-through strength (`base`) at
-- full alpha, gone at none. Backings fade here rather than in a CanvasGroup, which clips them to
-- the widget and washes their black out to grey.
function CombatHud.backingTransparency(base: number, alpha: number): number
	return 1 - (1 - base) * math.clamp(alpha, 0, 1)
end

-- The strengths (0..1) of `count` strips that make a backing's soft edge, outermost first: a
-- smoothstep sampled at each strip's middle, so the edge has no hard line.
function CombatHud.featherStrengths(count: number): { number }
	local strengths = {}
	for index = 1, count do
		local t = (index - 0.5) / count
		strengths[index] = t * t * (3 - 2 * t)
	end
	return strengths
end

local KEY_NAMES: { [string]: string } = {
	LeftShift = "SHIFT",
	RightShift = "SHIFT",
	LeftControl = "CTRL",
	RightControl = "CTRL",
	LeftAlt = "ALT",
	RightAlt = "ALT",
	Return = "ENTER",
	Space = "SPACE",
	Tab = "TAB",
	Backspace = "BKSP",
}

-- The text on a prompt's key box: the letter the keyboard layout gives (UserInputService:
-- GetStringForKeyCode), upper-cased, or a short name when the layout gives nothing printable.
function CombatHud.keyLabel(keyName: string, fromLayout: string): string
	local named = KEY_NAMES[keyName]
	if named then
		return named
	end
	local printed = string.gsub(fromLayout, "%s", "")
	if printed ~= "" then
		return string.upper(printed)
	end
	return string.upper(keyName)
end

return CombatHud
