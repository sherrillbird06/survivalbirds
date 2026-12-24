--!strict
-- Over-the-shoulder camera tuning (brief §3.1). Distances are in studs, angles in radians.

return table.freeze({
	-- First person, as Metro is (tried 2026-11-16, off by the owner's call for now): the camera sits at
	-- the eyes, your own head is hidden and the rest of the body stays, so you see your arms, the
	-- watch on your wrist and what's in your hands. The shoulder offset below is unused while on.
	FIRST_PERSON = false,
	EYE_FORWARD = 0.35, -- the eye sits this far ahead of the head's centre, clear of the collar
	FOCUS_HEIGHT = 1.6, -- eye height above HumanoidRootPart when standing
	-- x = shoulder side, z = distance behind: close and low, so the character fills the lower left
	-- as in the owner's 2026-12-10 clips (docs/superpowers/specs/2026-12-10-combat-ui-design.md)
	SHOULDER_OFFSET = Vector3.new(2.1, 0.85, 4.4),
	COLLISION_RADIUS = 0.45,

	-- Firing from the shoulder closes the view in behind the gun (Config/Weapons handling.close), as in
	-- Factions: Rearmed. It slides along the line of aim, so it never moves the shot. It holds this
	-- long after the last round, and narrows the view to this share.
	CLOSE_HOLD = 1.4,
	CLOSE_FOV = 0.9,
	CLOSE_SPRING = table.freeze({ frequency = 11, damping = 1 }),
	-- Aiming a gun with handling.overShoulder: level with the head and tight behind it, so the head fills
	-- the left third (measured on Factions: Rearmed, docs/references/R4-gunfeel/factions_firefight.jpg).
	AIM_OFFSET = Vector3.new(1.55, 0.3, 2.3),
	PITCH_MIN = math.rad(-75),
	PITCH_MAX = math.rad(70),

	MOUSE_RADIANS_PER_PIXEL = math.rad(0.25),
	GAMEPAD_RADIANS_PER_SECOND = math.rad(220),
	GAMEPAD_DEADZONE = 0.15,

	AIM_FOV_SCALE = 0.72, -- ADS field of view = settings.fieldOfView * this (sights override in M2)
	SPRINT_FOV_BONUS = 6,

	BODY_FADE_RATE = 8, -- how fast your own body fades when it covers the aim, shares a second
	LEAN_OFFSET = 1.4, -- sideways peek distance
	LEAN_ROLL = math.rad(9),

	-- Spring tuning: frequency (Hz-ish angular speed) and damping ratio.
	SHOULDER_SPRING = table.freeze({ frequency = 9, damping = 1 }),
	AIM_SPRING = table.freeze({ frequency = 14, damping = 1 }),
	LEAN_SPRING = table.freeze({ frequency = 10, damping = 0.85 }),
	HEIGHT_SPRING = table.freeze({ frequency = 8, damping = 1 }),
	FOV_SPRING = table.freeze({ frequency = 10, damping = 1 }),
	RECOIL_SPRING = table.freeze({ frequency = 24, damping = 0.8 }),

	-- Weapon recoil: this share of each kick stays in the aim; the rest recovers at RECOIL_RECOVERY per second.
	RECOIL_PERMANENT = 0.35,
	RECOIL_RECOVERY = 4.5, -- slow, as Tarkov's: the muzzle takes its time coming back (SHEET: GUNPLAY)

	-- Turning faster than an aimed gun's weight lets: at most this many seconds of it is made up after.
	TURN_HOLD = 0.05,

	-- The view punch on each round (Config/Weapons punch), on the picture only: it never tilts the
	-- world more than PUNCH_ROLL_MAX, and the view never leaves PUNCH_CONE around the aim.
	PUNCH_ROLL_MAX = math.rad(3),
	PUNCH_CONE = math.rad(6),

	-- Camera shake (trauma model): shake = trauma^2 * max angle, trauma decays per second.
	SHAKE_MAX_ANGLE = math.rad(4),
	SHAKE_DECAY = 1.6,
	SHAKE_FREQUENCY = 18,
})
