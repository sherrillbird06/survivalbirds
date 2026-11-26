--!strict
-- Character looks (brief §3.2). Dresses every character from what it wears (Config/GearLooks)
-- when it spawns and whenever that changes, so all players see it; the face, skin and hair are the
-- player's own Roblox avatar's (server/Util/AvatarLook), the body type the saved appearance's. Saves looks from the customizer (sanitized against Config/Appearance);
-- opens the customizer at safehouse wardrobes; and publishes a bare R15 rig that clients dress for
-- their previews (customizer, main menu scene).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local Look = require(Shared.Util.Look)
local CatalogHair = require(Shared.Util.CatalogHair)
local AppearanceConfig = require(Shared.Config.Appearance)
local GearLooks = require(Shared.Config.GearLooks)
local Items = require(Shared.Config.Items)
local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)
local AvatarLook = require(script.Parent.Parent.Util.AvatarLook)

local WARDROBE_TAG = "WardrobeStation"
local RIG_PARTS =
	{ "Head", "UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm", "LeftUpperLeg", "RightUpperLeg" }

local AppearanceService = { priority = 15 }

-- the gas mask drawn on anyone wearing one (Config/Radiation), unless their look has its own
-- Which of the owner's gas mask models (src/shared/Models, MaskController) each brand's mask is.
local MASK_MODELS: { [string]: string } = {
	Lantern = "Mask_GM41_Shakhta",
	Ridgeback = "Mask_PV9_Panorama",
	Kessler = "Mask_GM41S_Bokovoy",
}
local MASK_FALLBACK = "Mask_GM41_Shakhta"
-- when the avatar can't be read: the classic Roblox face (Look's default), a mid skin tone, no hair
local AVATAR_FALLBACK: AvatarLook.Body = { skin = AppearanceConfig.SKIN_TONES[3], hair = {} }
local worn: { [Player]: string } = {} -- the gear each character was last dressed in (gearKey)

-- Which items are worn, slot by slot: a character is redressed when this changes.
local function gearKey(player: Player): string
	local key = {}
	for _, slot in Items.WEAR_SLOTS do
		local item = InventoryService.getEquipped(player, slot)
		table.insert(key, if item then item.id else "-")
	end
	return table.concat(key, ",")
end

local function savedLook(player: Player): AppearanceConfig.Appearance
	local profile = DataService.get(player)
	return AppearanceConfig.sanitize(if profile then profile.characters[1].appearance else nil)
end

local function dress(player: Player, character: Model)
	for _, name in RIG_PARTS do
		if character:WaitForChild(name, 10) == nil then
			return
		end
	end
	local avatar = AvatarLook.fetch(player.UserId) or AVATAR_FALLBACK
	if player.Character == character then
		-- the body and face from the saved look; every piece of kit from what's worn, nothing else
		local look = savedLook(player)
		for key in AppearanceConfig.GEAR do
			look[key] = "None"
		end
		local dressed: { [string]: boolean } = {}
		for _, slot in Items.WEAR_SLOTS do
			local item = InventoryService.getEquipped(player, slot)
			local itemTemplate = item and Items.get(item.itemId)
			if item and itemTemplate and not dressed[item.id] then
				dressed[item.id] = true -- a one-piece fills several slots; dress it once
				for key, style in GearLooks.lookFor(itemTemplate, item.rarity) do
					look[key] = style
				end
			end
		end
		-- nothing on top: the plain T-shirt underneath, the base layer
		if look.jacket == "None" then
			look.jacket = "Undershirt"
		end
		-- the gas mask is the owner's mask model for its brand, put on by every client
		-- (MaskController); a face cover worn under it stays
		local mask = InventoryService.getEquipped(player, "Mask")
		local template = mask and Items.get(mask.itemId)
		worn[player] = gearKey(player)
		Look.apply(character, look, avatar)
		character:SetAttribute(
			"MaskModel",
			if template then MASK_MODELS[template.brand or ""] or MASK_FALLBACK else nil
		)
	end
end

local function onSave(player: Player, look: AppearanceConfig.Appearance)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	profile.characters[1].appearance = look
	profile.characters[1].created = true
	DataService.replicate(player)
	local character = player.Character
	if character then
		task.spawn(dress, player, character)
	end
end

local function validate(payload: unknown): AppearanceConfig.Appearance?
	local raw = Guard.table(payload, 40)
	if raw == nil then
		return nil
	end
	return AppearanceConfig.sanitize(raw)
end

local function setupWardrobe(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = "Customize"
	prompt.ObjectText = "Wardrobe"
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 7
	prompt.RequiresLineOfSight = false
	prompt.Parent = instance
	prompt.Triggered:Connect(function(player: Player)
		Net.OpenCustomizer:fireClient(player, "Wardrobe")
	end)
end

-- Publishes ReplicatedStorage.AG_Rigs.Preview: a bare R15 body for client previews.
local function publishPreviewRig()
	local rig = Players:CreateHumanoidModelFromDescription(
		Instance.new("HumanoidDescription"),
		Enum.HumanoidRigType.R15
	)
	rig.Name = "Preview"
	for _, name in { "Animate", "Health" } do
		local script = rig:FindFirstChild(name)
		if script then
			script:Destroy()
		end
	end
	local humanoid = rig:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	end
	local folder = Instance.new("Folder")
	folder.Name = "AG_Rigs"
	rig.Parent = folder
	folder.Parent = ReplicatedStorage
end

function AppearanceService.init()
	Net.SaveAppearance:onServer(validate, onSave)
end

function AppearanceService.start()
	publishPreviewRig()
	local hairIds = {}
	for _, hair in AppearanceConfig.HAIR do
		if hair.catalog then
			table.insert(hairIds, hair.catalog)
		end
	end
	CatalogHair.preload(hairIds)
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			dress(player, character)
		end)
		if player.Character then
			task.spawn(dress, player, player.Character)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	-- putting gear on or taking it off redresses the character
	InventoryService.Changed:Connect(function(player: Player)
		local character = player.Character
		if character and worn[player] ~= nil and worn[player] ~= gearKey(player) then
			task.spawn(dress, player, character)
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		worn[player] = nil
		AvatarLook.forget(player.UserId)
	end)
	CollectionService:GetInstanceAddedSignal(WARDROBE_TAG):Connect(setupWardrobe)
	for _, instance in CollectionService:GetTagged(WARDROBE_TAG) do
		setupWardrobe(instance)
	end
end

return AppearanceService
