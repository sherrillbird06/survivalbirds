--!strict
-- Healing over time (Config/Recovery): rest in a safe zone heals you to full; on the surface only
-- light wounds close by themselves, slowly, once you've been left alone for a while. Medkits do
-- the rest (InventoryService). Roblox's default regeneration is replaced by an empty Health script
-- in StarterCharacterScripts.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Recovery = require(Shared.Config.Recovery)
local PvpConfig = require(Shared.Config.Pvp)

local CombatService = require(script.Parent.CombatService)
local ZoneService = require(script.Parent.ZoneService)

local hurtAt: { [Player]: number } = {}

local RecoveryService = { priority = 61 }

local function isSafe(position: Vector3): boolean
	for _, zoneId in PvpConfig.SAFE_ZONES do
		if ZoneService.contains(zoneId, position) then
			return true
		end
	end
	return false
end

local function heal(player: Player, now: number)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid == nil or root == nil or not root:IsA("BasePart") then
		return
	end
	if humanoid.Health <= 0 or humanoid.Health >= humanoid.MaxHealth then
		return
	end
	if isSafe(root.Position) then
		humanoid.Health = math.min(humanoid.MaxHealth, humanoid.Health + Recovery.SAFE_RATE * Recovery.TICK)
		return
	end
	local cap = humanoid.MaxHealth * Recovery.LIGHT_CAP
	if humanoid.Health < cap and now - (hurtAt[player] or -math.huge) >= Recovery.LIGHT_DELAY then
		humanoid.Health = math.min(cap, humanoid.Health + Recovery.LIGHT_RATE * Recovery.TICK)
	end
end

function RecoveryService.start()
	CombatService.Damaged:Connect(function(victim: Model)
		local player = Players:GetPlayerFromCharacter(victim)
		if player then
			hurtAt[player] = os.clock()
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		hurtAt[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(Recovery.TICK)
			local now = os.clock()
			for _, player in Players:GetPlayers() do
				heal(player, now)
			end
		end
	end)
end

return RecoveryService
