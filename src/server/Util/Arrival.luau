--!strict
-- Puts a character down without landing it on someone already standing there. Everyone spawns at
-- the middle of a SpawnLocation and every hatch and door sends you to one point, so two players
-- arriving together ended up head on head (found in the two-player test).

local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local Arrival = {}

local CLEAR = 3 -- studs sideways between two characters
local RINGS = { 4, 7 } -- radii tried round the spot, nearest first
local STEPS = 8
local ROOT_HEIGHT = 3 -- a standing character's root above the floor

local function others(self: Model): { Instance }
	local list: { Instance } = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		if character and character ~= self then
			table.insert(list, character)
		end
	end
	return list
end

local function taken(floor: Vector3, characters: { Instance }): boolean
	for _, character in characters do
		local root = (character :: Model).PrimaryPart
		if root then
			local d = root.Position - floor
			if Vector3.new(d.X, 0, d.Z).Magnitude < CLEAR and d.Y > -2 and d.Y < 12 then
				return true
			end
		end
	end
	return false
end

-- The point on the floor where `character` should stand: `floor` itself, or when someone's there
-- the nearest free point round it with floor under it and no wall in between.
function Arrival.spot(character: Model, floor: Vector3): Vector3
	local characters = others(character)
	if not taken(floor, characters) then
		return floor
	end
	local ignore = table.clone(characters)
	table.insert(ignore, character)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	local up = Vector3.new(0, 2, 0)
	for _, radius in RINGS do
		for k = 0, STEPS - 1 do
			local angle = k / STEPS * 2 * math.pi
			local p = floor + Vector3.new(math.cos(angle) * radius, 0, math.sin(angle) * radius)
			local ground = Workspace:Raycast(p + up, Vector3.new(0, -4, 0), params)
			if
				ground
				and Workspace:Raycast(floor + up, p - floor, params) == nil
				and not taken(ground.Position, characters)
			then
				return ground.Position
			end
		end
	end
	return floor
end

-- Teleports a living player's character to stand at `target` (a point on the floor, facing its way).
function Arrival.moveTo(player: Player, target: CFrame)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil or humanoid.Health <= 0 then
		return
	end
	pcall(function()
		player:RequestStreamAroundAsync(target.Position, 5)
	end)
	local at = Arrival.spot(character, target.Position)
	character:PivotTo(target.Rotation + at + Vector3.new(0, ROOT_HEIGHT, 0))
end

-- After a spawn: if Roblox stood the new character on someone's head, steps it aside.
function Arrival.settle(character: Model)
	local root = character.PrimaryPart
	if root == nil then
		return
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local ignore = others(character)
	table.insert(ignore, character)
	params.FilterDescendantsInstances = ignore
	local ground = Workspace:Raycast(root.Position, Vector3.new(0, -20, 0), params)
	if ground == nil then
		return
	end
	local at = Arrival.spot(character, ground.Position)
	if at ~= ground.Position then
		character:PivotTo(character:GetPivot().Rotation + at + Vector3.new(0, ROOT_HEIGHT, 0))
	end
end

return Arrival
