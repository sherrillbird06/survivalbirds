--!strict
-- Builds a human NPC body: an R15 avatar dressed by Util/Look in one of the
-- faction's outfits (rolled skin, face and hair, faction emblem), its weapon in
-- hand, server physics ownership, streamed as one unit, and the attributes the
-- rest of the game reads (Faction, Role, Stance).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local AppearanceConfig = require(Shared.Config.Appearance)
local CombatConfig = require(Shared.Config.Combat)
local AiRoles = require(Shared.Config.AiRoles)
local Factions = require(Shared.Config.Factions)
local Weapons = require(Shared.Config.Weapons)
local Look = require(Shared.Util.Look)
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

-- nobody out here is smiling
local GRIM_FACES = { "Steady", "Stern", "Weary", "Sly" }

local function pick<T>(rng: Random, list: { T }): T
	return list[rng:NextInteger(1, #list)]
end

-- A member's look: a faction outfit on a rolled face, hair and skin.
local function rollLook(faction: Factions.Faction, rng: Random): { [string]: string | number }
	local look: { [string]: string | number } = {
		skin = pick(rng, faction.skins),
		face = pick(rng, GRIM_FACES),
		eyeColor = rng:NextInteger(1, #AppearanceConfig.EYE_COLORS),
		hair = pick(rng, AppearanceConfig.HAIR).id,
		hairColor = rng:NextInteger(1, #AppearanceConfig.HAIR_COLORS),
		facialHair = pick(rng, AppearanceConfig.FACIAL_HAIR).id,
		emblem = faction.emblem,
		accent1 = faction.accent1,
		accent2 = faction.accent2,
	}
	for key, value in pick(rng, faction.outfits) do
		look[key] = value
	end
	return look
end

function NpcFactory.build(
	faction: Factions.Faction,
	role: string,
	weapon: Weapons.WeaponDef,
	melee: AiRoles.Melee?, -- fights hand to hand: a blade, or bare hands
	position: Vector3,
	parent: Instance,
	rng: Random
): Body
	local model = Players:CreateHumanoidModelFromDescription(
		Instance.new("HumanoidDescription"),
		Enum.HumanoidRigType.R15
	)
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
	Look.apply(model, rollLook(faction, rng)) -- average body, so this does not yield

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

	if melee == nil then
		humanoid:EquipTool(WeaponModel.buildTool(weapon))
	elseif melee.blade ~= false then
		humanoid:EquipTool(WeaponModel.buildBlade())
	end
	NpcAnimator.attach(humanoid)

	return { model = model, humanoid = humanoid, root = root, head = head, facing = facing }
end

return NpcFactory
