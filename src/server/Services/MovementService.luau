--!strict
-- Server view of player movement. Character physics are client-owned (Roblox
-- network ownership), so the server records the validated stance as a character
-- attribute for hitboxes, AI hearing and stance animation on other clients.
-- Speed and teleport sanity checks land with the PvP layer (M8).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Types = require(ReplicatedStorage.Shared.Types)
local Net = require(ReplicatedStorage.Shared.Net)
local Guard = require(ReplicatedStorage.Shared.Util.Guard)

local STANCES: { Types.Stance } = { "Stand", "Crouch", "Prone" }

local MovementService = {}

function MovementService.init()
	Net.SetStance:onServer(function(payload: unknown): Types.Stance?
		return Guard.oneOf(payload, STANCES) :: Types.Stance?
	end, function(player: Player, stance: Types.Stance)
		local character = player.Character
		if character then
			character:SetAttribute("Stance", stance)
		end
	end)
end

return MovementService
