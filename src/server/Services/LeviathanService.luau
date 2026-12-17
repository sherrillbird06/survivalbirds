--!strict
-- The Siltmaw (brief §5.3: giant river leviathan). A hazard, not a fight: one
-- serpent per river reach (Config/Map RIVER) cruising deep and out of sight.
-- Anyone swimming in its reach draws it: it closes in just under the surface
-- with its dorsal ridge showing (the warning), rears up with a roar the first
-- time, then bites every few seconds until the swimmer leaves the water or
-- dies. It isn't a combatant: shots pass through and nothing hunts it.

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

type Serpent = {
	model: Model,
	root: BasePart,
	flyer: Flight.Flyer,
	reach: Map.Rect,
	goal: Vector3,
	target: Model?,
	lastInWaterAt: number,
	nextBiteAt: number,
	roared: boolean,
}

local THINK_INTERVAL = 0.2
local HEAD_OFFSET = 19 -- studs from the root (mid-body) to the jaws
local MARGIN = 30 -- keeps the patrol off the banks
local SWIM_LINE = 1 -- a root this close under the surface (or deeper) is swimming
local GIVE_UP = 2 -- seconds a swimmer can be out of the water before it turns away

local def = Creatures.get("Leviathan") :: Creatures.CreatureDef
local swim = def.swim :: Creatures.Swim
local rng = Random.new()
local serpents: { Serpent } = {}
local folder = Instance.new("Folder")
folder.Name = "Leviathans"

local LeviathanService = { priority = 67 }

local function rootOf(model: Model): BasePart?
	return model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function inside(rect: Map.Rect, position: Vector3, margin: number): boolean
	return position.X >= rect.x0 - margin
		and position.X <= rect.x1 + margin
		and position.Z >= rect.z0 - margin
		and position.Z <= rect.z1 + margin
end

local function patrolPoint(reach: Map.Rect): Vector3
	local function along(a: number, b: number): number
		local inset = math.min(MARGIN, (b - a) / 2 - 1)
		return rng:NextNumber(a + inset, b - inset)
	end
	return Vector3.new(along(reach.x0, reach.x1), Map.WATER_LEVEL - swim.depth, along(reach.z0, reach.z1))
end

-- The nearest human swimming in this reach, within sight range.
local function findSwimmer(serpent: Serpent): Model?
	local best, bestDistance = nil, def.sightRange
	for _, model in Hostility.living() do
		local root = rootOf(model)
		if
			root
			and model:GetAttribute("Creature") == nil
			and root.Position.Y <= Map.WATER_LEVEL + SWIM_LINE
			and root.Position.Y >= Map.WATER_LEVEL - Map.RIVER_DEPTH
			and inside(serpent.reach, root.Position, 4)
		then
			local distance = (root.Position - serpent.root.Position).Magnitude
			if distance < bestDistance then
				best, bestDistance = model, distance
			end
		end
	end
	return best
end

local function action(model: Model, clip: string)
	model:SetAttribute("ActionClip", clip)
	model:SetAttribute("ActionAt", os.clock())
end

local function think(serpent: Serpent, now: number)
	local swimmer = findSwimmer(serpent)
	if swimmer then
		if swimmer ~= serpent.target then
			serpent.roared = false
		end
		serpent.target, serpent.lastInWaterAt = swimmer, now
	elseif serpent.target and now - serpent.lastInWaterAt > GIVE_UP then
		serpent.target = nil
		action(serpent.model, "Dive")
		serpent.goal = patrolPoint(serpent.reach)
	end

	local target = serpent.target
	local targetRoot = target and rootOf(target)
	if target == nil or targetRoot == nil then
		if (serpent.root.Position - serpent.goal).Magnitude < 10 then
			serpent.goal = patrolPoint(serpent.reach)
		end
		return
	end

	-- close in just under the surface, jaws first
	local toward = Vector3.new(
		targetRoot.Position.X - serpent.root.Position.X,
		0,
		targetRoot.Position.Z - serpent.root.Position.Z
	)
	local direction = if toward.Magnitude > 1e-3 then toward.Unit else serpent.flyer.facing
	local surface = Map.WATER_LEVEL - swim.stalkDepth
	serpent.goal = Vector3.new(targetRoot.Position.X, surface, targetRoot.Position.Z)
		- direction * HEAD_OFFSET
	local jaws = serpent.root.Position + serpent.flyer.facing * HEAD_OFFSET
	local reach = Vector3.new(targetRoot.Position.X - jaws.X, 0, targetRoot.Position.Z - jaws.Z).Magnitude
	if not serpent.roared and reach <= 30 then
		serpent.roared = true
		action(serpent.model, def.callClip or "Emerge")
		local player = Players:GetPlayerFromCharacter(target)
		if player then
			InventoryService.notify(player, "SOMETHING IN THE WATER: GET OUT", "Warning")
		end
	elseif reach <= def.biteRange and now >= serpent.nextBiteAt then
		serpent.nextBiteAt = now + swim.biteCooldown
		action(serpent.model, def.attackClip)
		CombatService.damage(target, def.biteDamage, serpent.model, "LeviathanBite", false)
	end
end

local function spawnIn(reach: Map.Rect)
	local start = patrolPoint(reach)
	local body = CreatureFactory.build(def, start, folder, false)
	for _, part in body.model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CanQuery = false -- shots pass through: it can't be hurt
			part.CanTouch = false
		end
	end
	local serpent: Serpent = {
		model = body.model,
		root = body.root,
		flyer = Flight.new(body.root, body.humanoid),
		reach = reach,
		goal = patrolPoint(reach),
		target = nil,
		lastInWaterAt = -math.huge,
		nextBiteAt = 0,
		roared = false,
	}
	Flight.place(serpent.flyer, start)
	table.insert(serpents, serpent)
end

-- For DevQA: the serpent patrolling the reach containing `position`, if any.
function LeviathanService.near(position: Vector3): Model?
	for _, serpent in serpents do
		if inside(serpent.reach, position, 50) then
			return serpent.model
		end
	end
	return nil
end

function LeviathanService.start()
	if not MapService.isBuilt() then
		return
	end
	folder.Parent = Workspace
	for _, reach in Map.RIVER do
		local middle = Vector3.new((reach.x0 + reach.x1) / 2, 0, (reach.z0 + reach.z1) / 2)
		if Areas.isHere(middle) then
			spawnIn(reach) -- each place keeps the reaches of its own river (Config/Areas)
		end
	end
	local thinkAt = 0
	local function profiledLeviathan(dt: number)
		local now = os.clock()
		local thinking = now >= thinkAt
		if thinking then
			thinkAt = now + THINK_INTERVAL
		end
		for _, serpent in serpents do
			if thinking then
				think(serpent, now)
			end
			local hunting = serpent.target ~= nil
			local face = nil
			if hunting then
				local root = serpent.target and rootOf(serpent.target)
				face = if root then root.Position - serpent.root.Position else nil
				face = if face then Vector3.new(face.X, 0, face.Z) else nil
			end
			Flight.step(
				serpent.flyer,
				serpent.goal,
				if hunting then def.runSpeed else def.walkSpeed,
				dt,
				face
			)
		end
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Leviathan")
		profiledLeviathan(dt)
		debug.profileend()
	end)
end

return LeviathanService
