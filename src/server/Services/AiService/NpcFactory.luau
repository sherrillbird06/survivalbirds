--!strict
-- Builds a human NPC body: an R15 avatar dressed by Util/Look in one of the
-- faction's outfits (rolled skin, face and hair, faction emblem), its weapon in
-- hand, server physics ownership, streamed as one unit, and the attributes the
-- rest of the game reads (Faction, Role, Stance).

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local AppearanceConfig = require(Shared.Config.Appearance)
local CombatConfig = require(Shared.Config.Combat)
local AiRoles = require(Shared.Config.AiRoles)
local Factions = require(Shared.Config.Factions)
local Weapons = require(Shared.Config.Weapons)
local Wardrobe = require(Shared.Config.Wardrobe)
local Look = require(Shared.Util.Look)
local Outfit = require(Shared.Util.Outfit)
local GearLooks = require(Shared.Config.GearLooks)
local Items = require(Shared.Config.Items)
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
local GRIM_EYES = { "Steady", "Sharp", "Narrow", "Tired", "Hooded", "Fierce", "Slit" }
local GRIM_BROWS = { "Straight", "Stern", "Thick", "Furrowed", "Worried", "Thin" }
local NOSES = { "None", "None", "None", "Line", "Hook" } -- mostly none, as the reference faces are drawn
local GRIM_MOUTHS = { "Flat", "Frown", "Scowl", "Grim", "Smirk", "Open" }

local function pick<T>(rng: Random, list: { T }): T
	return list[rng:NextInteger(1, #list)]
end

-- A wardrobe garment whose id starts with one of `prefixes`.
local function pickWardrobe(rng: Random, entries: { Wardrobe.Entry }, prefixes: { string }): string?
	local matches = {}
	for _, entry in entries do
		for _, prefix in prefixes do
			if string.sub(entry.id, 1, #prefix) == prefix then
				table.insert(matches, entry.id)
				break
			end
		end
	end
	return if #matches > 0 then pick(rng, matches) else nil
end

-- A member's look: a faction outfit on a rolled face, hair and skin.
local function rollLook(faction: Factions.Faction, rng: Random): { [string]: string | number }
	local look: { [string]: string | number } = {
		skin = pick(rng, faction.skins),
		face = pick(rng, GRIM_FACES),
		eyes = pick(rng, GRIM_EYES),
		brows = pick(rng, GRIM_BROWS),
		nose = pick(rng, NOSES),
		mouth = pick(rng, GRIM_MOUTHS),
		eyeColor = rng:NextInteger(1, #AppearanceConfig.EYE_COLORS),
		hair = pick(rng, AppearanceConfig.HAIR).id,
		hairColor = rng:NextInteger(1, #AppearanceConfig.HAIR_COLORS),
		facialHair = pick(rng, AppearanceConfig.FACE_PARTS.facialHair).id,
		-- the wasteland leaves its marks
		marks = pick(rng, { "None", "Grime", "Weathered", "Bags", "Grime" }),
		emblem = faction.emblem,
		accent1 = faction.accent1,
		accent2 = faction.accent2,
	}
	for key, value in pick(rng, faction.outfits) do
		look[key] = value
	end
	local pool = faction.wardrobe
	if pool and rng:NextNumber() < 0.55 then
		local shirt = pickWardrobe(rng, Wardrobe.shirts, pool.shirts)
		local pants = pickWardrobe(rng, Wardrobe.pants, pool.pants)
		if shirt and pants then
			look.jacket = shirt
			look.pants = pants
		end
	end
	-- the modelled layers on top: coats, scarves, hats, masks, pads (Config/Factions `layers`)
	local layers: { [string]: { chance: number, ids: { string } } } = faction.layers or {}
	for slot, layer in layers do
		if rng:NextNumber() < layer.chance then
			look[slot] = pick(rng, layer.ids)
		end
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
	local look = rollLook(faction, rng)
	-- real clothing over the rolled look: it shows, and it's what can drop (LootService)
	local wear = faction.wear or {}
	local dressed = Outfit.dressed(Outfit.pick(wear, rng), wear, rng)
	local pieces: { [string]: GearLooks.WornPiece } = {}
	for slot, worn in dressed do
		local template = Items.get(worn.item)
		if template then
			pieces[slot] = { id = worn.item, template = template, rarity = worn.rarity or "Standard" }
		end
	end
	for key, style in GearLooks.dress(pieces) do
		look[key] = style
	end
	-- slot -> { item, rarity? }: a piece drops at the rarity it was worn, or rolls one (LootService)
	model:SetAttribute("Wearing", if next(dressed) then HttpService:JSONEncode(dressed) else nil)
	-- which mask it has on, as a player's: its breath comes out of the mask's valve
	model:SetAttribute("MaskModel", Outfit.maskModel(dressed))
	Look.apply(model, look) -- average body, so this does not yield
	-- kept so a named enemy can be re-dressed in its own look over this one (NamedEnemyService)
	model:SetAttribute("LookJson", HttpService:JSONEncode(look))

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

	local tool = if melee == nil
		then WeaponModel.buildTool(weapon)
		elseif melee.blade ~= false then WeaponModel.buildBlade()
		else nil
	if tool then
		WeaponModel.placeInHand(model, tool) -- in the hand before it's joined (WeaponModel)
		humanoid:EquipTool(tool)
	end
	NpcAnimator.attach(humanoid)

	return { model = model, humanoid = humanoid, root = root, head = head, facing = facing }
end

return NpcFactory
