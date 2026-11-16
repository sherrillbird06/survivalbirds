--!strict
-- Weapon definitions (brief §4.3). Adding a weapon = adding an entry here; the
-- server, client, HUD and model builder all read from this table.
-- Angles are in degrees, distances in studs, times in seconds.
-- `model` is greybox geometry for the Blender pass to replace (see Util/WeaponModel).

export type FireMode = "Auto" | "Semi"
export type SightKind = "RedDot" | "Iron"

export type ModelPart = {
	name: string,
	size: Vector3,
	cframe: CFrame, -- relative to the Handle (grip); barrel points along -Z, up is +Y
	color: Color3,
	material: Enum.Material,
	transparency: number?,
}

export type WeaponDef = {
	id: string,
	displayName: string,
	class: "Rifle" | "Pistol",
	melee: boolean?, -- a blade: no ammo, hits only within `range` (held and drawn like a pistol)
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
		pitch: number,
		yaw: number, -- random +/- per shot
		adsMultiplier: number,
	},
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
		damage = 24,
		headshotMultiplier = 1.6,
		range = 320,
		falloffStart = 60,
		falloffEnd = 180,
		minDamageScale = 0.6,
		magSize = 30,
		reserveMax = 240,
		reloadTime = 2.3,
		spread = {
			hip = 2.2,
			ads = 0.3,
			moving = 1.2,
			crouchMultiplier = 0.75,
			perShot = 0.22,
			maxBloom = 2.4,
			recovery = 6,
		},
		recoil = { pitch = 0.55, yaw = 0.22, adsMultiplier = 0.7 },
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
		damage = 32,
		headshotMultiplier = 1.8,
		range = 160,
		falloffStart = 25,
		falloffEnd = 70,
		minDamageScale = 0.5,
		magSize = 12,
		reserveMax = 72,
		reloadTime = 1.6,
		spread = {
			hip = 1.6,
			ads = 0.4,
			moving = 0.8,
			crouchMultiplier = 0.8,
			perShot = 0.55,
			maxBloom = 2,
			recovery = 5,
		},
		recoil = { pitch = 1.2, yaw = 0.35, adsMultiplier = 0.75 },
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

local byId: { [string]: WeaponDef } = {}
for _, def in DEFS do
	byId[def.id] = def
end

local Weapons = {}

function Weapons.get(id: string): WeaponDef?
	return byId[id]
end

return table.freeze(Weapons)
