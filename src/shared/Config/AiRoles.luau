--!strict
-- Human AI tuning (brief §5.2). Every spawn's settings are resolved as
-- DEFAULTS <- faction baseline <- role preset <- per-spawn overrides:
-- the faction sets its members' general tendencies, the role specializes
-- them, and a designer can still tweak any single NPC without new code.

export type Behavior = "Passive" | "Defensive" | "Guard" | "Aggressive"
export type Role = "Rusher" | "Suppressor" | "Flanker" | "Sniper" | "Medic" | "Zealot" | "Horde"

export type Commands = {
	patrol: { Vector3 }?, -- loop through these points while idle
	hold: Vector3?, -- stay near this point (overrides patrol)
	followLeader: boolean?, -- stay near the squad leader while idle
	flank: boolean?, -- prefer cover off to the target's side
	lurk: boolean?, -- wait crouched out of sight until something comes close (ambushers)
}

-- Close-quarters weapon (cultist zealots): charge, then strike within `reach`.
export type Melee = { damage: number, reach: number, cooldown: number, blade: boolean? } -- blade false: bare hands

export type AiConfig = {
	behavior: Behavior,
	reactionTime: number, -- seconds from spotting a target to the first shot
	aimSpeed: number, -- degrees per second the aim can turn
	shootDelay: number, -- seconds between bursts
	burst: { min: number, max: number }, -- rounds per burst
	accuracy: number, -- 0..1; 1 = weapon spread only
	useCover: boolean,
	canDive: boolean, -- dive to cover when under fire
	sightRange: number,
	fieldOfView: number, -- degrees, full cone
	hearingRange: number,
	-- senses (Config/Stealth): how fast it notices what it sees, what it hears, and how much
	-- the dark hides a body from it
	sight: number,
	hearing: number,
	nightEyes: number,
	preferredRange: number, -- distance the NPC tries to fight from
	guardRadius: number, -- Guard/Defensive: how far from home it will go
	retreatAt: number, -- health fraction that triggers a retreat (0 = never)
	-- morale: the share of its squad lost that breaks the rest (0 = never); broken members fall
	-- back to cover, and with breakFlee they stop shooting and just get away
	breakAt: number,
	breakFlee: boolean,
	peekTime: { min: number, max: number }, -- seconds exposed per peek
	coverTime: { min: number, max: number }, -- seconds hidden between peeks
	damageScale: number, -- multiplier on weapon damage dealt
	weapon: string, -- Config.Weapons id
	melee: Melee?, -- fights hand to hand instead of shooting
	throwable: string?, -- Config.Throwables id thrown at targets in cover
	throwCooldown: number, -- seconds between throws
	commands: Commands,
}

local DEFAULTS: AiConfig = {
	behavior = "Aggressive",
	reactionTime = 0.6,
	aimSpeed = 240,
	shootDelay = 0.9,
	burst = { min = 3, max = 6 },
	accuracy = 0.55,
	useCover = true,
	canDive = true,
	sightRange = 160,
	fieldOfView = 130,
	hearingRange = 220,
	sight = 1,
	hearing = 1,
	nightEyes = 0.45,
	preferredRange = 45,
	guardRadius = 30,
	retreatAt = 0.25,
	breakAt = 0,
	breakFlee = false,
	peekTime = { min = 1.4, max = 2.6 },
	coverTime = { min = 1, max = 2.2 },
	damageScale = 0.3, -- a full squad in the open should take a few seconds to drop a player
	weapon = "R4Carbine",
	melee = nil,
	throwable = nil,
	throwCooldown = 14,
	commands = {},
}

-- Squad roles (brief §5.2). Only the fields that differ from DEFAULTS.
local ROLES: { [Role]: { [string]: any } } = {
	Rusher = {
		useCover = false,
		canDive = false,
		preferredRange = 12,
		reactionTime = 0.45,
		accuracy = 0.4,
		burst = { min = 2, max = 3 },
		shootDelay = 0.5,
		weapon = "P9Sidearm",
		retreatAt = 0,
	},
	Suppressor = {
		preferredRange = 55,
		accuracy = 0.35,
		burst = { min = 6, max = 10 },
		shootDelay = 0.6,
		peekTime = { min = 2.4, max = 3.6 },
	},
	Flanker = {
		preferredRange = 30,
		accuracy = 0.55,
		commands = { flank = true },
	},
	Sniper = {
		behavior = "Guard",
		preferredRange = 110,
		sightRange = 260,
		fieldOfView = 90,
		accuracy = 0.9,
		reactionTime = 1.1,
		burst = { min = 1, max = 1 },
		shootDelay = 2.2,
		guardRadius = 12,
		damageScale = 1.2,
	},
	Medic = {
		behavior = "Defensive",
		preferredRange = 50,
		accuracy = 0.45,
		weapon = "P9Sidearm",
		commands = { followLeader = true },
	},
	-- melee charger (cultists): no cover, closes in and cuts
	Zealot = {
		behavior = "Aggressive",
		useCover = false,
		canDive = false,
		preferredRange = 3,
		reactionTime = 0.3,
		retreatAt = 0,
		weapon = "P9Sidearm", -- carried, never fired
		melee = { damage = 16, reach = 5, cooldown = 1.1 },
	},
	-- feral horde (mutated humans): sprint at anything that moves and claw at it
	Horde = {
		behavior = "Aggressive",
		useCover = false,
		canDive = false,
		preferredRange = 3.5, -- a ring around the prey, not a pile on it
		reactionTime = 0.2,
		sightRange = 70,
		fieldOfView = 240,
		hearingRange = 180,
		retreatAt = 0,
		weapon = "P9Sidearm", -- never carried or fired
		melee = { damage = 6, reach = 4.5, cooldown = 1.1, blade = false },
	},
}

local AiRoles = {}

AiRoles.DEFAULTS = DEFAULTS

-- Medic: heal a squadmate below this health fraction, this much over HEAL_TIME seconds.
AiRoles.MEDIC = table.freeze({ HEAL_BELOW = 0.5, HEAL_AMOUNT = 40, HEAL_TIME = 3, HEAL_RANGE = 6 })

-- Shallow merge for top-level fields; `commands` merges one level deeper.
local function merge(base: AiConfig, overrides: { [string]: any }?): AiConfig
	local result = table.clone(base) :: any
	if overrides then
		for key, value in overrides do
			if key == "commands" then
				local commands = table.clone(result.commands)
				for commandKey, commandValue in value do
					commands[commandKey] = commandValue
				end
				result.commands = commands
			else
				result[key] = value
			end
		end
	end
	return result :: AiConfig
end

function AiRoles.resolve(
	role: Role,
	factionOverrides: { [string]: any }?,
	spawnOverrides: { [string]: any }?
): AiConfig
	return merge(merge(merge(DEFAULTS, factionOverrides), ROLES[role]), spawnOverrides)
end

return AiRoles
