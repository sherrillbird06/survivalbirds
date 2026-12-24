--!strict
-- The expedition loop between deaths and sessions (Config/Expedition):
--   * after a death, once you're back on your feet, you're told where your pack lies;
--   * leaving the game on the surface keeps your place there, safehouses too: you come back where
--     you left;
--   * leaving within moments of a fight drops your pack where you stood, as a death would;
--   * coming home on a train turns the contaminated loot you carried clean, and stashes it.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Expedition = require(Shared.Config.Expedition)
local GearLooks = require(Shared.Config.GearLooks)
local Map = require(Shared.Config.Map)
local Areas = require(Shared.Config.Areas)
local Travel = require(Shared.Util.Travel)
local PvpConfig = require(Shared.Config.Pvp)

local CombatService = require(script.Parent.CombatService)
local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)
local LootService = require(script.Parent.LootService)
local QuestService = require(script.Parent.QuestService)
local ZoneService = require(script.Parent.ZoneService)
local TravelService = require(script.Parent.TravelService)
local Arrival = require(script.Parent.Parent.Util.Arrival)

local NOTICE_DELAY = 2.5 -- seconds after spawning, so the message isn't lost in the fade-in

local lastCombatAt: { [Player]: number } = {}
local diedAt: { [Player]: Vector3 } = {}
local spawnedThisSession: { [Player]: boolean } = {}

local ExpeditionService = { priority = 60 }

local function rootOf(model: Model?): BasePart?
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- A leaving player's body as it was taken away: the engine removes the character before
-- PlayerRemoving, so where they stood and whether they were alive is kept from CharacterRemoving.
type Body = { position: Vector3, alive: boolean, at: number }
local lastBody: { [Player]: Body } = {}
local BODY_FRESH = 2 -- seconds: only a body removed just now is the one they left in

-- arrivals stand on the world itself: not on whoever got there first, nor on a roof nobody sees
local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include

local function groundAt(position: Vector3): Vector3?
	local include: { Instance } = { Workspace.Terrain }
	local map = Workspace:FindFirstChild("Map")
	if map then
		table.insert(include, map)
	end
	groundParams.FilterDescendantsInstances = include
	local hit = Workspace:Raycast(position + Vector3.yAxis * 600, Vector3.yAxis * -1200, groundParams)
	return if hit then hit.Position else nil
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

-- Puts a just-arrived character where `arrival` says (Util/Travel.arrival), stepping aside from
-- anyone already standing there (Util/Arrival), and says where they are.
function ExpeditionService.place(player: Player, character: Model, arrival: Travel.Arrival, headline: string)
	local position = arrival.at
	pcall(function()
		player:RequestStreamAroundAsync(position)
	end)
	local root = rootOf(character)
	if root == nil or character.Parent == nil then
		return
	end
	-- stations and gates are kept at ground level (y 0): stand on the ground there
	local ground = if arrival.kind == "Logout" then position else (groundAt(position) or position)
	local spot = Arrival.spot(character, ground)
	character:PivotTo(CFrame.new(spot + Vector3.yAxis * 3))
	task.wait(NOTICE_DELAY)
	InventoryService.notify(player, `{headline} · {placeName(spot)}`, "Info")
end

-- Off the train in the Undercroft: only now is what came out of the Contested Zone yours to use.
local function onHome(player: Player)
	local moved = InventoryService.extract(player)
	if moved == 0 then
		return
	end
	QuestService.emit(player, { type = "Interacted", fields = { target = "TrainHome" } })
	task.delay(NOTICE_DELAY, function()
		if player.Parent == Players then
			local items = if moved == 1 then "ITEM" else "ITEMS"
			InventoryService.notify(player, `{moved} CONTAMINATED {items} CLEANED · IN YOUR STASH`, "Loot")
		end
	end)
end

local function onSpawned(player: Player, character: Model)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	local first = not spawnedThisSession[player]
	spawnedThisSession[player] = true

	-- arriving in an area's place (Config/Areas): at the gate the train brought them to, back where
	-- they left the game, or at the area's main station (Util/Travel.arrival). In the dev range,
	-- just back where they left.
	local expedition = profile.expedition
	local area = Areas.current()
	local arrival: Travel.Arrival? = nil
	if first and Map.WORLD == "Greybox" and Areas.LIST[area].rect then
		arrival = Travel.arrival(area, expedition.travel, expedition.logout, os.time())
	elseif first and Map.WORLD ~= "Greybox" and expedition.logout then
		local logout = expedition.logout :: Types.Logout
		arrival = { kind = "Logout", at = Vector3.new(logout.x, logout.y, logout.z) }
	end
	local home = first and Travel.cameHome(area, expedition.travel)
	if first then
		expedition.travel = nil
		expedition.logout = nil
	end
	if home then
		onHome(player)
	end
	if arrival then
		local headline = if arrival.kind == "Logout"
			then "BACK WHERE YOU LEFT OFF"
			else string.upper(Areas.LIST[area].displayName)
		task.spawn(ExpeditionService.place, player, character, arrival, headline)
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
	if TravelService.isTravelling(player) then
		return -- off to another place by train or gate: not a quit (Util/Travel.leaveKind)
	end
	local profile = DataService.get(player)
	local character = player.Character
	local root = rootOf(character)
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local position: Vector3? = nil
	local alive = false
	if root and humanoid then
		position, alive = root.Position, humanoid.Health > 0
	else
		local body = lastBody[player]
		if body and os.clock() - body.at < BODY_FRESH then
			position, alive = body.position, body.alive
		end
	end
	if profile == nil or position == nil or not alive then
		return
	end
	local area: Areas.AreaId? = if Map.WORLD == "Greybox" then Areas.current() else nil
	local safe = isSafe(position)
	if not Travel.quitKeepsPlace(area, safe) then
		profile.expedition.logout = nil
		return
	end
	local fought = lastCombatAt[player]
	if not safe and fought and os.clock() - fought < Expedition.COMBAT_LOG_SECONDS then
		-- the pack stays behind, but only for a real exit: a server shutting down removes everyone
		-- before it says so, so this waits a moment first (DataService.holdLeave)
		DataService.holdLeave(player, Expedition.COMBAT_LOG_GRACE, function()
			local worn = InventoryService.getEquipped(player, "Backpack")
			local style = GearLooks.packStyle(if worn then worn.rarity else nil)
			local dropped = InventoryService.strip(player, function(item, _template): number
				return item.count or 1
			end, true)
			if #dropped > 0 then
				LootService.dropPack(player, style, dropped, position, Expedition.DEATH_DROP_SECONDS)
			end
			InventoryService.removeIssued(player) -- as a death would: a fresh kit on coming back
			profile.expedition.combatLogged = true
		end)
	end
	profile.expedition.logout = {
		x = position.X,
		y = position.Y,
		z = position.Z,
		area = area,
	}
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
		player.CharacterRemoving:Connect(function(character: Model)
			local root = rootOf(character)
			local humanoid = character:FindFirstChildOfClass("Humanoid")
			if root then
				lastBody[player] = {
					position = root.Position,
					alive = humanoid ~= nil and humanoid.Health > 0,
					at = os.clock(),
				}
			end
		end)
		player.CharacterAdded:Connect(function(character: Model)
			lastBody[player] = nil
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
			lastBody[player] = nil
			diedAt[player] = nil
			spawnedThisSession[player] = nil
		end)
	end)
end

return ExpeditionService
