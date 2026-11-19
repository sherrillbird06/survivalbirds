--!strict
-- The expedition loop between deaths and sessions (Config/Expedition):
--   * after a death, once you're back on your feet, you're told where your pack lies;
--   * after a death, a survivor with no gun anywhere (pack or stash) is slipped an old pistol, now
--     and then;
--   * leaving the game on the surface keeps your place there: you come back where you left;
--   * leaving within moments of a fight drops your pack where you stood, as a death would.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Expedition = require(Shared.Config.Expedition)
local Items = require(Shared.Config.Items)
local Weapons = require(Shared.Config.Weapons)
local Map = require(Shared.Config.Map)
local PvpConfig = require(Shared.Config.Pvp)
local ItemRoll = require(Shared.Util.ItemRoll)

local CombatService = require(script.Parent.CombatService)
local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)
local LootService = require(script.Parent.LootService)
local ZoneService = require(script.Parent.ZoneService)

local NOTICE_DELAY = 2.5 -- seconds after spawning, so the message isn't lost in the fade-in

local lastCombatAt: { [Player]: number } = {}
local diedAt: { [Player]: Vector3 } = {}
local spawnedThisSession: { [Player]: boolean } = {}

local ExpeditionService = { priority = 60 }

local function rootOf(model: Model?): BasePart?
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function isSafe(position: Vector3): boolean
	for _, zoneId in PvpConfig.SAFE_ZONES do
		if ZoneService.contains(zoneId, position) then
			return true
		end
	end
	return false
end

local function placeName(position: Vector3): string
	local district = Map.districtAt(position.X, position.Z)
	return if district then string.upper(district.displayName) else "THE WASTE"
end

local function hasGun(items: { any }): boolean
	for _, item in items do
		local template = Items.get(item.itemId)
		local weapon = template and template.weaponId and Weapons.get(template.weaponId)
		if weapon and not weapon.melee then
			return true
		end
	end
	return false
end

-- An old pistol for someone with no gun at all, now and then.
local function dole(player: Player)
	local profile = DataService.get(player)
	if profile == nil or hasGun(profile.inventory) or hasGun(profile.stash) then
		return
	end
	if os.time() - profile.expedition.doleAt < Expedition.DOLE_COOLDOWN then
		return
	end
	local rng = Random.new()
	local rolls = {}
	for _, entry in Expedition.DOLE do
		local template = Items.get(entry.item)
		if template then
			table.insert(
				rolls,
				if template.maxStack
					then ItemRoll.stack(template, entry.count or 1)
					else ItemRoll.equipment(template, entry.rarity or "Worn", 1, rng)
			)
		end
	end
	InventoryService.grant(player, rolls, false)
	profile.expedition.doleAt = os.time()
	InventoryService.notify(
		player,
		"PETRA SLIPPED AN OLD PISTOL IN YOUR PACK · DON'T MAKE A HABIT OF IT",
		"Info"
	)
end

local function onSpawned(player: Player, character: Model)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	local first = not spawnedThisSession[player]
	spawnedThisSession[player] = true

	-- back where they left the game, on the surface
	local logout = profile.expedition.logout
	if first and logout then
		profile.expedition.logout = nil
		local position = Vector3.new(logout.x, logout.y, logout.z)
		task.spawn(function()
			pcall(function()
				player:RequestStreamAroundAsync(position)
			end)
			local root = rootOf(character)
			if root and character.Parent then
				character:PivotTo(CFrame.new(position + Vector3.yAxis * 2))
				task.wait(NOTICE_DELAY)
				InventoryService.notify(player, `BACK WHERE YOU LEFT OFF · {placeName(position)}`, "Info")
			end
		end)
	end

	task.delay(NOTICE_DELAY, function()
		if player.Character ~= character then
			return
		end
		if profile.expedition.combatLogged then
			profile.expedition.combatLogged = nil
			InventoryService.notify(
				player,
				"YOU LEFT MID-FIGHT · YOUR PACK STAYED WHERE YOU STOOD",
				"Warning"
			)
		end
		local fell = diedAt[player]
		if fell then
			diedAt[player] = nil
			local minutes = math.floor(Expedition.DEATH_DROP_SECONDS / 60)
			InventoryService.notify(
				player,
				`YOUR PACK LIES IN {placeName(fell)} · ABOUT {minutes} MIN BEFORE IT'S PICKED CLEAN`,
				"Warning"
			)
			-- only after a death: a new survivor starts with a knife and finds the rest
			dole(player)
		end
	end)
end

local function onDied(player: Player, character: Model)
	local root = rootOf(character)
	local profile = DataService.get(player)
	if profile then
		profile.expedition.logout = nil
	end
	if root and not isSafe(root.Position) then
		diedAt[player] = root.Position
	end
	lastCombatAt[player] = nil
end

-- Leaving the game: on the surface, keep the place; mid-fight, the pack stays behind.
local function onLeaving(player: Player)
	local profile = DataService.get(player)
	local character = player.Character
	local root = rootOf(character)
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if profile == nil or root == nil or humanoid == nil or humanoid.Health <= 0 then
		return
	end
	local position = root.Position
	if isSafe(position) then
		profile.expedition.logout = nil
		return
	end
	local fought = lastCombatAt[player]
	if fought and os.clock() - fought < Expedition.COMBAT_LOG_SECONDS then
		local dropped = InventoryService.strip(player, function(item, _template): number
			return item.count or 1
		end, true)
		if #dropped > 0 then
			LootService.dropPublic(dropped, position, Expedition.DEATH_DROP_SECONDS)
		end
		profile.expedition.combatLogged = true
	end
	profile.expedition.logout = { x = position.X, y = position.Y, z = position.Z }
end

function ExpeditionService.start()
	CombatService.Damaged:Connect(function(victim: Model, attacker: Model?)
		local now = os.clock()
		local hurt = Players:GetPlayerFromCharacter(victim)
		if hurt then
			lastCombatAt[hurt] = now
		end
		local by = if attacker then Players:GetPlayerFromCharacter(attacker) else nil
		if by then
			lastCombatAt[by] = now
		end
	end)
	DataService.Leaving:Connect(onLeaving)

	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			local humanoid = character:WaitForChild("Humanoid", 10)
			if humanoid and humanoid:IsA("Humanoid") then
				humanoid.Died:Once(function()
					onDied(player, character)
				end)
			end
			onSpawned(player, character)
		end)
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		task.defer(function()
			lastCombatAt[player] = nil
			diedAt[player] = nil
			spawnedThisSession[player] = nil
		end)
	end)
end

return ExpeditionService
