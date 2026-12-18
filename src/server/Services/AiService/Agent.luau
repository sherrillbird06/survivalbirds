--!strict
-- One human NPC (brief §5.2): a state machine ticked by AiService at a
-- distance-based rate (think), plus a per-frame motor for aim, fire and peeks.
--   Idle     patrol / hold / follow the leader / medic heals
--   Alert    heard gunfire: investigate it (Aggressive) or take cover facing it
--   Combat   with cover: Moving -> Hidden <-> Peeking, repositioning when flanked
--            or after a few peeks; without cover (rushers): Exposed, closing to
--            preferred range and strafing while firing
--   Retreat  low health (or Passive and threatened): fall back to cover away from
--            the threat; still returns fire from there unless Passive
-- Melee fighters (config.melee) charge and cut instead of shooting; NPCs with a
-- throwable lob it at targets that went to ground, now and then.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local AiRoles = require(Shared.Config.AiRoles)
local CombatConfig = require(Shared.Config.Combat)
local Ballistics = require(Shared.Util.Ballistics)
local ThrowablesConfig = require(Shared.Config.Throwables)
local CombatService = require(script.Parent.Parent.CombatService)
local MeleeConfig = require(ReplicatedStorage.Shared.Config.Melee)
local AgentTypes = require(script.Parent.AgentTypes)
local Cover = require(script.Parent.Cover)
local Navigator = require(script.Parent.Navigator)
local Perception = require(script.Parent.Perception)
local NpcAnimator = require(script.Parent.NpcAnimator)
local EnemyAttack = require(ReplicatedStorage.Shared.Util.EnemyAttack)
local Clips = require(ReplicatedStorage.Shared.Config.Clips)
local Throwables = require(script.Parent.Throwables)

type Agent = AgentTypes.Agent

local MEMORY_SECONDS = 10 -- forget a target not seen or heard for this long
local COVER_RECHECK = 1.5
local COVER_SEARCH_RADIUS = 45
local PEEKS_BEFORE_REPOSITION = 3
local RUN_SPEED = 17
local WALK_SPEED = 9
local DIVE_SPEED = 30
local DIVE_TIME = 0.35
local AIM_TOLERANCE = math.rad(7)
local MAX_AIM_ERROR = 7 -- extra spread in degrees at accuracy 0
local MOVING_TARGET_ERROR = 0.08 -- extra degrees per stud/s of target speed, scaled by inaccuracy
local PATROL_PAUSE = 2
local FOLLOW_DISTANCE = 10
local MEDIC_SEARCH = 40
local CREATURE_BACKOFF_DISTANCE = 9
local CREATURE_BACKOFF_STEP = 10
local HIDING_BEFORE_THROW = 1.5 -- target out of sight this long draws a throw
local THROW_CHANCE = 0.12 -- otherwise, chance per decision while in range
local THROW_RETHINK = 2
local STRIKE_DELAY = 0.25 -- the blade lands mid-swing
local STUDIO = RunService:IsStudio()
local SEARCH_SECONDS = 16 -- how long it hunts around for someone it lost
local FLEE_HEADINGS = { 0, 35, -35, 70, -70, 110, -110 }
local FLEE_DISTANCE = 45 -- how far a broken, fleeing NPC runs when there's no cover
local SEARCH_SWEEP = 14 -- studs around the last sighting it checks

local Agent = {}

local function flat(vector: Vector3): Vector3?
	local horizontal = Vector3.new(vector.X, 0, vector.Z)
	return if horizontal.Magnitude > 1e-3 then horizontal.Unit else nil
end

local function between(rng: Random, range: { min: number, max: number }): number
	return rng:NextNumber(range.min, range.max)
end

local function flatDistance(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

local function setStance(agent: Agent, stance: string)
	if agent.stance ~= stance then
		agent.stance = stance
		agent.model:SetAttribute("Stance", stance)
	end
end

local function face(agent: Agent, direction: Vector3)
	local horizontal = flat(direction)
	if horizontal then
		agent.facing.CFrame = CFrame.lookAlong(Vector3.zero, horizontal)
	end
end

local function moveTo(agent: Agent, goal: Vector3, speed: number, onDone: ((boolean) -> ())?)
	agent.moveSpeed = speed
	if os.clock() >= agent.staggerUntil then
		agent.humanoid.WalkSpeed = speed
	end
	Navigator.moveTo(agent.mover, goal, onDone)
end

-- Keeps a destination inside the guard radius for Guard and Defensive agents.
local function leash(agent: Agent, goal: Vector3): Vector3
	local behavior = agent.config.behavior
	if behavior ~= "Guard" and behavior ~= "Defensive" then
		return goal
	end
	local offset = goal - agent.home
	local radius = agent.config.guardRadius
	return if offset.Magnitude > radius then agent.home + offset.Unit * radius else goal
end

-- Behaviour gate: may this agent start or keep fighting its current target?
local function mayEngage(agent: Agent, now: number): boolean
	local behavior = agent.config.behavior
	if behavior == "Aggressive" or behavior == "Guard" then
		return true
	elseif behavior == "Defensive" then
		local recentlyHit = now - agent.lastHitAt < 20
		local nearHome = agent.lastKnown ~= nil
			and (agent.lastKnown - agent.home).Magnitude <= agent.config.guardRadius * 2
		return recentlyHit or nearHome
	end
	return false -- Passive never starts a fight
end

local function releaseCover(agent: Agent)
	Cover.release(agent.cover, agent.model)
	agent.cover = nil
end

local function dive(agent: Agent, toward: Vector3)
	local direction = flat(toward - agent.root.Position)
	local attachment = agent.root:FindFirstChild("RootAttachment") :: Attachment?
	if direction == nil or attachment == nil then
		return
	end
	setStance(agent, "Crouch")
	local velocity = Instance.new("LinearVelocity")
	velocity.Attachment0 = attachment
	velocity.RelativeTo = Enum.ActuatorRelativeTo.World
	velocity.VelocityConstraintMode = Enum.VelocityConstraintMode.Plane
	velocity.PrimaryTangentAxis = Vector3.xAxis
	velocity.SecondaryTangentAxis = Vector3.zAxis
	velocity.PlaneVelocity = Vector2.new(direction.X, direction.Z) * DIVE_SPEED
	velocity.MaxForce = 60000
	velocity.Parent = agent.root
	task.delay(DIVE_TIME, function()
		velocity:Destroy()
	end)
end

local function arriveAtCover(agent: Agent, now: number)
	local cover = agent.cover
	if cover == nil then
		return
	end
	agent.phase = "Hidden"
	agent.phaseUntil = now + between(agent.rng, agent.config.coverTime) * 0.5
	setStance(agent, if cover.low then "Crouch" else "Stand")
	face(agent, cover.facing)
end

local function goToCover(agent: Agent, point: Cover.CoverPoint, now: number)
	releaseCover(agent)
	Cover.reserve(point, agent.model)
	agent.cover = point
	agent.phase = "Moving"
	agent.peeksLeft = PEEKS_BEFORE_REPOSITION
	agent.coverCheckAt = now + COVER_RECHECK
	setStance(agent, "Stand")

	local underFire = now - agent.lastHitAt < 1.5 or now < agent.suppressedUntil
	local distance = (point.position - agent.root.Position).Magnitude
	if agent.config.canDive and underFire and distance > 4 and distance < 14 then
		dive(agent, point.position)
	end
	moveTo(agent, point.position, RUN_SPEED, function()
		if agent.cover == point and agent.phase == "Moving" then
			arriveAtCover(agent, os.clock())
		end
	end)
end

local function startPeek(agent: Agent, now: number)
	local cover = agent.cover
	if cover == nil then
		return
	end
	agent.phase = "Peeking"
	agent.phaseUntil = now + between(agent.rng, agent.config.peekTime)
	agent.peeksLeft -= 1
	setStance(agent, "Stand")
	if cover.peek ~= Vector3.zero then
		agent.humanoid.WalkSpeed = WALK_SPEED
		agent.humanoid:MoveTo(Cover.peekPosition(cover))
	end
end

local function endPeek(agent: Agent, now: number)
	local cover = agent.cover
	if cover == nil then
		return
	end
	agent.phase = "Hidden"
	agent.phaseUntil = now + between(agent.rng, agent.config.coverTime)
	setStance(agent, if cover.low then "Crouch" else "Stand")
	if cover.peek ~= Vector3.zero then
		agent.humanoid:MoveTo(cover.position)
	end
end

local function findCover(agent: Agent, threatEye: Vector3, retreat: boolean): Cover.CoverPoint?
	local cfg = agent.config
	local flankSide: Vector3? = nil
	if cfg.commands.flank and not retreat then
		local away = flat(agent.root.Position - threatEye)
		if away then
			flankSide = Vector3.new(-away.Z, 0, away.X) * agent.flankSign
		end
	end
	local leashed = cfg.behavior == "Guard" or cfg.behavior == "Defensive"
	return Cover.find({
		agent = agent.model,
		from = agent.root.Position,
		threatEye = threatEye,
		maxDistance = COVER_SEARCH_RADIUS,
		preferredRange = cfg.preferredRange,
		flankSide = flankSide,
		retreat = retreat,
		home = if leashed then agent.home else nil,
		homeRadius = if leashed then cfg.guardRadius else nil,
	})
end

local fleeParams = RaycastParams.new()
fleeParams.FilterType = Enum.RaycastFilterType.Exclude
fleeParams.RespectCanCollide = true

-- Somewhere to run to, roughly away from the threat: the most open of a few headings, as far
-- as the way is clear (up to FLEE_DISTANCE), so the path isn't into a wall.
local function fleeGoal(agent: Agent, away: Vector3): Vector3?
	fleeParams.FilterDescendantsInstances = { agent.model }
	local origin = agent.root.Position
	local best: Vector3? = nil
	local bestReach = 8 -- not worth running less than this
	for _, angle in FLEE_HEADINGS do
		local direction = CFrame.Angles(0, math.rad(angle), 0):VectorToWorldSpace(away)
		local hit = Workspace:Raycast(origin, direction * FLEE_DISTANCE, fleeParams)
		local reach = if hit then (hit.Position - origin).Magnitude - 3 else FLEE_DISTANCE
		if reach > bestReach + 4 then -- prefer straighter-away headings unless clearly more open
			best, bestReach = origin + direction * reach, reach
		end
	end
	return best
end

-- Fighting in the open: close to preferred range, then strafe.
local function exposedThink(agent: Agent)
	agent.phase = "Exposed"
	setStance(agent, "Stand")
	local threat = agent.lastKnown
	if threat == nil then
		return
	end
	local offset = threat - agent.root.Position
	local toThreat = flat(offset)
	if toThreat == nil then
		return
	end
	local distance = Vector3.new(offset.X, 0, offset.Z).Magnitude
	local preferred = agent.config.preferredRange
	local slack = if agent.config.melee then 1 else 5 -- blades have to close all the way
	if not agent.targetVisible or distance > preferred + slack then
		local goal = threat - toThreat * math.min(preferred, distance)
		moveTo(agent, leash(agent, goal), RUN_SPEED)
	elseif not Navigator.isMoving(agent.mover) then
		local side = Vector3.new(-toThreat.Z, 0, toThreat.X) * agent.rng:NextNumber(-7, 7)
		moveTo(agent, leash(agent, agent.root.Position + side), RUN_SPEED * 0.7)
	end
end

-- Mutants charge rather than trade fire, so peeking from cover is pointless: plant your feet
-- and shoot, backing off when one gets too close.
local function holdAgainstCreature(agent: Agent, target: Model)
	releaseCover(agent)
	agent.phase = "Exposed"
	setStance(agent, "Stand")
	local root = target:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root == nil then
		return
	end
	local offset = agent.root.Position - root.Position
	local away = flat(offset)
	if away and offset.Magnitude < CREATURE_BACKOFF_DISTANCE then
		moveTo(agent, leash(agent, agent.root.Position + away * CREATURE_BACKOFF_STEP), RUN_SPEED)
	elseif Navigator.isMoving(agent.mover) then
		Navigator.stop(agent.mover)
	end
end

-- Lobs the throwable at a target that went to ground (or, now and then, any target in range).
local function maybeThrow(agent: Agent, now: number)
	local kind = agent.config.throwable
	local spot = agent.lastKnown
	if kind == nil or spot == nil or agent.target == nil or now < agent.throwReadyAt then
		return
	end
	local distance = (spot - agent.root.Position).Magnitude
	if distance < ThrowablesConfig.MIN_RANGE or distance > ThrowablesConfig.MAX_RANGE then
		return
	end
	local hiding = not agent.targetVisible and now - agent.lastSeenAt > HIDING_BEFORE_THROW
	if not hiding and agent.rng:NextNumber() > THROW_CHANCE then
		agent.throwReadyAt = now + THROW_RETHINK
		return
	end
	agent.throwReadyAt = now + agent.config.throwCooldown * agent.rng:NextNumber(0.8, 1.3)
	NpcAnimator.swing(agent.humanoid)
	local origin = agent.head.Position + agent.root.CFrame.LookVector * 2 + Vector3.yAxis
	Throwables.throw(kind, origin, spot - Vector3.yAxis * 2, agent.model, agent.faction)
end

local function combatThink(agent: Agent, now: number, retreating: boolean)
	local threatEye = agent.lastKnown
	if threatEye == nil then
		return
	end
	if not retreating then
		maybeThrow(agent, now)
	end
	local target = agent.target
	if target and target:GetAttribute("Creature") and not retreating then
		holdAgainstCreature(agent, target)
		return
	end
	if not agent.config.useCover then
		exposedThink(agent)
		return
	end

	local cover = agent.cover
	local needCover = cover == nil or (agent.phase ~= "Moving" and agent.peeksLeft <= 0)
	if cover and now >= agent.coverCheckAt then
		agent.coverCheckAt = now + COVER_RECHECK
		if not Cover.protects(cover, threatEye) then
			needCover = true -- flanked: this cover no longer hides us
		end
	end
	if needCover then
		local point = findCover(agent, threatEye, retreating)
		if point and point ~= cover then
			goToCover(agent, point, now)
			return
		end
		agent.peeksLeft = PEEKS_BEFORE_REPOSITION
		-- the best cover is the one it's already behind (say, on switching to a retreat): settle
		-- in rather than standing frozen between phases
		if point and point == cover and agent.phase == "None" then
			arriveAtCover(agent, now)
			return
		end
		if point == nil and (cover == nil or not Cover.protects(cover, threatEye)) then
			releaseCover(agent)
			-- nowhere to hide and the squad has broken: just run
			local fleeing = retreating
				and agent.config.breakFlee
				and agent.squad ~= nil
				and agent.squad.broken
			if fleeing then
				local away = flat(agent.root.Position - threatEye)
				-- a move already under way (to cover, say) may be stuck: running takes over from it
				if away and (agent.phase ~= "Fleeing" or not Navigator.isMoving(agent.mover)) then
					-- not leashed: a broken guard abandons its post
					local goal = fleeGoal(agent, away)
					if goal then
						agent.phase = "Fleeing"
						moveTo(agent, goal, RUN_SPEED)
					end
				end
				return
			end
			exposedThink(agent)
		end
	end
end

local function enterCombat(agent: Agent)
	agent.state = "Combat"
	agent.phase = "None"
	agent.peeksLeft = PEEKS_BEFORE_REPOSITION
	agent.flankSign = if agent.rng:NextNumber() < 0.5 then -1 else 1
	agent.coverCheckAt = 0
end

local function leaveCombat(agent: Agent, now: number)
	agent.state = "Idle"
	agent.phase = "None"
	agent.target = nil
	agent.targetVisible = false
	releaseCover(agent)
	Navigator.stop(agent.mover)
	setStance(agent, "Stand")
	-- lost them: go and look where they were last seen, sweeping the area, before giving up
	-- (a broken squad doesn't come looking)
	local broken = agent.squad ~= nil and agent.squad.broken
	if agent.lastKnown and agent.config.behavior ~= "Passive" and not broken then
		agent.investigate = agent.lastKnown
		agent.alertUntil = now + SEARCH_SECONDS
		agent.cautious = true
		agent.searching = true
	end
end

-- Medic: patch up the most hurt nearby squadmate.
local function medicThink(agent: Agent, now: number): boolean
	local squad = agent.squad
	if agent.role ~= "Medic" or squad == nil or now < agent.healReadyAt then
		return false
	end
	local medic = AiRoles.MEDIC
	local patient: Agent? = nil
	local lowest = medic.HEAL_BELOW
	for _, mate in squad.members do
		local fraction = mate.humanoid.Health / mate.humanoid.MaxHealth
		local distance = (mate.root.Position - agent.root.Position).Magnitude
		if mate ~= agent and mate.humanoid.Health > 0 and fraction < lowest and distance < MEDIC_SEARCH then
			lowest = fraction
			patient = mate
		end
	end
	if patient == nil then
		return false
	end
	if (patient.root.Position - agent.root.Position).Magnitude <= medic.HEAL_RANGE then
		Navigator.stop(agent.mover)
		setStance(agent, "Crouch")
		local humanoid = patient.humanoid
		humanoid.Health = math.min(humanoid.MaxHealth, humanoid.Health + medic.HEAL_AMOUNT)
		agent.healReadyAt = now + medic.HEAL_TIME
	else
		moveTo(agent, patient.root.Position, RUN_SPEED)
	end
	return true
end

local function idleThink(agent: Agent, now: number)
	agent.state = "Idle"
	if medicThink(agent, now) then
		return
	end
	local commands = agent.config.commands
	setStance(agent, if commands.lurk then "Crouch" else "Stand")
	local position = agent.root.Position
	if commands.hold then
		if flatDistance(commands.hold, position) > 4 and not Navigator.isMoving(agent.mover) then
			moveTo(agent, commands.hold, WALK_SPEED)
		end
	elseif commands.patrol and #commands.patrol > 0 then
		local waypoint = commands.patrol[agent.patrolIndex]
		if flatDistance(waypoint, position) < 3 then
			if agent.patrolWaitUntil == 0 then
				agent.patrolWaitUntil = now + PATROL_PAUSE
			elseif now >= agent.patrolWaitUntil then
				agent.patrolWaitUntil = 0
				agent.patrolIndex = agent.patrolIndex % #commands.patrol + 1
			end
		elseif not Navigator.isMoving(agent.mover) then
			moveTo(agent, waypoint, WALK_SPEED)
		end
	elseif commands.followLeader and agent.squad and agent.squad.leader and agent.squad.leader ~= agent then
		local leader = agent.squad.leader
		local offset = leader.root.Position - position
		if
			leader.humanoid.Health > 0
			and offset.Magnitude > FOLLOW_DISTANCE
			and not Navigator.isMoving(agent.mover)
		then
			moveTo(agent, leader.root.Position - offset.Unit * (FOLLOW_DISTANCE * 0.6), WALK_SPEED)
		end
	elseif flatDistance(agent.home, position) > 6 and not Navigator.isMoving(agent.mover) then
		moveTo(agent, agent.home, WALK_SPEED)
	end
end

-- Heard gunfire with nothing in sight: hunt it down, or get behind cover facing it.
local function alertThink(agent: Agent, now: number)
	agent.state = "Alert"
	local spot = agent.investigate
	if spot == nil then
		return
	end
	face(agent, spot - agent.root.Position)
	-- something half-seen or heard: walk up to it slowly, weapon raised (Passive just watches);
	-- searching for someone it lost, it sweeps from one spot nearby to the next
	if agent.cautious then
		if agent.config.behavior ~= "Passive" and not Navigator.isMoving(agent.mover) then
			if (spot - agent.root.Position).Magnitude > 6 then
				moveTo(agent, leash(agent, spot), WALK_SPEED * (if agent.searching then 0.8 else 0.6))
			elseif agent.searching then
				local angle = agent.rng:NextNumber(0, math.pi * 2)
				local radius = agent.rng:NextNumber(SEARCH_SWEEP * 0.5, SEARCH_SWEEP)
				agent.investigate = spot + Vector3.new(math.cos(angle), 0, math.sin(angle)) * radius
			end
		end
		return
	end
	if agent.config.behavior == "Aggressive" then
		if not Navigator.isMoving(agent.mover) and (spot - agent.root.Position).Magnitude > 8 then
			moveTo(agent, spot, RUN_SPEED * 0.7)
		end
	elseif agent.config.useCover and agent.cover == nil then
		local point = findCover(agent, spot, false)
		if point then
			goToCover(agent, point, now)
		end
	end
end

-- Brain tick. `candidates` are all living combatants; Perception keeps the hostile ones.
-- Studio only: what the brain is doing, readable from the command bar (QA).
local function debugState(agent: Agent, now: number)
	local target = agent.target
	local text = `{agent.state}/{agent.phase} target={if target then target.Name else "-"} seen={math.floor(
		now - agent.lastSeenAt
	)}s ago investigate={if agent.investigate and now < agent.alertUntil then "yes" else "no"}`
	if agent.model:GetAttribute("AiDebug") ~= text then
		agent.model:SetAttribute("AiDebug", text)
	end
end

function Agent.think(agent: Agent, now: number, candidates: { Model })
	Perception.update(agent, now, candidates)
	if STUDIO then
		debugState(agent, now)
	end
	local cfg = agent.config
	local threatened = agent.target ~= nil
		and agent.lastKnown ~= nil
		and now - agent.lastSeenAt < MEMORY_SECONDS

	if not threatened then
		if agent.state == "Combat" or agent.state == "Retreat" then
			leaveCombat(agent, now)
		end
		if agent.investigate and now < agent.alertUntil then
			alertThink(agent, now)
		else
			agent.investigate = nil
			agent.searching = false
			idleThink(agent, now)
		end
		return
	end
	agent.searching = false

	local health = agent.humanoid.Health / agent.humanoid.MaxHealth
	local broken = agent.squad ~= nil and agent.squad.broken
	local wantsRetreat = broken
		or (cfg.behavior == "Passive" and now - agent.lastHitAt < 20)
		or (cfg.retreatAt > 0 and health <= cfg.retreatAt)
	if wantsRetreat then
		if agent.state ~= "Retreat" then
			enterCombat(agent)
			agent.state = "Retreat"
			agent.peeksLeft = 0 -- find fallback cover right away
		end
		combatThink(agent, now, true)
	elseif mayEngage(agent, now) then
		if agent.state ~= "Combat" then
			enterCombat(agent)
		end
		combatThink(agent, now, false)
	else
		idleThink(agent, now)
	end
end

local function turnToward(current: Vector3, desired: Vector3, maxAngle: number): Vector3
	local angle = math.acos(math.clamp(current:Dot(desired), -1, 1))
	if angle <= maxAngle or angle < 1e-4 then
		return desired
	end
	local axis = current:Cross(desired)
	if axis.Magnitude < 1e-4 then
		return desired
	end
	return CFrame.fromAxisAngle(axis.Unit, maxAngle):VectorToWorldSpace(current).Unit
end

local function canDamage(agent: Agent): (Model) -> boolean
	return function(victim: Model): boolean
		return victim:GetAttribute("Faction") ~= agent.faction
	end
end

local function tryFire(agent: Agent, now: number, target: Model)
	if
		agent.reloading
		or now < agent.nextShotAt
		or now < agent.staggerUntil
		or now - agent.spottedAt < agent.config.reactionTime
	then
		return
	end
	local cfg = agent.config
	local point = Perception.aimPoint(target, agent.role == "Sniper")
	if point == nil then
		return
	end
	local eye = agent.head.Position
	local desired = (point - eye).Unit
	if math.acos(math.clamp(agent.aim:Dot(desired), -1, 1)) > AIM_TOLERANCE then
		return
	end
	if agent.burstLeft <= 0 then
		agent.burstLeft = agent.rng:NextInteger(cfg.burst.min, cfg.burst.max)
	end

	local def = agent.weapon
	local targetRoot = target:FindFirstChild("HumanoidRootPart") :: BasePart?
	local targetSpeed = if targetRoot then targetRoot.AssemblyLinearVelocity.Magnitude else 0
	local inaccuracy = 1 - cfg.accuracy
	local spread = def.spread.hip * 0.5
		+ inaccuracy * MAX_AIM_ERROR
		+ targetSpeed * MOVING_TARGET_ERROR * inaccuracy
	local direction = Ballistics.cone(agent.aim, spread, agent.rng)
	CombatService.fireFromNpc(agent.model, def, eye, direction, cfg.damageScale, canDamage(agent))

	agent.mag -= 1
	agent.burstLeft -= 1
	local cycle = 60 / def.rpm
	if def.fireMode == "Semi" then
		cycle = math.max(cycle, 0.28)
	end
	agent.nextShotAt = now
		+ (if agent.burstLeft <= 0 then cfg.shootDelay * agent.rng:NextNumber(0.8, 1.25) else cycle)
	if agent.mag <= 0 then
		agent.reloading = true
		agent.reloadDoneAt = now + def.reloadTime
		agent.burstLeft = 0
		agent.model:SetAttribute("Reloading", true)
	end
end

-- Melee: cut the target when it is within reach.
local function tryStrike(agent: Agent, now: number, target: Model)
	local melee = agent.config.melee
	local targetRoot = target:FindFirstChild("HumanoidRootPart") :: BasePart?
	if melee == nil or targetRoot == nil or now < agent.meleeReadyAt or now < agent.staggerUntil then
		return
	end
	if (targetRoot.Position - agent.root.Position).Magnitude > melee.reach then
		return
	end
	-- the tell first (Config/Melee TELLS): green, a cut you can parry; now and then red, a heavy
	-- blow that goes through a guard and has to be dodged
	local tells = MeleeConfig.TELLS
	local heavy = agent.rng:NextNumber() < tells.heavyChance
	local windup = if heavy then tells.heavyWindup else tells.windup
	agent.meleeReadyAt = now + melee.cooldown + windup
	agent.model:SetAttribute("TellKind", if heavy then "Dodge" else "Parry")
	agent.model:SetAttribute("TellAt", Workspace:GetServerTimeNow())
	local allowed = canDamage(agent)
	-- the attack's clip from the tell (Config/Clips NPC, Util/EnemyAttack): its HitStart lands on the
	-- wind-up's end, and the blow is taken once, at HitStart, only if the target is still in reach and
	-- in front; a clip that never sends the marker is resolved on time instead
	local clip = EnemyAttack.clipFor(melee.blade ~= false, heavy)
	local track = NpcAnimator.attack(agent.humanoid, clip, EnemyAttack.speedFor(clip, windup))
	local landed = false
	local function land()
		if landed then
			return
		end
		landed = true
		if os.clock() < agent.staggerUntil then
			if track then
				track:Stop(Clips.HIT_FADE) -- knocked off balance during the wind-up
			end
			return
		end
		if
			agent.humanoid.Health > 0
			and target.Parent
			and EnemyAttack.canHit(agent.root.CFrame, targetRoot.Position, melee.reach)
			and allowed(target)
		then
			agent.model:SetAttribute("Unblockable", if heavy then true else nil)
			CombatService.damage(
				target,
				melee.damage * (if heavy then tells.heavyDamage else 1),
				agent.model,
				"Machete",
				false
			)
			agent.model:SetAttribute("Unblockable", nil)
		end
	end
	if track then
		local marker = track:GetMarkerReachedSignal("HitStart"):Connect(land)
		task.delay(windup + EnemyAttack.MARKER_GRACE, function()
			marker:Disconnect()
			land()
		end)
	else
		task.delay(math.max(0, windup - STRIKE_DELAY), function()
			if agent.humanoid.Health > 0 and os.clock() >= agent.staggerUntil then
				NpcAnimator.swing(agent.humanoid)
			end
		end)
		task.delay(windup, land)
	end
end

-- Per-frame motor while a player is nearby: aim, fire, peek timing, reloads.
function Agent.step(agent: Agent, dt: number, now: number)
	if agent.reloading and now >= agent.reloadDoneAt then
		agent.reloading = false
		agent.mag = agent.weapon.magSize
		agent.model:SetAttribute("Reloading", nil)
	end
	if agent.staggerUntil > 0 and now >= agent.staggerUntil then
		agent.staggerUntil = 0
		if agent.moveSpeed > 0 then
			agent.humanoid.WalkSpeed = agent.moveSpeed
		end
	end

	local fighting = agent.state == "Combat" or agent.state == "Retreat"
	-- a broken squad that flees keeps its head down: no peeks, no shots
	local fled = agent.config.breakFlee and agent.squad ~= nil and agent.squad.broken
	local target = agent.target
	local lastKnown = agent.lastKnown
	local exposed = agent.phase == "Peeking" or agent.phase == "Exposed"
	-- weapon up in a fight, and while looking into something it half-saw: the tell to back off
	local aiming = (fighting and exposed and agent.targetVisible)
		or (agent.state == "Alert" and agent.investigate ~= nil)
	if aiming ~= agent.aimingSent then
		agent.aimingSent = aiming
		agent.model:SetAttribute("Aiming", aiming)
	end

	if fighting and lastKnown and (exposed or agent.phase == "Hidden") then
		local point = if target and agent.targetVisible then Perception.aimPoint(target) else lastKnown
		if point then
			local desired = (point - agent.head.Position).Unit
			agent.aim = turnToward(agent.aim, desired, math.rad(agent.config.aimSpeed) * dt)
			face(agent, agent.aim)
			local pitch = math.asin(math.clamp(agent.aim.Y, -1, 1))
			if math.abs(pitch - agent.pitchSent) > 0.05 then
				agent.pitchSent = pitch
				agent.model:SetAttribute("AimPitch", math.round(pitch * 100) / 100)
			end
		end
	elseif agent.humanoid.MoveDirection.Magnitude > 0.1 then
		face(agent, agent.humanoid.MoveDirection)
		agent.aim = agent.root.CFrame.LookVector
	end

	if not fighting then
		return
	end

	if agent.phase == "Hidden" then
		local ready = now >= agent.phaseUntil and now >= agent.suppressedUntil and not agent.reloading
		if ready and agent.config.behavior ~= "Passive" and not fled then
			startPeek(agent, now)
		end
	elseif agent.phase == "Peeking" then
		local justHit = now - agent.lastHitAt < 0.15
		if now >= agent.phaseUntil or justHit or agent.reloading then
			endPeek(agent, now)
		end
	end

	if exposed and target and agent.targetVisible and agent.config.behavior ~= "Passive" and not fled then
		if agent.config.melee then
			tryStrike(agent, now, target)
		else
			tryFire(agent, now, target)
		end
	end
end

-- A round hit it: the aim is knocked off and, for a moment, it can't fire; a heavy
-- hit also stops it running. Hits overlap rather than stack, so it can't be stunlocked.
function Agent.stagger(agent: Agent, now: number, power: number)
	local tuning = CombatConfig.STAGGER
	agent.staggerUntil = math.max(agent.staggerUntil, now + tuning.base + tuning.perPower * power)
	if agent.moveSpeed == 0 then
		agent.moveSpeed = agent.humanoid.WalkSpeed
	end
	if power >= tuning.slowPower then
		agent.humanoid.WalkSpeed = tuning.slowSpeed
	end
	local error = math.rad(tuning.aimError * power)
	local wobble = CFrame.Angles(agent.rng:NextNumber(-error, error), agent.rng:NextNumber(-error, error), 0)
	agent.aim = wobble:VectorToWorldSpace(agent.aim).Unit
end

function Agent.onDeath(agent: Agent)
	releaseCover(agent)
	Navigator.stop(agent.mover)
end

return Agent
