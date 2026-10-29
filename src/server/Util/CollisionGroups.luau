--!strict
-- Physics collision groups. Creatures collide with the world but not with
-- characters (players and human NPCs), so lunges can't shove or launch anyone;
-- creature attacks are resolved by CreatureService, not by contact physics.

local PhysicsService = game:GetService("PhysicsService")

local CHARACTERS = "Characters"
local CREATURES = "Creatures"

for _, group in { CHARACTERS, CREATURES } do
	if not PhysicsService:IsCollisionGroupRegistered(group) then
		PhysicsService:RegisterCollisionGroup(group)
	end
end
PhysicsService:CollisionGroupSetCollidable(CHARACTERS, CREATURES, false)

local CollisionGroups = {}

-- Puts every part of `model` (and parts added later, like tools) in `group`.
local function assign(model: Model, group: string)
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("BasePart") then
			descendant.CollisionGroup = group
		end
	end
	model.DescendantAdded:Connect(function(descendant: Instance)
		if descendant:IsA("BasePart") then
			descendant.CollisionGroup = group
		end
	end)
end

function CollisionGroups.character(model: Model)
	assign(model, CHARACTERS)
end

function CollisionGroups.creature(model: Model)
	assign(model, CREATURES)
end

return CollisionGroups
