--!strict
-- Builds a human NPC body: R15 rig with the faction's colours and armband,
-- its weapon in hand, server physics ownership, streamed as one unit, and the
-- attributes the rest of the game reads (Faction, Role, Stance).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local CombatConfig = require(Shared.Config.Combat)
local Factions = require(Shared.Config.Factions)
local Weapons = require(Shared.Config.Weapons)
local WeaponModel = require(Shared.Util.WeaponModel)
local NpcAnimator = require(script.Parent.NpcAnimator)
local CollisionGroups = require(script.Parent.Parent.Parent.Util.CollisionGroups)

export type Body = {
	model: Model,
	humanoid: Humanoid,
	root: BasePart,
	head: BasePart,
	facing: AlignOrientation,
}

local NpcFactory = {}

local function pick<T>(rng: Random, list: { T }): T
	return list[rng:NextInteger(1, #list)]
end

local function armband(model: Model, color: Color3)
	local arm = model:FindFirstChild("LeftUpperArm") :: BasePart?
	if arm == nil then
		return
	end
	local band = Instance.new("Part")
	band.Name = "Armband"
	band.Size = Vector3.new(arm.Size.X + 0.08, 0.32, arm.Size.Z + 0.08)
	band.Color = color
	band.Material = Enum.Material.Fabric
	band.CanCollide = false
	band.CanQuery = false
	band.CanTouch = false
	band.Massless = true
	band.CFrame = arm.CFrame * CFrame.new(0, 0.15, 0)
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = arm
	weld.Part1 = band
	weld.Parent = band
	band.Parent = model
end

function NpcFactory.build(
	faction: Factions.Faction,
	role: string,
	weapon: Weapons.WeaponDef,
	position: Vector3,
	parent: Instance,
	rng: Random
): Body
	local skin = pick(rng, faction.skinTones)
	local description = Instance.new("HumanoidDescription")
	description.HeadColor = skin
	description.LeftArmColor = skin
	description.RightArmColor = skin
	description.TorsoColor = pick(rng, faction.clothing.torso)
	local legs = pick(rng, faction.clothing.legs)
	description.LeftLegColor = legs
	description.RightLegColor = legs

	local model = Players:CreateHumanoidModelFromDescription(description, Enum.HumanoidRigType.R15)
	local stockAnimate = model:FindFirstChild("Animate")
	if stockAnimate then
		stockAnimate:Destroy() -- NpcAnimator drives server-side animation instead
	end
	model.Name = `{faction.displayName} {role}`
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model:SetAttribute("Faction", faction.id)
	model:SetAttribute("Role", role)
	model:SetAttribute("Stance", "Stand")

	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	humanoid.DisplayName = faction.displayName
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.MaxHealth = faction.health
	humanoid.Health = faction.health
	humanoid.AutoRotate = false
	armband(model, faction.color)

	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	local head = model:FindFirstChild("Head") :: BasePart
	local facing = Instance.new("AlignOrientation")
	facing.Name = "AG_Facing"
	facing.Mode = Enum.OrientationAlignmentMode.OneAttachment
	facing.Attachment0 = root:FindFirstChild("RootAttachment") :: Attachment
	facing.Responsiveness = 30
	facing.MaxTorque = math.huge
	facing.Parent = root

	model:PivotTo(CFrame.new(position + Vector3.yAxis * 3))
	facing.CFrame = root.CFrame.Rotation
	CollectionService:AddTag(model, CombatConfig.COMBATANT_TAG)
	CollisionGroups.character(model)
	model.Parent = parent
	root:SetNetworkOwner(nil)

	humanoid:EquipTool(WeaponModel.buildTool(weapon))
	NpcAnimator.attach(humanoid)

	return { model = model, humanoid = humanoid, root = root, head = head, facing = facing }
end

return NpcFactory
