--!strict
-- Server-side checks for client-reported shots. Each check returns nil when it
-- passes, or a short reason for the rejection log.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local CombatConfig = require(Shared.Config.Combat)
local GlassConfig = require(Shared.Config.Glass)

local TAG = CombatConfig.COMBATANT_TAG

local HEAD_ACCESSORIES: { [Enum.AccessoryType]: boolean } = {
	[Enum.AccessoryType.Hat] = true,
	[Enum.AccessoryType.Hair] = true,
	[Enum.AccessoryType.Face] = true,
	[Enum.AccessoryType.Eyebrow] = true,
	[Enum.AccessoryType.Eyelash] = true,
}

-- World-only raycasts: every combatant is excluded, so bodies never block line of sight.
local worldParams = RaycastParams.new()
worldParams.FilterType = Enum.RaycastFilterType.Exclude
worldParams.CollisionGroup = GlassConfig.BULLETS -- you can see and shoot through glass

local function refreshFilter()
	worldParams.FilterDescendantsInstances = CollectionService:GetTagged(TAG)
end
CollectionService:GetInstanceAddedSignal(TAG):Connect(refreshFilter)
CollectionService:GetInstanceRemovedSignal(TAG):Connect(refreshFilter)
refreshFilter()

local HitValidation = {}

-- The tagged combatant model that owns `part` (body part, accessory or tool), if any.
function HitValidation.findCombatant(part: BasePart): Model?
	local node = part.Parent
	while node and node ~= Workspace do
		if node:IsA("Model") and CollectionService:HasTag(node, TAG) then
			return node
		end
		node = node.Parent
	end
	return nil
end

function HitValidation.isHeadshot(part: BasePart): boolean
	if part.Name == "Head" then
		return true
	end
	local accessory = part.Parent
	return accessory ~= nil
		and accessory:IsA("Accessory")
		and HEAD_ACCESSORIES[accessory.AccessoryType] == true
end

-- The shot must start near the shooter, allowing for movement during latency.
function HitValidation.checkOrigin(root: BasePart, origin: Vector3): string?
	local allowance = CombatConfig.MAX_ORIGIN_DISTANCE
		+ root.AssemblyLinearVelocity.Magnitude * CombatConfig.ORIGIN_LAG
	if (origin - root.Position).Magnitude > allowance then
		return "origin too far from shooter"
	end
	return nil
end

-- True when no world geometry (combatants excluded) lies between the two points.
function HitValidation.clearLine(from: Vector3, to: Vector3): boolean
	local offset = to - from
	local distance = offset.Magnitude
	if distance < 0.5 then
		return true
	end
	return Workspace:Raycast(from, offset.Unit * (distance - 0.25), worldParams) == nil
end

-- The claimed hit must be near the part, where the server sees it now or where the shooter saw
-- it (`seenAt`, from CombatService/Rewind), with clear line of sight.
function HitValidation.checkHit(shot: Types.ShotPayload, part: BasePart, seenAt: Vector3?): string?
	local slack = part.Size.Magnitude / 2
		+ CombatConfig.HIT_TOLERANCE
		+ part.AssemblyLinearVelocity.Magnitude * CombatConfig.HIT_LAG
	local nearNow = (shot.endPoint - part.Position).Magnitude <= slack
	local nearSeen = seenAt ~= nil
		and (shot.endPoint - seenAt).Magnitude <= part.Size.Magnitude / 2 + CombatConfig.HIT_TOLERANCE
	if not nearNow and not nearSeen then
		return "hit point far from target"
	end

	local toHit = shot.endPoint - shot.origin
	local distance = toHit.Magnitude
	if distance > 1 then
		local blocked = Workspace:Raycast(shot.origin, toHit.Unit * (distance - 0.5), worldParams)
		if blocked then
			return `line of sight blocked by {blocked.Instance:GetFullName()}`
		end
	end
	return nil
end

return HitValidation
