--!strict
-- Mutated creatures (brief §5.3), starting with the Ashjaw pack hunter. A pack
-- shares one brain: it wanders near home until any member sees or hears prey;
-- the first to spot it howls, pulling in other packs within howlRadius. The pack
-- then spreads into a slowly rotating circle around the target, and members take
-- turns lunging (at most maxAttackers at once) before dropping back into the
-- circle. Badly hurt members break off and flee.
--
--   CreatureService.spawnPack({ creature = "PackHunter", origin = p, size = 5 })

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Creatures = require(ReplicatedStorage.Shared.Config.Creatures)
local WorldClock = require(ReplicatedStorage.Shared.Util.WorldClock)
local CombatService = require(script.Parent.CombatService)
local Navigator = require(script.Parent.AiService.Navigator)
local CreatureFactory = require(script.CreatureFactory)
local Hostility = require(script.Parent.Parent.Util.Hostility)

type Def = Creatures.CreatureDef
type HunterState = "Wander" | "Circle" | "Lunge" | "Recover" | "Flee"

type Hunter = {
	model: Model,
	humanoid: Humanoid,
	root: BasePart,
	head: BasePart,
	mover: Navigator.Mover,
	skinned: boolean, -- imported mesh animated by clients; false for the greybox
	state: HunterState,
	stateUntil: number,
	nextLungeAt: number,
	wanderAt: number,
	bit: boolean,
	lastHitAt: number,
}

export type Pack = {
	def: Def,
	members: { Hunter },
	home: Vector3,
	target: Model?,
	lastSeenAt: number,
	orbit: number,
	rng: Random,
	nextThinkAt: number,
	onWiped: (() -> ())?,
}

export type PackSpec = {
	creature: string,
	origin: Vector3,
	size: number?,
	onWiped: (() -> ())?,
}

local THINK_INTERVAL = 0.2
local IDLE_THINK_INTERVAL = 2
local WAKE_RANGE = 400 -- packs with no player this close think rarely
local MEMORY_SECONDS = 8
local HEARING_RANGE = 150
local CHASE_FACTOR = 2.5 -- beyond circleRadius * this, path straight to the target
local FLEE_DISTANCE = 45
local FLEE_ANGLES = { 0, 45, -45, 90, -90 }
local BODY_LIFETIME = 8
local BITE_HEIGHT = 3.5 -- max vertical gap between jaw and target root for a bite to land
local STICKINESS = 12 -- studs of preference for the current prey, so the pack doesn't flip-flop

local packs: { Pack } = {}
local hunterPack: { [Model]: Pack } = {}
local folder = Instance.new("Folder")
folder.Name = "Creatures"

local CreatureService = { priority = 65 }

local function alive(model: Model?): boolean
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0 and model ~= nil and model.Parent ~= nil
end

local function rootOf(model: Model): BasePart?
	return model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function flat(vector: Vector3): Vector3?
	local horizontal = Vector3.new(vector.X, 0, vector.Z)
	return if horizontal.Magnitude > 1e-3 then horizontal.Unit else nil
end

-- True at night (brief §5.4: creatures dominate the dark).
function CreatureService.isNight(): boolean
	return WorldClock.isNight()
end

-- One-shot clip for clients' CreatureAnimator (attack, howl, hit, death).
local function action(hunter: Hunter, clip: string)
	hunter.model:SetAttribute("ActionClip", clip)
	hunter.model:SetAttribute("ActionAt", os.clock())
end

local function canSee(def: Def, hunter: Hunter, target: Model): boolean
	local root = rootOf(target)
	local range = def.sightRange * (if WorldClock.isNight() then def.nightSight else 1)
	if root == nil or (root.Position - hunter.root.Position).Magnitude > range then
		return false
	end
	return CombatService.lineOfSight(hunter.head.Position, root.Position + Vector3.yAxis)
end

local function setTarget(pack: Pack, target: Model, now: number)
	pack.target = target
	pack.lastSeenAt = now
end

-- The spotter howls; packs within earshot join the hunt on the same target.
local function howl(pack: Pack, hunter: Hunter, target: Model, now: number)
	action(hunter, "Howl")
	for _, other in packs do
		local leader = other.members[1]
		if other ~= pack and other.target == nil and leader then
			if (leader.root.Position - hunter.root.Position).Magnitude <= pack.def.howlRadius then
				setTarget(other, target, now)
			end
		end
	end
end

local function startLunge(pack: Pack, hunter: Hunter, targetRoot: BasePart, now: number)
	local def = pack.def
	local direction = flat(targetRoot.Position - hunter.root.Position)
	local attachment = hunter.root:FindFirstChild("LungeAttachment") :: Attachment?
	if direction == nil or attachment == nil then
		return
	end
	hunter.state = "Lunge"
	hunter.stateUntil = now + def.lungeTime
	hunter.bit = false
	Navigator.stop(hunter.mover)
	hunter.root.CFrame = CFrame.lookAlong(hunter.root.Position, direction)
	hunter.humanoid.Jump = true

	local velocity = Instance.new("LinearVelocity")
	velocity.Attachment0 = attachment
	velocity.RelativeTo = Enum.ActuatorRelativeTo.World
	velocity.VelocityConstraintMode = Enum.VelocityConstraintMode.Plane
	velocity.PrimaryTangentAxis = Vector3.xAxis
	velocity.SecondaryTangentAxis = Vector3.zAxis
	velocity.PlaneVelocity = Vector2.new(direction.X, direction.Z) * def.lungeSpeed
	velocity.MaxForce = 40000
	velocity.Parent = hunter.root
	task.delay(def.lungeTime, function()
		velocity:Destroy()
	end)
	action(hunter, "AttackBite")
end

local function wander(pack: Pack, hunter: Hunter, now: number)
	if hunter.state ~= "Wander" then
		hunter.state = "Wander"
		hunter.wanderAt = 0
	end
	if now >= hunter.wanderAt then
		hunter.wanderAt = now + pack.rng:NextNumber(4, 8)
		local angle = pack.rng:NextNumber(0, math.pi * 2)
		local radius = pack.rng:NextNumber(0, pack.def.wanderRadius)
		hunter.humanoid.WalkSpeed = pack.def.walkSpeed
		Navigator.moveTo(hunter.mover, pack.home + Vector3.new(math.cos(angle), 0, math.sin(angle)) * radius)
	end
end

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Exclude

-- Somewhere to run that has ground under it: straight away from the threat if possible,
-- otherwise angled away, otherwise back home.
local function fleeGoal(pack: Pack, hunter: Hunter, away: Vector3): Vector3
	groundParams.FilterDescendantsInstances = { hunter.model }
	for _, angle in FLEE_ANGLES do
		local direction = CFrame.Angles(0, math.rad(angle), 0):VectorToWorldSpace(away)
		local goal = hunter.root.Position + direction * FLEE_DISTANCE
		if Workspace:Raycast(goal + Vector3.yAxis * 10, Vector3.yAxis * -30, groundParams) then
			return goal
		end
	end
	return pack.home
end

local function think(pack: Pack, now: number, candidates: { Model })
	local def = pack.def
	if pack.target and not alive(pack.target) then
		pack.target = nil
	end

	-- Prey is any human the pack can see (players and faction NPCs alike): the nearest one to
	-- any member wins, with some stickiness so the pack commits to a kill.
	local best: Model? = nil
	local bestScore = math.huge
	local spotter: Hunter? = nil
	for _, candidate in candidates do
		local root = rootOf(candidate)
		if root and Hostility.hostile(Hostility.CREATURES, Hostility.sideOf(candidate)) then
			for _, hunter in pack.members do
				local score = (root.Position - hunter.root.Position).Magnitude
					- (if candidate == pack.target then STICKINESS else 0)
				if score < bestScore and canSee(def, hunter, candidate) then
					best, bestScore, spotter = candidate, score, hunter
				end
			end
		end
	end
	if best and spotter then
		if pack.target == nil then
			howl(pack, spotter, best, now)
		end
		setTarget(pack, best, now)
	end
	if pack.target and now - pack.lastSeenAt > MEMORY_SECONDS then
		pack.target = nil
	end

	local target = pack.target
	local targetRoot = target and rootOf(target)
	if targetRoot == nil then
		for _, hunter in pack.members do
			wander(pack, hunter, now)
		end
		return
	end

	pack.orbit += def.circleSpeed * THINK_INTERVAL
	local attacking = 0
	for _, hunter in pack.members do
		if hunter.state == "Lunge" then
			attacking += 1
		end
	end

	for index, hunter in pack.members do
		local offset = targetRoot.Position - hunter.root.Position
		local distance = offset.Magnitude
		local health = hunter.humanoid.Health / hunter.humanoid.MaxHealth

		if health <= def.fleeAt then
			if hunter.state ~= "Flee" then
				hunter.state = "Flee"
				hunter.humanoid.WalkSpeed = def.runSpeed
				Navigator.moveTo(hunter.mover, fleeGoal(pack, hunter, flat(-offset) or Vector3.xAxis))
			end
		elseif hunter.state == "Lunge" or (hunter.state == "Recover" and now < hunter.stateUntil) then
			continue
		else
			hunter.state = "Circle"
			hunter.humanoid.WalkSpeed = def.runSpeed * 0.75
			if distance > def.circleRadius * CHASE_FACTOR then
				if not Navigator.isMoving(hunter.mover) then
					Navigator.moveTo(hunter.mover, targetRoot.Position)
				end
			else
				local angle = pack.orbit + (index - 1) * math.pi * 2 / #pack.members
				local slot = targetRoot.Position
					+ Vector3.new(math.cos(angle), 0, math.sin(angle)) * def.circleRadius
				Navigator.stop(hunter.mover)
				hunter.humanoid:MoveTo(slot)
			end

			local ready = now >= hunter.nextLungeAt and attacking < def.maxAttackers
			if
				ready
				and distance <= def.lungeRange
				and CombatService.lineOfSight(hunter.head.Position, targetRoot.Position)
			then
				startLunge(pack, hunter, targetRoot, now)
				attacking += 1
			end
		end
	end
end

-- Per-frame: bite contact during lunges, then recovery.
local function step(pack: Pack, now: number)
	local def = pack.def
	local target = pack.target
	local targetRoot = target and rootOf(target)
	for _, hunter in pack.members do
		if hunter.root.Parent == nil and hunter.humanoid.Health > 0 then
			hunter.humanoid.Health = 0 -- fell out of the world; let the normal death path clean up
		end
		if hunter.state == "Lunge" then
			-- Reach is horizontal; the height window covers a target crouching or standing tall.
			local reach = targetRoot and targetRoot.Position - hunter.head.Position
			if
				not hunter.bit
				and target
				and reach
				and Vector3.new(reach.X, 0, reach.Z).Magnitude <= def.biteRange
				and math.abs(reach.Y) <= BITE_HEIGHT
			then
				hunter.bit = true
				CombatService.damage(target, def.biteDamage, hunter.model, `{def.id}Bite`, false)
			end
			if now >= hunter.stateUntil then
				hunter.state = "Recover"
				hunter.stateUntil = now + def.recoverTime
				hunter.nextLungeAt = now + pack.rng:NextNumber(def.lungeCooldown.min, def.lungeCooldown.max)
			end
		end
	end
end

local function removeHunter(pack: Pack, hunter: Hunter)
	local index = table.find(pack.members, hunter)
	if index then
		table.remove(pack.members, index)
	end
	hunterPack[hunter.model] = nil
	if #pack.members == 0 then
		local packIndex = table.find(packs, pack)
		if packIndex then
			table.remove(packs, packIndex)
		end
		if pack.onWiped then
			pack.onWiped()
		end
	end
end

-- Removes a pack quietly (its area emptied of players): no death, no loot, no onWiped.
function CreatureService.despawnPack(pack: Pack)
	pack.onWiped = nil
	for _, hunter in table.clone(pack.members) do
		hunterPack[hunter.model] = nil
		Navigator.stop(hunter.mover)
		hunter.model:Destroy()
	end
	table.clear(pack.members)
	local index = table.find(packs, pack)
	if index then
		table.remove(packs, index)
	end
end

function CreatureService.spawnPack(spec: PackSpec): Pack?
	local def = Creatures.get(spec.creature)
	if def == nil then
		warn(`[CreatureService] unknown creature {spec.creature}`)
		return nil
	end
	local rng = Random.new()
	local pack: Pack = {
		def = def,
		members = {},
		home = spec.origin,
		target = nil,
		lastSeenAt = -math.huge,
		orbit = rng:NextNumber(0, math.pi * 2),
		rng = rng,
		nextThinkAt = 0,
		onWiped = spec.onWiped,
	}
	local size = spec.size or rng:NextInteger(def.packSize.min, def.packSize.max)
	for i = 1, size do
		local angle = i / size * math.pi * 2
		local body = CreatureFactory.build(
			def,
			spec.origin + Vector3.new(math.cos(angle), 0, math.sin(angle)) * 4,
			folder
		)
		local attachment = Instance.new("Attachment")
		attachment.Name = "LungeAttachment"
		attachment.Parent = body.root
		local hunter: Hunter = {
			model = body.model,
			humanoid = body.humanoid,
			root = body.root,
			head = body.head,
			mover = Navigator.new(body.humanoid, body.root),
			skinned = body.skinned,
			state = "Wander",
			stateUntil = 0,
			nextLungeAt = 0,
			wanderAt = rng:NextNumber(0, 3),
			bit = false,
			lastHitAt = -math.huge,
		}
		table.insert(pack.members, hunter)
		hunterPack[body.model] = pack
		body.humanoid.Died:Once(function()
			if os.clock() - hunter.lastHitAt > 1 then
				warn(`[CreatureService] {body.model.Name} died without combat damage at {body.root.Position}`)
			end
			action(hunter, if rng:NextNumber() < 0.5 then "DeathSide" else "DeathForward")
			Navigator.stop(hunter.mover)
			removeHunter(pack, hunter)
			if not hunter.skinned then
				hunter.root.CFrame *= CFrame.Angles(0, 0, math.rad(80)) -- the greybox has no death clip; tip it over
			end
			task.delay(BODY_LIFETIME, function()
				body.model:Destroy()
			end)
		end)
	end
	table.insert(packs, pack)
	return pack
end

-- Living player characters: packs think at full rate only near players.
local function playerCharacters(): { Model }
	local characters = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		if character and alive(character) then
			table.insert(characters, character)
		end
	end
	return characters
end

local function nearestDistance(position: Vector3, targets: { Model }): number
	local nearest = math.huge
	for _, target in targets do
		local root = rootOf(target)
		if root then
			nearest = math.min(nearest, (root.Position - position).Magnitude)
		end
	end
	return nearest
end

function CreatureService.start()
	folder.Parent = Workspace

	-- Hit: the whole pack turns on the attacker.
	CombatService.Damaged:Connect(function(victim: Model, attacker: Model?)
		local pack = hunterPack[victim]
		if pack == nil then
			return
		end
		for _, hunter in pack.members do
			if hunter.model == victim then
				hunter.lastHitAt = os.clock()
				if hunter.state ~= "Lunge" and hunter.humanoid.Health > 0 then
					action(hunter, "HitReact")
				end
			end
		end
		if attacker and Hostility.hostile(Hostility.CREATURES, Hostility.sideOf(attacker)) then
			setTarget(pack, attacker, os.clock())
		end
	end)

	-- Gunfire draws nearby idle packs toward the shooter.
	CombatService.ShotHeard:Connect(function(shooter: Model, origin: Vector3)
		if not Hostility.hostile(Hostility.CREATURES, Hostility.sideOf(shooter)) then
			return
		end
		local now = os.clock()
		for _, pack in packs do
			local leader = pack.members[1]
			if
				pack.target == nil
				and leader
				and (leader.root.Position - origin).Magnitude <= HEARING_RANGE
			then
				setTarget(pack, shooter, now - MEMORY_SECONDS / 2)
			end
		end
	end)

	RunService.Heartbeat:Connect(function()
		local now = os.clock()
		local players = playerCharacters()
		local combatants = Hostility.living() -- think() keeps the humans
		for _, pack in packs do
			if now >= pack.nextThinkAt then
				local leader = pack.members[1]
				local awake = pack.target ~= nil
					or (leader ~= nil and nearestDistance(leader.root.Position, players) < WAKE_RANGE)
				pack.nextThinkAt = now + (if awake then THINK_INTERVAL else IDLE_THINK_INTERVAL)
				think(pack, now, combatants)
			end
			step(pack, now)
		end
	end)
end

return CreatureService
