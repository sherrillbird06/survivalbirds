--!strict
-- Character looks (brief §3.2). Dresses every character from its saved
-- appearance when it spawns, so all players see it; saves looks from the
-- customizer (sanitized against Config/Appearance); opens the customizer at
-- safehouse wardrobes; and publishes a bare R15 rig that clients dress for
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
local DataService = require(script.Parent.DataService)

local WARDROBE_TAG = "WardrobeStation"
local RIG_PARTS =
	{ "Head", "UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm", "LeftUpperLeg", "RightUpperLeg" }

local AppearanceService = { priority = 15 }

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
	if player.Character == character then
		Look.apply(character, savedLook(player))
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
	CollectionService:GetInstanceAddedSignal(WARDROBE_TAG):Connect(setupWardrobe)
	for _, instance in CollectionService:GetTagged(WARDROBE_TAG) do
		setupWardrobe(instance)
	end
end

return AppearanceService
