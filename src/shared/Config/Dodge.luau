--!strict
-- The dodge (the roll): for a moment after it starts, hand-to-hand hits pass through you.
-- DodgeService applies it; DodgeController draws it.

return table.freeze({
	-- hand-to-hand hits pass through you for this long after the roll starts
	DODGE_IFRAMES = 0.32,
	DODGE_COOLDOWN = 0.55, -- the roll's own cooldown, with a little slack for the network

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
