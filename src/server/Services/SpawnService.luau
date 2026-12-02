--!strict
-- Keeps the map's tagged enemy spawns populated near players (brief §8:
-- spawn zones are tagged parts; §5.2: AI stays cheap where nobody is).
--   NpcSpawn       Faction, Roles ("Rusher,Sniper"), Patrol? (loop radius), Respawn, Time?
--   CreatureSpawn  Creature, Respawn, Time?
-- A spawn fills when a player comes within ACTIVATE_RANGE, is removed quietly
-- (no loot or credit) once nobody has been within DEACTIVATE_RANGE for
-- IDLE_SECONDS, and after being wiped waits its Respawn seconds. A spawn with
-- a Time ("Day" / "Night") only fills at that time of day, and slips away
-- once its time is over and nobody is within WITNESS_RANGE. Some spawns sit out a while
-- (QUIET_CHANCE), so not every street is always occupied.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AiRoles = require(ReplicatedStorage.Shared.Config.AiRoles)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local WorldClock = require(ReplicatedStorage.Shared.Util.WorldClock)
local AiService = require(script.Parent.AiService)
local CreatureService = require(script.Parent.CreatureService)

type Entry = {
	part: BasePart,
	kind: "Squad" | "Pack",
	group: any?, -- AiService squad or CreatureService pack
	respawnAt: number,
	farSince: number?,
}

local ACTIVATE_RANGE = 850
local DEACTIVATE_RANGE = 1000
local IDLE_SECONDS = 30
local WITNESS_RANGE = 250
local TICK = 2
-- Room for quiet: each time a spawn could fill, it may stay empty for a while instead, more often
-- in the safer districts (by Config/Map tier). Dangerous places are reliably dangerous. Cut back
-- after the first testers found nothing to fight (2026-12-02; EncounterService adds the rest).
local QUIET_CHANCE: { [number]: number } = { [1] = 0.15, [2] = 0.1, [3] = 0 }
local QUIET_SECONDS = { min = 480, max = 900 }
local rng = Random.new()

-- Rolls whether this spawn sits out this time; if so it won't try again for a while.
local function staysQuiet(entry: Entry, now: number): boolean
	local position = entry.part.Position
	local district = Map.districtAt(position.X, position.Z)
	local chance = QUIET_CHANCE[if district then district.tier else 1] or 0.3
	if rng:NextNumber() < chance then
		entry.respawnAt = now + rng:NextNumber(QUIET_SECONDS.min, QUIET_SECONDS.max)
		return true
	end
	return false
end

local entries: { Entry } = {}

local SpawnService = { priority = 85 }

local function nearestPlayer(position: Vector3): number
	local nearest = math.huge
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root then
			nearest = math.min(nearest, (root.Position - position).Magnitude)
		end
	end
	return nearest
end

local function patrolRoute(center: Vector3, radius: number): { Vector3 }
	return {
		center + Vector3.new(radius, 0, 0),
		center + Vector3.new(0, 0, radius),
		center + Vector3.new(-radius, 0, 0),
		center + Vector3.new(0, 0, -radius),
	}
end

local function wiped(entry: Entry)
	local respawn = entry.part:GetAttribute("Respawn")
	entry.group = nil
	entry.respawnAt = os.clock() + (if type(respawn) == "number" then respawn else 120)
end

local function fill(entry: Entry)
	local part = entry.part
	local origin = part.Position - Vector3.yAxis * 0.5
	if entry.kind == "Squad" then
		local faction = part:GetAttribute("Faction")
		local rolesText = part:GetAttribute("Roles")
		local patrol = part:GetAttribute("Patrol")
		local roles: { AiRoles.Role } = {}
		for _, role in string.split(if type(rolesText) == "string" then rolesText else "Rusher", ",") do
			table.insert(roles, role :: AiRoles.Role)
		end
		entry.group = AiService.spawnSquad({
			faction = if type(faction) == "string" then faction else "Scavengers",
			origin = origin,
			roles = roles,
			config = if type(patrol) == "number"
				then { commands = { patrol = patrolRoute(origin, patrol) } }
				else nil,
			onWiped = function()
				wiped(entry)
			end,
		})
	else
		local creature = part:GetAttribute("Creature")
		entry.group = CreatureService.spawnPack({
			creature = if type(creature) == "string" then creature else "PackHunter",
			origin = origin,
			onWiped = function()
				wiped(entry)
			end,
		})
	end
end

local function empty(entry: Entry)
	local group = entry.group
	if group == nil then
		return
	end
	if entry.kind == "Squad" then
		AiService.despawnSquad(group)
	else
		CreatureService.despawnPack(group)
	end
	entry.group = nil -- respawnAt is unchanged: it refills when players come back
end

-- Active groups / total spawns, for QA and the streaming test.
function SpawnService.counts(): (number, number)
	local active = 0
	for _, entry in entries do
		if entry.group then
			active += 1
		end
	end
	return active, #entries
end

local function add(instance: Instance, kind: "Squad" | "Pack")
	if instance:IsA("BasePart") then
		table.insert(entries, { part = instance, kind = kind, group = nil, respawnAt = 0, farSince = nil })
	end
end

function SpawnService.start()
	local function watch(tag: string, kind: "Squad" | "Pack")
		CollectionService:GetInstanceAddedSignal(tag):Connect(function(instance: Instance)
			add(instance, kind)
		end)
		for _, instance in CollectionService:GetTagged(tag) do
			add(instance, kind)
		end
	end
	watch("NpcSpawn", "Squad")
	watch("CreatureSpawn", "Pack")
	task.wait(1) -- cover points first
	while true do
		local now = os.clock()
		for _, entry in entries do
			local distance = nearestPlayer(entry.part.Position)
			local time = entry.part:GetAttribute("Time")
			local inTime = WorldClock.allows(if type(time) == "string" then time else nil)
			if entry.group == nil then
				if
					distance < ACTIVATE_RANGE
					and now >= entry.respawnAt
					and inTime
					and not staysQuiet(entry, now)
				then
					fill(entry)
				end
			elseif not inTime and distance > WITNESS_RANGE then
				entry.farSince = nil
				empty(entry) -- night raiders melt away at dawn, unseen
			elseif distance > DEACTIVATE_RANGE then
				entry.farSince = entry.farSince or now
				if now - (entry.farSince :: number) > IDLE_SECONDS then
					entry.farSince = nil
					empty(entry)
				end
			else
				entry.farSince = nil
			end
		end
		task.wait(TICK)
	end
end

return SpawnService
