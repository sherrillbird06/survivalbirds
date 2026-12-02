--!strict
-- Session flow for the main menu (brief §7.1): characters don't spawn on join.
-- The client deploys from the menu once its profile is loaded; after a death
-- the server brings the character back at a safehouse spawn.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Net = require(ReplicatedStorage.Shared.Net)
local Guard = require(ReplicatedStorage.Shared.Util.Guard)
local CorpseService = require(script.Parent.CorpseService)
local DataService = require(script.Parent.DataService)
local TravelService = require(script.Parent.TravelService)
local Arrival = require(script.Parent.Parent.Util.Arrival)

local RESPAWN_SECONDS = 6

local deployed: { [Player]: boolean } = {}

local function spawnCharacter(player: Player)
	task.spawn(function()
		local ok, err = pcall(function()
			player:LoadCharacterAsync()
		end)
		if not ok then
			warn(`[SessionService] could not spawn {player.Name}: {err}`)
		end
	end)
end

local SessionService = { priority = 1 }

local function alive(player: Player): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0
end

-- Spawns the player's character if it's ready to play and not already in the world.
function SessionService.deploy(player: Player): boolean
	if DataService.get(player) == nil or alive(player) or deployed[player] then
		return false
	end
	if
		TravelService.resume(player, function(left: Player)
			-- couldn't get back out there: into the Undercroft after all
			if left.Parent == Players and not alive(left) and not deployed[left] then
				deployed[left] = true
				spawnCharacter(left)
			end
		end)
	then
		return true -- logged out out in an area: going straight back there (TravelService)
	end
	deployed[player] = true
	spawnCharacter(player)
	return true
end

function SessionService.init()
	Players.CharacterAutoLoads = false
	Net.Deploy:onServer(function(payload: unknown): boolean?
		return Guard.boolean(payload)
	end, function(player: Player)
		SessionService.deploy(player)
	end)
end

function SessionService.start()
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			local humanoid = character:WaitForChild("Humanoid", 10)
			if character:WaitForChild("HumanoidRootPart", 10) then
				-- a second player on the spawn lands on the first one's head: step aside
				task.defer(Arrival.settle, character)
			end
			if humanoid and humanoid:IsA("Humanoid") then
				humanoid.Died:Once(function()
					task.delay(RESPAWN_SECONDS, function()
						if
							player.Parent == Players
							and deployed[player]
							and player.Character == character
						then
							CorpseService.keep(character) -- respawning removes the original
							spawnCharacter(player)
						end
					end)
				end)
			end
		end)
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		deployed[player] = nil
	end)
end

return SessionService
