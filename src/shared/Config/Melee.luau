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
export type Crit = {
	key: string,
	windup: number, -- the telegraph: the blade raised and flashing before it falls
	duration: number, -- the whole move
	cooldown: number,
	damage: number, -- times the weapon's damage
	reach: number, -- studs from the attacker
	cone: number, -- dot of facing and the way to the target
	posture: number, -- times the posture a blocked hit costs
	keys: { Key },
}
-- Where a weapon rides on the body when it isn't in hand (CombatService), and the holster it
-- hangs in there: a piece of its model (Assets.Weapons.<id>_Holster) built in the weapon's own
-- frame, so the weapon sits in it on the same mount.
export type Sling = { part: string, offset: CFrame }
-- A melee weapon's moves: the M1 combo, the R critical, and where it's carried.
export type Set = { combo: { Move }, crit: Crit, sling: Sling, holster: string? }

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

local CRIT: Crit = table.freeze({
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
})

-- The Scrap Machete (testers, 2026-12-03: makeshift melee): a heavier, wider-cutting blade than the
-- knife, slower to swing. Diagonal down-cut, rising backhand, overhead chop, and a flat finisher
-- swung from behind the hip across the whole body.
local MACHETE_COMBO: { Move } = {
	{
		keys = {
			rest(0),
			key(0.3, Vector3.new(2.2, 1.6, 0.3), Vector3.new(40, -70, 20), -30, -3),
			key(0.52, Vector3.new(-0.5, -0.4, -1.6), Vector3.new(-40, 60, -10), 28, 8),
			rest(1),
		},
		damage = 1,
		recovery = 0,
	},
	{
		keys = {
			rest(0),
			key(0.3, Vector3.new(-0.4, -0.3, -1.0), Vector3.new(-30, 80, -15), 26, -2),
			key(0.52, Vector3.new(2.4, 1.0, -1.0), Vector3.new(30, -65, 15), -30, 6),
			rest(1),
		},
		damage = 1,
		recovery = 0,
	},
	{
		keys = {
			rest(0),
			key(0.32, Vector3.new(1.1, 2.5, 0.4), Vector3.new(95, 0, 0), -8, -10),
			key(0.54, Vector3.new(0.5, -0.6, -1.7), Vector3.new(-60, 10, 0), 10, 16),
			rest(1),
		},
		damage = 1.2,
		recovery = 0,
	},
	{
		keys = {
			rest(0),
			key(0.34, Vector3.new(2.6, 0.6, 0.9), Vector3.new(0, -95, 10), -40, -4),
			key(0.56, Vector3.new(-0.9, 0.3, -1.4), Vector3.new(0, 80, -10), 36, 10),
			rest(1),
		},
		damage = 1.6,
		recovery = 0.65,
	},
}
local MACHETE_CRIT: Crit = table.freeze({
	key = "R",
	windup = 0.5,
	duration = 1.1,
	cooldown = 4.5,
	damage = 2.4,
	reach = 9.5,
	cone = 0.45,
	posture = 2.8,
	keys = {
		rest(0),
		key(0.4, Vector3.new(1.5, 2.5, 1.0), Vector3.new(115, -20, 20), -38, -12),
		key(0.5, Vector3.new(1.55, 2.55, 1.05), Vector3.new(118, -20, 20), -38, -12),
		key(0.66, Vector3.new(-0.1, -0.7, -1.9), Vector3.new(-75, 30, 0), 36, 26),
		rest(1),
	} :: { Key },
})

-- The Pipe Club: two hands, slow and heavy. A flat swing from the right, the backswing from the
-- left, and an overhead slam that ends the string; the critical is wound up over the shoulder and
-- brought straight down.
local CLUB_COMBO: { Move } = {
	{
		keys = {
			rest(0),
			key(0.34, Vector3.new(1.9, 0.9, 0.6), Vector3.new(-40, -80, 0), -40, -3),
			key(0.56, Vector3.new(-0.7, 0.5, -1.4), Vector3.new(-60, 75, 0), 34, 8),
			rest(1),
		},
		damage = 1,
		recovery = 0,
	},
	{
		keys = {
			rest(0),
			key(0.34, Vector3.new(-0.6, 0.8, -0.6), Vector3.new(-50, 85, 0), 30, -2),
			key(0.56, Vector3.new(1.9, 0.5, -1.2), Vector3.new(-60, -70, 0), -34, 8),
			rest(1),
		},
		damage = 1.05,
		recovery = 0,
	},
	{
		keys = {
			rest(0),
			key(0.36, Vector3.new(0.7, 2.3, 0.6), Vector3.new(70, 0, 0), -6, -12),
			key(0.58, Vector3.new(0.4, -0.6, -1.7), Vector3.new(-100, 0, 0), 6, 22),
			rest(1),
		},
		damage = 1.5,
		recovery = 0.75,
	},
}
local CLUB_CRIT: Crit = table.freeze({
	key = "R",
	windup = 0.6,
	duration = 1.3,
	cooldown = 5,
	damage = 2.6,
	reach = 10,
	cone = 0.5,
	posture = 3.2,
	keys = {
		rest(0),
		key(0.42, Vector3.new(1.0, 2.4, 1.1), Vector3.new(85, -10, 10), -30, -14),
		key(0.6, Vector3.new(1.05, 2.45, 1.15), Vector3.new(88, -10, 10), -30, -14),
		key(0.72, Vector3.new(0.3, -0.8, -1.8), Vector3.new(-110, 5, 0), 10, 30),
		rest(1),
	} :: { Key },
})

local rad = math.rad
-- on the left hip, point down: the knife's sheath, and the machete's (a little further back, its
-- longer blade raked behind the leg)
local LEFT_HIP: Sling = table.freeze({
	part = "LowerTorso",
	offset = CFrame.new(-1.08, 0.1, 0.15) * CFrame.Angles(rad(-80), 0, 0),
})
local SETS: { [string]: Set } = {
	Knife = table.freeze({ combo = COMBO, crit = CRIT, sling = LEFT_HIP }),
	ScrapMachete = table.freeze({
		combo = MACHETE_COMBO,
		crit = MACHETE_CRIT,
		sling = table.freeze({
			part = "LowerTorso",
			offset = CFrame.new(-1.12, 0.15, 0.22) * CFrame.Angles(rad(-72), 0, 0),
		}),
		holster = "Sheath",
	}),
	-- across the back, the handle up over the right shoulder and the head down by the left hip,
	-- the tee's branches lying flat along the back and the loop's strap against it
	PipeClub = table.freeze({
		combo = CLUB_COMBO,
		crit = CLUB_CRIT,
		sling = table.freeze({
			part = "UpperTorso",
			offset = CFrame.fromMatrix(
				Vector3.new(0.55, 0.55, 0.64),
				Vector3.new(0, 0, -1),
				Vector3.new(-0.894, 0.447, 0),
				Vector3.new(0.447, 0.894, 0)
			),
		}),
		holster = "Loop",
	}),
}

-- A weapon's moves; anything without its own swings like the knife.
local function setFor(weaponId: string?): Set
	return (if weaponId then SETS[weaponId] else nil) or SETS.Knife
end

return table.freeze({
	COMBO = COMBO, -- the knife's (setFor gives each weapon's own)
	-- swing again within this long after a swing to carry the combo on; later starts it over
	COMBO_WINDOW = 0.9,
	-- the hit lands this far into the swing, as the blade comes through
	STRIKE_AT = 0.42,

	CRIT = CRIT, -- the knife's
	REST_AT = REST_AT,
	SETS = table.freeze(SETS),
	setFor = setFor,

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
