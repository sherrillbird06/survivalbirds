--!strict
-- Shared type definitions. Anything that crosses the client/server boundary
-- (remote payloads, the profile schema) is declared here so both sides agree.

export type Stance = "Stand" | "Crouch" | "Prone"

export type Currency = {
	scrip: number,
	credits: number,
}

-- Filled out in M4 (loot). `id` is a server-generated GUID so items can't be duplicated.
export type ItemInstance = {
	id: string,
	itemId: string,
	rarity: string,
	level: number,
	rolls: { [string]: number },
}

-- Filled out in M7 (customizer). Appearance is cosmetic only; `equipped` maps slot -> item id.
export type CharacterSlot = {
	appearance: { [string]: string | number },
	equipped: { [string]: string },
}

export type QuestProgress = { [string]: number }

export type Quests = {
	active: { [string]: QuestProgress },
	completed: { [string]: number }, -- questId -> os.time() of completion
	season: { week: number, progress: QuestProgress },
}

export type RogueStatus = {
	active: boolean,
	bounty: number,
	expiresAt: number,
}

export type Settings = {
	mouseSensitivity: number,
	aimSensitivity: number,
	fieldOfView: number,
	rightShoulder: boolean,
	toggleAim: boolean,
	toggleCrouch: boolean,
}

-- Persistent player profile (brief §10). Bump via Migrations, never by editing in place.
export type Profile = {
	version: number,
	level: number,
	xp: number,
	skills: { [string]: number }, -- skill id (Config.Game.SKILLS) -> skill xp
	currency: Currency,
	characters: { CharacterSlot },
	stash: { ItemInstance },
	inventory: { ItemInstance },
	blueprints: { string },
	quests: Quests,
	faction: string, -- "" = unaligned
	crewId: string, -- "" = no crew
	rogueStatus: RogueStatus,
	settings: Settings,
}

-- The slice of the profile replicated to the owning client.
export type PublicProfile = {
	level: number,
	xp: number,
	skills: { [string]: number },
	currency: Currency,
	faction: string,
	rogueStatus: RogueStatus,
	settings: Settings,
}

-- Partial settings update sent by the client; every key is checked against Config.Settings.RULES.
export type SettingsPatch = { [string]: number | boolean }

-- One fired round as the client saw it. The server re-checks every field.
export type ShotPayload = {
	weaponId: string,
	origin: Vector3,
	direction: Vector3,
	endPoint: Vector3, -- where the client's ray stopped (hit point or max range)
	hitPart: BasePart?, -- what the client's ray hit, if anything
}

export type AmmoState = {
	weaponId: string,
	mag: number,
	reserve: number,
	reloading: boolean,
}

export type HitConfirm = {
	position: Vector3,
	damage: number,
	headshot: boolean,
	killed: boolean,
	targetName: string,
	targetIsPlayer: boolean,
}

-- Look pitch and lean, so other clients can pose this character's upper body.
export type AimState = {
	pitch: number,
	lean: number,
}

-- Another combatant's shot (player or NPC), for tracers and impacts.
export type ShotReplication = {
	shooter: Model,
	weaponId: string,
	origin: Vector3,
	endPoint: Vector3,
	hitCharacter: boolean,
}

return nil
