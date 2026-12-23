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
	-- With lag compensation (CombatService/Rewind) the target is also checked where the shooter
	-- saw it, so these stay tight.
	HIT_TOLERANCE = 1.5,
	HIT_LAG = 0.15,
	-- Rewind: look back the shooter's one-way ping plus the interpolation delay, at most this far.
	REWIND_INTERP = 0.1,
	REWIND_MAX = 0.6,
	-- Claimed hit point may sit at most this far off the reported shot ray.
	RAY_TOLERANCE = 2.5,
	-- Shots the fire-rate bucket allows back to back (absorbs network jitter).
	FIRE_BURST = 3,
	-- Other players within this distance of a gunshot are told of it, to hear it (Audio.GUN); within
	-- SHOT_SIGHT_RANGE (all a melee blow gets) they see its tracer too.
	SHOT_REPLICATION_RANGE = 1200,
	SHOT_SIGHT_RANGE = 700,
	-- Farther than that they're told only roughly where it came from: the origin to this many studs.
	SHOT_HEARD_GRID = 25,

	-- However many NPCs are firing, a player takes at most this much per second from
	-- them: a whole squad in the open has to give you time to reach cover.
	NPC_DAMAGE_PER_SECOND = 24,
	NPC_DAMAGE_BURST = 26,

	-- A hit this share of the victim's max health reads as full power.
	FULL_POWER_SHARE = 0.34,

	-- Staggering an NPC: it can't fire or run for this long, by the power of the hit.
	STAGGER = table.freeze({ base = 0.1, perPower = 0.45, aimError = 7, slowPower = 0.3, slowSpeed = 3 }),

	CORPSE = table.freeze({
		maxBodies = 12,
		lifetime = 90,
		settleMin = 1.2, -- seconds before it can stiffen
		settleMax = 5,
		settleSpeed = 1.2, -- studs per second
		pushMin = 9, -- studs per second from the killing shot, by its power
		pushMax = 24,
		pushUp = 3,
		limbShare = 0.55,
		jointFriction = 6,
	}),
})
