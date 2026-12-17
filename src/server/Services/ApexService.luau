--!strict
-- The Skyharrow (brief §5.3: winged apex predator, a roaming world boss). One
-- per server. It roosts on the highest roof at a roost point (Config/Map
-- APEX_ROOSTS) and watches the streets below; when prey shows up it roars,
-- takes off, circles overhead and swoops. A swoop that reaches its prey either
-- rakes it or snatches it: snatched prey is carried up and dropped (damage by
-- the height of the fall) unless enough damage makes the Skyharrow let go.
-- Every quarter of its health lost, it crashes to the ground for a few
-- seconds, the window to unload on it. With nothing to hunt it moves on to
-- another roost. Killed, it rolls boss loot for everyone who hurt it
-- (LootService) and returns after Map.APEX_RESPAWN seconds.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Creatures = require(ReplicatedStorage.Shared.Config.Creatures)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local CombatService = require(script.Parent.CombatService)
local InventoryService = require(script.Parent.InventoryService)
local MapService = require(script.Parent.MapService)
local CreatureFactory = require(script.Parent.CreatureService.CreatureFactory)
local Flight = require(script.Parent.CreatureService.Flight)
local Hostility = require(script.Parent.Parent.Util.Hostility)

type State = "Roost" | "Circle" | "Swoop" | "Climb" | "Carry" | "Stagger" | "Travel"

type Boss = {
	model: Model,
	humanoid: Humanoid,
	root: BasePart,
	flyer: Flight.Flyer,
	state: State,
	stateUntil: number,
	roost: Vector3, -- perch point on the current roof
	target: Model?,
	lastSeenAt: number,
	orbit: number,
	nextSwoopAt: number,
	moveAt: number, -- when an idle roost gets boring
	carried: Model?,
	weld: WeldConstraint?,
	carryDamage: number, -- taken while carrying (breakFree)
	nextStaggerAt: number, -- health at which it next crashes
	goal: Vector3,
}

local THINK_INTERVAL = 0.1
local LOSE_TARGET = 15 -- seconds without sight before it gives up and moves on
local PREFER_PLAYERS = 100 -- studs of preference for players over NPCs
local PERCH_HEIGHT = 1.6 -- root above the roof while perched
local WARN_RANGE = 350

local def = Creatures.get("Apex") :: Creatures.CreatureDef
local flight = def.flight :: Creatures.Flight
local rng = Random.new()
local roosts: { Vector3 } = {}
local boss: Boss? = nil
local folder = Instance.new("Folder")
folder.Name = "WorldBosses"

local ApexService = { priority = 66 }

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Exclude

local function rootOf(model: Model): BasePart?
	return model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function alive(model: Model?): boolean
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0 and model ~= nil and model.Parent ~= nil
end

local function action(model: Model, clip: string)
	model:SetAttribute("ActionClip", clip)
	model:SetAttribute("ActionAt", os.clock())
end

local function groundBelow(position: Vector3, ignore: { Instance }): Vector3?
	groundParams.FilterDescendantsInstances = ignore
	local hit = Workspace:Raycast(position, Vector3.yAxis * -1000, groundParams)
	return if hit then hit.Position else nil
end

local function announce(text: string, near: Vector3?)
	for _, player in Players:GetPlayers() do
		local root = player.Character and rootOf(player.Character)
		if near == nil or (root and (root.Position - near).Magnitude <= WARN_RANGE) then
			InventoryService.notify(player, text, "Warning")
		end
	end
end

-- The top of whatever stands at each roost point (towers, the stadium, roofs).
local function findRoosts()
	groundParams.FilterDescendantsInstances = {}
	for _, point in Map.APEX_ROOSTS do
		if not Areas.isHere(point) then
			continue -- another place's roost (Config/Areas)
		end
		local hit = Workspace:Raycast(Vector3.new(point.X, 900, point.Z), Vector3.yAxis * -1200, groundParams)
		table.insert(roosts, if hit then hit.Position else point)
	end
end

local function setState(current: Boss, state: State, duration: number?)
	current.state = state
	current.stateUntil = os.clock() + (duration or 0)
	current.model:SetAttribute("Pose", if state == "Roost" or state == "Stagger" then "Perch" else nil)
end

-- Hostile humans within reach of the boss and in its sight; players first.
local function findPrey(current: Boss, range: number): Model?
	local best, bestScore = nil, math.huge
	for _, model in Hostility.living() do
		local root = rootOf(model)
		if
			root
			and model:GetAttribute("Creature") == nil
			and Hostility.hostile(Hostility.CREATURES, Hostility.sideOf(model))
		then
			local flat = Vector3.new(
				root.Position.X - current.root.Position.X,
				0,
				root.Position.Z - current.root.Position.Z
			)
			local score = flat.Magnitude
				+ (if Players:GetPlayerFromCharacter(model) then 0 else PREFER_PLAYERS)
				- (if model == current.target then 30 else 0)
			if
				flat.Magnitude <= range
				and score < bestScore
				and CombatService.lineOfSight(current.root.Position, root.Position + Vector3.yAxis)
			then
				best, bestScore = model, score
			end
		end
	end
	return best
end

local function release(current: Boss)
	local carried, weld = current.carried, current.weld
	current.carried, current.weld = nil, nil
	if weld then
		weld:Destroy()
	end
	if carried == nil then
		return
	end
	local root = rootOf(carried)
	local humanoid = carried:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.PlatformStand = false
	end
	if root == nil then
		return
	end
	local player = Players:GetPlayerFromCharacter(carried)
	pcall(function()
		root:SetNetworkOwner(player)
	end)
	-- damage by the height of the drop, when it lands
	local ground = groundBelow(root.Position, { carried, current.model })
	local height = if ground then root.Position.Y - ground.Y else 0
	local damage = math.clamp((height - 12) * 1.3, 0, 85)
	if damage > 0 then
		task.delay(math.sqrt(2 * height / Workspace.Gravity), function()
			if alive(carried) then
				CombatService.damage(carried, damage, current.model, "ApexDrop", false)
			end
		end)
	end
end

local function snatch(current: Boss, prey: Model)
	local root = rootOf(prey)
	if root == nil then
		return
	end
	root.CFrame = current.root.CFrame * CFrame.new(0, -4.5, -1.5)
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = current.root
	weld.Part1 = root
	weld.Parent = current.root
	pcall(function()
		current.root:SetNetworkOwner(nil)
	end)
	local humanoid = prey:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.PlatformStand = true
	end
	current.carried, current.weld, current.carryDamage = prey, weld, 0
	action(current.model, "AttackGrab")
	CombatService.damage(prey, flight.grabDamage, current.model, "ApexTalons", false)
	current.goal = current.root.Position + Vector3.yAxis * flight.carryHeight + current.flyer.facing * 30
	setState(current, "Carry", flight.carryTime)
	local player = Players:GetPlayerFromCharacter(prey)
	if player then
		InventoryService.notify(player, "SNATCHED: SHOOT IT TO BREAK FREE", "Warning")
	end
end

local function think(current: Boss, now: number)
	local root = current.root
	local target = current.target
	if target and not alive(target) then
		current.target, target = nil, nil
	end

	if current.state == "Carry" then
		if current.carried == nil or not alive(current.carried) or now >= current.stateUntil then
			release(current)
			current.goal = root.Position + Vector3.yAxis * 10
			setState(current, "Climb", 1.5)
		end
		return
	elseif current.state == "Stagger" then
		if now >= current.stateUntil then
			action(current.model, "Roar")
			current.goal = root.Position + Vector3.yAxis * flight.altitude
			setState(current, "Climb", 2.5)
		end
		return
	elseif current.state == "Roost" then
		local prey = findPrey(current, flight.roostSearch)
		if prey then
			current.target, current.lastSeenAt = prey, now
			action(current.model, def.callClip or "Roar")
			announce("SKYHARROW HUNTING OVERHEAD", root.Position)
			current.goal = root.Position + Vector3.yAxis * 25
			current.nextSwoopAt = now + rng:NextNumber(def.lungeCooldown.min, def.lungeCooldown.max)
			setState(current, "Climb", 2)
		elseif now >= current.moveAt then
			-- roam: another roost, the one nearest a random player when there is one
			local players = Players:GetPlayers()
			local player = if #players > 0 then players[rng:NextInteger(1, #players)] else nil
			local near = player and player.Character and rootOf(player.Character)
			local pick = roosts[rng:NextInteger(1, #roosts)]
			if near then
				local best = math.huge
				for _, roost in roosts do
					local distance = (roost - near.Position).Magnitude
					if distance < best and roost ~= current.roost then
						pick, best = roost, distance
					end
				end
			end
			current.roost = pick
			current.goal = root.Position + Vector3.yAxis * 30
			setState(current, "Travel")
		end
		return
	end

	-- in the air: keep track of prey
	local seen = findPrey(current, def.sightRange)
	if seen then
		current.target, current.lastSeenAt, target = seen, now, seen
	elseif target and now - current.lastSeenAt > LOSE_TARGET then
		current.target, target = nil, nil
	end
	local targetRoot = target and rootOf(target)

	if current.state == "Travel" then
		if targetRoot then
			setState(current, "Circle")
		else
			local over = current.roost + Vector3.yAxis * 20
			local flat = Vector3.new(root.Position.X - over.X, 0, root.Position.Z - over.Z)
			current.goal = if flat.Magnitude > 8
				then Vector3.new(over.X, math.max(over.Y, root.Position.Y), over.Z)
				else current.roost + Vector3.yAxis * PERCH_HEIGHT
			if (root.Position - (current.roost + Vector3.yAxis * PERCH_HEIGHT)).Magnitude < 3 then
				current.moveAt = now + rng:NextNumber(120, 200)
				setState(current, "Roost")
			end
		end
		return
	end

	if targetRoot == nil then
		current.goal = root.Position + Vector3.yAxis * 5
		setState(current, "Travel")
		return
	end

	if current.state == "Swoop" then
		local reach = (targetRoot.Position - (root.Position - Vector3.yAxis * 3)).Magnitude
		if reach <= def.biteRange then
			if rng:NextNumber() < 0.6 and current.carried == nil then
				snatch(current, target :: Model)
				return
			end
			CombatService.damage(target :: Model, def.biteDamage, current.model, "ApexTalons", false)
			action(current.model, "AttackBite")
			current.goal = root.Position + Vector3.yAxis * flight.altitude + current.flyer.facing * 40
			setState(current, "Climb", 2)
		elseif now >= current.stateUntil then
			current.goal = root.Position + Vector3.yAxis * flight.altitude
			setState(current, "Climb", 2)
		else
			current.goal = targetRoot.Position + Vector3.yAxis * 2.5
		end
		return
	elseif current.state == "Climb" and now < current.stateUntil then
		return
	end

	-- circle overhead and swoop when ready and the dive is clear
	current.orbit += def.circleSpeed * THINK_INTERVAL
	current.goal = targetRoot.Position
		+ Vector3.new(math.cos(current.orbit), 0, math.sin(current.orbit)) * def.circleRadius
		+ Vector3.yAxis * flight.altitude
	setState(current, "Circle")
	local distance = (targetRoot.Position - root.Position).Magnitude
	if
		now >= current.nextSwoopAt
		and distance <= def.lungeRange
		and CombatService.lineOfSight(root.Position, targetRoot.Position + Vector3.yAxis)
	then
		action(current.model, def.attackClip)
		current.nextSwoopAt = now + rng:NextNumber(def.lungeCooldown.min, def.lungeCooldown.max)
		setState(current, "Swoop", def.lungeTime)
	end
end

local function speedFor(current: Boss): number
	local state = current.state
	if state == "Swoop" then
		return def.lungeSpeed
	elseif state == "Carry" then
		return flight.carryHeight / flight.carryTime
	elseif state == "Stagger" then
		return 60
	elseif state == "Climb" then
		return def.walkSpeed
	end
	local distance = (current.goal - current.root.Position).Magnitude
	return if distance > 80 then def.runSpeed else def.walkSpeed
end

local function spawnBoss()
	if #roosts == 0 or boss ~= nil then
		return -- one at a time (the timed spawn may find one DevQA already made)
	end
	local roost = roosts[rng:NextInteger(1, #roosts)]
	local body = CreatureFactory.build(def, roost, folder)
	local humanoid = body.humanoid
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.Viewer
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOn
	humanoid.NameDisplayDistance = 400
	humanoid.HealthDisplayDistance = 400
	local current: Boss = {
		model = body.model,
		humanoid = humanoid,
		root = body.root,
		flyer = Flight.new(body.root, humanoid),
		state = "Roost",
		stateUntil = 0,
		roost = roost,
		target = nil,
		lastSeenAt = -math.huge,
		orbit = rng:NextNumber(0, math.pi * 2),
		nextSwoopAt = 0,
		moveAt = os.clock() + rng:NextNumber(60, 120),
		carried = nil,
		weld = nil,
		carryDamage = 0,
		nextStaggerAt = def.health * (1 - flight.staggerEvery),
		goal = roost + Vector3.yAxis * PERCH_HEIGHT,
	}
	Flight.place(current.flyer, current.goal)
	setState(current, "Roost")
	boss = current

	humanoid.HealthChanged:Connect(function(health: number)
		if health > 0 and health <= current.nextStaggerAt and current.state ~= "Stagger" then
			current.nextStaggerAt -= def.health * flight.staggerEvery
			release(current)
			action(current.model, "Stagger")
			local ground = groundBelow(current.root.Position, { current.model })
			current.goal = (ground or current.root.Position) + Vector3.yAxis * 3
			setState(current, "Stagger", flight.staggerTime)
		end
	end)
	humanoid.Died:Once(function()
		release(current)
		action(current.model, def.deathClips[rng:NextInteger(1, #def.deathClips)])
		Flight.release(current.flyer)
		current.model:SetAttribute("Pose", nil)
		boss = nil
		announce("THE SKYHARROW IS DOWN", nil)
		task.delay(20, function()
			current.model:Destroy()
		end)
		task.delay(Map.APEX_RESPAWN, spawnBoss)
	end)
end

-- For DevQA: spawns now if it isn't up, and returns it.
function ApexService.get(): Model?
	if boss == nil then
		spawnBoss()
	end
	return if boss then boss.model else nil
end

function ApexService.start()
	if not MapService.isBuilt() then
		return
	end
	folder.Parent = Workspace
	findRoosts()

	-- shooting it while it carries someone makes it let go
	CombatService.Damaged:Connect(function(victim: Model, _attacker: Model?, damage: number)
		local current = boss
		if current and victim == current.model and current.carried then
			current.carryDamage += damage
			if current.carryDamage >= flight.breakFree then
				release(current)
				action(current.model, "HitReact")
				current.goal = current.root.Position + Vector3.yAxis * 15
				setState(current, "Climb", 1.5)
			end
		end
	end)

	task.delay(Map.APEX_FIRST_SPAWN, spawnBoss)
	local thinkAt = 0
	local function profiledApex(dt: number)
		local current = boss
		if current == nil or current.humanoid.Health <= 0 then
			return
		end
		local now = os.clock()
		if now >= thinkAt then
			thinkAt = now + THINK_INTERVAL
			think(current, now)
		end
		Flight.step(current.flyer, current.goal, speedFor(current), dt)
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Apex")
		profiledApex(dt)
		debug.profileend()
	end)
end

return ApexService
