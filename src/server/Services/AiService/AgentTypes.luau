--!strict
-- Types shared by the AiService modules (kept apart to avoid circular requires).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AiRoles = require(ReplicatedStorage.Shared.Config.AiRoles)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local Cover = require(script.Parent.Cover)
local Navigator = require(script.Parent.Navigator)

export type State = "Idle" | "Alert" | "Combat" | "Retreat"
export type Phase = "None" | "Moving" | "Hidden" | "Peeking" | "Exposed" | "Fleeing" -- a broken squad running for it

export type Squad = {
	members: { Agent },
	leader: Agent?,
	onWiped: (() -> ())?,
	size: number, -- how many it started with (morale counts the losses)
	broken: boolean, -- lost too many: the rest fall back or run (AiConfig.breakAt)
}

export type Agent = {
	model: Model,
	humanoid: Humanoid,
	root: BasePart,
	head: BasePart,
	facing: AlignOrientation,
	mover: Navigator.Mover,
	config: AiRoles.AiConfig,
	weapon: Weapons.WeaponDef,
	faction: string,
	role: AiRoles.Role,
	squad: Squad?,
	home: Vector3,
	rng: Random,

	state: State,
	phase: Phase,
	phaseUntil: number,
	stance: string,
	pitchSent: number,

	-- perception
	target: Model?,
	targetVisible: boolean,
	lastKnown: Vector3?, -- target aim point when last seen or heard
	lastSeenAt: number,
	spottedAt: number, -- start of the current stretch of visibility (reaction time)
	investigate: Vector3?,
	searching: boolean, -- lost its target: sweeping around where it was last seen
	cautious: boolean, -- investigating something half-seen or heard, not gunfire: walk up to it, weapon raised
	awareness: { [Model]: number }, -- 0..1 per body it has seen or heard (Config/Stealth)
	perceivedAt: number,
	awareSent: number, -- the Aware attribute last written
	alertUntil: number,
	lastHitAt: number,
	staggerUntil: number, -- hit hard: can't fire or run until then
	moveSpeed: number, -- the speed it means to move at, once it recovers
	aimingSent: boolean,
	lastAttacker: Model?,
	suppressedUntil: number,

	-- cover
	cover: Cover.CoverPoint?,
	coverCheckAt: number,
	peeksLeft: number,
	flankSign: number,

	-- weapon
	aim: Vector3, -- current aim direction (unit), turned at aimSpeed
	mag: number,
	reloading: boolean,
	reloadDoneAt: number,
	burstLeft: number,
	nextShotAt: number,
	throwReadyAt: number,
	meleeReadyAt: number,

	-- idle behaviour
	patrolIndex: number,
	patrolWaitUntil: number,
	healReadyAt: number,

	-- scheduling
	nextThinkAt: number,
	active: boolean,
}

return nil
