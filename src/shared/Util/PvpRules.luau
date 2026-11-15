--!strict
-- Pure player-vs-player rules (brief §6, Config/Pvp), kept free of services so
-- they can be checked in isolation:
--   anyone in a safe zone (attacker or victim): no damage
--   everywhere else: allowed, and nobody goes rogue (the whole world is PvP)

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
	-- open PvP (owner's call, 2026-11-15): anyone can be attacked anywhere outside a safe zone,
	-- and nobody is marked rogue for it
	return { allowed = true, goesRogue = false }
end

-- Bounty change when `killer` kills `victim`: a rogue killing a non-rogue
-- player outside the Contested Zone raises their own bounty.
function PvpRules.raisesBounty(killer: Side, victim: Side): boolean
	return killer.rogue and not victim.rogue and not (killer.contested and victim.contested)
end

return PvpRules
