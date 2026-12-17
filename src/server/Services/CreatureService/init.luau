--!strict
-- Mutated creatures (brief §5.3). A group (pack) shares one brain: it wanders
-- near home until any member sees or hears prey; the first to spot it may call
-- (howlRadius), pulling in other groups. What members do next depends on the
-- creature's brain (Config/Creatures):
--   Pack     spread into a slowly rotating circle and take turns lunging (at most
--            maxAttackers at once), dropping back into the circle between bites
--   Stalker  hang back out of the prey's sight, behind it, and lunge only when its
--            back is turned (or it comes close), then fall back again
--   Brute    plod straight in and slam whatever is in front of it; charge from range
--   Burrower lie buried until prey walks over its spot, burst out beside it, fight
--            like a pack, and dig down again after a while (or once badly hurt) to
--            resurface somewhere else
-- Light-shy creatures recoil from flashlight beams and take extra damage while
-- lit. Badly hurt members break off and flee.
--
--   CreatureService.spawnPack({ creature = "PackHunter", origin = p, size = 5 })

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Creatures = require(ReplicatedStorage.Shared.Config.Creatures)
local FlashlightConfig = require(ReplicatedStorage.Shared.Config.Flashlight)
local WorldClock = require(ReplicatedStorage.Shared.Util.WorldClock)
local Stealth = require(ReplicatedStorage.Shared.Config.Stealth)
local CombatService = require(script.Parent.CombatService)
local Navigator = require(script.Parent.AiService.Navigator)
local CreatureFactory = require(script.CreatureFactory)
local Hostility = require(script.Parent.Parent.Util.Hostility)

type Def = Creatures.CreatureDef
type HunterState = "Wander" | "Circle" | "Lunge" | "Recover" | "Flee" | "Slam" | "Shy" | "Buried" | "Dazed"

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
	flankSign: number, -- Stalker: which side of the prey's back it prefers
	-- Burrower
	spot: Vector3, -- ground point it's buried under
	digging: boolean, -- playing BurrowIn; buries when the clip ends
	surfacedAt: number,
	nextEmergeAt: number,
	hurtDig: boolean, -- has already dug away once from low health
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
	-- awareness of each body seen or heard, 0..1 (Config/Stealth); full = the hunt is on
	awareness: { [Model]: number },
	perceivedAt: number,
	-- half-noticed: the pack drifts toward it to look
	glimpse: Vector3?,
	glimpseUntil: number,
	awareSent: number,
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
local CHARGE_OVERRUN = 14 -- studs a brute's charge carries on past where the prey stood
local CHARGE_MAX_TIME = 1.6
local LUNGE_ACCELERATION = 900 -- studs/s² a lunge's push can give the body
local CRASH_REACH = 1.6 -- studs ahead of a charging brute that count as running into a wall
local HEARING_RANGE = 150
local CHASE_FACTOR = 2.5 -- beyond circleRadius * this, path straight to the target
local FLEE_DISTANCE = 45
local FLEE_ANGLES = { 0, 45, -45, 90, -90 }
local BODY_LIFETIME = 8
local BITE_HEIGHT = 3.5 -- max vertical gap between the body (root to head) and target root for a bite to land
local STICKINESS = 12 -- studs of preference for the current prey, so the pack doesn't flip-flop
local STALK_ANGLE = math.rad(40) -- off the prey's back
local UNSEEN_DOT = 0.3 -- prey facing further away than this from the stalker counts as not looking
local STALK_CLOSE = 8 -- a stalker this close strikes regardless
local BRUTE_CHARGE_MIN = 12 -- closer than this a brute slams instead of charging
local BURY_DEPTH = 12 -- studs under the ground (or the metro floor) while buried
local EMERGE_TIME = 0.9 -- BurrowOut before it fights
local DIG_TIME = 1.1 -- BurrowIn before it's gone
local BURST_RADIUS = 4.5 -- bursting out hurts anyone this close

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

-- The spotter calls; groups within earshot join the hunt on the same target.
local function howl(pack: Pack, hunter: Hunter, target: Model, now: number)
	if pack.def.callClip then
		action(hunter, pack.def.callClip)
	end
	if pack.def.howlRadius <= 0 then
		return
	end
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
	-- a brute's charge doesn't stop where the prey stood: it runs on past, into whatever's behind
	local duration = def.lungeTime
	if def.brain == "Brute" then
		local distance = (targetRoot.Position - hunter.root.Position).Magnitude
		duration = math.min(CHARGE_MAX_TIME, (distance + CHARGE_OVERRUN) / def.lungeSpeed)
	end
	hunter.state = "Lunge"
	hunter.stateUntil = now + duration
	-- a bite can be parried or blocked: the green tell
	hunter.model:SetAttribute("TellKind", "Parry")
	hunter.model:SetAttribute("TellAt", Workspace:GetServerTimeNow())
	hunter.bit = false
	Navigator.stop(hunter.mover)
	hunter.root.CFrame = CFrame.lookAlong(hunter.root.Position, direction)
	if def.brain == "Brute" then
		-- a heavy body stays on the ground: its own legs drive the charge (a walking Humanoid
		-- otherwise brakes the push down to its walk speed)
		hunter.humanoid.WalkSpeed = def.lungeSpeed
		hunter.humanoid:Move(direction)
	else
		hunter.humanoid.Jump = true
	end

	local velocity = Instance.new("LinearVelocity")
	velocity.Attachment0 = attachment
	velocity.RelativeTo = Enum.ActuatorRelativeTo.World
	velocity.VelocityConstraintMode = Enum.VelocityConstraintMode.Plane
	velocity.PrimaryTangentAxis = Vector3.xAxis
	velocity.SecondaryTangentAxis = Vector3.zAxis
	velocity.PlaneVelocity = Vector2.new(direction.X, direction.Z) * def.lungeSpeed
	-- enough to carry a heavy body (a Shellback) at full charge speed, not just a light one
	velocity.MaxForce = math.max(40000, hunter.root.AssemblyMass * LUNGE_ACCELERATION)
	velocity.Parent = hunter.root
	task.delay(duration, function()
		velocity:Destroy()
	end)
	action(hunter, def.attackClip)
end

-- The player character whose flashlight beam covers `position`, if any.
local function litBy(position: Vector3): Model?
	local cone = math.cos(math.rad(FlashlightConfig.HALF_ANGLE))
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local head = character and character:FindFirstChild("Head") :: BasePart?
		if character and head and character:GetAttribute("Flashlight") == true then
			local offset = position - head.Position
			local distance = offset.Magnitude
			if
				distance > 0.5
				and distance <= FlashlightConfig.RANGE
				and head.CFrame.LookVector:Dot(offset.Unit) >= cone
				and CombatService.lineOfSight(head.Position, position)
			then
				return character
			end
		end
	end
	return nil
end

-- Caught in a beam: recoil, back off into the dark, and stay soft while lit.
local function shy(pack: Pack, hunter: Hunter, now: number): boolean
	local source = litBy(hunter.root.Position)
	hunter.model:SetAttribute("DamageTaken", if source then Creatures.LIT_DAMAGE else nil)
	if source == nil then
		return hunter.state == "Shy" and now < hunter.stateUntil
	end
	if hunter.state ~= "Shy" or now >= hunter.stateUntil then
		action(hunter, "Recoil")
	end
	hunter.state = "Shy"
	hunter.stateUntil = now + Creatures.SHY_TIME
	local sourceRoot = rootOf(source)
	local away = if sourceRoot then flat(hunter.root.Position - sourceRoot.Position) else nil
	hunter.humanoid.WalkSpeed = pack.def.runSpeed
	Navigator.moveTo(hunter.mover, hunter.root.Position + (away or Vector3.xAxis) * 25)
	return true
end

-- Stalker: keep to a spot behind the prey; strike when it isn't looking.
local function stalk(
	pack: Pack,
	hunter: Hunter,
	targetRoot: BasePart,
	now: number,
	attacking: number
): boolean
	local def = pack.def
	local look = flat(targetRoot.CFrame.LookVector) or Vector3.zAxis
	local behind = CFrame.Angles(0, STALK_ANGLE * hunter.flankSign, 0):VectorToWorldSpace(-look)
	local slot = targetRoot.Position + behind * def.circleRadius
	local offset = hunter.root.Position - targetRoot.Position
	local distance = offset.Magnitude
	hunter.state = "Circle"
	hunter.humanoid.WalkSpeed = def.runSpeed * 0.7
	if (hunter.root.Position - slot).Magnitude > 4 and not Navigator.isMoving(hunter.mover) then
		Navigator.moveTo(hunter.mover, slot)
	end
	local toStalker = flat(offset)
	local unseen = toStalker == nil or look:Dot(toStalker) < UNSEEN_DOT
	local ready = now >= hunter.nextLungeAt and attacking < def.maxAttackers
	if
		ready
		and distance <= def.lungeRange
		and (unseen or distance < STALK_CLOSE)
		and CombatService.lineOfSight(hunter.head.Position, targetRoot.Position)
	then
		startLunge(pack, hunter, targetRoot, now)
		return true
	end
	return false
end

-- Brute: walk in and slam up close; charge when the prey keeps its distance.
local function bully(
	pack: Pack,
	hunter: Hunter,
	targetRoot: BasePart,
	now: number,
	attacking: number
): boolean
	local def = pack.def
	local slam = def.slam
	local distance = (targetRoot.Position - hunter.root.Position).Magnitude
	local ready = now >= hunter.nextLungeAt and attacking < def.maxAttackers
	local sees = CombatService.lineOfSight(hunter.head.Position, targetRoot.Position)
	hunter.state = "Circle"
	if slam and distance <= slam.range and now >= hunter.stateUntil then
		local direction = flat(targetRoot.Position - hunter.root.Position)
		if direction then
			hunter.root.CFrame = CFrame.lookAlong(hunter.root.Position, direction)
		end
		Navigator.stop(hunter.mover)
		hunter.state = "Slam"
		hunter.stateUntil = now + slam.windup
		-- a slam goes through any guard: the red tell, dodge it
		hunter.model:SetAttribute("TellKind", "Dodge")
		hunter.model:SetAttribute("TellAt", Workspace:GetServerTimeNow())
		action(hunter, "AttackSlam")
		return true
	end
	if ready and sees and distance >= BRUTE_CHARGE_MIN and distance <= def.lungeRange then
		startLunge(pack, hunter, targetRoot, now)
		return true
	end
	hunter.humanoid.WalkSpeed = def.walkSpeed
	if not Navigator.isMoving(hunter.mover) then
		Navigator.moveTo(hunter.mover, targetRoot.Position)
	end
	return false
end

-- The slam lands: everything hostile in front of the brute within the radius.
local function landSlam(pack: Pack, hunter: Hunter)
	local slam = pack.def.slam
	if slam == nil then
		return
	end
	local center = hunter.root.Position + hunter.root.CFrame.LookVector * (slam.radius * 0.6)
	for _, model in Hostility.living() do
		local root = rootOf(model)
		if
			root
			and model ~= hunter.model
			and Hostility.hostile(Hostility.CREATURES, Hostility.sideOf(model))
			and (root.Position - center).Magnitude <= slam.radius
		then
			hunter.model:SetAttribute("Unblockable", true)
			CombatService.damage(model, slam.damage, hunter.model, `{pack.def.id}Slam`, false)
			hunter.model:SetAttribute("Unblockable", nil)
		end
	end
end

local function dust(position: Vector3)
	local part = Instance.new("Part")
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part.Size = Vector3.one
	part.CFrame = CFrame.new(position)
	local emitter = Instance.new("ParticleEmitter")
	emitter.Texture = "rbxasset://textures/particles/smoke_main.dds"
	emitter.Color = ColorSequence.new(Color3.fromRGB(120, 108, 92))
	emitter.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 2), NumberSequenceKeypoint.new(1, 6) })
	emitter.Transparency =
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.3), NumberSequenceKeypoint.new(1, 1) })
	emitter.Lifetime = NumberRange.new(1, 1.8)
	emitter.Speed = NumberRange.new(6, 14)
	emitter.SpreadAngle = Vector2.new(60, 60)
	emitter.Acceleration = Vector3.new(0, -8, 0)
	emitter.Rate = 0
	emitter.Parent = part
	part.Parent = folder
	emitter:Emit(30)
	Debris:AddItem(part, 3)
end

local burrowParams = RaycastParams.new()
burrowParams.FilterType = Enum.RaycastFilterType.Exclude

local function groundUnder(position: Vector3, ignore: { Instance }): Vector3?
	burrowParams.FilterDescendantsInstances = ignore
	local hit = Workspace:Raycast(position + Vector3.yAxis * 6, Vector3.yAxis * -14, burrowParams)
	return if hit then hit.Position else nil
end

-- Out of sight under `at` (a ground point), anchored, waiting.
local function bury(hunter: Hunter, at: Vector3)
	hunter.state = "Buried"
	hunter.digging = false
	hunter.spot = at
	Navigator.stop(hunter.mover)
	hunter.root.Anchored = true
	hunter.root.CFrame = CFrame.new(at - Vector3.yAxis * BURY_DEPTH)
end

-- Bursts out of the ground beside the prey.
local function surface(pack: Pack, hunter: Hunter, targetRoot: BasePart, now: number)
	local def = pack.def
	local burrow = def.burrow :: Creatures.Burrow
	local angle = pack.rng:NextNumber(0, math.pi * 2)
	local beside = targetRoot.Position
		+ Vector3.new(math.cos(angle), 0, math.sin(angle)) * pack.rng:NextNumber(4, 6)
	local target = targetRoot.Parent :: Model
	local ground = groundUnder(beside, { hunter.model, target })
	if ground == nil then
		return
	end
	local facing = flat(targetRoot.Position - ground) or Vector3.zAxis
	hunter.root.CFrame =
		CFrame.lookAlong(ground + Vector3.yAxis * (def.hipHeight + def.rootSize.Y / 2), facing)
	hunter.root.Anchored = false
	pcall(function()
		hunter.root:SetNetworkOwner(nil)
	end)
	hunter.state = "Recover"
	hunter.stateUntil = now + EMERGE_TIME
	hunter.surfacedAt = now
	hunter.nextLungeAt = now + EMERGE_TIME + 0.4
	action(hunter, "BurrowOut")
	dust(ground)
	for _, model in Hostility.living() do
		local root = rootOf(model)
		if
			root
			and Hostility.hostile(Hostility.CREATURES, Hostility.sideOf(model))
			and (root.Position - ground).Magnitude <= BURST_RADIUS
		then
			CombatService.damage(model, burrow.emergeDamage, hunter.model, `{def.id}Burst`, false)
		end
	end
	setTarget(pack, target, now)
end

-- Burrower decisions; true when it handled this member (buried, digging, or starting to dig).
local function burrowThink(pack: Pack, hunter: Hunter, now: number, candidates: { Model }): boolean
	local burrow = pack.def.burrow
	if burrow == nil then
		return false
	elseif hunter.digging then
		return true
	elseif hunter.state == "Buried" then
		if now < hunter.nextEmergeAt then
			return true
		end
		-- it feels prey walking over its spot; it doesn't need to see it
		local best: BasePart? = nil
		local bestDistance = burrow.ambushRange
		for _, model in candidates do
			local root = rootOf(model)
			if
				root
				and model:GetAttribute("Creature") == nil
				and alive(model)
				and Hostility.hostile(Hostility.CREATURES, Hostility.sideOf(model))
			then
				local distance = (root.Position - hunter.spot).Magnitude
				if distance < bestDistance then
					best, bestDistance = root, distance
				end
			end
		end
		if best then
			surface(pack, hunter, best, now)
		end
		return true
	end
	local health = hunter.humanoid.Health / hunter.humanoid.MaxHealth
	local hurt = health <= burrow.digAt and not hunter.hurtDig
	if
		hunter.state ~= "Lunge"
		and hunter.state ~= "Recover"
		and (now - hunter.surfacedAt > burrow.surfaceTime or hurt)
	then
		hunter.hurtDig = hunter.hurtDig or hurt
		hunter.digging = true
		hunter.state = "Recover"
		hunter.stateUntil = now + DIG_TIME
		Navigator.stop(hunter.mover)
		action(hunter, "BurrowIn")
		dust(hunter.root.Position - Vector3.yAxis * (pack.def.hipHeight + pack.def.rootSize.Y / 2))
		return true
	end
	return false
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

	-- Prey is any human the pack has noticed (players and faction NPCs alike): awareness of
	-- each builds up as members see or hear it (Config/Stealth; creatures can hunt by ear
	-- alone), and of those it's sure of, the nearest to any member wins, with some stickiness
	-- so the pack commits to a kill.
	local elapsed = math.max(0, now - pack.perceivedAt)
	local dt = math.min(elapsed, 2.5)
	pack.perceivedAt = now
	if elapsed > dt then
		for model, level in pack.awareness do
			local left = level - Stealth.DECAY * (elapsed - dt)
			if left > 0 then
				pack.awareness[model] = left
			else
				pack.awareness[model] = nil
			end
		end
	end
	local sight, hearing = def.sight or 1, def.hearing or 1
	local best: Model? = nil
	local bestScore = math.huge
	local spotter: Hunter? = nil
	local touched: { [Model]: boolean } = {}
	local loudest = 0
	for _, candidate in candidates do
		local root = rootOf(candidate)
		if root and Hostility.hostile(Hostility.CREATURES, Hostility.sideOf(candidate)) then
			local level = pack.awareness[candidate] or 0
			if candidate == pack.target and now - pack.lastSeenAt < MEMORY_SECONDS then
				level = 1
			end
			local seenBy: Hunter? = nil
			local nearest = math.huge
			local nearestSeen = math.huge
			for _, hunter in pack.members do
				if hunter.state ~= "Buried" then
					local distance = (root.Position - hunter.root.Position).Magnitude
					nearest = math.min(nearest, distance)
					if
						distance < nearestSeen
						and distance <= def.sightRange * 1.5
						and canSee(def, hunter, candidate)
					then
						seenBy, nearestSeen = hunter, distance
					end
				end
			end
			if nearest <= def.sightRange * 1.5 then
				touched[candidate] = true
				local body = Stealth.read(candidate)
				local range = def.sightRange * (if WorldClock.isNight() then def.nightSight else 1)
				local heard = Stealth.noiseGain(body, nearest, hearing)
				if seenBy then
					-- they own the dark: no night penalty for creatures
					level += Stealth.sightGain(body, nearestSeen, range, sight, false) * dt
				end
				level += heard * dt
				if seenBy == nil and heard <= 0 then
					level -= Stealth.DECAY * dt
				end
				level = math.clamp(level, 0, 1)
				if level > 0 then
					pack.awareness[candidate] = level
				else
					pack.awareness[candidate] = nil
				end
				if level >= 1 then
					local score = nearest - (if candidate == pack.target then STICKINESS else 0)
					if score < bestScore then
						best, bestScore = candidate, score
						spotter = seenBy or pack.members[1]
					end
				elseif level >= Stealth.SUSPICIOUS and level > loudest then
					loudest = level
					pack.glimpse = root.Position
					pack.glimpseUntil = now + Stealth.INVESTIGATE_SECONDS
				end
			end
		end
	end
	for model, level in pack.awareness do
		if not touched[model] then
			local left = level - Stealth.DECAY * dt
			if left > 0 and model.Parent then
				pack.awareness[model] = left
			else
				pack.awareness[model] = nil
			end
		end
	end
	-- how sure the pack is of anything, on its members (QA reads it; 1 = hunting)
	local most = if best then 1 else loudest
	local shown = math.floor(most * 10) / 10
	if shown ~= pack.awareSent then
		pack.awareSent = shown
		for _, hunter in pack.members do
			hunter.model:SetAttribute("Aware", if shown > 0 then shown else nil)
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
		-- something half-noticed: they stop wandering and nose toward it
		local glimpse = if now < pack.glimpseUntil then pack.glimpse else nil
		for _, hunter in pack.members do
			if not burrowThink(pack, hunter, now, candidates) then
				if glimpse and hunter.state ~= "Buried" then
					hunter.state = "Wander"
					hunter.wanderAt = now + 2
					hunter.humanoid.WalkSpeed = pack.def.walkSpeed
					if (glimpse - hunter.root.Position).Magnitude > 8 then
						Navigator.moveTo(hunter.mover, glimpse)
					end
				else
					wander(pack, hunter, now)
				end
			end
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

		if burrowThink(pack, hunter, now, candidates) then
			continue
		elseif def.lightShy and shy(pack, hunter, now) then
			continue
		elseif health <= def.fleeAt then
			if hunter.state ~= "Flee" then
				hunter.state = "Flee"
				hunter.humanoid.WalkSpeed = def.runSpeed
				Navigator.moveTo(hunter.mover, fleeGoal(pack, hunter, flat(-offset) or Vector3.xAxis))
			end
		elseif
			hunter.state == "Lunge"
			or hunter.state == "Slam"
			or hunter.state == "Dazed"
			or (hunter.state == "Recover" and now < hunter.stateUntil)
		then
			continue
		elseif def.brain == "Stalker" then
			if stalk(pack, hunter, targetRoot, now, attacking) then
				attacking += 1
			end
		elseif def.brain == "Brute" then
			if bully(pack, hunter, targetRoot, now, attacking) then
				attacking += 1
			end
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

-- Ends a lunge's push early.
local function stopLunge(hunter: Hunter)
	for _, child in hunter.root:GetChildren() do
		if child:IsA("LinearVelocity") then
			child:Destroy()
		end
	end
end

local crashParams = RaycastParams.new()
crashParams.FilterType = Enum.RaycastFilterType.Exclude
crashParams.RespectCanCollide = true

-- A charging brute about to hit something solid (a wall, a car, a container), not a body.
local function crashed(hunter: Hunter): boolean
	crashParams.FilterDescendantsInstances =
		{ hunter.model, folder, Workspace:FindFirstChild("NPCs") :: Instance }
	local ahead = hunter.root.CFrame.LookVector * (hunter.root.Size.Z / 2 + CRASH_REACH)
	local hit = Workspace:Raycast(hunter.root.Position, Vector3.new(ahead.X, 0, ahead.Z), crashParams)
	if hit == nil or not hit.Instance.Anchored then
		return false
	end
	local model = hit.Instance:FindFirstAncestorOfClass("Model")
	if model and model:FindFirstChildOfClass("Humanoid") then
		return false
	end
	if RunService:IsStudio() then
		hunter.model:SetAttribute("DazedBy", `{hit.Instance:GetFullName()} at {hit.Position}`) -- QA
	end
	return true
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
		if hunter.state == "Lunge" and def.brain == "Brute" and crashed(hunter) then
			-- a charge that ends in a wall leaves it dazed, its back open (Config/Creatures DAZE)
			hunter.state = "Dazed"
			hunter.stateUntil = now + Creatures.DAZE_SECONDS
			hunter.nextLungeAt = now + Creatures.DAZE_SECONDS + def.lungeCooldown.min
			stopLunge(hunter)
			Navigator.stop(hunter.mover)
			hunter.humanoid:Move(Vector3.zero)
			hunter.humanoid.WalkSpeed = def.walkSpeed
			hunter.model:SetAttribute("DamageTaken", Creatures.DAZE_DAMAGE)
			hunter.model:SetAttribute("Dazed", true)
			hunter.model:SetAttribute("Pose", "Dazed") -- the reeling loop once the hit reaction ends
			action(hunter, "HitReact")
		elseif hunter.state == "Dazed" then
			if now >= hunter.stateUntil then
				hunter.state = "Recover"
				hunter.stateUntil = now + def.recoverTime
				hunter.model:SetAttribute("DamageTaken", nil)
				hunter.model:SetAttribute("Dazed", nil)
				hunter.model:SetAttribute("Pose", nil)
			end
		elseif hunter.state == "Lunge" then
			-- Reach is horizontal from the head; the height window spans the body from root to
			-- head (a tall stalker strikes down) and covers a target crouching or standing tall.
			local reach = targetRoot and targetRoot.Position - hunter.head.Position
			local rootY, headY = hunter.root.Position.Y, hunter.head.Position.Y
			if
				not hunter.bit
				and target
				and targetRoot
				and reach
				and Vector3.new(reach.X, 0, reach.Z).Magnitude <= def.biteRange
				and targetRoot.Position.Y >= math.min(rootY, headY) - BITE_HEIGHT
				and targetRoot.Position.Y <= math.max(rootY, headY) + BITE_HEIGHT
			then
				hunter.bit = true
				CombatService.damage(target, def.biteDamage, hunter.model, `{def.id}Bite`, false)
			end
			if now >= hunter.stateUntil then
				hunter.state = "Recover"
				hunter.stateUntil = now + def.recoverTime
				hunter.nextLungeAt = now + pack.rng:NextNumber(def.lungeCooldown.min, def.lungeCooldown.max)
				if def.brain == "Brute" then
					hunter.humanoid:Move(Vector3.zero)
					hunter.humanoid.WalkSpeed = def.walkSpeed
				end
				if def.brain == "Stalker" then
					-- melt back into the dark on the other side
					hunter.flankSign = -hunter.flankSign
					local away = targetRoot and flat(hunter.root.Position - targetRoot.Position)
					hunter.humanoid.WalkSpeed = def.runSpeed
					Navigator.moveTo(
						hunter.mover,
						hunter.root.Position + (away or Vector3.xAxis) * def.circleRadius
					)
				end
			end
		elseif hunter.digging and now >= hunter.stateUntil then
			local ground = groundUnder(hunter.root.Position, { hunter.model })
			bury(hunter, ground or hunter.root.Position)
			hunter.nextEmergeAt = now + pack.rng:NextNumber(2.5, 5)
		elseif hunter.state == "Slam" and now >= hunter.stateUntil then
			landSlam(pack, hunter)
			hunter.state = "Recover"
			hunter.stateUntil = now + def.recoverTime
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
		awareness = {},
		perceivedAt = 0,
		glimpse = nil,
		glimpseUntil = 0,
		awareSent = 0,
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
			flankSign = if rng:NextNumber() < 0.5 then -1 else 1,
			spot = spec.origin,
			digging = false,
			surfacedAt = 0,
			nextEmergeAt = 0,
			hurtDig = false,
		}
		if def.burrow then
			bury(hunter, spec.origin + Vector3.new(math.cos(angle), 0, math.sin(angle)) * 4)
		end
		table.insert(pack.members, hunter)
		hunterPack[body.model] = pack
		body.humanoid.Died:Once(function()
			if os.clock() - hunter.lastHitAt > 1 then
				warn(`[CreatureService] {body.model.Name} died without combat damage at {body.root.Position}`)
			end
			action(hunter, def.deathClips[rng:NextInteger(1, #def.deathClips)])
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
				elseif pack.def.brain == "Stalker" and hunter.state == "Lunge" and not hunter.bit then
					-- shot mid-lunge: it breaks off, no bite, and melts back into the dark
					hunter.bit = true
					hunter.stateUntil = os.clock()
					stopLunge(hunter)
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

	local function profiledCreature()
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
	end
	RunService.Heartbeat:Connect(function()
		debug.profilebegin("AG_Creature")
		profiledCreature()
		debug.profileend()
	end)
end

return CreatureService
