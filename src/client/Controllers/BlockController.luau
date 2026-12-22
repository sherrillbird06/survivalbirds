--!strict
-- The block (Config/Block, BlockService): hold F or L1 with a melee weapon out or bare-handed.
-- Near something to pick up, F is the pickup instead. A blocked hit on anyone knocks and, off a
-- weapon, sparks (the BlockedAt attribute).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local CombatConfig = require(Shared.Config.Combat)
local Weapons = require(Shared.Config.Weapons)
local InputController = require(script.Parent.InputController)
local WeaponController = require(script.Parent.WeaponController)
local SoundController = require(script.Parent.SoundController)
local VfxController = require(script.Parent.VfxController)

local SEND_EVERY = 0.15 -- seconds between sends: mashing never outruns Net.Block's rate limit
local SPARKS_AS = 0.033 -- as many sparks as this hit-stop throws (Util/MeleeFeel): a few

local player = Players.LocalPlayer
local held = false -- the key is down: up it goes once a swing under way is through
local raised = false
local sent, sentAt = false, 0 -- what the server was last told
local watched: { [Model]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local shownPrompts: { [ProximityPrompt]: boolean } = {}

local BlockController = { priority = 46 }

local function canBlock(): boolean
	local def = WeaponController.getEquipped()
	return def == nil or def.melee == true
end

local function promptInReach(): boolean
	for prompt in shownPrompts do
		if prompt.Parent and prompt.KeyboardKeyCode == Enum.KeyCode.F then
			return true
		end
	end
	return false
end

local function setRaised(value: boolean)
	raised = value
end

-- Shows the block here at once, over any late echo from the server, and tells the server.
local function publish()
	local character = player.Character
	if character and (character:GetAttribute("Blocking") == true) ~= raised then
		character:SetAttribute("Blocking", if raised then true else nil)
	end
	local now = os.clock()
	if sent ~= raised and now - sentAt >= SEND_EVERY then
		sent, sentAt = raised, now
		Net.Block:fireServer(raised)
	end
end

function BlockController.isRaised(): boolean
	return raised
end

local function blocked(model: Model)
	local root = model:FindFirstChild("HumanoidRootPart")
	if root == nil or not root:IsA("BasePart") then
		return
	end
	local look = root.CFrame.LookVector
	local at = root.Position + look * 1.4 + Vector3.yAxis
	local tool = model:FindFirstChildOfClass("Tool")
	local def = if tool then Weapons.get(tool.Name) else nil
	if def and def.melee then
		SoundController.blow(def.id, "Metal", if model == player.Character then nil else at)
		VfxController.blow(at, look, -look, Enum.Material.Metal, false, SPARKS_AS)
	else
		SoundController.playAt("Hit_Flesh", at) -- on the forearms
	end
end

local function watch(instance: Instance)
	if instance:IsA("Model") and not watched[instance] then
		watched[instance] = true
		instance:GetAttributeChangedSignal("BlockedAt"):Connect(function()
			blocked(instance)
		end)
	end
end

function BlockController.init()
	InputController.on("Block", function(pressed: boolean, keyCode: Enum.KeyCode): boolean?
		if pressed then
			if not canBlock() or (keyCode == Enum.KeyCode.F and promptInReach()) then
				return false -- the pickup prompt takes F
			end
			held = true
			return true
		end
		local was = held
		held = false
		setRaised(false)
		return was
	end)
	ProximityPromptService.PromptShown:Connect(function(prompt: ProximityPrompt)
		shownPrompts[prompt] = true
	end)
	ProximityPromptService.PromptHidden:Connect(function(prompt: ProximityPrompt)
		shownPrompts[prompt] = nil
	end)
end

function BlockController.start()
	-- it drops with a gun drawn and on respawn
	WeaponController.EquippedChanged:Connect(function()
		if held and not canBlock() then
			held = false
			setRaised(false)
		end
	end)
	player.CharacterAdded:Connect(function()
		held = false
		raised = false
		sent = false -- the new character starts without one
	end)
	RunService.Heartbeat:Connect(function()
		if held and not raised and WeaponController.getSwing() == nil then
			setRaised(true)
		end
		publish()
	end)
	CollectionService:GetInstanceAddedSignal(CombatConfig.COMBATANT_TAG):Connect(watch)
	for _, instance in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
		watch(instance)
	end
end

return BlockController
