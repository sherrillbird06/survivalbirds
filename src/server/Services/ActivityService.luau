--!strict
-- World activities (brief §4.1 clear/capture and escort/defend, §6 events).
-- Hold: started from its ActivityStart prompt; enemy waves spawn on a ring and
-- converge on the zone; it succeeds when every wave is down and fails when the
-- zone stays empty too long. Capture: a control point that is captured when no
-- hostile faction member is left in its zone while a player stands in it.
-- Completed fires (activityId, kind, players in the zone) for quests.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Activities = require(Shared.Config.Activities)
local AiRoles = require(Shared.Config.AiRoles)
local CombatConfig = require(Shared.Config.Combat)
local AiService = require(script.Parent.AiService)
local ZoneService = require(script.Parent.ZoneService)
local InventoryService = require(script.Parent.InventoryService)

type Activity = Activities.Activity
type RunState = "Idle" | "Active" | "Cooldown" | "Held" | "Captured"
type Run = {
	def: Activity,
	state: RunState,
	wave: number,
	token: number, -- bumped when a run ends, so stale wave callbacks do nothing
	emptySince: number?,
	cooldownUntil: number,
	hostiles: number,
	prompts: { ProximityPrompt },
}

local BANNER_RANGE = 140 -- studs from the zone center that see the banner
local TICK = 1

local runs: { [string]: Run } = {}

local ActivityService = {
	priority = 75,
	-- Fires (activityId, kind, players) when an activity is completed.
	Completed = Signal.new(),
}

local function audience(run: Run): { Player }
	local center = ZoneService.center(run.def.zone)
	local list = ZoneService.playersIn(run.def.zone)
	if center == nil then
		return list
	end
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root and (root.Position - center).Magnitude <= BANNER_RANGE and not table.find(list, player) then
			table.insert(list, player)
		end
	end
	return list
end

local function broadcast(run: Run, text: string, state: "Active" | "Completed" | "Failed")
	local payload = { id = run.def.id, title = run.def.title, text = text, state = state }
	for _, player in audience(run) do
		Net.ActivityState:fireClient(player, payload)
	end
end

local function setPrompts(run: Run, enabled: boolean)
	for _, prompt in run.prompts do
		prompt.Enabled = enabled
	end
end

local function finish(run: Run, success: boolean)
	run.token += 1
	run.state = "Cooldown"
	run.cooldownUntil = os.clock() + (if success then run.def.cooldown else 10)
	if success then
		local players = ZoneService.playersIn(run.def.zone)
		broadcast(run, if run.def.kind == "Hold" then "DEFENSE SUCCESSFUL" else "AREA SECURED", "Completed")
		ActivityService.Completed:Fire(run.def.id, run.def.kind, players)
	else
		broadcast(run, "FAILED", "Failed")
	end
end

local function nextWave(run: Run, token: number)
	local waves = run.def.waves or {}
	if run.token ~= token or run.state ~= "Active" then
		return
	end
	run.wave += 1
	if run.wave > #waves then
		finish(run, true)
		return
	end
	broadcast(run, `WAVE {run.wave} / {#waves}`, "Active")
	local center = ZoneService.center(run.def.zone) or Vector3.zero
	local angle = math.random() * math.pi * 2
	local radius = run.def.spawnRadius or 40
	local origin = center + Vector3.new(math.cos(angle) * radius, 0, math.sin(angle) * radius)
	local roles: { AiRoles.Role } = {}
	for _, role in waves[run.wave].roles do
		table.insert(roles, role :: AiRoles.Role)
	end
	AiService.spawnSquad({
		faction = run.def.hostileFaction,
		origin = origin,
		roles = roles,
		config = { behavior = "Aggressive", commands = { hold = center }, sightRange = 200 },
		onWiped = function()
			task.delay(run.def.waveDelay or 5, nextWave, run, token)
		end,
	})
end

-- A player starts a Hold activity at its prompt.
function ActivityService.begin(activityId: string, player: Player): boolean
	local run = runs[activityId]
	if run == nil or run.def.kind ~= "Hold" then
		return false
	end
	if run.state ~= "Idle" then
		InventoryService.notify(player, "NOT READY YET", "Info")
		return false
	end
	run.state = "Active"
	run.wave = 0
	run.emptySince = nil
	setPrompts(run, false)
	nextWave(run, run.token)
	return true
end

local function hostilesIn(run: Run): number
	local count = 0
	for _, instance in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
		local model = instance :: Model
		local humanoid = model:FindFirstChildOfClass("Humanoid")
		local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if
			model:GetAttribute("Faction") == run.def.hostileFaction
			and humanoid
			and humanoid.Health > 0
			and root
			and ZoneService.contains(run.def.zone, root.Position)
		then
			count += 1
		end
	end
	return count
end

local function tickHold(run: Run, now: number)
	if run.state == "Cooldown" and now >= run.cooldownUntil then
		run.state = "Idle"
		setPrompts(run, true)
	elseif run.state == "Active" then
		if #ZoneService.playersIn(run.def.zone) > 0 then
			run.emptySince = nil
		elseif run.emptySince == nil then
			run.emptySince = now
		elseif now - run.emptySince > (run.def.abandonAfter or 20) then
			finish(run, false)
		end
	end
end

local function tickCapture(run: Run, now: number)
	local hostiles = hostilesIn(run)
	local players = ZoneService.playersIn(run.def.zone)
	if run.state == "Held" then
		if hostiles == 0 and #players > 0 then
			run.state = "Captured"
			run.cooldownUntil = now + run.def.cooldown
			broadcast(run, "AREA SECURED", "Completed")
			ActivityService.Completed:Fire(run.def.id, run.def.kind, players)
		elseif #players > 0 and hostiles ~= run.hostiles then
			broadcast(run, `HOSTILES REMAINING: {hostiles}`, "Active")
		end
	elseif run.state == "Captured" and now >= run.cooldownUntil and hostiles > 0 then
		run.state = "Held" -- retaken once the cooldown is over and enemies are back
	end
	run.hostiles = hostiles
end

local function setupStart(instance: Instance)
	local activityId = instance:GetAttribute("ActivityId")
	local run = if type(activityId) == "string" then runs[activityId] else nil
	if not instance:IsA("BasePart") or run == nil then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	prompt.ActionText = "Start"
	prompt.ObjectText = run.def.title
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = 1
	prompt.MaxActivationDistance = 10
	prompt.RequiresLineOfSight = false
	prompt.Enabled = run.state == "Idle"
	prompt.Parent = instance
	prompt.Triggered:Connect(function(player: Player)
		ActivityService.begin(run.def.id, player)
	end)
	table.insert(run.prompts, prompt)
end

-- Current state name, for QA and the quest log.
function ActivityService.state(activityId: string): string?
	local run = runs[activityId]
	return if run then run.state else nil
end

function ActivityService.init()
	for id, def in Activities.all() do
		runs[id] = {
			def = def,
			state = if def.kind == "Hold" then "Idle" else "Held",
			wave = 0,
			token = 0,
			emptySince = nil,
			cooldownUntil = 0,
			hostiles = -1,
			prompts = {},
		}
	end
end

function ActivityService.start()
	CollectionService:GetInstanceAddedSignal(Activities.START_TAG):Connect(setupStart)
	for _, instance in CollectionService:GetTagged(Activities.START_TAG) do
		setupStart(instance)
	end
	task.spawn(function()
		while true do
			task.wait(TICK)
			local now = os.clock()
			for _, run in runs do
				if run.def.kind == "Hold" then
					tickHold(run, now)
				else
					tickCapture(run, now)
				end
			end
		end
	end)
end

return ActivityService
