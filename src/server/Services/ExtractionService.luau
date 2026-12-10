--!strict
-- Helicopter extraction from the Contested Zone (brief §6). A player fires
-- the flare at a landing (the stand tagged "ExtractionPoint"). Everyone near
-- or inside the zone is told, a Scavenger squad answers the flare, and the
-- helicopter is inbound for `callTime` seconds. Then the rope hangs for
-- `window` seconds: anyone on the pad can attach their contaminated loot
-- (ExtractAttach, from a prompt the client shows on the pad), which arrives in
-- their stash clean. Rivals can kill carriers and take their
-- loot before then. The landing then cools down. The server owns the state;
-- clients draw the flare, the helicopter and the markers from ExtractionState.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local Map = require(Shared.Config.Map)
local Areas = require(Shared.Config.Areas)
local PvpConfig = require(Shared.Config.Pvp)
local AiService = require(script.Parent.AiService)
local InventoryService = require(script.Parent.InventoryService)
local QuestService = require(script.Parent.QuestService)
local ZoneService = require(script.Parent.ZoneService)

type State = "Idle" | "Inbound" | "Waiting" | "Cooldown"
type Landing = {
	id: string,
	name: string,
	position: Vector3,
	state: State,
	endsAt: number,
	token: number, -- bumped on every state change, so stale timers do nothing
	wave: any?, -- the squad the flare drew (AiService squad)
	call: ProximityPrompt?,
}

local TAG = "ExtractionPoint"
local ROPE_NOTICE_RANGE = 150

local config = PvpConfig.EXTRACTION
local rng = Random.new()
local landings: { [string]: Landing } = {}
local order: { Landing } = {}

local ExtractionService = { priority = 85 }

local function now(): number
	return Workspace:GetServerTimeNow()
end

local function snapshot(): { Types.ExtractionState }
	local list = {}
	for _, landing in order do
		table.insert(list, {
			id = landing.id,
			name = landing.name,
			position = landing.position,
			state = landing.state,
			endsAt = landing.endsAt,
		})
	end
	return list
end

local function rootOf(player: Player): BasePart?
	local character = player.Character
	return if character then character:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

local function playersNear(position: Vector3, range: number, orInZone: boolean): { Player }
	local list = {}
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if
			root
			and (
				(root.Position - position).Magnitude <= range
				or (orInZone and ZoneService.isIn(player, PvpConfig.CONTESTED_ZONE))
			)
		then
			table.insert(list, player)
		end
	end
	return list
end

local function setState(landing: Landing, state: State, duration: number?): number
	landing.state = state
	landing.endsAt = if duration then now() + duration else 0
	landing.token += 1
	if landing.call then
		landing.call.Enabled = state == "Idle"
	end
	Net.ExtractionState:fireAll(snapshot())
	return landing.token
end

local function clearWave(landing: Landing)
	local wave = landing.wave
	landing.wave = nil
	if wave and #wave.members > 0 then
		AiService.despawnSquad(wave)
	end
end

-- The flare draws a squad in from a random side of the pad.
local function sendWave(landing: Landing)
	clearWave(landing)
	local angle = rng:NextNumber() * math.pi * 2
	local origin = landing.position
		+ Vector3.new(math.cos(angle) * config.waveDistance, 0, math.sin(angle) * config.waveDistance)
	landing.wave = AiService.spawnSquad({
		faction = config.waveFaction,
		origin = origin,
		roles = config.wave :: any,
	})
end

local function finish(landing: Landing)
	local token = setState(landing, "Cooldown", config.cooldown)
	task.delay(config.cooldown, function()
		if landing.token == token then
			clearWave(landing)
			setState(landing, "Idle", nil)
		end
	end)
end

local function lowerRope(landing: Landing)
	local token = setState(landing, "Waiting", config.window)
	for _, player in playersNear(landing.position, ROPE_NOTICE_RANGE, false) do
		InventoryService.notify(player, "ROPE IS DOWN: ATTACH YOUR LOOT", "Quest")
	end
	task.delay(config.window, function()
		if landing.token == token then
			finish(landing)
		end
	end)
end

-- Fires the flare at a landing. Returns whether it was called.
function ExtractionService.call(id: string, player: Player): boolean
	local landing = landings[id]
	if landing == nil or landing.state ~= "Idle" then
		return false
	end
	local token = setState(landing, "Inbound", config.callTime)
	InventoryService.notify(player, "EXTRACTION CALLED: HOLD THE LANDING", "Quest")
	for _, other in playersNear(landing.position, config.alertRange, true) do
		if other ~= player then
			InventoryService.notify(other, `EXTRACTION CALLED: {string.upper(landing.name)}`, "Warning")
		end
	end
	task.delay(config.waveDelay, function()
		if landing.token == token then
			sendWave(landing)
		end
	end)
	task.delay(config.callTime, function()
		if landing.token == token then
			lowerRope(landing)
		end
	end)
	return true
end

local function attach(landing: Landing, player: Player)
	local root = rootOf(player)
	if landing.state ~= "Waiting" or root == nil then
		return
	end
	if (root.Position - landing.position).Magnitude > config.radius + 6 then
		return
	end
	local moved = InventoryService.extract(player)
	if moved == 0 then
		InventoryService.notify(player, "NOTHING CONTAMINATED TO EXTRACT", "Info")
		return
	end
	InventoryService.notify(
		player,
		`EXTRACTED {moved} {if moved == 1 then "ITEM" else "ITEMS"} TO YOUR STASH`,
		"Loot"
	)
	QuestService.emit(player, { type = "Interacted", fields = { target = "Extraction" } })
end

local function prompt(
	parent: Instance,
	action: string,
	object: string,
	hold: number,
	range: number
): ProximityPrompt
	local made = Instance.new("ProximityPrompt")
	made.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	made.ActionText = action
	made.ObjectText = object
	made.KeyboardKeyCode = Enum.KeyCode.F
	made.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	made.HoldDuration = hold
	made.MaxActivationDistance = range
	made.RequiresLineOfSight = false
	made.Parent = parent
	return made
end

-- Hooks a landing's flare stand (built by MapService/Sites) when it appears.
local function setupStand(instance: Instance)
	local id = instance:GetAttribute("ExtractionId")
	local landing = if type(id) == "string" then landings[id] else nil
	if landing == nil or not instance:IsA("BasePart") or landing.call then
		return
	end
	local call = prompt(instance, "Call extraction", landing.name, 1.5, 8)
	call.Triggered:Connect(function(player: Player)
		ExtractionService.call(landing.id, player)
	end)
	landing.call = call
	call.Enabled = landing.state == "Idle"
end

function ExtractionService.init()
	Net.ExtractAttach:onServer(function(payload: unknown): string?
		return Guard.string(payload, 40)
	end, function(player: Player, id: string)
		local landing = landings[id]
		if landing then
			attach(landing, player)
		end
	end)
end

function ExtractionService.start()
	for _, entry in Map.EXTRACTIONS do
		if not Areas.isHere(Map.SITES[entry.site].position) then
			continue -- the landings are in the South-east's place (Config/Areas)
		end
		local landing: Landing = {
			id = entry.id,
			name = entry.name,
			position = Map.SITES[entry.site].position,
			state = "Idle",
			endsAt = 0,
			token = 0,
		}
		landings[entry.id] = landing
		table.insert(order, landing)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(setupStand)
	for _, stand in CollectionService:GetTagged(TAG) do
		setupStand(stand)
	end
	Players.PlayerAdded:Connect(function(player: Player)
		Net.ExtractionState:fireClient(player, snapshot())
	end)
	Net.ExtractionState:fireAll(snapshot())
end

return ExtractionService
