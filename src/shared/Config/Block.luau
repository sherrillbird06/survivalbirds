--!strict
-- The block: hold F (L1 on a controller) with a melee weapon out or bare-handed, and hand-to-hand
-- hits from in front do far less. That's all it does: no parry, no meter, nothing to break. You
-- walk while it's up and can't swing. Guns go straight through it. BlockService applies it;
-- BlockController on the client.

return table.freeze({
	-- a blocked hit lets this share of its damage through
	TAKES = 0.15,
	-- only hits from in front (dot of facing and the way to the attacker) are blocked
	FRONT_DOT = 0.1,
	-- walking speed while it's up
	SPEED = 8,
})
