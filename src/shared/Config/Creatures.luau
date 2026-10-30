--!strict
-- Mutated creatures (brief §5.3). Data only; CreatureService reads it.
-- `asset` names a model under ReplicatedStorage.Assets.Creatures (the Blender
-- export, see assets/blender/<Creature>.md); without it a greybox of the same
-- size is built. Animation clips are baked from Blender into
-- Shared/Animations/<id> and played by the client CreatureAnimator.
--
-- Brains share one group framework (spawn, perception, lunge, flee, death):
--   Pack     circle the prey and take turns lunging (Ashjaw, Gloamcrawler)
--   Stalker  hang back out of the prey's sight, strike when its back is turned,
--            then slip away again (Longshank)
--   Brute    plod in, slam anything in front, charge from range (Shellback)
-- `lightShy` creatures recoil from flashlight beams and take extra damage
-- while lit. `hitZones` add invisible hitboxes that scale damage (carapace,
-- weak spots).

export type HitZone = { name: string, offset: Vector3, size: Vector3, damageScale: number }
export type Slam = { range: number, radius: number, damage: number, windup: number }

export type CreatureDef = {
	id: string,
	displayName: string,
	asset: string,
	brain: "Pack" | "Stalker" | "Brute",
	health: number,
	walkSpeed: number,
	runSpeed: number,
	hipHeight: number,
	rootSize: Vector3, -- the invisible collision root (Humanoid-driven)
	headBone: string, -- bone the headshot hitbox sits on
	headSize: Vector3,
	sightRange: number,
	packSize: { min: number, max: number },
	-- hunting
	circleRadius: number, -- Pack: circle; Stalker: how far it hangs back
	circleSpeed: number, -- radians per second the circle rotates
	maxAttackers: number, -- members allowed to lunge at once
	lungeRange: number,
	lungeSpeed: number,
	lungeTime: number,
	lungeCooldown: { min: number, max: number },
	biteRange: number,
	biteDamage: number,
	recoverTime: number,
	fleeAt: number, -- health fraction (0 = never)
	howlRadius: number, -- other groups this close join the hunt when one calls (0 = no call)
	wanderRadius: number,
	nightSight: number, -- sight range multiplier at night (brief §5.4: they own the dark)
	-- clips (Shared/Animations/<id>)
	attackClip: string,
	callClip: string?,
	deathClips: { string },
	-- archetype extras
	slam: Slam?, -- Brute: close-range ground slam in front of it
	lightShy: boolean?, -- recoils from flashlight beams, weaker while lit
	hitZones: { HitZone }?,
	lootTable: string, -- Config.LootTables id rolled for each player who helped kill one
}

local PACK_HUNTER: CreatureDef = {
	id = "PackHunter",
	displayName = "Ashjaw",
	asset = "PackHunter",
	brain = "Pack",
	health = 110,
	walkSpeed = 9,
	runSpeed = 24,
	hipHeight = 1.6,
	rootSize = Vector3.new(1.6, 1.8, 4.6),
	headBone = "Head",
	headSize = Vector3.new(0.8, 0.8, 1.5),
	sightRange = 120,
	packSize = { min = 4, max = 6 },
	circleRadius = 14,
	circleSpeed = 0.55,
	maxAttackers = 2,
	lungeRange = 16,
	lungeSpeed = 36,
	lungeTime = 0.55,
	lungeCooldown = { min = 2.5, max = 5 },
	biteRange = 4.5,
	biteDamage = 14,
	recoverTime = 1.1,
	fleeAt = 0.2,
	howlRadius = 120,
	wanderRadius = 25,
	nightSight = 1.4,
	attackClip = "AttackBite",
	callClip = "Howl",
	deathClips = { "DeathSide", "DeathForward" },
	lootTable = "PackHunter",
}

-- Lanky stalker: interiors and metro tunnels; never fights fair.
local STALKER: CreatureDef = {
	id = "Stalker",
	displayName = "Longshank",
	asset = "Stalker",
	brain = "Stalker",
	health = 240,
	walkSpeed = 10,
	runSpeed = 26,
	hipHeight = 1.6,
	rootSize = Vector3.new(1.6, 5, 1.6),
	headBone = "Head",
	headSize = Vector3.new(0.8, 0.9, 1.6),
	sightRange = 140,
	packSize = { min = 1, max = 2 },
	circleRadius = 20,
	circleSpeed = 0.25,
	maxAttackers = 1,
	lungeRange = 22,
	lungeSpeed = 44,
	lungeTime = 0.6,
	lungeCooldown = { min = 4, max = 7 },
	biteRange = 6.5,
	biteDamage = 26,
	recoverTime = 1.6,
	fleeAt = 0,
	howlRadius = 0,
	wanderRadius = 30,
	nightSight = 1.3,
	attackClip = "AttackLunge",
	deathClips = { "DeathForward", "DeathSide" },
	lootTable = "Stalker",
}

-- Armored crustacean brute: flooded streets and shorelines. Shoot the back.
local BRUTE: CreatureDef = {
	id = "Brute",
	displayName = "Shellback",
	asset = "Brute",
	brain = "Brute",
	health = 900,
	walkSpeed = 7,
	runSpeed = 30,
	hipHeight = 0.6,
	rootSize = Vector3.new(4.5, 2.6, 5),
	headBone = "Head",
	headSize = Vector3.new(1.1, 0.8, 1),
	sightRange = 110,
	packSize = { min = 1, max = 1 },
	circleRadius = 0,
	circleSpeed = 0,
	maxAttackers = 1,
	lungeRange = 34, -- charge
	lungeSpeed = 32,
	lungeTime = 0.9,
	lungeCooldown = { min = 7, max = 11 },
	biteRange = 6,
	biteDamage = 32,
	recoverTime = 1.8,
	fleeAt = 0,
	howlRadius = 0,
	wanderRadius = 20,
	nightSight = 1.2,
	attackClip = "Rear",
	deathClips = { "DeathSide", "DeathForward" },
	slam = { range = 8, radius = 8, damage = 38, windup = 0.6 },
	hitZones = {
		-- the frontal carapace shrugs off most of a hit; the glowing sacs on its back don't
		{
			name = "Carapace",
			offset = Vector3.new(0, 0.65, -2.2),
			size = Vector3.new(5.4, 2.8, 1.4),
			damageScale = 0.25,
		},
		{
			name = "Sacs",
			offset = Vector3.new(0, 0.9, 2.1),
			size = Vector3.new(2.4, 1.4, 1.6),
			damageScale = 2,
		},
	},
	lootTable = "Brute",
}

-- Spider-like crawler: dark interiors only. Light drives it back and leaves it exposed.
local CRAWLER: CreatureDef = {
	id = "Crawler",
	displayName = "Gloamcrawler",
	asset = "Crawler",
	brain = "Pack",
	health = 70,
	walkSpeed = 11,
	runSpeed = 26,
	hipHeight = 0.5,
	rootSize = Vector3.new(2, 1.4, 3),
	headBone = "Body",
	headSize = Vector3.new(0.8, 0.6, 0.9),
	sightRange = 70,
	packSize = { min = 3, max = 5 },
	circleRadius = 10,
	circleSpeed = 0.8,
	maxAttackers = 2,
	lungeRange = 12,
	lungeSpeed = 38,
	lungeTime = 0.45,
	lungeCooldown = { min = 2, max = 4 },
	biteRange = 4,
	biteDamage = 10,
	recoverTime = 0.9,
	fleeAt = 0.15,
	howlRadius = 0,
	wanderRadius = 20,
	nightSight = 1,
	attackClip = "AttackBite",
	deathClips = { "DeathSide" },
	lightShy = true,
	lootTable = "Crawler",
}

local Creatures = {}

-- Flashlight beam a light-shy creature reacts to (Config/Flashlight drives the real light).
Creatures.LIT_DAMAGE = 1.6 -- damage multiplier while caught in a beam
Creatures.SHY_TIME = 2.5 -- seconds a crawler backs off after being lit

local BY_ID: { [string]: CreatureDef } = {
	PackHunter = PACK_HUNTER,
	Stalker = STALKER,
	Brute = BRUTE,
	Crawler = CRAWLER,
}

function Creatures.get(id: string): CreatureDef?
	return BY_ID[id]
end

return table.freeze(Creatures)
