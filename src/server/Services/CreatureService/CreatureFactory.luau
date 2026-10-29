--!strict
-- Builds a creature body: an invisible HumanoidRootPart driven by a Humanoid
-- (so pathfinding and MoveTo work for any shape), dressed either with the
-- imported Blender model (ReplicatedStorage.Assets.Creatures/<asset>) or, until
-- that exists, a greybox with the same proportions. Visual parts are welded,
-- massless and non-colliding; the part named "Head" takes headshot damage.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local CombatConfig = require(Shared.Config.Combat)
local Creatures = require(Shared.Config.Creatures)
local CollisionGroups = require(script.Parent.Parent.Parent.Util.CollisionGroups)

export type Body = {
	model: Model,
	humanoid: Humanoid,
	root: BasePart,
	head: BasePart,
	skinned: boolean, -- imported mesh with bones (clients animate it)
}

local SKIN = Color3.fromRGB(62, 52, 50)
local BONE = Color3.fromRGB(160, 146, 116)
local ROOT_SIZE = Vector3.new(1.6, 1.8, 4.6)

local CreatureFactory = {}

local function attach(root: BasePart, part: BasePart)
	part.Anchored = false
	part.CanCollide = false
	part.CanTouch = false
	part.Massless = true
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = root
	weld.Part1 = part
	weld.Parent = part
end

-- Greybox in root space: -Z is forward, the root's center sits hipHeight + 0.9 above the ground.
local function greybox(model: Model, root: BasePart): BasePart
	local function part(
		name: string,
		size: Vector3,
		offset: CFrame,
		color: Color3,
		shape: Enum.PartType?
	): BasePart
		local p = Instance.new("Part")
		p.Name = name
		p.Shape = shape or Enum.PartType.Block
		p.Size = size
		p.Color = color
		p.Material = Enum.Material.SmoothPlastic
		p.CFrame = root.CFrame * offset
		p.Parent = model
		attach(root, p)
		return p
	end
	part("Torso", Vector3.new(1.1, 1.2, 3.6), CFrame.new(0, 0.1, 0.4), SKIN)
	part("Chest", Vector3.new(1.5, 1.8, 1.6), CFrame.new(0, 0.3, -1.3), SKIN)
	part(
		"Neck",
		Vector3.new(0.7, 0.7, 1.2),
		CFrame.new(0, 0.75, -2.4) * CFrame.Angles(math.rad(25), 0, 0),
		SKIN
	)
	local head = part(
		"Head",
		Vector3.new(0.75, 0.75, 1.5),
		CFrame.new(0, 0.9, -3.4) * CFrame.Angles(math.rad(-10), 0, 0),
		SKIN
	)
	part("Jaw", Vector3.new(0.45, 0.25, 1.1), CFrame.new(0, 0.45, -3.6), SKIN)
	for side = -1, 1, 2 do
		part("FrontLeg", Vector3.new(0.3, 2.6, 0.3), CFrame.new(0.6 * side, -1.2, -1.4), SKIN)
		part(
			"HindThigh",
			Vector3.new(0.45, 1.2, 0.45),
			CFrame.new(0.55 * side, -0.4, 1.4) * CFrame.Angles(math.rad(25), 0, 0),
			SKIN
		)
		part(
			"HindShin",
			Vector3.new(0.25, 1.7, 0.25),
			CFrame.new(0.6 * side, -1.6, 1.6) * CFrame.Angles(math.rad(-20), 0, 0),
			SKIN
		)
	end
	part(
		"Tail",
		Vector3.new(0.2, 0.2, 2.4),
		CFrame.new(0, 0.1, 3.2) * CFrame.Angles(math.rad(20), 0, 0),
		SKIN
	)
	for i = 0, 5 do
		part(
			"Plate",
			Vector3.new(0.12, 0.35, 0.3),
			CFrame.new(0, 0.85 + (if i > 3 then 0.2 else 0), 1.6 - i * 0.65),
			BONE
		)
	end
	return head
end

local function fromAsset(def: Creatures.CreatureDef, model: Model, root: BasePart): BasePart?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("Creatures")
	local source = folder and folder:FindFirstChild(def.asset)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	local visual = source:Clone()
	-- Place by the body mesh, not the model pivot (importers leave arbitrary pivots): the asset is
	-- authored upright facing -Z, so stand the body on the ground centered under the root.
	local body = visual:FindFirstChildWhichIsA("MeshPart", true)
		or visual:FindFirstChildWhichIsA("BasePart", true)
	if body == nil then
		return nil
	end
	local ground = root.CFrame * CFrame.new(0, -(def.hipHeight + ROOT_SIZE.Y / 2), 0)
	local target = ground * CFrame.new(0, body.Size.Y / 2, 0) * body.CFrame.Rotation
	visual:PivotTo(target * body.CFrame:Inverse() * visual:GetPivot())
	for _, descendant in visual:GetDescendants() do
		if descendant:IsA("BasePart") then
			attach(root, descendant)
		end
	end
	visual.Parent = model

	-- One skinned mesh has no separate head part, so add an invisible hitbox at the skull for headshots.
	local skull = visual:FindFirstChild("Head", true)
	local hitbox = Instance.new("Part")
	hitbox.Name = "Head"
	hitbox.Size = Vector3.new(0.8, 0.8, 1.5)
	hitbox.Transparency = 1
	local skullPosition = if skull and skull:IsA("Bone") then skull.WorldPosition else root.Position
	hitbox.CFrame = CFrame.lookAlong(skullPosition + root.CFrame.LookVector * 0.6, root.CFrame.LookVector)
	hitbox.Parent = model
	attach(root, hitbox)
	return hitbox
end

function CreatureFactory.build(def: Creatures.CreatureDef, position: Vector3, parent: Instance): Body
	local model = Instance.new("Model")
	model.Name = def.displayName
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model:SetAttribute("Creature", def.id)
	model:SetAttribute("Faction", "Creatures")

	local root = Instance.new("Part")
	root.Name = "HumanoidRootPart"
	root.Size = ROOT_SIZE
	root.Transparency = 1
	root.CanCollide = true
	root.CFrame = CFrame.new(position + Vector3.yAxis * (def.hipHeight + ROOT_SIZE.Y / 2))
	root.Parent = model
	model.PrimaryPart = root

	local assetHead = fromAsset(def, model, root)
	local head = assetHead or greybox(model, root)

	local humanoid = Instance.new("Humanoid")
	humanoid.RequiresNeck = false
	humanoid.BreakJointsOnDeath = false
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.HipHeight = def.hipHeight
	humanoid.UseJumpPower = true
	humanoid.JumpPower = 22 -- a short hop for lunges; the default arcs clean over a standing player
	humanoid.MaxHealth = def.health
	humanoid.Health = def.health
	humanoid.WalkSpeed = def.walkSpeed
	humanoid.DisplayName = def.displayName
	humanoid.Parent = model

	CollectionService:AddTag(model, CombatConfig.COMBATANT_TAG)
	CollisionGroups.creature(model)
	model.Parent = parent
	root:SetNetworkOwner(nil)

	local animator = Instance.new("Animator")
	animator.Parent = humanoid
	return { model = model, humanoid = humanoid, root = root, head = head, skinned = assetHead ~= nil }
end

return CreatureFactory
