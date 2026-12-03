--!strict
-- Weapon upkeep, in the Metro manner: gear wears with use and abuse and has to be looked
-- after, but it never fails without warning and a little care keeps it going.
--
-- Weapons: every round fired wears the gun a little (WEAR). Past JAM_FROM condition it can jam:
-- the trigger goes dead and R clears it (CLEAR_TIME) instead of reloading. The worse it is, the
-- likelier (up to about one pull in twenty on a ruined gun). Gun oil (in the field) or the
-- workbench brings it back. Holding R to check the magazine also tells you how the gun feels.
-- Condition lives on the item (0..1, nil = new).

local Upkeep = {}

Upkeep.WEAR =
	table.freeze({ R4Carbine = 0.0011, P9Sidearm = 0.0008, K91Rifle = 0.002 }) :: { [string]: number }
Upkeep.JAM_FROM = 0.55
Upkeep.JAM_MAX = 0.05 -- chance a pull jams at condition 0
Upkeep.CLEAR_TIME = 1.1

-- How a gun feels at a condition, for the magazine check.
function Upkeep.describeGun(condition: number): string
	if condition >= 0.85 then
		return "RUNS CLEAN"
	elseif condition >= Upkeep.JAM_FROM then
		return "GETTING GRITTY"
	elseif condition >= 0.25 then
		return "FILTHY, MAY JAM"
	end
	return "BARELY WORKS"
end

-- The best a gun can be made to run (a makeshift gun's `maxCondition`; else new). Cleaning and
-- the workbench stop there.
function Upkeep.ceiling(template: { maxCondition: number? }): number
	return template.maxCondition or 1
end

-- A gun's condition after cleaning it by `amount` (gun oil): up to its ceiling, and never lower
-- than it was (a gun above its ceiling, made before there was one, keeps what it has).
function Upkeep.cleaned(condition: number, amount: number, ceiling: number): number
	return math.max(condition, math.min(ceiling, condition + amount))
end

-- A gun's condition after the workbench service: its ceiling (new for a found gun), never lower.
function Upkeep.serviced(condition: number, ceiling: number): number
	return math.max(condition, ceiling)
end

-- Chance this pull jams at `condition`.
function Upkeep.jamChance(condition: number): number
	if condition >= Upkeep.JAM_FROM then
		return 0
	end
	return (Upkeep.JAM_FROM - condition) / Upkeep.JAM_FROM * Upkeep.JAM_MAX
end

return table.freeze(Upkeep)
