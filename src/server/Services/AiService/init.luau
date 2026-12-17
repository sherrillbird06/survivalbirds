--!strict
-- Human NPC AI (brief §5.2): spawning, squads, and scheduling. Each agent's
-- brain ticks at a rate set by its distance to the nearest player, and its
-- per-frame motor only runs while a player is within ACTIVE_RANGE, so idle
-- parts of the map cost almost nothing.
--
--   AiService.spawn({ faction = "Scavengers", role = "Flanker", position = p,
--       config = { accuracy = 0.8, commands = { patrol = { a, b } } } })
--   AiService.spawnSquad({ faction = "Scavengers", origin = p, roles = { ... } })

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local AiRoles = require(Shared.Config.AiRoles)
local CombatConfig = require(Shared.Config.Combat)
local GuardConfig = require(Shared.Config.Guard)
local Factions = require(Shared.Config.Factions)
local Weapons = require(Shared.Config.Weapons)
local CombatService = require(script.Parent.CombatService)
local GuardService = require(script.Parent.GuardService)

local Agent = require(script.Agent)
local AgentTypes = require(script.AgentTypes)
local Cover = require(script.Cover)
local Navigator = require(script.Navigator)
local NpcFactory = require(script.NpcFactory)
local Perception = require(script.Perception)
local Hostility = require(script.Parent.Parent.Util.Hostility)

type Agent = AgentTypes.Agent
type Squad = AgentTypes.Squad

export type SpawnSpec = {
	faction: string,
	role: AiRoles.Role,
	position: Vector3,
	config: { [string]: any }?, -- per-spawn overrides of any AiConfig field
	squad: Squad?,
}

export type SquadSpec = {
	faction: string,
	origin: Vector3,
	roles: { AiRoles.Role },
	config: { [string]: any }?, -- overrides shared by every member
	spacing: number?,
	onWiped: (() -> ())?,
}

local ACTIVE_RANGE = 400

-- Brain tick interval by distance to the nearest player.
local function thinkInterval(distance: number): number
	if distance < 60 then
		return 0.1
	elseif distance < 150 then
		return 0.2
	elseif distance < ACTIVE_RANGE then
		return 0.5
	end
	return 2
end

local agents: { [Model]: Agent } = {}
local npcFolder = Instance.new("Folder")
npcFolder.Name = "NPCs"
local coverFolder = Instance.new("Folder")
coverFolder.Name = "CoverPoints"

local AiService = { priority = 60 }

function AiService.getAgent(model: Model): Agent?
	return agents[model]
end

local function removeFromSquad(agent: Agent)
	local squad = agent.squad
	if squad == nil then
		return
	end
	local index = table.find(squad.members, agent)
	if index then
		table.remove(squad.members, index)
	end
	if squad.leader == agent then
		squad.leader = squad.members[1]
	end
	-- morale (AiConfig.breakAt): lose enough of the squad and the rest break off
	local breakAt = agent.config.breakAt
	if
		not squad.broken
		and breakAt > 0
		and squad.size > 1
		and #squad.members > 0
		and (squad.size - #squad.members) / squad.size >= breakAt
	then
		squad.broken = true
		for _, mate in squad.members do
			mate.peeksLeft = 0 -- find fallback cover at once
		end
	end
	if #squad.members == 0 and squad.onWiped then
		squad.onWiped()
	end
end

function AiService.spawn(spec: SpawnSpec): Agent?
	local faction = Factions.get(spec.faction)
	if faction == nil then
		warn(`[AiService] unknown faction {spec.faction}`)
		return nil
	end
	local config = AiRoles.resolve(spec.role, faction.ai, spec.config)
	local weapon = Weapons.get(config.weapon)
	if weapon == nil then
		warn(`[AiService] unknown weapon {config.weapon}`)
		return nil
	end

	local rng = Random.new()
	local body = NpcFactory.build(faction, spec.role, weapon, config.melee, spec.position, npcFolder, rng)
	local agent: Agent = {
		model = body.model,
		humanoid = body.humanoid,
		root = body.root,
		head = body.head,
		facing = body.facing,
		mover = Navigator.new(body.humanoid, body.root),
		config = config,
		weapon = weapon,
		faction = faction.id,
		role = spec.role,
		squad = spec.squad,
		home = config.commands.hold or spec.position,
		rng = rng,
		state = "Idle",
		phase = "None",
		phaseUntil = 0,
		stance = "Stand",
		pitchSent = 0,
		target = nil,
		targetVisible = false,
		lastKnown = nil,
		lastSeenAt = -math.huge,
		spottedAt = 0,
		investigate = nil,
		alertUntil = 0,
		awareness = {},
		cautious = false,
		searching = false,
		perceivedAt = 0,
		awareSent = 0,
		lastHitAt = -math.huge,
		staggerUntil = 0,
		moveSpeed = 0,
		aimingSent = false,
		lastAttacker = nil,
		suppressedUntil = 0,
		cover = nil,
		coverCheckAt = 0,
		peeksLeft = 0,
		flankSign = 1,
		aim = body.root.CFrame.LookVector,
		mag = weapon.magSize,
		reloading = false,
		reloadDoneAt = 0,
		burstLeft = 0,
		nextShotAt = 0,
		throwReadyAt = 0,
		meleeReadyAt = 0,
		patrolIndex = 1,
		patrolWaitUntil = 0,
		healReadyAt = 0,
		nextThinkAt = 0,
		active = false,
	}
	agents[body.model] = agent
	if spec.squad then
		table.insert(spec.squad.members, agent)
		spec.squad.leader = spec.squad.leader or agent
	end

	body.humanoid.Died:Once(function()
		if os.clock() - agent.lastHitAt > 1 then
			local position = body.root.Position
			warn(
				`[AiService] {body.model.Name} died without combat damage at {position} (speed {body.root.AssemblyLinearVelocity.Magnitude})`
			)
		end
		agents[body.model] = nil
		Agent.onDeath(agent)
		removeFromSquad(agent)
	end)
	return agent
end

-- Removes a squad quietly (its area emptied of players): no death, no loot, no credit, no onWiped.
function AiService.despawnSquad(squad: Squad)
	squad.onWiped = nil
	for _, agent in table.clone(squad.members) do
		agents[agent.model] = nil
		Agent.onDeath(agent)
		agent.model:Destroy()
	end
	table.clear(squad.members)
	squad.leader = nil
end

-- Spawns one agent per role in a loose line around `origin`, sharing a squad.
function AiService.spawnSquad(spec: SquadSpec): Squad
	local squad: Squad = { members = {}, leader = nil, onWiped = spec.onWiped, size = 0, broken = false }
	local spacing = spec.spacing or 5
	for index, role in spec.roles do
		local offset = Vector3.new((index - (#spec.roles + 1) / 2) * spacing, 0, 0)
		AiService.spawn({
			faction = spec.faction,
			role = role :: AiRoles.Role,
			position = spec.origin + offset,
			config = spec.config,
			squad = squad,
		})
	end
	squad.size = #squad.members
	return squad
end

-- Living player characters: AI runs at full rate only near players.
local function playerCharacters(): { Model }
	local targets = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		if character and Perception.isAlive(character) then
			table.insert(targets, character)
		end
	end
	return targets
end

local function nearestDistance(position: Vector3, targets: { Model }): number
	local nearest = math.huge
	for _, target in targets do
		local root = target:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root then
			nearest = math.min(nearest, (root.Position - position).Magnitude)
		end
	end
	return nearest
end

function AiService.start()
	npcFolder.Parent = Workspace
	coverFolder.Parent = Workspace

	-- Cover raycasts ignore every combatant: bodies are never cover.
	local function refreshFilter()
		Cover.setWorldFilter(CollectionService:GetTagged(CombatConfig.COMBATANT_TAG))
	end
	CollectionService:GetInstanceAddedSignal(CombatConfig.COMBATANT_TAG):Connect(refreshFilter)
	CollectionService:GetInstanceRemovedSignal(CombatConfig.COMBATANT_TAG):Connect(refreshFilter)
	refreshFilter()
	Cover.start(coverFolder)

	CombatService.Damaged:Connect(function(victim: Model, attacker: Model?)
		local agent = agents[victim]
		if agent then
			local now = os.clock()
			Perception.hit(agent, attacker, now)
			local power = victim:GetAttribute("HitPower")
			Agent.stagger(agent, now, if type(power) == "number" then power else 0.2)
		end
	end)
	-- a parried cut leaves the NPC reeling: no swings, no shots until it recovers
	GuardService.Parried:Connect(function(_defender: Model, attacker: Model?)
		local agent = if attacker then agents[attacker] else nil
		if agent then
			agent.staggerUntil = math.max(agent.staggerUntil, os.clock() + GuardConfig.PARRY_STUN)
		end
	end)
	CombatService.ShotHeard:Connect(function(shooter: Model, origin: Vector3, endPoint: Vector3)
		local now = os.clock()
		for _, agent in agents do
			if agent.active then
				Perception.hear(agent, shooter, origin, endPoint, now)
			end
		end
	end)

	local function profiledAi(dt: number)
		local now = os.clock()
		local players = playerCharacters()
		local combatants = Hostility.living() -- Perception keeps only the ones hostile to each agent
		for _, agent in agents do
			if now >= agent.nextThinkAt then
				local distance = nearestDistance(agent.root.Position, players)
				agent.active = distance < ACTIVE_RANGE
				agent.nextThinkAt = now + thinkInterval(distance)
				Agent.think(agent, now, combatants)
			end
			if agent.active then
				Agent.step(agent, dt, now)
			end
		end
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Ai")
		profiledAi(dt)
		debug.profileend()
	end)
end

return AiService
