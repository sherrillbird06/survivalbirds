--!strict
-- What an NPC knows: sight (range, view cone and line of sight to the target's
-- stance-adjusted body; crouched and prone targets are spotted from closer),
-- hearing (gunshots in range, and near misses that reveal the shooter's
-- direction), being hit, and squadmates sharing what they see.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Ballistics = require(ReplicatedStorage.Shared.Util.Ballistics)
local CombatService = require(script.Parent.Parent.CombatService)
local AgentTypes = require(script.Parent.AgentTypes)
local Hostility = require(script.Parent.Parent.Parent.Util.Hostility)

type Agent = AgentTypes.Agent

local FEEL_RADIUS = 10 -- always notices targets this close, view cone or not
local NEAR_MISS = 4 -- a round passing this close counts as being shot at
local SUPPRESS_SECONDS = 1.4
local ALERT_SECONDS = 12
local STANCE_SIGHT: { [string]: number } = { Stand = 1, Crouch = 0.7, Prone = 0.4 }
local STANCE_HEIGHT: { [string]: number } = { Stand = 1.1, Crouch = 0.1, Prone = -1.7 }
local STICKINESS = 10 -- studs of preference for the current target, so targets don't flicker
local ATTACKER_PRIORITY = 40 -- studs of preference for whoever hit us recently
local ATTACKER_MEMORY = 6

local Perception = {}

local function stanceOf(model: Model): string
	local stance = model:GetAttribute("Stance")
	return if type(stance) == "string" and STANCE_HEIGHT[stance] then stance else "Stand"
end

-- Where to shoot at `target`: chest height for its stance, or the head when `head` is set.
function Perception.aimPoint(target: Model, head: boolean?): Vector3?
	local root = target:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root == nil then
		return nil
	end
	if target:GetAttribute("Creature") then
		local skull = target:FindFirstChild("Head")
		return if head
				and skull
				and skull:IsA("BasePart")
			then skull.Position
			else root.Position + Vector3.yAxis * 0.3
	end
	local height = STANCE_HEIGHT[stanceOf(target)] + (if head then 0.6 else 0)
	return root.Position + Vector3.yAxis * height
end

function Perception.isAlive(model: Model?): boolean
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0 and model ~= nil and model.Parent ~= nil
end

function Perception.canSee(agent: Agent, target: Model): boolean
	local point = Perception.aimPoint(target)
	if point == nil then
		return false
	end
	local eye = agent.head.Position
	local offset = point - eye
	local distance = offset.Magnitude
	if distance > agent.config.sightRange * STANCE_SIGHT[stanceOf(target)] then
		return false
	end
	if distance > FEEL_RADIUS then
		local cone = math.cos(math.rad(agent.config.fieldOfView / 2))
		if agent.root.CFrame.LookVector:Dot(offset.Unit) < cone then
			return false
		end
	end
	return CombatService.lineOfSight(eye, point)
end

-- Tells squadmates without a target about this agent's target.
local function share(agent: Agent, now: number)
	local squad = agent.squad
	if squad == nil or agent.target == nil then
		return
	end
	for _, mate in squad.members do
		if mate ~= agent and mate.target == nil then
			mate.target = agent.target
			mate.lastKnown = agent.lastKnown
			mate.lastSeenAt = now - 1
		end
	end
end

-- Refreshes target, visibility and memory. `candidates` are hostile models in the world.
function Perception.update(agent: Agent, now: number, candidates: { Model })
	if agent.target and not Perception.isAlive(agent.target) then
		agent.target = nil
		agent.targetVisible = false
	end

	-- Pick the most pressing visible threat, not just "the player": nearest wins, with a
	-- preference for whoever just hit us and a little stickiness to the current target.
	local ranked: { { model: Model, score: number } } = {}
	for _, candidate in candidates do
		local root = candidate:FindFirstChild("HumanoidRootPart") :: BasePart?
		if
			root
			and candidate ~= agent.model
			and Hostility.hostile(agent.faction, Hostility.sideOf(candidate))
		then
			local distance = (root.Position - agent.root.Position).Magnitude
			if distance <= agent.config.sightRange then
				local score = distance
				if candidate == agent.target then
					score -= STICKINESS
				end
				if candidate == agent.lastAttacker and now - agent.lastHitAt < ATTACKER_MEMORY then
					score -= ATTACKER_PRIORITY
				end
				table.insert(ranked, { model = candidate, score = score })
			end
		end
	end
	table.sort(ranked, function(a, b)
		return a.score < b.score
	end)
	local visibleTarget: Model? = nil
	for _, entry in ranked do
		if Perception.canSee(agent, entry.model) then
			visibleTarget = entry.model
			break
		end
	end

	if visibleTarget then
		if not agent.targetVisible or agent.target ~= visibleTarget then
			agent.spottedAt = now
		end
		local isNew = agent.target ~= visibleTarget
		agent.target = visibleTarget
		agent.targetVisible = true
		agent.lastKnown = Perception.aimPoint(visibleTarget)
		agent.lastSeenAt = now
		agent.investigate = nil
		if isNew then
			share(agent, now)
		end
	else
		agent.targetVisible = false
	end
end

-- A round was fired somewhere: alert on sound, and treat near misses as being shot at.
function Perception.hear(agent: Agent, shooter: Model, origin: Vector3, endPoint: Vector3, now: number)
	if shooter == agent.model or not Hostility.hostile(agent.faction, Hostility.sideOf(shooter)) then
		return
	end
	local direction = endPoint - origin
	local nearMiss = direction.Magnitude > 0.1
		and Ballistics.distanceFromRay(origin, direction.Unit, agent.head.Position) < NEAR_MISS
		and (agent.head.Position - origin).Magnitude <= direction.Magnitude + NEAR_MISS
	if nearMiss then
		agent.suppressedUntil = now + SUPPRESS_SECONDS
		if agent.target == nil or not agent.targetVisible then
			agent.target = shooter
			agent.lastKnown = origin
			agent.lastSeenAt = now
			share(agent, now)
		end
	elseif agent.target == nil and (origin - agent.root.Position).Magnitude <= agent.config.hearingRange then
		agent.investigate = origin
		agent.alertUntil = now + ALERT_SECONDS
	end
end

-- This agent took damage from `attacker` (nil for environmental damage).
function Perception.hit(agent: Agent, attacker: Model?, now: number)
	agent.lastHitAt = now
	agent.suppressedUntil = now + SUPPRESS_SECONDS
	if
		attacker
		and attacker ~= agent.model
		and Hostility.hostile(agent.faction, Hostility.sideOf(attacker))
	then
		agent.lastAttacker = attacker
		local point = Perception.aimPoint(attacker)
		if point and (agent.target == nil or not agent.targetVisible) then
			agent.target = attacker
			agent.lastKnown = point
			agent.lastSeenAt = now
		end
		share(agent, now)
	end
end

return Perception
