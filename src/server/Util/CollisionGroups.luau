--!strict
-- Physics collision groups. Creatures collide with the world but not with
-- characters (players and human NPCs), so lunges can't shove or launch anyone;
-- creature attacks are resolved by CreatureService, not by contact physics.

local PhysicsService = game:GetService("PhysicsService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GlassConfig = require(ReplicatedStorage.Shared.Config.Glass)
local ZoneKitConfig = require(ReplicatedStorage.Shared.Config.ZoneKit)

local CHARACTERS = "Characters"
local CREATURES = "Creatures"
local CORPSES = "Corpses"

for _, group in { CHARACTERS, CREATURES } do
	if not PhysicsService:IsCollisionGroupRegistered(group) then
		PhysicsService:RegisterCollisionGroup(group)
	end
end
PhysicsService:CollisionGroupSetCollidable(CHARACTERS, CREATURES, false)

-- Glass (Config/Glass): rays in BULLETS pass through it and rays in RAY see only it.
for _, group in { GlassConfig.GROUP, GlassConfig.BULLETS, GlassConfig.RAY, GlassConfig.SHARDS } do
	if not PhysicsService:IsCollisionGroupRegistered(group) then
		PhysicsService:RegisterCollisionGroup(group)
	end
end
PhysicsService:CollisionGroupSetCollidable(GlassConfig.BULLETS, GlassConfig.GROUP, false)
for _, group in { "Default", CHARACTERS, CREATURES, GlassConfig.BULLETS, GlassConfig.SHARDS } do
	PhysicsService:CollisionGroupSetCollidable(GlassConfig.RAY, group, false)
end
for _, group in { CHARACTERS, CREATURES, GlassConfig.GROUP, GlassConfig.SHARDS } do
	PhysicsService:CollisionGroupSetCollidable(GlassConfig.SHARDS, group, false)
end

-- Bodies lie on the world but never trip anyone up.
if not PhysicsService:IsCollisionGroupRegistered(CORPSES) then
	PhysicsService:RegisterCollisionGroup(CORPSES)
end
for _, group in { CHARACTERS, CREATURES, GlassConfig.GROUP, GlassConfig.SHARDS, GlassConfig.RAY } do
	PhysicsService:CollisionGroupSetCollidable(CORPSES, group, false)
end

-- Railings (Config/ZoneKit) stop bodies, but rounds and sight pass between the pickets.
if not PhysicsService:IsCollisionGroupRegistered(ZoneKitConfig.RAILING) then
	PhysicsService:RegisterCollisionGroup(ZoneKitConfig.RAILING)
end
for _, group in { GlassConfig.BULLETS, GlassConfig.RAY } do
	PhysicsService:CollisionGroupSetCollidable(ZoneKitConfig.RAILING, group, false)
end

local CollisionGroups = { CORPSES = CORPSES }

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
