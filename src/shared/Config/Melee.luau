--!strict
-- Hand-to-hand moves, after Deepwoken: M1 strings four swings into a combo (forehand slash,
-- backhand slash, overhead chop, lunging thrust finisher) that resets if you stop swinging,
-- and R winds up a critical attack: a heavy blow that can't be parried, only blocked, and that
-- tears through a guard's posture. CombatService validates and applies them; Util/Pose draws
-- the swings from the keys here; MeleeController drives the client side.

export type Key = {
	t: number, -- 0..1 through the swing
	at: Vector3, -- where the grip is, in the upper torso's space (x right, y up, -z forward)
	turn: Vector3, -- the blade's pitch, yaw, roll in degrees off the resting hold
	waist: number, -- the upper body's twist in degrees (+ turns toward its left)
	lean: number, -- the whole body's lean in degrees (+ forward)
}
export type Move = { keys: { Key }, damage: number, recovery: number }

local REST_AT = Vector3.new(0.75, -0.2, -1.1)

local function key(t: number, at: Vector3, turn: Vector3, waist: number, lean: number): Key
	return { t = t, at = at, turn = turn, waist = waist, lean = lean }
end
local function rest(t: number): Key
	return key(t, REST_AT, Vector3.zero, 0, 0)
end

local COMBO: { Move } = {
	-- 1: forehand slash, out from the right and across to the left
	{
		keys = {
			rest(0),
			key(0.28, Vector3.new(2.5, 0.8, 0.5), Vector3.new(0, -75, 10), -28, -2),
			key(0.5, Vector3.new(-0.6, 0.3, -1.6), Vector3.new(0, 65, -10), 26, 6),
			rest(1),
		},
		damage = 1,
		recovery = 0,
	},
	-- 2: backhand slash, back across from the left to the right
	{
		keys = {
			rest(0),
			key(0.28, Vector3.new(-0.3, 0.9, -0.9), Vector3.new(0, 80, -15), 24, -2),
			key(0.5, Vector3.new(2.6, 0.2, -1.0), Vector3.new(0, -65, 15), -28, 6),
			rest(1),
		},
		damage = 1,
		recovery = 0,
	},
	-- 3: overhead chop
	{
		keys = {
			rest(0),
			key(0.3, Vector3.new(1.2, 2.4, 0.3), Vector3.new(85, 0, 0), -6, -8),
			key(0.52, Vector3.new(0.5, -0.4, -1.7), Vector3.new(-55, 10, 0), 8, 14),
			rest(1),
		},
		damage = 1.15,
		recovery = 0,
	},
	-- 4: the finisher, drawn back to the hip and driven forward in a lunge
	{
		keys = {
			rest(0),
			key(0.32, Vector3.new(1.4, -0.5, 0.9), Vector3.new(-5, -10, 0), -32, -4),
			key(0.52, Vector3.new(0.5, 0.5, -2.6), Vector3.new(0, 0, 0), 22, 18),
			rest(1),
		},
		damage = 1.5,
		recovery = 0.55, -- a beat before the combo can start again
	},
}

return table.freeze({
	COMBO = COMBO,
	-- swing again within this long after a swing to carry the combo on; later starts it over
	COMBO_WINDOW = 0.9,
	-- the hit lands this far into the swing, as the blade comes through
	STRIKE_AT = 0.42,

	CRIT = table.freeze({
		key = "R",
		windup = 0.45, -- the telegraph: the blade raised and flashing before it falls
		duration = 1.0, -- the whole move
		cooldown = 4,
		damage = 2.2, -- times the weapon's damage
		reach = 9, -- studs from the attacker
		cone = 0.45, -- dot of facing and the way to the target
		posture = 2.5, -- times the posture a blocked hit costs
		keys = {
			rest(0),
			key(0.38, Vector3.new(1.6, 2.3, 0.9), Vector3.new(105, -25, 20), -36, -10),
			key(0.45, Vector3.new(1.6, 2.35, 0.95), Vector3.new(108, -25, 20), -36, -10),
			key(0.62, Vector3.new(0.0, -0.6, -1.9), Vector3.new(-70, 30, 0), 34, 24),
			rest(1),
		} :: { Key },
	}),
	REST_AT = REST_AT,

	-- Enemy tells, Deepwoken's colour code: before an NPC or creature strikes, a flash at its
	-- weapon. Green: it can be parried or blocked. Red: a heavy blow that goes through any
	-- guard, so get out of the way (the roll's i-frames take it). MeleeController draws them.
	TELLS = table.freeze({
		windup = 0.45, -- seconds from the green flash to the blade landing
		heavyWindup = 0.7, -- and from the red one
		heavyChance = 0.25, -- of a human NPC's swings
		heavyDamage = 1.8, -- times its usual cut
		parryColor = Color3.fromRGB(110, 255, 140),
		dodgeColor = Color3.fromRGB(255, 70, 60),
	}),
})
