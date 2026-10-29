--!strict
-- Personal loot (brief §4.3). Every player who damaged an enemy gets their own
-- roll from its loot table when it dies, dropped around the body and sent only
-- to them, so nobody steals anybody's drop. Searchable crates (tag "LootCrate")
-- roll per player on a per-player cooldown. Drops live only on the server
-- until picked up; the client just draws markers.

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local ItemRoll = require(Shared.Util.ItemRoll)
local Items = require(Shared.Config.Items)
local Factions = require(Shared.Config.Factions)
local Creatures = require(Shared.Config.Creatures)
local CombatConfig = require(Shared.Config.Combat)
local CombatService = require(script.Parent.CombatService)
local InventoryService = require(script.Parent.InventoryService)

type Drop = { id: string, owner: Player, position: Vector3, roll: ItemRoll.Roll }

local DROP_LIFETIME = 120
local PICKUP_RANGE = 10 -- studs, server side (the client prompt is shorter)
local SCATTER = 3.5 -- studs drops spread around the body
local CRATE_TAG = "LootCrate"
local CRATE_TABLE = "Crate"
local CRATE_COOLDOWN = 300 -- seconds before the same player can search the same crate again

local rng = Random.new()
local drops: { [string]: Drop } = {}
local contributors: { [Model]: { [Player]: boolean } } = setmetatable({}, { __mode = "k" }) :: any
local searched: { [Instance]: { [Player]: number } } = setmetatable({}, { __mode = "k" }) :: any

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Exclude

local LootService = { priority = 30 }

local function lootTableOf(victim: Model): string?
	local creatureId = victim:GetAttribute("Creature")
	if type(creatureId) == "string" then
		local def = Creatures.get(creatureId)
		return if def then def.lootTable else nil
	end
	local factionId = victim:GetAttribute("Faction")
	if type(factionId) == "string" then
		local faction = Factions.get(factionId)
		return if faction then faction.lootTable else nil
	end
	return nil -- players, dummies
end

local function groundAt(position: Vector3): Vector3
	groundParams.FilterDescendantsInstances = CollectionService:GetTagged(CombatConfig.COMBATANT_TAG)
	local result = Workspace:Raycast(position + Vector3.yAxis * 4, Vector3.yAxis * -30, groundParams)
	return if result then result.Position else position
end

local function removeDrop(id: string)
	local drop = drops[id]
	if drop == nil then
		return
	end
	drops[id] = nil
	Net.LootRemoved:fireClient(drop.owner, id)
end

local function dropFor(owner: Player, roll: ItemRoll.Roll, center: Vector3)
	local template = Items.get(roll.itemId)
	if template == nil then
		return
	end
	local angle = rng:NextNumber() * math.pi * 2
	local radius = rng:NextNumber(0.5, SCATTER)
	local position = groundAt(center + Vector3.new(math.cos(angle) * radius, 0, math.sin(angle) * radius))
	local drop: Drop =
		{ id = HttpService:GenerateGUID(false), owner = owner, position = position, roll = roll }
	drops[drop.id] = drop
	Net.LootDropped:fireClient(owner, {
		id = drop.id,
		position = position,
		label = template.displayName,
		rarity = roll.rarity,
		count = roll.count or 1,
	})
	task.delay(DROP_LIFETIME, removeDrop, drop.id)
end

-- Drops rolled items for one player around a point (kills, crates, QA).
function LootService.drop(owner: Player, rolls: { ItemRoll.Roll }, center: Vector3)
	for _, roll in rolls do
		dropFor(owner, roll, center)
	end
end

local function onDamaged(victim: Model, attacker: Model?)
	local player = if attacker then Players:GetPlayerFromCharacter(attacker) else nil
	if player == nil then
		return
	end
	local set = contributors[victim]
	if set == nil then
		set = {}
		contributors[victim] = set
	end
	set[player] = true
end

local function onKilled(victim: Model)
	local set = contributors[victim]
	contributors[victim] = nil
	local tableId = lootTableOf(victim)
	local root = victim:FindFirstChild("HumanoidRootPart") :: BasePart?
	if set == nil or tableId == nil or root == nil then
		return
	end
	local center = root.Position
	for player in set do
		if player.Parent == Players then
			for _, roll in ItemRoll.loot(tableId, rng) do
				dropFor(player, roll, center)
			end
		end
	end
end

local function onPickup(player: Player, id: string)
	local drop = drops[id]
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if drop == nil or drop.owner ~= player or root == nil then
		return
	end
	if (root.Position - drop.position).Magnitude > PICKUP_RANGE then
		return
	end
	local overflow = InventoryService.grant(player, { drop.roll }, true)
	if #overflow == 0 then
		removeDrop(id)
	end
end

-- One player searches a crate: a personal roll, at most once per CRATE_COOLDOWN.
function LootService.search(crate: BasePart, player: Player)
	local byPlayer = searched[crate]
	if byPlayer == nil then
		byPlayer = {}
		searched[crate] = byPlayer
	end
	local now = os.clock()
	local last = byPlayer[player]
	if last and now - last < CRATE_COOLDOWN then
		InventoryService.notify(player, "ALREADY SEARCHED", "Info")
		return
	end
	byPlayer[player] = now
	local tableId = crate:GetAttribute("LootTable")
	local rolls = ItemRoll.loot(if type(tableId) == "string" then tableId else CRATE_TABLE, rng)
	if #rolls == 0 then
		InventoryService.notify(player, "NOTHING USEFUL", "Info")
		return
	end
	local front = crate.Position + crate.CFrame.LookVector * (crate.Size.Z / 2 + 1.5)
	for _, roll in rolls do
		dropFor(player, roll, front)
	end
end

local function setupCrate(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local crate = instance
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = "Search"
	prompt.ObjectText = "Supply Crate"
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = 1
	prompt.MaxActivationDistance = 8
	prompt.RequiresLineOfSight = false
	prompt.Parent = crate
	prompt.Triggered:Connect(function(player: Player)
		LootService.search(crate, player)
	end)
end

function LootService.init()
	Net.LootPickup:onServer(function(payload: unknown): string?
		return Guard.string(payload, 64)
	end, onPickup)
end

function LootService.start()
	CombatService.Damaged:Connect(onDamaged)
	CombatService.Killed:Connect(onKilled)

	CollectionService:GetInstanceAddedSignal(CRATE_TAG):Connect(setupCrate)
	for _, crate in CollectionService:GetTagged(CRATE_TAG) do
		setupCrate(crate)
	end

	Players.PlayerRemoving:Connect(function(player: Player)
		for id, drop in drops do
			if drop.owner == player then
				drops[id] = nil
			end
		end
	end)
end

return LootService
