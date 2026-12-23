--!strict
-- Player-vs-player layer (brief §6; Config/Pvp, Util/PvpRules). It judges
-- every player-on-player hit for CombatService. It runs rogue status: the
-- clock pauses inside safe zones, a bounty sits on the rogue, and every
-- player sees them through the Rogue and Bounty character attributes. It
-- settles deaths: contaminated gear and a rogue's share of carried loot fall
-- as public drops anyone can take, and whoever kills a rogue claims the
-- bounty. It also keeps each player's PvP HUD state current.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local PvpConfig = require(Shared.Config.Pvp)
local Expedition = require(Shared.Config.Expedition)
local GearLooks = require(Shared.Config.GearLooks)
local PvpRules = require(Shared.Util.PvpRules)
local TestMode = require(script.Parent.Parent.Config.TestMode)
local DataService = require(script.Parent.DataService)
local CombatService = require(script.Parent.CombatService)
local InventoryService = require(script.Parent.InventoryService)
local LootService = require(script.Parent.LootService)
local QuestService = require(script.Parent.QuestService)
local ZoneService = require(script.Parent.ZoneService)

local TICK = 1 -- seconds between rogue timer checks

local settled: { [Model]: boolean } = setmetatable({}, { __mode = "k" }) :: any

local PvpService = { priority = 40 }

local function now(): number
	return Workspace:GetServerTimeNow()
end

local function rootOf(player: Player): BasePart?
	local character = player.Character
	return if character then character:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

local function isRogue(player: Player): boolean
	local profile = DataService.get(player)
	return profile ~= nil and profile.rogueStatus.active
end

-- Where a player stands, for the rules (by position, so it holds at the moment of death).
local function sideOf(player: Player): PvpRules.Side
	local root = rootOf(player)
	local position = if root then root.Position else nil
	local safe = false
	if position then
		for _, zoneId in PvpConfig.SAFE_ZONES do
			safe = safe or ZoneService.contains(zoneId, position)
		end
	end
	return {
		safe = safe,
		contested = position ~= nil and ZoneService.contains(PvpConfig.CONTESTED_ZONE, position),
		rogue = isRogue(player),
	}
end

local function sendState(player: Player)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	local side = sideOf(player)
	local status = profile.rogueStatus
	Net.PvpState:fireClient(player, {
		rogue = status.active,
		rogueEndsAt = status.expiresAt,
		bounty = status.bounty,
		contested = side.contested,
		safe = side.safe,
		contaminated = InventoryService.countContaminated(player),
		contaminatedLimit = PvpConfig.CONTAMINATED.limit,
	})
end

-- The Rogue / Bounty attributes other clients draw the red marker from.
local function syncMarker(player: Player)
	local profile = DataService.get(player)
	local character = player.Character
	if profile == nil or character == nil then
		return
	end
	local status = profile.rogueStatus
	character:SetAttribute("Rogue", if status.active then true else nil)
	character:SetAttribute("Bounty", if status.active then status.bounty else nil)
end

local function changed(player: Player)
	syncMarker(player)
	DataService.replicate(player)
	sendState(player)
end

-- Tells every other player near `player` (within the marker range).
local function announce(player: Player, text: string)
	local root = rootOf(player)
	for _, other in Players:GetPlayers() do
		local otherRoot = rootOf(other)
		if
			other ~= player
			and root
			and otherRoot
			and (otherRoot.Position - root.Position).Magnitude <= PvpConfig.ROGUE.markerRange
		then
			InventoryService.notify(other, text, "Warning")
		end
	end
end

-- Starts rogue status, or restarts its clock.
function PvpService.goRogue(player: Player)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	local status = profile.rogueStatus
	local fresh = not status.active
	status.active = true
	status.expiresAt = now() + PvpConfig.ROGUE.duration
	if fresh then
		status.bounty = PvpConfig.ROGUE.bounty
		InventoryService.notify(player, "YOU WENT ROGUE", "Warning")
		announce(player, `{string.upper(player.DisplayName)} WENT ROGUE`)
		changed(player)
	else
		sendState(player)
	end
end

function PvpService.clearRogue(player: Player, message: string?)
	local profile = DataService.get(player)
	if profile == nil or not profile.rogueStatus.active then
		return
	end
	profile.rogueStatus.active = false
	profile.rogueStatus.bounty = 0
	profile.rogueStatus.expiresAt = 0
	if message then
		InventoryService.notify(player, message, "Info")
	end
	changed(player)
end

-- CombatService asks this for every player-on-player hit.
local function canDamage(attacker: Player, victim: Player): boolean
	if attacker == victim or TestMode.mixed(attacker, victim) then
		return false -- a tester's free guns never cost a normal player their gear
	end
	local verdict = PvpRules.judge(sideOf(attacker), sideOf(victim))
	if verdict.allowed and verdict.goesRogue then
		PvpService.goRogue(attacker)
	end
	return verdict.allowed
end

local function payBounty(killer: Player, bounty: number)
	local profile = DataService.get(killer)
	if profile == nil then
		return
	end
	profile.currency.scrip += bounty
	InventoryService.notify(killer, `BOUNTY CLAIMED  +{bounty} SCRIP`, "Quest")
	QuestService.awardXp(killer, PvpConfig.ROGUE.bountyXp)
	DataService.replicate(killer)
end

-- What a death costs: everything carried and worn falls (but the knife), the issued kit is gone;
-- a rogue's killer claims the bounty, and a rogue killing an innocent raises their own. Runs once
-- per character.
local function settle(player: Player, character: Model, killer: Model?)
	if settled[character] then
		return
	end
	settled[character] = true
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	-- a body that fell out of the world has no root left: it still dies with everything on it,
	-- which is lost to the void
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local victimSide = sideOf(player)
	local rogue = profile.rogueStatus.active
	local bounty = profile.rogueStatus.bounty
	local worn = InventoryService.getEquipped(player, "Backpack") -- the pack they leave looks like it
	local style = GearLooks.packStyle(if worn then worn.rarity else nil)
	local dropped = InventoryService.strip(player, function(item, _template): number
		local have = item.count or 1
		return have -- everything falls where you die; the knife and the issued kit never do (strip)
	end, true)
	InventoryService.removeIssued(player)
	if #dropped > 0 and root then
		-- it lies there in their pack a good while: there's a chance to go back for it
		-- (Config/Expedition)
		LootService.dropPack(player, style, dropped, root.Position, Expedition.DEATH_DROP_SECONDS)
		InventoryService.notify(player, "YOU DROPPED EVERYTHING YOU CARRIED", "Warning")
	elseif #dropped > 0 then
		InventoryService.notify(player, "EVERYTHING YOU CARRIED IS LOST", "Warning")
	end

	local killerPlayer = if killer then Players:GetPlayerFromCharacter(killer) else nil
	if killerPlayer and killerPlayer ~= player then
		if rogue then
			payBounty(killerPlayer, bounty)
		elseif PvpRules.raisesBounty(sideOf(killerPlayer), victimSide) then
			local killerProfile = DataService.get(killerPlayer)
			if killerProfile then
				killerProfile.rogueStatus.bounty += PvpConfig.ROGUE.bountyPerKill
				InventoryService.notify(
					killerPlayer,
					`BOUNTY RAISED TO {killerProfile.rogueStatus.bounty}`,
					"Warning"
				)
				changed(killerPlayer)
			end
		end
	end
	if rogue then
		PvpService.clearRogue(player, "ROGUE STATUS CLEARED")
	end
	sendState(player)
end

local function tick()
	local t = now()
	for _, player in Players:GetPlayers() do
		local profile = DataService.get(player)
		if profile and profile.rogueStatus.active then
			if sideOf(player).safe then
				profile.rogueStatus.expiresAt += TICK -- hiding in a safehouse doesn't run the clock down
				sendState(player)
			elseif t >= profile.rogueStatus.expiresAt then
				PvpService.clearRogue(player, "ROGUE STATUS EXPIRED")
			end
		end
	end
end

local function isPvpZone(zoneId: string): boolean
	return zoneId == PvpConfig.CONTESTED_ZONE or table.find(PvpConfig.SAFE_ZONES, zoneId) ~= nil
end

function PvpService.init()
	CombatService.setPlayerDamageRule(canDamage)
end

function PvpService.start()
	-- deferred so quests read the victim's rogue status before it is cleared
	CombatService.Defeated:Connect(function(victim: Model, killer: Model?)
		local player = Players:GetPlayerFromCharacter(victim)
		if player then
			task.defer(settle, player, victim, killer)
		end
	end)

	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			local humanoid = character:WaitForChild("Humanoid") :: Humanoid
			syncMarker(player)
			sendState(player)
			humanoid.Died:Connect(function()
				task.defer(settle, player, character, nil) -- falls and other non-combat deaths
			end)
		end)
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end

	DataService.ProfileLoaded:Connect(function(player: Player)
		local profile = DataService.get(player)
		if profile and profile.rogueStatus.active and now() >= profile.rogueStatus.expiresAt then
			PvpService.clearRogue(player, nil) -- ran out while offline
		end
		sendState(player)
	end)
	InventoryService.Changed:Connect(sendState)

	ZoneService.Entered:Connect(function(player: Player, zoneId: string)
		if zoneId == PvpConfig.CONTESTED_ZONE then
			InventoryService.notify(player, "CONTESTED ZONE: PVP ALWAYS ON", "Warning")
		end
		if isPvpZone(zoneId) then
			sendState(player)
		end
	end)
	ZoneService.Left:Connect(function(player: Player, zoneId: string)
		if isPvpZone(zoneId) then
			sendState(player)
		end
	end)

	task.spawn(function()
		while true do
			task.wait(TICK)
			tick()
		end
	end)
end

return PvpService
