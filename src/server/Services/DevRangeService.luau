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
-- Quest sites (M5): the Quartermaster in the safehouse, Dr. Brandt's clinic
-- (-85, 90), a radio tower (-150, 40), the water purifier (60, -130), the rail
-- yard where Rust holds out (-165, 165) and a hospital annex (110, 150), each
-- with a Zone volume; the Scavenger camp is the ScavCamp control point.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CombatConfig = require(ReplicatedStorage.Shared.Config.Combat)
local Map = require(ReplicatedStorage.Shared.Config.Map)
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
local WHITE = Color3.fromRGB(214, 214, 206)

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

-- Invisible volume tagged "Zone" (ZoneService) with a ZoneId.
local function zone(parent: Instance, zoneId: string, center: Vector3, size: Vector3)
	local part = block(parent, `Zone_{zoneId}`, size, center, Color3.new(1, 1, 1))
	part.Transparency = 1
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part:SetAttribute("ZoneId", zoneId)
	CollectionService:AddTag(part, "Zone")
end

-- Small invisible pad facing `facing` (giver and spawn spots).
local function pad(parent: Instance, name: string, position: Vector3, facing: Vector3): Part
	local part = block(parent, name, Vector3.new(3, 0.2, 3), position + Vector3.yAxis * 0.1, CONCRETE)
	part.CFrame = CFrame.lookAt(part.Position, part.Position + facing)
	part.Transparency = 1
	part.CanCollide = false
	part.CanQuery = false
	return part
end

local function buildQuestSites(range: Model)
	-- Safehouse: Quartermaster at its south end, out of the stash prompt's range.
	zone(range, "Safehouse", Vector3.new(-38, 6, 32), Vector3.new(30, 12, 44))
	-- the safehouse stands in for the Undercroft here: clean air (Config/Radiation)
	zone(range, "Undercroft", Vector3.new(-38, 6, 32), Vector3.new(30, 12, 44))
	-- the Undercroft's townsfolk, for testing (Config/QuestGivers ACTIVE)
	for i, giverId in { "Tinker", "Medic", "Warden" } do
		local spot = pad(range, `Giver_{giverId}`, Vector3.new(-28, 0, 14 + i * 7), -Vector3.xAxis)
		spot:SetAttribute("GiverId", giverId)
		CollectionService:AddTag(spot, "QuestGiver")
	end
	-- the Undercroft's traders, for testing (Config/Traders)
	for i, traderId in { "Supplier", "Gunsmith", "Fence" } do
		local spot = pad(range, `Trader_{traderId}`, Vector3.new(-50, 0, 18 + i * 8), Vector3.xAxis)
		spot:SetAttribute("TraderId", traderId)
		CollectionService:AddTag(spot, "TraderStation")
	end
	local quartermaster = pad(range, "Giver_Quartermaster", Vector3.new(-36, 0, 12), Vector3.xAxis)
	quartermaster:SetAttribute("GiverId", "Quartermaster")
	CollectionService:AddTag(quartermaster, "QuestGiver")
	local wardrobe = block(range, "Wardrobe", Vector3.new(4, 8, 1), Vector3.new(-26, 4, 30), STEEL)
	wardrobe.Material = Enum.Material.Glass
	CollectionService:AddTag(wardrobe, "WardrobeStation")

	-- Clinic outpost: Dr. Brandt.
	local clinicFloor =
		block(range, "ClinicFloor", Vector3.new(16, 0.4, 16), Vector3.new(-85, 0.2, 90), WHITE)
	clinicFloor.Material = Enum.Material.SmoothPlastic
	block(range, "ClinicWall", Vector3.new(1, 8, 16), Vector3.new(-93, 4, 90), WHITE)
	block(range, "ClinicWallBack", Vector3.new(16, 8, 1), Vector3.new(-85, 4, 98), WHITE)
	zone(range, "Clinic", Vector3.new(-85, 6, 90), Vector3.new(22, 12, 22))
	local researcher = pad(range, "Giver_Researcher", Vector3.new(-89, 0.4, 92), Vector3.xAxis)
	researcher:SetAttribute("GiverId", "Researcher")
	CollectionService:AddTag(researcher, "QuestGiver")

	-- Radio tower with a transmitter to repair.
	local tower = block(range, "RadioTower", Vector3.new(4, 44, 4), Vector3.new(-150, 22, 40), STEEL)
	tower.Material = Enum.Material.DiamondPlate
	zone(range, "RadioTower", Vector3.new(-150, 10, 40), Vector3.new(30, 40, 30))
	local transmitter = block(range, "Transmitter", Vector3.new(3, 3, 2), Vector3.new(-145, 1.5, 40), OLIVE)
	transmitter.Material = Enum.Material.Metal
	transmitter:SetAttribute("InteractId", "Transmitter")
	transmitter:SetAttribute("ActionText", "Repair")
	transmitter:SetAttribute("HoldSeconds", 3)
	CollectionService:AddTag(transmitter, "QuestInteract")

	-- Water purifier: the Hold activity, with low cover around it.
	local purifier = block(range, "WaterPurifier", Vector3.new(7, 7, 7), Vector3.new(60, 3.5, -130), STEEL)
	purifier.Shape = Enum.PartType.Cylinder
	purifier.CFrame = CFrame.new(60, 3.5, -130) * CFrame.Angles(0, 0, math.rad(90))
	local control =
		block(range, "PurifierControls", Vector3.new(3, 3, 1.5), Vector3.new(60, 1.5, -124), OLIVE)
	control:SetAttribute("ActivityId", "PurifierHold")
	CollectionService:AddTag(control, "ActivityStart")
	zone(range, "Purifier", Vector3.new(60, 6, -130), Vector3.new(36, 16, 36))
	for index, offset in { Vector3.new(10, 0, 0), Vector3.new(-10, 0, 0), Vector3.new(0, 0, -10) } do
		local size = if offset.X ~= 0 then Vector3.new(1.5, 4, 8) else Vector3.new(8, 4, 1.5)
		local barrier =
			block(range, `PurifierBarrier{index}`, size, Vector3.new(60, 2, -130) + offset, CONCRETE)
		CollectionService:AddTag(barrier, "CoverObject")
	end

	-- Scavenger camp control point (the AI arena squad).
	zone(range, "ScavCamp", Vector3.new(172, 8, 1), Vector3.new(76, 20, 82))

	-- Rail yard: Rust and his escort among containers.
	zone(range, "RustYard", Vector3.new(-165, 6, 165), Vector3.new(50, 14, 40))
	for index, spec in
		{
			{ size = Vector3.new(8, 8.5, 20), position = Vector3.new(-180, 4.25, 165) },
			{ size = Vector3.new(20, 8.5, 8), position = Vector3.new(-155, 4.25, 150) },
		}
	do
		local container = block(range, `RailContainer{index}`, spec.size, spec.position, RUST)
		CollectionService:AddTag(container, "CoverObject")
	end
	local rustSpot = pad(range, "NamedSpawn_Rust", Vector3.new(-160, 0, 175), -Vector3.zAxis)
	rustSpot:SetAttribute("NamedId", "Rust")
	CollectionService:AddTag(rustSpot, "NamedSpawn")

	-- Hospital annex with the medical supply cache.
	block(range, "AnnexWallA", Vector3.new(24, 9, 1), Vector3.new(110, 4.5, 162), WHITE)
	block(range, "AnnexWallB", Vector3.new(1, 9, 20), Vector3.new(98, 4.5, 152), WHITE)
	zone(range, "HospitalAnnex", Vector3.new(110, 6, 152), Vector3.new(30, 14, 26))
	local cache = block(range, "MedicalCache", Vector3.new(3, 2, 2), Vector3.new(112, 1, 150), WHITE)
	cache.Material = Enum.Material.SmoothPlastic
	cache:SetAttribute("ItemId", "MedicalSupplies")
	cache:SetAttribute("ActionText", "Recover")
	CollectionService:AddTag(cache, "QuestPickup")
end

function DevRangeService.init()
	-- Studio only, and only when Config/Map says so: the Undercroft's own place has no map either
	if not RunService:IsStudio() or Map.WORLD ~= "DevRange" or Workspace:FindFirstChild("Map") then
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
	local bench = block(range, "Workbench", Vector3.new(5, 3, 2.4), Vector3.new(-43, 1.5, 42), OLIVE)
	bench.Material = Enum.Material.WoodPlanks
	CollectionService:AddTag(bench, "Workbench")

	-- Supply crates: one by the safehouse, one in the Scavenger camp, one near the Ashjaw den.
	for index, spot in CRATE_SPOTS do
		local crate =
			block(range, `SupplyCrate{index}`, Vector3.new(4, 3, 3), spot + Vector3.yAxis * 1.5, OLIVE)
		crate.Material = Enum.Material.Wood
		CollectionService:AddTag(crate, "LootCrate")
	end

	buildQuestSites(range)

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
