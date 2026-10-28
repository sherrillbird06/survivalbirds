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
		CLEARANCE = Vector3.new(1.8, 4.4, 1.8), -- free space needed where the character lands
	}),

	-- Animation asset ids per movement state; empty until the M3 animation pass.
	-- MovementController plays these when set, otherwise the state only changes speed/camera.
	ANIMATIONS = table.freeze({
		Crouch = "",
		Prone = "",
		Slide = "",
		Roll = "",
		Vault = "",
		Mantle = "",
	} :: { [string]: string }),
})
