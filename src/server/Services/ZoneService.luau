--!strict
-- Named areas of the map (brief §8: "quest locations are tagged parts").
-- A zone is an invisible box part tagged "Zone" with a ZoneId attribute.
-- Player positions are checked a few times a second; Entered / Left fire on
-- changes, and other services ask which zone a point is in.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signal = require(ReplicatedStorage.Packages.Signal)

local ZONE_TAG = "Zone"
local CHECK_INTERVAL = 0.25

local zones: { [string]: { BasePart } } = {}
local inside: { [Player]: { [string]: boolean } } = {}

local ZoneService = {
	priority = 5,
	-- Fires (player, zoneId) when a player's character enters / leaves a zone.
	Entered = Signal.new(),
	Left = Signal.new(),
}

local function contains(part: BasePart, position: Vector3): boolean
	local relative = part.CFrame:PointToObjectSpace(position)
	local half = part.Size / 2
	return math.abs(relative.X) <= half.X
		and math.abs(relative.Y) <= half.Y
		and math.abs(relative.Z) <= half.Z
end

function ZoneService.contains(zoneId: string, position: Vector3): boolean
	local parts: { BasePart } = zones[zoneId] or {}
	for _, part in parts do
		if contains(part, position) then
			return true
		end
	end
	return false
end

-- The smallest zone containing a point, so a camp inside a district reports the camp.
function ZoneService.zoneAt(position: Vector3): string?
	local best: string? = nil
	local bestVolume = math.huge
	for zoneId, parts in zones do
		for _, part in parts do
			local volume = part.Size.X * part.Size.Y * part.Size.Z
			if volume < bestVolume and contains(part, position) then
				best, bestVolume = zoneId, volume
			end
		end
	end
	return best
end

function ZoneService.isIn(player: Player, zoneId: string): boolean
	local set = inside[player]
	return set ~= nil and set[zoneId] == true
end

function ZoneService.playersIn(zoneId: string): { Player }
	local list = {}
	for player, set in inside do
		if set[zoneId] then
			table.insert(list, player)
		end
	end
	return list
end

function ZoneService.center(zoneId: string): Vector3?
	local parts = zones[zoneId]
	return if parts and parts[1] then parts[1].Position else nil
end

local function addZone(instance: Instance)
	local zoneId = instance:GetAttribute("ZoneId")
	if not instance:IsA("BasePart") or type(zoneId) ~= "string" then
		return
	end
	local list = zones[zoneId]
	if list == nil then
		list = {}
		zones[zoneId] = list
	end
	table.insert(list, instance)
end

local function removeZone(instance: Instance)
	for _, list in zones do
		local index = table.find(list, instance :: any)
		if index then
			table.remove(list, index)
		end
	end
end

local function check()
	for _, player in Players:GetPlayers() do
		local set = inside[player]
		if set == nil then
			set = {}
			inside[player] = set
		end
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local alive = root ~= nil and humanoid ~= nil and humanoid.Health > 0
		for zoneId in zones do
			local now = alive and ZoneService.contains(zoneId, (root :: BasePart).Position)
			if now and not set[zoneId] then
				set[zoneId] = true
				ZoneService.Entered:Fire(player, zoneId)
			elseif not now and set[zoneId] then
				set[zoneId] = nil
				ZoneService.Left:Fire(player, zoneId)
			end
		end
	end
end

function ZoneService.start()
	CollectionService:GetInstanceAddedSignal(ZONE_TAG):Connect(addZone)
	CollectionService:GetInstanceRemovedSignal(ZONE_TAG):Connect(removeZone)
	for _, instance in CollectionService:GetTagged(ZONE_TAG) do
		addZone(instance)
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		inside[player] = nil
	end)
	task.spawn(function()
		while true do
			check()
			task.wait(CHECK_INTERVAL)
		end
	end)
end

return ZoneService
