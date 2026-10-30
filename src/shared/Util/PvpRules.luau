--!strict
-- Pure player-vs-player rules (brief §6, Config/Pvp), kept free of services so
-- they can be checked in isolation:
--   anyone in a safe zone (attacker or victim): no damage
--   both inside the Contested Zone: allowed, nobody goes rogue
--   victim is rogue: allowed, hunting rogues is free
--   otherwise (open world, victim not rogue): allowed, the attacker goes rogue

export type Side = {
	safe: boolean, -- inside a safe zone
	contested: boolean, -- inside the Contested Zone
	rogue: boolean,
}

export type Verdict = { allowed: boolean, goesRogue: boolean }

local PvpRules = {}

function PvpRules.judge(attacker: Side, victim: Side): Verdict
	if attacker.safe or victim.safe then
		return { allowed = false, goesRogue = false }
	end
	if attacker.contested and victim.contested then
		return { allowed = true, goesRogue = false }
	end
	if victim.rogue then
		return { allowed = true, goesRogue = false }
	end
	return { allowed = true, goesRogue = true }
end

-- Bounty change when `killer` kills `victim`: a rogue killing a non-rogue
-- player outside the Contested Zone raises their own bounty.
function PvpRules.raisesBounty(killer: Side, victim: Side): boolean
	return killer.rogue and not victim.rogue and not (killer.contested and victim.contested)
end

return PvpRules
