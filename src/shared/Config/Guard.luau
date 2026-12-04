--!strict
-- Blocking and parrying hand-to-hand attacks, the way Deepwoken does it: press block and for
-- a moment you parry (the hit does nothing and the attacker reels); keep holding and you block
-- (most of the hit is stopped, but it wears your posture down until your guard breaks and you
-- reel instead). Guns can't be blocked. GuardService applies it; WeaponController and
-- GuardController on the client.

return table.freeze({
	-- the parry: this long after pressing block, a blockable hit is turned aside
	PARRY_WINDOW = 0.22,
	-- pressing again this soon after a press doesn't open a new window: no mashing
	PARRY_COOLDOWN = 0.6,
	-- how long a parried attacker reels: can't attack, slowed
	PARRY_STUN = 1.1,
	-- a parry steadies you: this much posture back
	PARRY_POSTURE = 25,

	-- a blocked hit lets this much through
	BLOCK_TAKES = 0.15,
	-- and costs this much posture per point of damage it would have done
	POSTURE_PER_DAMAGE = 1.6,
	POSTURE_MAX = 100,
	-- posture comes back this fast once nothing has hit the guard for REGEN_DELAY seconds
	REGEN_PER_SECOND = 18,
	REGEN_DELAY = 1.5,
	-- a broken guard: the hit that breaks it lands at this share, then you reel this long
	BREAK_TAKES = 0.5,
	BREAK_STUN = 1.4,

	-- the dodge (the roll): hand-to-hand hits pass through you for this long after it starts
	DODGE_IFRAMES = 0.32,
	DODGE_COOLDOWN = 0.55, -- the roll's own cooldown, with a little slack for the network

	-- only hits from in front (dot of facing and the way to the attacker) can be stopped
	FRONT_DOT = 0.1,
	-- walking speed while the guard is up, and while reeling
	BLOCK_SPEED = 8,
	STUN_SPEED = 5,

	-- what counts as hand to hand: weapon ids, and the endings of creature attack ids
	MELEE_IDS = table.freeze({
		Knife = true,
		ScrapMachete = true,
		PipeClub = true,
		Machete = true,
		Fists = true,
		ApexTalons = true,
		LeviathanBite = true,
	}),
	MELEE_SUFFIXES = table.freeze({ "Bite", "Slam" }),
})
