--!strict
-- Weapon definitions (brief §4.3). Adding a weapon = adding an entry here; the
-- server, client, HUD and model builder all read from this table.
-- Angles are in degrees, distances in studs, times in seconds.
-- `model` is greybox geometry for the Blender pass to replace (see Util/WeaponModel).

export type FireMode = "Auto" | "Semi"
export type SightKind = "RedDot" | "Iron" | "Scope" -- a scope fills the screen (HudController/Scope)

export type ModelPart = {
	name: string,
	size: Vector3,
	cframe: CFrame, -- relative to the Handle (grip); barrel points along -Z, up is +Y
	color: Color3,
	material: Enum.Material,
	transparency: number?,
}

-- How heavy a gun feels (SHEET: GUNPLAY (TARKOV WEIGHT), Util/GunFeel). Guns only; blades leave them out.
-- The view punch moves the picture, never the aim: degrees up and of roll (its sign flips each
-- round) per shot, the field of view's kick, its spring, and the camera trauma each round adds.
-- A scoped sight punches `scopedPitch`/`scopedRoll` and never kicks the field of view.
export type Punch = {
	pitch: number,
	roll: number,
	fov: number,
	frequency: number,
	damping: number,
	trauma: number,
	scopedPitch: number?,
	scopedRoll: number?,
}
-- The gun kicking in the hands (Util/Pose, ViewmodelController): degrees muzzle-up, studs back, and
-- degrees it tips to one side or the other, seen down the sight.
export type Kick = { pitch: number, back: number, roll: number?, frequency: number, damping: number }
-- Weight: seconds to come up to the eye; while aimed, the fastest it turns (degrees a second) and how
-- long the view trails the mouse; how wide the breath sway is (degrees) when rested.
-- A gun with `drift` moves with the mouse and shows its weight in the sights instead: they lead the way
-- you swing by `gain` seconds of the turn, up to `most` degrees off, and come back by the spring (a
-- heavier gun drifts farther and comes back slower). Rounds go where the sights point.
-- `close`: how far behind the shoulder the view sits while the gun fires unaimed (Config/Camera CLOSE_HOLD).
-- `overShoulder`: it aims from behind the shoulder, as Factions: Rearmed does; without it, down its sight.
export type Drift = { gain: number, most: number, frequency: number, damping: number }
export type Handling = {
	adsTime: number,
	turnRate: number,
	turnLag: number,
	breath: number,
	drift: Drift?,
	close: number?,
	overShoulder: boolean?,
}
-- What leaves the muzzle (VfxController): the flash's size, how many sparks fan out and puffs of smoke.
export type Flash = { size: number, sparks: number, smoke: number }
-- The slide or bolt running as a round fires: the joint, how far back (studs), and the seconds it is
-- fully open and shut again at.
export type Cycle = { part: string, back: number, open: number, shut: number }
-- Gamepad rumble per round: the motor, its strength and seconds, then an optional tail.
export type Rumble =
	{ large: boolean, strength: number, seconds: number, tail: number?, tailSeconds: number? }

export type WeaponDef = {
	id: string,
	displayName: string,
	class: "Rifle" | "Pistol",
	melee: boolean?, -- a blade: no ammo, hits only within `range` (held and drawn like a pistol)
	-- its own hold in Config/WeaponHolds instead of its class's (the club, held out by the hip)
	hold: string?,
	caliber: string,
	fireMode: FireMode,
	rpm: number,
	damage: number,
	headshotMultiplier: number,
	range: number,
	falloffStart: number,
	falloffEnd: number,
	minDamageScale: number,
	magSize: number,
	reserveMax: number,
	reloadTime: number,
	spread: {
		hip: number,
		ads: number,
		moving: number, -- added while moving
		crouchMultiplier: number,
		perShot: number, -- bloom added per shot
		maxBloom: number,
		recovery: number, -- bloom recovered per second
	},
	recoil: {
		pitch: number, -- degrees up per shot
		yaw: number, -- random +/- per shot
		adsMultiplier: number,
		-- the pattern (WeaponController): each shot in a string kicks `climb` more than the last,
		-- up to `climbMax` times the first; the muzzle wanders `drift` degrees a shot to one side
		-- and swaps sides now and then; the first shot after `reset` seconds off the trigger kicks
		-- `firstShot` times as hard; `keep` is how much of the kick stays in your aim (the rest
		-- springs back)
		climb: number?,
		climbMax: number?,
		drift: number?,
		firstShot: number?,
		reset: number?,
		keep: number?,
	},
	punch: Punch?,
	kick: Kick?,
	handling: Handling?,
	rumble: Rumble?,
	flash: Flash?,
	cycle: Cycle?, -- run by Util/Pose for a gun whose shots play no clip
	ads: {
		fovScale: number,
		sight: SightKind,
		eyeDistance: number, -- how far in front of the eye the sight sits when aiming
	},
	grip: CFrame, -- Tool.Grip
	model: {
		parts: { ModelPart },
		muzzle: Vector3,
		sight: Vector3, -- point on the sight line, aligned to screen center when aiming
	},
	sounds: { fire: string, reload: string }, -- asset ids; filled in the audio pass
}

local GUNMETAL = Color3.fromRGB(72, 75, 80)
local POLYMER = Color3.fromRGB(46, 48, 50)
local TAN = Color3.fromRGB(128, 112, 84)
local LENS = Color3.fromRGB(150, 40, 36)
local WOOD = Color3.fromRGB(98, 62, 38)
local GLASS = Color3.fromRGB(40, 60, 70)

local function part(
	name: string,
	size: Vector3,
	position: Vector3,
	color: Color3,
	material: Enum.Material?
): ModelPart
	return {
		name = name,
		size = size,
		cframe = CFrame.new(position),
		color = color,
		material = material or Enum.Material.SmoothPlastic,
	}
end

local DEFS: { WeaponDef } = {
	{
		id = "R4Carbine",
		displayName = "R-4 Carbine",
		class = "Rifle",
		caliber = "5.56x45mm",
		fireMode = "Auto",
		rpm = 750,
		damage = 26,
		headshotMultiplier = 1.7,
		range = 320,
		falloffStart = 60,
		falloffEnd = 180,
		minDamageScale = 0.6,
		magSize = 30,
		reserveMax = 240,
		reloadTime = 2.3,
		-- a workhorse at medium range: taps and 5-round bursts land; a held trigger climbs and
		-- wanders off unless you pull it down. Tuned with tools/recoil_sim.py on a chest-sized
		-- target at 30 studs: taps 100%, bursts 100%, a full magazine 21% left alone and 36%
		-- pulling down half the climb (Tarkov weight, G1; it was 29% / 68% before, 13% / 18% first).
		spread = {
			hip = 2.6,
			ads = 0.22,
			moving = 2.6,
			crouchMultiplier = 0.7,
			perShot = 0.1,
			maxBloom = 1.4,
			recovery = 6,
		},
		recoil = {
			pitch = 0.52,
			yaw = 0.2,
			adsMultiplier = 0.7,
			climb = 0.06,
			climbMax = 2.4,
			drift = 0.25,
			firstShot = 0.6,
			reset = 0.28,
			keep = 0.45,
		},
		punch = { pitch = 0.26, roll = 0.39, fov = -0.52, frequency = 40, damping = 0.65, trauma = 0.03 },
		kick = { pitch = 4, back = 0.07, roll = 2, frequency = 34, damping = 0.6 },
		handling = {
			adsTime = 0.32,
			turnRate = 260,
			turnLag = 0,
			breath = 0.08,
			drift = { gain = 0.016, most = 3, frequency = 14, damping = 0.8 },
			close = 2.5,
			overShoulder = true,
		},
		rumble = { large = false, strength = 0.35, seconds = 0.04 },
		cycle = { part = "Bolt", back = 0.28, open = 0.03, shut = 0.075 },
		flash = { size = 1.15, sparks = 9, smoke = 1 }, -- a very short barrel
		ads = { fovScale = 0.8, sight = "RedDot", eyeDistance = 1.15 },
		grip = CFrame.new(0, -0.1, 0.05),
		model = {
			parts = {
				part(
					"Receiver",
					Vector3.new(0.3, 0.4, 1.4),
					Vector3.new(0, 0.35, -0.3),
					GUNMETAL,
					Enum.Material.Metal
				),
				part("Handguard", Vector3.new(0.28, 0.3, 0.85), Vector3.new(0, 0.38, -1.4), POLYMER),
				part(
					"Barrel",
					Vector3.new(0.1, 0.1, 0.55),
					Vector3.new(0, 0.4, -2.08),
					GUNMETAL,
					Enum.Material.Metal
				),
				part("Stock", Vector3.new(0.22, 0.42, 0.85), Vector3.new(0, 0.3, 0.8), TAN),
				part("Magazine", Vector3.new(0.18, 0.6, 0.3), Vector3.new(0, -0.05, -0.62), POLYMER),
				part("SightBase", Vector3.new(0.16, 0.1, 0.36), Vector3.new(0, 0.6, -0.42), POLYMER),
				-- an open reflex sight: a thin frame you look through, with a dot floating in it
				part("SightFrameL", Vector3.new(0.035, 0.34, 0.08), Vector3.new(-0.2, 0.76, -0.56), POLYMER),
				part("SightFrameR", Vector3.new(0.035, 0.34, 0.08), Vector3.new(0.2, 0.76, -0.56), POLYMER),
				part("SightFrameT", Vector3.new(0.44, 0.04, 0.08), Vector3.new(0, 0.94, -0.56), POLYMER),
				part("SightFrameB", Vector3.new(0.44, 0.1, 0.1), Vector3.new(0, 0.6, -0.56), POLYMER),
				part(
					"SightDot",
					Vector3.new(0.012, 0.012, 0.012),
					Vector3.new(0, 0.76, -0.56),
					LENS,
					Enum.Material.Neon
				),
				part(
					"TopRail",
					Vector3.new(0.14, 0.06, 1.2),
					Vector3.new(0, 0.58, -0.75),
					GUNMETAL,
					Enum.Material.Metal
				),
				part("ChargingHandle", Vector3.new(0.2, 0.06, 0.12), Vector3.new(0, 0.58, 0.28), POLYMER),
				part(
					"GasBlock",
					Vector3.new(0.14, 0.16, 0.14),
					Vector3.new(0, 0.44, -1.86),
					GUNMETAL,
					Enum.Material.Metal
				),
				part("FrontPost", Vector3.new(0.05, 0.22, 0.05), Vector3.new(0, 0.62, -1.88), POLYMER),
				part("FlashHider", Vector3.new(0.13, 0.13, 0.2), Vector3.new(0, 0.4, -2.3), POLYMER),
				part("Foregrip", Vector3.new(0.12, 0.34, 0.14), Vector3.new(0, 0.08, -1.42), POLYMER),
				part("TriggerGuard", Vector3.new(0.05, 0.05, 0.3), Vector3.new(0, -0.02, -0.22), POLYMER),
			},
			muzzle = Vector3.new(0, 0.4, -2.36),
			sight = Vector3.new(0, 0.76, -0.3),
		},
		sounds = { fire = "", reload = "" },
	},
	{
		id = "P9Sidearm",
		displayName = "P9 Sidearm",
		class = "Pistol",
		caliber = "9x19mm",
		fireMode = "Semi",
		rpm = 400,
		damage = 30,
		headshotMultiplier = 2,
		range = 160,
		falloffStart = 25,
		falloffEnd = 70,
		minDamageScale = 0.5,
		magSize = 12,
		reserveMax = 72,
		reloadTime = 2.0, -- matches its reload recording (Config/Audio Pistol_Reload)
		-- the close-quarters tool: the steadiest from the hip and on the move, a sharp kick that
		-- settles fast, so paced shots land and mashed ones scatter. tools/recoil_sim.py, chest
		-- target: paced 100% (hip at 12 studs, aimed at 25 and 50); mashed 54% from the hip at 12,
		-- 31% aimed at 25 (Tarkov weight, G1; it was 65% / 39% before, 48% / 29% first). Range is handled by damage falloff (25-70 studs).
		spread = {
			hip = 1.0,
			ads = 0.32,
			moving = 0.7,
			crouchMultiplier = 0.85,
			perShot = 0.55,
			maxBloom = 2.0,
			recovery = 8,
		},
		recoil = {
			pitch = 1.3,
			yaw = 0.45,
			adsMultiplier = 0.75,
			climb = 0.05,
			climbMax = 1.3,
			firstShot = 1.2,
			reset = 0.22,
			keep = 0.25,
		},
		punch = { pitch = 0.65, roll = 1.04, fov = -1.3, frequency = 32, damping = 0.6, trauma = 0.03 },
		-- snappy: it jumps high and is back at once
		kick = { pitch = 12, back = 0.09, roll = 3, frequency = 36, damping = 0.62 },
		handling = {
			adsTime = 0.18,
			turnRate = 600,
			turnLag = 0,
			breath = 0.1,
			drift = { gain = 0.008, most = 1.5, frequency = 22, damping = 0.85 },
			close = 2.6,
			overShoulder = true,
		},
		rumble = { large = false, strength = 0.35, seconds = 0.04 },
		cycle = { part = "Slide", back = 0.17, open = 0.02, shut = 0.07 },
		flash = { size = 0.8, sparks = 5, smoke = 1 },
		ads = { fovScale = 0.9, sight = "Iron", eyeDistance = 1.5 },
		grip = CFrame.new(0, -0.05, 0),
		model = {
			parts = {
				part(
					"Slide",
					Vector3.new(0.16, 0.2, 0.78),
					Vector3.new(0, 0.3, -0.22),
					GUNMETAL,
					Enum.Material.Metal
				),
				part("Frame", Vector3.new(0.15, 0.12, 0.6), Vector3.new(0, 0.15, -0.2), POLYMER),
				part("FrontSight", Vector3.new(0.035, 0.06, 0.04), Vector3.new(0, 0.43, -0.56), GUNMETAL),
				part("RearSightL", Vector3.new(0.04, 0.06, 0.04), Vector3.new(-0.045, 0.43, 0.12), GUNMETAL),
				part("RearSightR", Vector3.new(0.04, 0.06, 0.04), Vector3.new(0.045, 0.43, 0.12), GUNMETAL),
			},
			muzzle = Vector3.new(0, 0.3, -0.63),
			sight = Vector3.new(0, 0.45, 0.12),
		},
		sounds = { fire = "", reload = "" },
	},
}

-- The bolt-action long rifle (the forest-sniping and container-yard clips, Deadfall's scoped Mosin):
-- five rounds, a bolt to work between shots, wild from the hip and dead on through its 4x scope,
-- which blacks out all but its round lens (HudController/Scope). A head shot kills.
table.insert(DEFS, {
	id = "K91Rifle",
	displayName = "K-91 Longrifle",
	class = "Rifle",
	caliber = "7.62x54mmR",
	fireMode = "Semi",
	rpm = 46, -- one round every 1.3 s: the bolt
	damage = 72,
	headshotMultiplier = 2.2,
	range = 900,
	falloffStart = 350,
	falloffEnd = 900,
	minDamageScale = 0.8,
	magSize = 5,
	reserveMax = 40,
	reloadTime = 3.6,
	-- dead on when you're still and aimed; on the move or from the hip it's a guess.
	-- tools/recoil_sim.py, chest target: re-aimed shots 100% at 100 and 200 studs; firing again
	-- the moment the bolt closes without re-aiming 20% (the kick stays in the aim); hip at 20, 38%.
	spread = {
		hip = 4.5,
		ads = 0.02,
		moving = 4,
		crouchMultiplier = 0.6,
		perShot = 0,
		maxBloom = 0,
		recovery = 10,
	},
	recoil = { pitch = 4.5, yaw = 0.8, adsMultiplier = 0.55, firstShot = 1.2, keep = 0.2 },
	punch = {
		pitch = 1.56,
		roll = 2.6,
		fov = -3.25,
		frequency = 20,
		damping = 0.6,
		trauma = 0.1,
		scopedPitch = 1.04,
		scopedRoll = 1.3,
	},
	-- one big slow shove. Its scope is drawn at the centre of the view, so its sights don't drift.
	kick = { pitch = 14, back = 0.22, roll = 4, frequency = 14, damping = 0.55 },
	handling = { adsTime = 0.45, turnRate = 170, turnLag = 0.07, breath = 0.12, close = 2.4 },
	flash = { size = 1.5, sparks = 14, smoke = 3 },
	rumble = { large = true, strength = 0.8, seconds = 0.09, tail = 0.3, tailSeconds = 0.06 },
	ads = { fovScale = 0.2, sight = "Scope", eyeDistance = 1.0 },
	grip = CFrame.new(0, -0.1, 0.05),
	model = {
		parts = {
			part("Stock", Vector3.new(0.24, 0.42, 1.5), Vector3.new(0, 0.26, 0.85), WOOD, Enum.Material.Wood),
			part("Butt", Vector3.new(0.26, 0.6, 0.2), Vector3.new(0, 0.18, 1.6), POLYMER),
			part("Wrist", Vector3.new(0.2, 0.3, 0.5), Vector3.new(0, 0.2, 0.05), WOOD, Enum.Material.Wood),
			part(
				"Forestock",
				Vector3.new(0.24, 0.26, 1.7),
				Vector3.new(0, 0.32, -1.25),
				WOOD,
				Enum.Material.Wood
			),
			part(
				"Receiver",
				Vector3.new(0.22, 0.24, 0.9),
				Vector3.new(0, 0.42, -0.25),
				GUNMETAL,
				Enum.Material.Metal
			),
			part(
				"Barrel",
				Vector3.new(0.09, 0.09, 1.5),
				Vector3.new(0, 0.44, -2.4),
				GUNMETAL,
				Enum.Material.Metal
			),
			part(
				"Crown",
				Vector3.new(0.12, 0.12, 0.12),
				Vector3.new(0, 0.44, -3.2),
				GUNMETAL,
				Enum.Material.Metal
			),
			part(
				"Bolt", -- the bolt handle: a moving part (WeaponModel), worked by the clips
				Vector3.new(0.34, 0.06, 0.06),
				Vector3.new(0.2, 0.42, 0.05),
				GUNMETAL,
				Enum.Material.Metal
			),
			part(
				"BoltKnob",
				Vector3.new(0.1, 0.1, 0.1),
				Vector3.new(0.38, 0.38, 0.05),
				GUNMETAL,
				Enum.Material.Metal
			),
			part(
				"Magwell",
				Vector3.new(0.16, 0.16, 0.5),
				Vector3.new(0, 0.22, -0.4),
				GUNMETAL,
				Enum.Material.Metal
			),
			part("TriggerGuard", Vector3.new(0.05, 0.05, 0.3), Vector3.new(0, 0.05, -0.05), GUNMETAL),
			-- the scope: a long tube on two rings, a wide objective bell in front, the eyepiece behind
			part(
				"ScopeTube",
				Vector3.new(0.14, 0.14, 1.1),
				Vector3.new(0, 0.66, -0.3),
				POLYMER,
				Enum.Material.Metal
			),
			part(
				"Objective",
				Vector3.new(0.24, 0.24, 0.34),
				Vector3.new(0, 0.66, -0.98),
				POLYMER,
				Enum.Material.Metal
			),
			part(
				"ObjectiveLens",
				Vector3.new(0.2, 0.2, 0.02),
				Vector3.new(0, 0.66, -1.16),
				GLASS,
				Enum.Material.Glass
			),
			part(
				"Eyepiece",
				Vector3.new(0.2, 0.2, 0.26),
				Vector3.new(0, 0.66, 0.36),
				POLYMER,
				Enum.Material.Metal
			),
			part(
				"Turret",
				Vector3.new(0.1, 0.12, 0.1),
				Vector3.new(0, 0.78, -0.3),
				GUNMETAL,
				Enum.Material.Metal
			),
			part(
				"RingFront",
				Vector3.new(0.18, 0.2, 0.08),
				Vector3.new(0, 0.55, -0.6),
				GUNMETAL,
				Enum.Material.Metal
			),
			part(
				"RingRear",
				Vector3.new(0.18, 0.2, 0.08),
				Vector3.new(0, 0.55, 0.05),
				GUNMETAL,
				Enum.Material.Metal
			),
			part(
				"Sling",
				Vector3.new(0.04, 0.08, 1.6),
				Vector3.new(-0.13, 0.12, -0.1),
				Color3.fromRGB(70, 60, 44),
				Enum.Material.Fabric
			),
		},
		muzzle = Vector3.new(0, 0.44, -3.3),
		sight = Vector3.new(0, 0.66, 0.5),
	},
	sounds = { fire = "", reload = "" },
})

-- The knife every survivor starts with: a stab every half second or so, within reach of an arm.
table.insert(DEFS, {
	id = "Knife",
	displayName = "Survival Knife",
	class = "Pistol",
	melee = true,
	caliber = "",
	fireMode = "Semi",
	rpm = 140, -- one M1 every 0.43 s (Config/Melee strings four into a combo)
	damage = 34,
	headshotMultiplier = 1.25,
	range = 7.5,
	falloffStart = 100,
	falloffEnd = 200,
	minDamageScale = 1,
	magSize = 0,
	reserveMax = 0,
	reloadTime = 0,
	spread = { hip = 0, ads = 0, moving = 0, crouchMultiplier = 1, perShot = 0, maxBloom = 0, recovery = 10 },
	recoil = { pitch = 0.5, yaw = 0.3, adsMultiplier = 1 },
	ads = { fovScale = 1, sight = "Iron", eyeDistance = 1.5 },
	grip = CFrame.new(0, -0.05, 0),
	model = {
		parts = {
			part(
				"Blade",
				Vector3.new(0.04, 0.2, 0.95),
				Vector3.new(0, 0.32, -0.62),
				Color3.fromRGB(150, 152, 150),
				Enum.Material.Metal
			),
			part(
				"Guard",
				Vector3.new(0.12, 0.34, 0.07),
				Vector3.new(0, 0.3, -0.13),
				GUNMETAL,
				Enum.Material.Metal
			),
			part(
				"Grip",
				Vector3.new(0.14, 0.2, 0.5),
				Vector3.new(0, 0.3, 0.14),
				Color3.fromRGB(58, 44, 34),
				Enum.Material.Leather
			),
		},
		muzzle = Vector3.new(0, 0.32, -1.1),
		sight = Vector3.new(0, 0.5, 0),
	},
	sounds = { fire = "", reload = "" },
})

-- Makeshift melee weapons (testers, 2026-12-03), bench-made from scrap (Config/Crafting), each with
-- its own moves (Config/Melee) and a holster on the body. Heavier than the knife: slower, harder,
-- further.
local function meleeDef(
	id: string,
	displayName: string,
	rpm: number,
	damage: number,
	range: number
): WeaponDef
	return {
		id = id,
		displayName = displayName,
		class = "Pistol",
		melee = true,
		caliber = "",
		fireMode = "Semi",
		rpm = rpm,
		damage = damage,
		headshotMultiplier = 1.25,
		range = range,
		falloffStart = 100,
		falloffEnd = 200,
		minDamageScale = 1,
		magSize = 0,
		reserveMax = 0,
		reloadTime = 0,
		spread = {
			hip = 0,
			ads = 0,
			moving = 0,
			crouchMultiplier = 1,
			perShot = 0,
			maxBloom = 0,
			recovery = 10,
		},
		recoil = { pitch = 0.5, yaw = 0.3, adsMultiplier = 1 },
		ads = { fovScale = 1, sight = "Iron", eyeDistance = 1.5 },
		grip = CFrame.new(0, -0.05, 0),
		model = { parts = {}, muzzle = Vector3.new(0, 0, -1.5), sight = Vector3.zero },
		sounds = { fire = "", reload = "" },
	}
end

-- a saw blade ground into a machete: one hand, wide cuts (assets/blender/scripts/build_weapon_scrap_machete.py)
local machete = meleeDef("ScrapMachete", "Scrap Machete", 105, 46, 8.5)
machete.model.parts = {
	part(
		"Blade",
		Vector3.new(0.04, 0.28, 1.85),
		Vector3.new(0, -0.02, -1.15),
		Color3.fromRGB(70, 62, 54),
		Enum.Material.Metal
	),
	part("Grip", Vector3.new(0.12, 0.17, 0.5), Vector3.new(0, 0, 0), WOOD, Enum.Material.Wood),
}
machete.model.muzzle = Vector3.new(0, -0.03, -1.95)
table.insert(DEFS, machete)

-- a water pipe with a tee screwed on the end: one hand, slow and heavy (build_weapon_pipe_club.py)
local club = meleeDef("PipeClub", "Pipe Club", 78, 60, 9.5)
club.hold = "Club"
club.model.parts = {
	part(
		"Pipe",
		Vector3.new(0.12, 0.12, 2.0),
		Vector3.new(0, 0, -0.75),
		Color3.fromRGB(78, 76, 72),
		Enum.Material.Metal
	),
	part(
		"Head",
		Vector3.new(0.2, 0.6, 0.22),
		Vector3.new(0, 0, -1.8),
		Color3.fromRGB(36, 33, 30),
		Enum.Material.Metal
	),
}
club.model.muzzle = Vector3.new(0, 0, -1.8)
table.insert(DEFS, club)

local byId: { [string]: WeaponDef } = {}
for _, def in DEFS do
	byId[def.id] = def
end

-- The scrap guns are another item on a found gun's action (Config/Items `model`): the same rounds and
-- recoil, but loose, rattling and dirty in the hands.
export type Feel = { kick: Kick?, handling: Handling?, flash: Flash? }
local ROUGH: { [string]: Feel } = {
	ScrapPistol = {
		kick = { pitch = 12, back = 0.12, roll = 8, frequency = 27, damping = 0.42 },
		handling = {
			adsTime = 0.24,
			turnRate = 480,
			turnLag = 0,
			breath = 0.14,
			drift = { gain = 0.012, most = 2.5, frequency = 15, damping = 0.55 },
			close = 2.6,
			overShoulder = true,
		},
		flash = { size = 1.1, sparks = 12, smoke = 3 },
	},
	ScrapCarbine = {
		kick = { pitch = 5, back = 0.1, roll = 5, frequency = 42, damping = 0.5 },
		handling = {
			adsTime = 0.4,
			turnRate = 220,
			turnLag = 0,
			breath = 0.12,
			drift = { gain = 0.02, most = 4, frequency = 11, damping = 0.55 },
			close = 2.5,
			overShoulder = true,
		},
		flash = { size = 1.45, sparks = 16, smoke = 2 },
	},
}

local Weapons = {}

-- How a gun handles in the hands: its own, unless the item wearing it (`look`) is a rough one.
function Weapons.feel(def: WeaponDef, look: string?): Feel
	local rough = if look then ROUGH[look] else nil
	return rough or def
end

function Weapons.get(id: string): WeaponDef?
	return byId[id]
end

function Weapons.all(): { WeaponDef }
	return table.clone(DEFS)
end

return table.freeze(Weapons)
