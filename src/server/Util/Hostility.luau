--!strict
-- Who fights whom, shared by human AI and creatures so neither treats the player
-- as the only enemy (brief §5: PvE between factions and mutants).
--   Creatures hunt every human: players and every faction.
--   Human factions fight creatures, players, and the factions in their hostileTo.
--   Members of the same side never fight. Combatants with no side (training
--   dummies) are ignored. Player-vs-player rules live in CombatService (M8).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CombatConfig = require(ReplicatedStorage.Shared.Config.Combat)
local Factions = require(ReplicatedStorage.Shared.Config.Factions)

local PLAYER = "Player"
local CREATURES = "Creatures"

local combatants: { [Model]: boolean } = {}

local function track(instance: Instance)
	if instance:IsA("Model") then
		combatants[instance] = true
	end
end
CollectionService:GetInstanceAddedSignal(CombatConfig.COMBATANT_TAG):Connect(track)
CollectionService:GetInstanceRemovedSignal(CombatConfig.COMBATANT_TAG):Connect(function(instance: Instance)
	if instance:IsA("Model") then
		combatants[instance] = nil
	end
end)
for _, instance in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
	track(instance)
end

local Hostility = {
	PLAYER = PLAYER,
	CREATURES = CREATURES,
}

-- "Player" for player characters, the Faction attribute for NPCs and creatures, nil for neutral.
function Hostility.sideOf(model: Model): string?
	if Players:GetPlayerFromCharacter(model) then
		return PLAYER
	end
	local faction = model:GetAttribute("Faction")
	return if type(faction) == "string" then faction else nil
end

function Hostility.hostile(a: string?, b: string?): boolean
	if a == nil or b == nil or a == b then
		return false
	end
	if a == CREATURES or b == CREATURES then
		return true -- mutants and humans are always at war
	end
	if a == PLAYER or b == PLAYER then
		return true -- every human faction is hostile to players
	end
	local factionA, factionB = Factions.get(a), Factions.get(b)
	return (factionA ~= nil and table.find(factionA.hostileTo, b) ~= nil)
		or (factionB ~= nil and table.find(factionB.hostileTo, a) ~= nil)
end

-- Every living tagged combatant (players, NPCs, creatures, dummies); callers filter with hostile().
function Hostility.living(): { Model }
	local list = {}
	for model in combatants do
		local humanoid = model:FindFirstChildOfClass("Humanoid")
		if model.Parent and humanoid and humanoid.Health > 0 then
			table.insert(list, model)
		end
	end
	return list
end

return Hostility
