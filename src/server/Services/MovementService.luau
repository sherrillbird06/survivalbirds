--!strict
-- Server view of player movement. Character physics are client-owned (Roblox
-- network ownership), so the server records the validated stance, look pitch
-- and lean as character attributes. AI uses Stance for aiming and detection;
-- every client's PoseController uses all three to pose other players.
-- Speed and teleport sanity checks land with the PvP layer (M8).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Types = require(ReplicatedStorage.Shared.Types)
local Net = require(ReplicatedStorage.Shared.Net)
local Guard = require(ReplicatedStorage.Shared.Util.Guard)
local Actions = require(ReplicatedStorage.Shared.Config.Actions)

local STANCES: { Types.Stance } = { "Stand", "Crouch", "Prone" }
local MAX_PITCH = 1.4

local MovementService = {}

local function round(value: number): number
	return math.round(value * 100) / 100
end

function MovementService.init()
	Net.SetStance:onServer(function(payload: unknown): Types.Stance?
		return Guard.oneOf(payload, STANCES) :: Types.Stance?
	end, function(player: Player, stance: Types.Stance)
		local character = player.Character
		if character then
			character:SetAttribute("Stance", stance)
		end
	end)

	-- A hand-keyed action (Config/Actions) shown to everyone: which, and when it started.
	Net.Act:onServer(function(payload: unknown): string?
		return if Actions.get(payload) then payload :: string else nil
	end, function(player: Player, id: string)
		local character = player.Character
		if character then
			character:SetAttribute("ActId", id)
			character:SetAttribute("ActAt", Workspace:GetServerTimeNow())
		end
	end)

	Net.AimState:onServer(function(payload: unknown): Types.AimState?
		local raw = Guard.table(payload, 4)
		local pitch = raw and Guard.number(raw.pitch, -MAX_PITCH, MAX_PITCH)
		local lean = raw and Guard.number(raw.lean, -1, 1)
		if pitch == nil or lean == nil then
			return nil
		end
		return {
			pitch = pitch,
			lean = lean,
			aiming = raw ~= nil and raw.aiming == true,
			watch = raw ~= nil and raw.watch == true,
		}
	end, function(player: Player, aim: Types.AimState)
		local character = player.Character
		if character then
			character:SetAttribute("AimPitch", round(aim.pitch))
			character:SetAttribute("Lean", round(aim.lean))
			character:SetAttribute("Aiming", aim.aiming)
			character:SetAttribute("CheckingWatch", aim.watch)
		end
	end)
end

return MovementService
