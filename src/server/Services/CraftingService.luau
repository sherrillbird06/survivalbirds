--!strict
-- Crafting (Config/Crafting): a recipe comes in as Net.Craft and is settled here. Field recipes
-- can be made anywhere; bench recipes need you standing at a workbench (a part tagged
-- "Workbench", placed by HubService, DevRangeService and the map's safe sites). Inputs come out
-- of your pack (never what's in your hands or on your back); the result goes in, or the craft is
-- refused when it won't fit. "Strip and Service" makes nothing: it cleans every gun you carry
-- (InventoryService.service).

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local ItemRoll = require(Shared.Util.ItemRoll)
local Items = require(Shared.Config.Items)
local Crafting = require(Shared.Config.Crafting)

local InventoryService = require(script.Parent.InventoryService)

local CraftingService = { priority = 42 }

local rng = Random.new()
-- a makeshift gun's gear score: the bottom (ItemRoll's level spread can't take it below zero)
local MAKESHIFT_LEVEL = 3

local function atBench(player: Player): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root == nil then
		return false
	end
	for _, bench in CollectionService:GetTagged(Crafting.BENCH_TAG) do
		if bench:IsA("BasePart") and (bench.Position - root.Position).Magnitude <= Crafting.BENCH_REACH then
			return true
		end
	end
	return false
end

local function craft(player: Player, recipeId: string)
	local recipe = Crafting.get(recipeId)
	if recipe == nil then
		return
	end
	if recipe.bench and not atBench(player) then
		InventoryService.notify(player, "NEEDS THE WORKBENCH", "Warning")
		return
	end
	for itemId, amount in recipe.inputs do
		if InventoryService.countItem(player, itemId) < amount then
			local template = Items.get(itemId)
			InventoryService.notify(
				player,
				`NOT ENOUGH {string.upper(if template then template.displayName else itemId)}`,
				"Warning"
			)
			return
		end
	end
	if recipe.output then
		local template = Items.get(recipe.output)
		if template == nil then
			return
		end
		-- the result first: if it won't fit, nothing is spent
		local made: ItemRoll.Roll
		if Items.isStackable(template) then
			made = ItemRoll.stack(template, recipe.count or 1)
		else
			-- a makeshift gun: worn, at the bottom of the gear score, and rough
			made = ItemRoll.equipment(template, recipe.rarity or "Worn", MAKESHIFT_LEVEL, rng)
			made.condition = recipe.condition
		end
		local overflow = InventoryService.grant(player, { made }, false)
		if #overflow > 0 then
			InventoryService.notify(player, "NO ROOM FOR IT", "Warning")
			return
		end
	end
	for itemId, amount in recipe.inputs do
		InventoryService.takeItem(player, itemId, amount)
	end
	if recipe.output == nil then
		InventoryService.service(player)
		InventoryService.notify(player, "GUNS SERVICED · RUNNING CLEAN", "Info")
	else
		InventoryService.notify(player, `MADE {string.upper(recipe.name)}`, "Info")
	end
end

local function addBench(instance: Instance)
	if not instance:IsA("BasePart") or instance:FindFirstChild("CraftPrompt") then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	prompt.Name = "CraftPrompt"
	prompt.ActionText = "Work"
	prompt.ObjectText = "Workbench"
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = Crafting.BENCH_REACH - 2
	prompt.RequiresLineOfSight = false
	prompt.Parent = instance
	prompt.Triggered:Connect(function(player: Player)
		Net.OpenCraft:fireClient(player, true)
	end)
end

function CraftingService.init()
	Net.Craft:onServer(function(payload: unknown): string?
		return Guard.string(payload, 32)
	end, craft)
end

function CraftingService.start()
	CollectionService:GetInstanceAddedSignal(Crafting.BENCH_TAG):Connect(addBench)
	for _, instance in CollectionService:GetTagged(Crafting.BENCH_TAG) do
		addBench(instance)
	end
end

return CraftingService
