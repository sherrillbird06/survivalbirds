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
}

export type WeaponDef = {
	id: string,
	displayName: string,
	class: "Rifle" | "Pistol",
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

local GUNMETAL = Color3.fromRGB(46, 48, 52)
local POLYMER = Color3.fromRGB(28, 29, 31)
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
				part("SightHousing", Vector3.new(0.2, 0.22, 0.08), Vector3.new(0, 0.74, -0.56), POLYMER),
				part(
					"SightLens",
					Vector3.new(0.14, 0.14, 0.02),
					Vector3.new(0, 0.74, -0.51),
					LENS,
					Enum.Material.Glass
				),
			},
			muzzle = Vector3.new(0, 0.4, -2.36),
			sight = Vector3.new(0, 0.74, -0.3),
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

local byId: { [string]: WeaponDef } = {}
for _, def in DEFS do
	byId[def.id] = def
end

local Weapons = {}

-- Hotbar slot -> weapon id. Replaced by the player's inventory in M4.
Weapons.STARTER_LOADOUT = table.freeze({
	[1] = "R4Carbine",
	[2] = "P9Sidearm",
} :: { [number]: string })

function Weapons.get(id: string): WeaponDef?
	return byId[id]
end

return table.freeze(Weapons)
