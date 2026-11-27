--!strict
-- Named enemies / high-value targets (brief §4.1). Each part tagged
-- "NamedSpawn" (NamedId attribute) keeps one named enemy alive there with an
-- escort squad; after it dies, it returns `respawn` seconds later, joining any
-- escorts still standing. The model carries a "Named" attribute for quest
-- kill events and loot.

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local NamedEnemies = require(ReplicatedStorage.Shared.Config.NamedEnemies)
local AiRoles = require(ReplicatedStorage.Shared.Config.AiRoles)
local Look = require(ReplicatedStorage.Shared.Util.Look)
local AiService = require(script.Parent.AiService)

local NamedEnemyService = { priority = 70 }

local function spawnAt(spot: BasePart, def: NamedEnemies.Named, squad: any?)
	local roles: { AiRoles.Role } = { def.role :: AiRoles.Role }
	local living = squad ~= nil and #squad.members > 0
	if not living then
		for _, role in def.escort do
			table.insert(roles, role :: AiRoles.Role)
		end
	end
	local named
	if living then
		named = AiService.spawn({
			faction = def.faction,
			role = def.role :: AiRoles.Role,
			position = spot.Position,
			config = def.ai,
			squad = squad,
		})
	else
		squad = AiService.spawnSquad({
			faction = def.faction,
			origin = spot.Position,
			roles = roles,
			config = def.ai,
			spacing = 4,
		})
		named = squad.members[1]
	end
	if named == nil then
		return
	end
	if def.look then
		-- the boss's own look over the rolled one: its face and skin stay, the outfit is theirs
		local look: { [string]: any } = {}
		local raw = named.model:GetAttribute("LookJson")
		if type(raw) == "string" then
			local ok, decoded = pcall(HttpService.JSONDecode, HttpService, raw)
			if ok and type(decoded) == "table" then
				look = decoded
			end
		end
		for key, value in def.look do
			look[key] = value
		end
		Look.apply(named.model, look)
		named.model:SetAttribute("Wearing", nil) -- dressed in its own look: no worn items to drop
		named.model:SetAttribute("MaskModel", nil) -- nor the gas mask it was rolled
	end
	named.model:SetAttribute("Named", def.id)
	named.model.Name = def.displayName
	named.humanoid.DisplayName = `{def.displayName} · {def.title}`
	named.humanoid.MaxHealth = def.health
	named.humanoid.Health = def.health
	named.humanoid.Died:Once(function()
		task.delay(def.respawn, function()
			if spot.Parent then
				spawnAt(spot, def, squad)
			end
		end)
	end)
end

local function setup(instance: Instance)
	local namedId = instance:GetAttribute("NamedId")
	local def = if type(namedId) == "string" then NamedEnemies.get(namedId) else nil
	if not instance:IsA("BasePart") or def == nil then
		return
	end
	spawnAt(instance, def, nil)
end

function NamedEnemyService.start()
	task.wait(1) -- AiService generates cover points first
	CollectionService:GetInstanceAddedSignal(NamedEnemies.TAG):Connect(setup)
	for _, instance in CollectionService:GetTagged(NamedEnemies.TAG) do
		setup(instance)
	end
end

return NamedEnemyService
