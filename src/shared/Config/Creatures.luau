--!strict
-- Mutated creatures (brief §5.3). Data only; CreatureService reads it.
-- `asset` names a model under ReplicatedStorage.Assets.Creatures (the Blender
-- export, see assets/blender/<Creature>.md); without it a greybox of the same
-- proportions is built. Animation clips are baked from Blender into
-- Shared/Animations/<id> and played by the client CreatureAnimator.

export type CreatureDef = {
	id: string,
	displayName: string,
	asset: string,
	health: number,
	walkSpeed: number,
	runSpeed: number,
	hipHeight: number,
	sightRange: number,
	packSize: { min: number, max: number },
	-- pack hunting
	circleRadius: number,
	circleSpeed: number, -- radians per second the circle rotates
	maxAttackers: number, -- pack members allowed to lunge at once
	lungeRange: number,
	lungeSpeed: number,
	lungeTime: number,
	lungeCooldown: { min: number, max: number },
	biteRange: number,
	biteDamage: number,
	recoverTime: number,
	fleeAt: number, -- health fraction
	howlRadius: number, -- other packs this close join the hunt
	wanderRadius: number,
	nightSight: number, -- sight range multiplier at night (brief §5.4: they own the dark)
	lootTable: string, -- Config.LootTables id rolled for each player who helped kill one
}

local PACK_HUNTER: CreatureDef = {
	id = "PackHunter",
	displayName = "Ashjaw",
	asset = "PackHunter",
	health = 110,
	walkSpeed = 9,
	runSpeed = 24,
	hipHeight = 1.6,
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
	lootTable = "PackHunter",
}

local Creatures = {}

local BY_ID: { [string]: CreatureDef } = { PackHunter = PACK_HUNTER }

function Creatures.get(id: string): CreatureDef?
	return BY_ID[id]
end

return table.freeze(Creatures)
