--!strict
-- Encounters (Config/Encounters; testers, 2026-12-02: "there were no enemies to fight"). Every few
-- seconds, for each living player out on the surface and outside a shelter: once nothing hostile
-- has been near them for a while, a group turns up a short walk away, on open ground, picked by the
-- air there. A group nobody is near any more slips away quietly. The map's fixed spawns
-- (SpawnService) are untouched.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Encounters = require(Shared.Config.Encounters)
local Radiation = require(Shared.Config.Radiation)
local Areas = require(Shared.Config.Areas)
local Map = require(Shared.Config.Map)
local CombatConfig = require(Shared.Config.Combat)
local WorldClock = require(Shared.Util.WorldClock)
local AiService = require(script.Parent.AiService)
local CreatureService = require(script.Parent.CreatureService)
local ZoneService = require(script.Parent.ZoneService)
local TravelService = require(script.Parent.TravelService)

type Active = {
	kind: "Squad" | "Pack",
	group: any, -- AiService squad or CreatureService pack
	owner: Player,
	farSince: number?,
	wiped: boolean,
}

local EncounterService = { priority = 86 }

local active: { Active } = {}
local quietSince: { [Player]: number } = {}
local quietFor: { [Player]: number } = {}
local rng = Random.new()

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
local roomParams = OverlapParams.new()
roomParams.FilterType = Enum.RaycastFilterType.Include

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function calm(position: Vector3): boolean
	for _, zoneId in Encounters.CALM_ZONES do
		if ZoneService.contains(zoneId, position) then
			return true
		end
	end
	return false
end

-- Living hostiles (tagged combatants that aren't players) within `range` of `position`.
local function hostilesNear(position: Vector3, range: number): number
	local count = 0
	for _, model in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
		if model:IsA("Model") and Players:GetPlayerFromCharacter(model) == nil then
			local humanoid = model:FindFirstChildOfClass("Humanoid")
			if
				humanoid
				and humanoid.Health > 0
				and (model:GetPivot().Position - position).Magnitude < range
			then
				count += 1
			end
		end
	end
	return count
end

-- The members' positions, for whether anyone is near the group.
local function membersOf(entry: Active): { Vector3 }
	local positions = {}
	for _, member in entry.group.members or {} do
		local model = member.model
		if model and model.Parent then
			table.insert(positions, model:GetPivot().Position)
		end
	end
	return positions
end

local function nearestPlayer(positions: { Vector3 }): number
	local nearest = math.huge
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root then
			for _, position in positions do
				nearest = math.min(nearest, (root.Position - position).Magnitude)
			end
		end
	end
	return nearest
end

-- Open ground a short walk from `from`, at about the player's height (not a roof, not water, not
-- inside a wall or a shelter, not over the area's edge). Nil if none turned up.
local function spotNear(from: Vector3): Vector3?
	local map = Workspace:FindFirstChild("Map")
	local include: { Instance } = { Workspace.Terrain }
	if map then
		table.insert(include, map)
	end
	groundParams.FilterDescendantsInstances = include
	roomParams.FilterDescendantsInstances = include
	local area = Areas.current()
	for _ = 1, 10 do
		local angle = rng:NextNumber() * math.pi * 2
		local distance = rng:NextNumber(Encounters.RANGE.min, Encounters.RANGE.max)
		local x = from.X + math.cos(angle) * distance
		local z = from.Z + math.sin(angle) * distance
		local hit = Workspace:Raycast(Vector3.new(x, from.Y + 80, z), Vector3.yAxis * -200, groundParams)
		if
			hit
			and hit.Material ~= Enum.Material.Water
			and hit.Normal.Y > 0.75
			and math.abs(hit.Position.Y - from.Y) < 20
			and Areas.contains(area, hit.Position)
			and Map.districtAt(hit.Position.X, hit.Position.Z) ~= nil
			and not calm(hit.Position)
		then
			local body = CFrame.new(hit.Position + Vector3.yAxis * 3.5)
			if #Workspace:GetPartBoundsInBox(body, Vector3.new(4, 5, 4), roomParams) == 0 then
				return hit.Position
			end
		end
	end
	return nil
end

local function send(player: Player, root: BasePart): boolean
	local spot = spotNear(root.Position)
	if spot == nil then
		return false
	end
	local level = Radiation.levelAt(spot)
	local group = Encounters.pick(level, WorldClock.isNight(), rng)
	local entry: Active = { kind = group.kind, group = nil, owner = player, farSince = nil, wiped = false }
	local function wiped()
		entry.wiped = true
	end
	if group.kind == "Squad" and group.faction and group.roles then
		entry.group = AiService.spawnSquad({
			faction = group.faction,
			origin = spot,
			roles = group.roles :: any,
			onWiped = wiped,
		})
	elseif group.creature then
		entry.group = CreatureService.spawnPack({ creature = group.creature, origin = spot, onWiped = wiped })
	end
	if entry.group == nil then
		return false
	end
	table.insert(active, entry)
	return true
end

local function remove(entry: Active)
	if entry.group and not entry.wiped then
		if entry.kind == "Squad" then
			AiService.despawnSquad(entry.group)
		else
			CreatureService.despawnPack(entry.group)
		end
	end
	local index = table.find(active, entry)
	if index then
		table.remove(active, index)
	end
end

local function sentAfter(player: Player): number
	local count = 0
	for _, entry in active do
		if entry.owner == player then
			count += 1
		end
	end
	return count
end

local function tick()
	local now = os.clock()
	-- groups wiped out, or nobody near any more
	for i = #active, 1, -1 do
		local entry = active[i]
		local positions = membersOf(entry)
		if entry.wiped or #positions == 0 then
			table.remove(active, i)
		elseif nearestPlayer(positions) > Encounters.LEAVE then
			entry.farSince = entry.farSince or now
			if now - (entry.farSince :: number) > Encounters.LEAVE_SECONDS then
				remove(entry)
			end
		else
			entry.farSince = nil
		end
	end
	-- the players it's been quiet around
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root == nil or calm(root.Position) or TravelService.isTravelling(player) then
			quietSince[player] = now
			continue
		end
		if hostilesNear(root.Position, Encounters.NEAR) > 0 then
			quietSince[player] = now
			continue
		end
		local since = quietSince[player] or now
		quietSince[player] = since
		quietFor[player] = quietFor[player]
			or rng:NextNumber(Encounters.QUIET_SECONDS.min, Encounters.QUIET_SECONDS.max)
		if
			now - since >= quietFor[player]
			and #active < Encounters.MAX_TOTAL
			and sentAfter(player) < Encounters.MAX_PER_PLAYER
		then
			if send(player, root) then
				quietSince[player] = now
				quietFor[player] = nil
			end
		end
	end
end

function EncounterService.start()
	if Areas.current() == "Hub" or Map.WORLD ~= "Greybox" then
		return -- nobody to meet in the Undercroft or on the dev range
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		quietSince[player] = nil
		quietFor[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(Encounters.TICK)
			local ok, problem: any = pcall(tick)
			if not ok then
				warn(`[EncounterService] {problem}`)
			end
		end
	end)
end

return EncounterService
