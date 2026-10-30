--!strict
-- Combat rules and the tolerances the server uses to validate client shots.
-- Tolerances trade cheat resistance against false rejections on laggy clients;
-- tune them from the "[Combat] rejected" warnings in live servers.

return table.freeze({
	PVP_ENABLED = true, -- player damage under the rogue / Contested Zone rules (Config/Pvp, PvpService)
	COMBATANT_TAG = "Combatant", -- CollectionService tag on every damageable character model
	CREATURE_RIG_TAG = "CreatureRig", -- every creature model clients animate, combatant or not

	-- Shot origin must be within this distance of the shooter's server-side root,
	-- plus their speed times ORIGIN_LAG seconds.
	MAX_ORIGIN_DISTANCE = 7,
	ORIGIN_LAG = 0.35,
	-- Claimed hit point must be within the hit part's half-size plus this many studs,
	-- plus the target's speed times HIT_LAG seconds, of where the server sees that part.
	HIT_TOLERANCE = 3,
	HIT_LAG = 0.4,
	-- Claimed hit point may sit at most this far off the reported shot ray.
	RAY_TOLERANCE = 2.5,
	-- Shots the fire-rate bucket allows back to back (absorbs network jitter).
	FIRE_BURST = 3,
	-- Other players within this distance of the shot see its tracer.
	SHOT_REPLICATION_RANGE = 700,
})
