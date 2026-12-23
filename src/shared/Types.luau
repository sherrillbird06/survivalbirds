--!strict
-- Shared type definitions. Anything that crosses the client/server boundary
-- (remote payloads, the profile schema) is declared here so both sides agree.

export type Stance = "Stand" | "Crouch" | "Prone"

export type Currency = {
	scrip: number,
	credits: number,
}

-- One owned item. `id` is a server-generated GUID so items can't be duplicated;
-- `itemId` names its Config.Items template. Stackables carry `count` and no rolls.
export type ItemInstance = {
	id: string,
	itemId: string,
	rarity: string,
	level: number, -- gear score
	rolls: { [string]: number }, -- stat id -> value
	talent: string?,
	count: number?,
	contaminated: boolean?, -- found in the Contested Zone; unusable until extracted (Config/Pvp)
	loaded: number?, -- a gun's rounds in its magazine: they stay in it, saved, and left with it on death
	condition: number?, -- wear on a gun or a mask, 0..1 (nil: new) (Config/Upkeep)
	jammed: boolean?, -- a gun that jammed and hasn't been cleared
	issued: boolean?, -- the respawn kit: can't be looted, sold, traded or stashed; gone on death
}

-- Totals from equipped gear (weapon rolls apply only while that weapon is in hand).
export type PlayerStats = {
	armor: number,
	health: number,
	weaponDamage: number,
	headshotDamage: number,
	creatureDamage: number,
	reloadSpeed: number,
	carry: number,
	radResist: number, -- share of radiation dose clothing keeps out (Config/Wearables caps it)
	concealment: number, -- share by which clothing slows enemies spotting you (capped)
	talents: { string },
	brands: { [string]: number }, -- pieces worn per brand
}

export type InventorySnapshot = {
	inventory: { ItemInstance },
	stash: { ItemInstance },
	equipped: { [string]: string }, -- slot -> item id
	seen: { [string]: boolean }, -- item ids ever owned (Profile.seen)
	weight: number,
	maxWeight: number,
	stats: PlayerStats,
	atStash: boolean,
}

export type InventoryActionKind = "Equip" | "Unequip" | "Store" | "Take" | "Discard" | "Use"

export type InventoryAction = {
	action: InventoryActionKind,
	itemId: string,
}

-- A personal loot drop, sent only to the player who earned it.
export type LootDrop = {
	id: string,
	itemId: string?, -- what it is, for its model on the ground (Config/Pickups)
	position: Vector3,
	label: string,
	rarity: string,
	count: number, -- items in the drop
	contaminated: boolean?,
	public: boolean?, -- anyone can pick it up (lost by a dead player, or put down by a living one)
}

export type Notice = {
	text: string,
	kind: "Loot" | "Info" | "Warning" | "Quest",
	rarity: string?,
}

-- One survivor. `appearance` is cosmetic only (Config/Appearance, transmog);
-- `equipped` maps stat-gear slot -> item id. `created` is set by the creator.
export type CharacterSlot = {
	appearance: { [string]: string | number },
	equipped: { [string]: string },
	created: boolean,
}

export type QuestProgress = { [string]: number }

-- One accepted quest. Objectives run in order; `stage` past the last one means
-- ready to turn in.
export type QuestState = {
	stage: number, -- index of the current objective
	count: number, -- progress on the current objective
	acceptedAt: number, -- os.time()
}

export type Quests = {
	active: { [string]: QuestState },
	completed: { [string]: number }, -- questId -> os.time() of the last completion
	season: { week: number, progress: QuestProgress },
}

-- A game event quests count (brief §4.1). `fields` are matched against an
-- objective's filter, e.g. { faction = "Scavengers", zone = "ScavCamp" }.
export type QuestEventType =
	"EnemyKilled"
	| "PlayerKilled"
	| "ZoneEntered"
	| "Interacted"
	| "ItemCollected"
	| "Delivered"
	| "EventCompleted"

export type QuestEvent = {
	type: QuestEventType,
	count: number?, -- default 1 (item stacks count per unit)
	fields: { [string]: string },
}

export type QuestSnapshot = {
	active: { [string]: QuestState },
	completed: { [string]: number },
	pvp: boolean, -- whether PvP quests can be offered
}

export type QuestActionKind = "Accept" | "Abandon" | "TurnIn"

export type QuestAction = {
	action: QuestActionKind,
	questId: string,
}

-- A world activity's progress, sent to players in or near it for the event banner.
export type ActivityState = {
	id: string,
	title: string,
	text: string, -- "WAVE 2 / 3", "CAPTURED"
	state: "Active" | "Completed" | "Failed",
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
	cameraShake: number, -- 0..1: the view punch, a shot's shake and other camera shake (never the aim)
	vibration: boolean, -- gamepad rumble when firing
}

-- The places the world is split into (Config/Areas): the Undercroft hub and three surface areas.
-- "Hub" | "North" | "Suburbs" | "SouthEast" (kept a plain string: Luau can't key maps by a union)
export type AreaId = string

-- Where a player left the game on the surface; `area` is missing on spots saved before the split.
export type Logout = { x: number, y: number, z: number, area: AreaId? }

-- A trip the server sent a player on (TravelService): written before the teleport, read by the
-- server they arrive in (Util/Travel.arrival). Never taken from the client.
export type TravelRecord = { area: AreaId, gate: string?, at: number }

-- client -> server: the area (and station) a player picked on the Undercroft platform's board.
export type BoardRequest = { area: AreaId, gate: string? }

-- server -> riders: a train or gate group waiting to leave (`leavesAt` in server time; 0 clears it).
export type DepartureState = { label: string, leavesAt: number, riders: number }

-- Where an expedition stands between sessions (Config/Expedition, ExpeditionService).
export type Expedition = {
	doleAt: number, -- os.time() of the last pistol handed to a survivor with none
	logout: Logout?, -- left the game here, on the surface
	combatLogged: boolean?, -- left mid-fight: the pack was dropped where they stood
	travel: TravelRecord?, -- on the way to another place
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
	grants: { [string]: boolean }, -- one-time grants already given (starter kit, event rewards)
	filterSeconds: number, -- clean air left in the filter in the mask (Config/Radiation)
	expedition: Expedition,
	seen: { [string]: boolean }, -- item ids ever owned (the inventory's NEW tag)
	kitDue: boolean, -- the issued kit goes out at the next spawn (new survivor, or after a death)
}

-- The slice of the profile replicated to the owning client.
export type PublicProfile = {
	appearance: { [string]: string | number },
	created: boolean, -- always true now that nothing is picked in a creator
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
	reloadTime: number, -- seconds, after the player's reload speed bonuses
	jammed: boolean?, -- the gun's jammed: R clears it (Config/Upkeep)
	condition: number?, -- the gun's condition, 0..1
}

export type HitConfirm = {
	position: Vector3,
	damage: number,
	headshot: boolean,
	killed: boolean,
	targetName: string,
	targetIsPlayer: boolean,
	victim: Model?, -- the body it struck
	landed: boolean, -- false when it passed through: mid-roll, or just spawned
	critical: boolean, -- a melee critical attack (Config/Melee)
}

-- The season manhunt as this player sees it (brief §4.2; Config/Season).
export type SeasonSnapshot = {
	week: number, -- latest unlocked week
	progress: QuestProgress, -- Config.Season objective / scout / hvt keys
}

-- The owning player's flashlight (brief §5.4), for the HUD's battery tag.
export type FlashlightState = { on: boolean, battery: number, max: number }

-- The owning player's PvP state (brief §6), for the HUD.
export type PvpState = {
	rogue: boolean,
	rogueEndsAt: number, -- Workspace:GetServerTimeNow() when rogue status lapses
	bounty: number,
	contested: boolean, -- inside the Contested Zone
	safe: boolean, -- inside a safe zone
	contaminated: number, -- contaminated items carried
	contaminatedLimit: number,
}

-- One extraction landing, sent to every player whenever any landing changes.
export type ExtractionState = {
	id: string,
	name: string,
	position: Vector3,
	state: "Idle" | "Inbound" | "Waiting" | "Cooldown",
	endsAt: number, -- Workspace:GetServerTimeNow() when the current state ends (0 when idle)
}

-- Look pitch and lean, so other clients can pose this character's upper body.
export type AimState = {
	pitch: number,
	lean: number,
	aiming: boolean,
	watch: boolean, -- reading the watch on the left wrist
}

-- This player was hit: for the screen edge, the direction arc and the camera jolt.
export type DamageTaken = {
	power: number, -- 0..1
	from: Vector3?, -- where it came from
}

-- Player-to-player trading in the Undercroft (TradeService).
export type TradeAction = {
	action: "Request" | "Accept" | "Decline" | "Cancel" | "Ready" | "Offer" | "Remove",
	target: number?, -- Request: the other player's UserId
	itemId: string?, -- Offer / Remove: an item instance in your pack
	count: number?, -- Offer: how many of a stack
	ready: boolean?,
}
export type TradeLine = { id: string, name: string, rarity: string, count: number }
export type TradeEvent = {
	kind: string, -- "Request" | "State" | "Done" | "Cancelled"
	partner: string?,
	reason: string?,
	mine: { TradeLine }?,
	theirs: { TradeLine }?,
	myReady: boolean?,
	theirReady: boolean?,
}

-- Buying from or selling to an Undercroft trader (Config/Traders).
export type TraderAction = {
	traderId: string,
	action: "Buy" | "Sell",
	index: number?, -- the offer bought (Buy)
	itemId: string?, -- the item instance sold (Sell)
	count: number?, -- how many of a stack sold
}

-- Another combatant's shot (player or NPC), for tracers and impacts.
-- Past Combat.SHOT_SIGHT_RANGE it's only heard: no shooter, no end point, and a rough origin.
export type ShotReplication = {
	shooter: Model?,
	weaponId: string,
	origin: Vector3,
	endPoint: Vector3,
	hitCharacter: boolean,
	victim: Model?, -- the body a blow really landed on (melee)
}

-- client -> server: open (true) or shut (false) a gate the player's hand just reached (GateService)
export type GateSwing = {
	gate: Model,
	open: boolean,
}

return nil
