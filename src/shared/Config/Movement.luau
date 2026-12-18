--!strict
-- Movement tuning (brief §3.1). Speeds in studs/s, heights in studs above the feet.

return table.freeze({
	SPEED = table.freeze({
		Walk = 12,
		Sprint = 21,
		Crouch = 7,
		Prone = 3,
	} :: { [string]: number }),
	AIM_SPEED_MULTIPLIER = 0.65,

	-- Camera eye height offset per stance (added to Config.Camera.FOCUS_HEIGHT).
	STANCE_HEIGHT = table.freeze({
		Stand = 0,
		Crouch = -1.3,
		Prone = -2.6,
	} :: { [string]: number }),

	Stamina = table.freeze({
		MAX = 100,
		SPRINT_DRAIN = 14, -- per second while sprinting and moving
		REGEN = 22, -- per second
		REGEN_DELAY = 1.1, -- seconds after the last spend
		MIN_TO_SPRINT = 12,
		ROLL_COST = 18,
		SLIDE_COST = 10,
		VAULT_COST = 6,
	}),

	Slide = table.freeze({
		MIN_SPEED = 16, -- must be moving at least this fast to slide
		SPEED = 30,
		DURATION = 0.7,
		END_SPEED = 8,
	}),

	BURST_FORCE = 60000, -- LinearVelocity force for slide/roll; must beat Humanoid movement

	Roll = table.freeze({
		SPEED = 26,
		DURATION = 0.42,
		COOLDOWN = 0.6,
	}),

	Vault = table.freeze({
		REACH = 3.2, -- how far ahead to look for an obstacle
		MIN_HEIGHT = 1.4, -- below this, just walk/step over
		VAULT_MAX_HEIGHT = 4, -- at or below: vault over if thin enough, else mantle onto
		MANTLE_MAX_HEIGHT = 7.5,
		MAX_THICKNESS = 3.5, -- obstacles thinner than this are vaulted over
		VAULT_TIME = 0.42,
		MANTLE_TIME = 0.6,
		-- the mantle rises this far back from the face (its clip plants the hands for it): a press from
		-- farther off closes in as it rises, from closer eases back (start, slice piece 2)
		MANTLE_AHEAD = 1.0,
		CLEARANCE = Vector3.new(1.8, 4.4, 1.8), -- free space needed where the character lands
	}),

	-- The gait Util/Pose lays over walking and running. Each cycle is key poses for one leg,
	-- { hip, knee, ankle } in degrees: `near` from its heel strike through contact, down,
	-- passing and up while it carries the body, then `far` the same four while it swings
	-- through behind and ahead. Hip + swings the thigh forward, knee - bends it, ankle +
	-- lifts the toe. The body's height comes from keeping the lowest foot on the ground;
	-- a run's `lift` (studs) also leaves the ground between steps. Walk blends into run
	-- between the two speeds.
	GAIT = table.freeze({
		walkSpeed = 12.5,
		runSpeed = 20,
		stride = 4.4, -- studs per step at a walk
		runStride = 7,
		crouchScale = 0.6, -- a crouch takes shorter, lower steps
		maxTurn = 50, -- the hips turn up to this far toward a strafe
		walk = table.freeze({
			near = { { 20, -4, 4 }, { 12, -16, 6 }, { -2, -6, 2 }, { -14, -4, -10 } },
			far = { { -18, -16, -6 }, { -4, -40, -4 }, { 16, -48, 8 }, { 24, -20, 6 } },
			lean = 3, -- degrees forward
			arms = 0.8, -- of the opposite thigh's swing
			elbow = 14,
			twist = 6, -- hips and shoulders turn against each other with the stride
		}),
		run = table.freeze({
			near = { { 28, -12, 12 }, { 16, -38, 14 }, { -4, -26, 6 }, { -30, -8, -28 } },
			far = { { -26, -70, -14 }, { 8, -105, -20 }, { 44, -92, -6 }, { 50, -48, 6 } },
			lift = { -0.12, -0.22, -0.06, 0.16 },
			lean = 10,
			arms = 1.1,
			elbow = 85,
			twist = 10,
		}),
	}),

	-- What draws each movement state's body. A name is the Config/Clips BODY clip ClipController
	-- plays over the move (MovementController.ActionStarted), fitted to its length; its id lives
	-- in Clips.BODY. "" is on purpose: the crouch and prone stances are drawn by Util/Pose (the
	-- stance held still, aimed and leaning with the camera), and moving while crouched plays the
	-- CrouchWalk gait loop (GaitController). Prone has no authored crawl yet.
	ANIMATIONS = table.freeze({
		Crouch = "",
		Prone = "",
		Slide = "Slide",
		Roll = "Roll",
		Vault = "Vault",
		Mantle = "Mantle",
	} :: { [string]: string }),
})
