--!strict
-- Studio-only test range, built when the place has no Workspace.Map yet (until
-- the M6 greybox). In front of spawn (-Z): one obstacle per traversal case
-- (step, vault, mantle, too tall). Behind spawn (+Z): training dummies for
-- gunplay at short and long range, plus one that patrols for moving-target checks.
-- East (x 100..200): an AI arena with tall and low cover, a Scavenger squad
-- (one of each role) camped at its far end, and a patrolling rusher.
-- South-west (around -130, -120): an Ashjaw pack, spawned regardless of time of day.
-- West of spawn: a safehouse corner with a stash locker and ammo resupply; supply
-- crates by the safehouse, in the Scavenger camp and near the Ashjaw den.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CombatConfig = require(ReplicatedStorage.Shared.Config.Combat)
local AiService = require(script.Parent.AiService)
local CreatureService = require(script.Parent.CreatureService)

local SQUAD_ORIGIN = Vector3.new(183, 0, 8)
local SQUAD_RESPAWN_SECONDS = 15
local PACK_HOME = Vector3.new(-130, 0, -120)
local PACK_RESPAWN_SECONDS = 20
local PATROL_ROUTE =
	{ Vector3.new(105, 0, 45), Vector3.new(160, 0, 48), Vector3.new(160, 0, 60), Vector3.new(105, 0, 60) }

local CONCRETE = Color3.fromRGB(120, 122, 118)
local RUST = Color3.fromRGB(122, 74, 52)
local MOSS = Color3.fromRGB(78, 96, 62)
local STEEL = Color3.fromRGB(84, 92, 98)
local OLIVE = Color3.fromRGB(86, 90, 58)

local CRATE_SPOTS = { Vector3.new(-40, 0, 50), Vector3.new(194, 0, 14), Vector3.new(-110, 0, -98) }

local DUMMY_HEALTH = 150
local DUMMY_RESPAWN_SECONDS = 3
local DUMMY_SPOTS = { Vector3.new(-10, 0, 75), Vector3.new(10, 0, 75), Vector3.new(0, 0, 130) }
local PATROL = { Vector3.new(-30, 0, 100), Vector3.new(30, 0, 100) }

local DevRangeService = { priority = -10 } -- before players can spawn

local function spawnDummy(parent: Instance, position: Vector3, patrol: { Vector3 }?)
	local model = Players:CreateHumanoidModelFromDescription(
		Instance.new("HumanoidDescription"),
		Enum.HumanoidRigType.R15
	)
	model.Name = "TrainingDummy"
	local stockAnimate = model:FindFirstChild("Animate")
	if stockAnimate then
		stockAnimate:Destroy()
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	humanoid.DisplayName = "Training Dummy"
	humanoid.MaxHealth = DUMMY_HEALTH
	humanoid.Health = DUMMY_HEALTH
	humanoid.WalkSpeed = 10
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOn
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model:PivotTo(CFrame.new(position + Vector3.yAxis * 3)) -- facing -Z, toward spawn
	CollectionService:AddTag(model, CombatConfig.COMBATANT_TAG)
	model.Parent = parent
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	root:SetNetworkOwner(nil) -- server-simulated, so clients can't move it

	if patrol then
		task.spawn(function()
			local index = 1
			while humanoid.Health > 0 and model.Parent do
				humanoid:MoveTo(patrol[index])
				humanoid.MoveToFinished:Wait()
				index = index % #patrol + 1
			end
		end)
	end

	humanoid.Died:Once(function()
		task.wait(DUMMY_RESPAWN_SECONDS)
		model:Destroy()
		if parent.Parent then
			spawnDummy(parent, position, patrol)
		end
	end)
end

local function block(parent: Instance, name: string, size: Vector3, position: Vector3, color: Color3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Size = size
	part.Position = position
	part.Color = color
	part.Material = Enum.Material.Concrete
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
end

function DevRangeService.init()
	if not RunService:IsStudio() or Workspace:FindFirstChild("Map") then
		return
	end

	local range = Instance.new("Model")
	range.Name = "DevRange"

	local floor = block(range, "Floor", Vector3.new(400, 2, 400), Vector3.new(0, -1, 0), MOSS)
	floor.Material = Enum.Material.Grass

	local spawn = Instance.new("SpawnLocation")
	spawn.Anchored = true
	spawn.Size = Vector3.new(8, 1, 8)
	spawn.Position = Vector3.new(0, 0.5, 30)
	spawn.Neutral = true
	spawn.Transparency = 0.6
	spawn.Parent = range

	-- Lanes along -Z, each with one obstacle type; heights are the top above the floor.
	local lanes: { { name: string, size: Vector3, color: Color3 } } = {
		{ name = "Step_1", size = Vector3.new(10, 1, 4), color = CONCRETE }, -- walk over
		{ name = "Vault_LowWall_3", size = Vector3.new(10, 3, 1.5), color = CONCRETE },
		{ name = "Vault_Barrier_4", size = Vector3.new(10, 4, 2.5), color = RUST },
		{ name = "Mantle_Crate_6", size = Vector3.new(10, 6, 8), color = RUST },
		{ name = "Mantle_Ledge_7", size = Vector3.new(10, 7, 10), color = CONCRETE },
		{ name = "Blocked_Wall_14", size = Vector3.new(10, 14, 2), color = CONCRETE },
	}
	for index, lane in lanes do
		local x = (index - (#lanes + 1) / 2) * 16
		block(range, lane.name, lane.size, Vector3.new(x, lane.size.Y / 2, 0), lane.color)
	end

	-- Cover for lean/peek and camera collision checks.
	block(range, "Pillar", Vector3.new(3, 12, 3), Vector3.new(-20, 6, 45), CONCRETE)
	block(range, "Container", Vector3.new(8, 8.5, 20), Vector3.new(25, 4.25, 45), RUST)

	-- AI arena (east): tall and low cover tagged for cover-point generation.
	local arena: { { name: string, size: Vector3, position: Vector3, color: Color3 } } = {
		{
			name = "ContainerA",
			size = Vector3.new(8, 8.5, 20),
			position = Vector3.new(130, 4.25, -15),
			color = RUST,
		},
		{
			name = "ContainerB",
			size = Vector3.new(20, 8.5, 8),
			position = Vector3.new(172, 4.25, 22),
			color = RUST,
		},
		{
			name = "Barrier1",
			size = Vector3.new(10, 4, 1.5),
			position = Vector3.new(112, 2, 18),
			color = CONCRETE,
		},
		{
			name = "Barrier2",
			size = Vector3.new(1.5, 4, 10),
			position = Vector3.new(148, 2, 8),
			color = CONCRETE,
		},
		{
			name = "Barrier3",
			size = Vector3.new(10, 4, 1.5),
			position = Vector3.new(158, 2, -32),
			color = CONCRETE,
		},
		{
			name = "Barrier4",
			size = Vector3.new(10, 4, 1.5),
			position = Vector3.new(186, 2, -6),
			color = CONCRETE,
		},
		{
			name = "Barrier5",
			size = Vector3.new(1.5, 4, 10),
			position = Vector3.new(120, 2, -40),
			color = CONCRETE,
		},
		{
			name = "Pillar1",
			size = Vector3.new(3, 12, 3),
			position = Vector3.new(142, 6, 36),
			color = CONCRETE,
		},
		{
			name = "Pillar2",
			size = Vector3.new(3, 12, 3),
			position = Vector3.new(176, 6, -42),
			color = CONCRETE,
		},
	}
	for _, spec in arena do
		local part = block(range, spec.name, spec.size, spec.position, spec.color)
		CollectionService:AddTag(part, "CoverObject")
	end

	-- Safehouse corner (west of spawn): stash locker and ammo resupply.
	block(range, "SafehouseWall", Vector3.new(1.5, 9, 24), Vector3.new(-46, 4.5, 30), CONCRETE)
	local stash = block(range, "StashLocker", Vector3.new(2, 6, 4), Vector3.new(-44, 3, 24), STEEL)
	stash.Material = Enum.Material.DiamondPlate
	CollectionService:AddTag(stash, "StashStation")
	local ammo = block(range, "AmmoCrate", Vector3.new(4, 2.5, 3), Vector3.new(-43, 1.25, 36), OLIVE)
	ammo.Material = Enum.Material.Wood
	CollectionService:AddTag(ammo, "AmmoStation")

	-- Supply crates: one by the safehouse, one in the Scavenger camp, one near the Ashjaw den.
	for index, spot in CRATE_SPOTS do
		local crate =
			block(range, `SupplyCrate{index}`, Vector3.new(4, 3, 3), spot + Vector3.yAxis * 1.5, OLIVE)
		crate.Material = Enum.Material.Wood
		CollectionService:AddTag(crate, "LootCrate")
	end

	range.Parent = Workspace
end

local function spawnScavengers()
	AiService.spawnSquad({
		faction = "Scavengers",
		origin = SQUAD_ORIGIN,
		roles = { "Suppressor", "Flanker", "Rusher", "Sniper", "Medic" },
		onWiped = function()
			task.delay(SQUAD_RESPAWN_SECONDS, spawnScavengers)
		end,
	})
end

local function spawnPatrol()
	local agent = AiService.spawn({
		faction = "Scavengers",
		role = "Rusher",
		position = PATROL_ROUTE[1],
		config = { commands = { patrol = PATROL_ROUTE } },
	})
	if agent then
		agent.humanoid.Died:Once(function()
			task.delay(SQUAD_RESPAWN_SECONDS, spawnPatrol)
		end)
	end
end

local function spawnPack()
	CreatureService.spawnPack({
		creature = "PackHunter",
		origin = PACK_HOME,
		size = 4,
		onWiped = function()
			task.delay(PACK_RESPAWN_SECONDS, spawnPack)
		end,
	})
end

function DevRangeService.start()
	local range = Workspace:FindFirstChild("DevRange")
	if range == nil then
		return
	end
	for _, spot in DUMMY_SPOTS do
		task.spawn(spawnDummy, range, spot, nil)
	end
	task.spawn(spawnDummy, range, PATROL[1], PATROL)

	task.wait(1) -- let AiService generate cover points first
	spawnScavengers()
	spawnPatrol()
	spawnPack()
end

return DevRangeService
