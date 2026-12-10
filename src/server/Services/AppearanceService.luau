--!strict
-- Character looks (brief §3.2). Dresses every character from what it wears (Config/GearLooks)
-- when it spawns and whenever that changes, so all players see it; the face, skin and hair are the
-- player's own Roblox avatar's (server/Util/AvatarLook), the body type the saved appearance's.
-- Nothing is picked in a customizer: a safehouse wardrobe opens the inventory, where you change
-- what you wear. Also publishes a bare R15 rig that clients dress for previews (main menu scene).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Look = require(Shared.Util.Look)
local CatalogHair = require(Shared.Util.CatalogHair)
local AppearanceConfig = require(Shared.Config.Appearance)
local GearLooks = require(Shared.Config.GearLooks)
local Masks = require(Shared.Config.Masks)
local Coalesce = require(Shared.Util.Coalesce)
local Items = require(Shared.Config.Items)
local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)
local AvatarLook = require(script.Parent.Parent.Util.AvatarLook)

local WARDROBE_TAG = "WardrobeStation"
local RIG_PARTS =
	{ "Head", "UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm", "LeftUpperLeg", "RightUpperLeg" }

local AppearanceService = { priority = 15 }

-- when the avatar can't be read: the classic Roblox face (Look's default), a mid skin tone, no hair
local AVATAR_FALLBACK: AvatarLook.Body = { skin = AppearanceConfig.SKIN_TONES[3], hair = {} }
local worn: { [Player]: string } = {} -- the gear each character was last dressed in (gearKey)
local maskWorn: { [Player]: string } = {} -- the mask it was last dressed in, or "-"
local swapUntil: { [Player]: number } = {} -- a mask going on or off: redress no sooner than this

-- Which items are worn, slot by slot: a character is redressed when this changes.
local function gearKey(player: Player): string
	local key = {}
	for _, slot in Items.WEAR_SLOTS do
		local item = InventoryService.getEquipped(player, slot)
		table.insert(key, if item then item.id else "-")
	end
	return table.concat(key, ",")
end

local function maskKey(player: Player): string
	local item = InventoryService.getEquipped(player, "Mask")
	return if item then item.id else "-"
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
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid and humanoid.Health <= 0 then
		return -- a body being stripped as it falls isn't redressed
	end
	if player.Character == character then
		-- the body and face from the saved look; every piece of kit from what's worn, nothing else
		local look = savedLook(player)
		for key in AppearanceConfig.GEAR do
			look[key] = "None"
		end
		local pieces: { [string]: GearLooks.WornPiece } = {}
		for _, slot in Items.WEAR_SLOTS do
			local item = InventoryService.getEquipped(player, slot)
			local itemTemplate = item and Items.get(item.itemId)
			if item and itemTemplate then
				pieces[slot] = { id = item.id, template = itemTemplate, rarity = item.rarity }
			end
		end
		for key, style in GearLooks.dress(pieces) do
			look[key] = style
		end
		-- nothing on top: the plain T-shirt underneath, the base layer
		if look.jacket == "None" then
			look.jacket = "Undershirt"
		end
		-- the gas mask is worn like the other gear (by rarity, Config/Masks); the HUD's visor frame
		-- reads which one it is
		local mask = InventoryService.getEquipped(player, "Mask")
		worn[player] = gearKey(player)
		maskWorn[player] = maskKey(player)
		Look.apply(character, look, avatar)
		character:SetAttribute("MaskModel", if mask then Masks.forRarity(mask.rarity).asset else nil)
	end
end

-- Dress requests per player, one at a time: a burst of equips is one or two rebuilds, and a slow
-- dress (Look.apply yields when the body scale changes) can't finish after a newer one.
local redress = Coalesce.wrap(function(player: Player)
	local character = player.Character
	if character and character.Parent then
		dress(player, character)
	end
end, 0.15)

local function setupWardrobe(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	prompt.ActionText = "Change clothes"
	prompt.ObjectText = "Wardrobe"
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 7
	prompt.RequiresLineOfSight = false
	prompt.Parent = instance
	prompt.Triggered:Connect(function(player: Player)
		Net.OpenInventory:fireClient(player, "Wardrobe")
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
		player.CharacterAdded:Connect(function()
			redress(player)
		end)
		if player.Character then
			redress(player)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	-- putting gear on or taking it off redresses the character; a gas mask goes on or comes off with
	-- the hands (MaskSwap, MaskSwapAt: the client plays Config/Clips MaskOn or MaskOff), so the
	-- redress waits until they reach the face (a respawn's issued mask just appears)
	InventoryService.Changed:Connect(function(player: Player)
		local character = player.Character
		if character == nil or worn[player] == nil or worn[player] == gearKey(player) then
			return
		end
		local now = os.clock()
		local mask = maskKey(player)
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		if mask ~= maskWorn[player] and humanoid and humanoid.Health > 0 then
			maskWorn[player] = mask
			character:SetAttribute("MaskSwap", if mask ~= "-" then "On" else "Off")
			character:SetAttribute("MaskSwapAt", Workspace:GetServerTimeNow())
			swapUntil[player] = now + Masks.SWAP_AT
			task.delay(Masks.SWAP_AT, redress, player)
		elseif (swapUntil[player] or 0) > now then
			task.delay(swapUntil[player] - now, redress, player)
		else
			redress(player)
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		worn[player] = nil
		maskWorn[player] = nil
		swapUntil[player] = nil
		AvatarLook.forget(player.UserId)
	end)
	CollectionService:GetInstanceAddedSignal(WARDROBE_TAG):Connect(setupWardrobe)
	for _, instance in CollectionService:GetTagged(WARDROBE_TAG) do
		setupWardrobe(instance)
	end
end

return AppearanceService
