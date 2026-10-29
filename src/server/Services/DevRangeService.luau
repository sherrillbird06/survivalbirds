--!strict
-- Studio-only test range, built when the place has no Workspace.Map yet (until
-- the M6 greybox). In front of spawn (-Z): one obstacle per traversal case
-- (step, vault, mantle, too tall). Behind spawn (+Z): training dummies for
-- gunplay at short and long range, plus one that patrols for moving-target checks.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CombatConfig = require(ReplicatedStorage.Shared.Config.Combat)

local CONCRETE = Color3.fromRGB(120, 122, 118)
local RUST = Color3.fromRGB(122, 74, 52)
local MOSS = Color3.fromRGB(78, 96, 62)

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
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	humanoid.DisplayName = "Training Dummy"
	humanoid.MaxHealth = DUMMY_HEALTH
	humanoid.Health = DUMMY_HEALTH
	humanoid.WalkSpeed = 10
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOn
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

function DevRangeService.start()
	local range = Workspace:FindFirstChild("DevRange")
	if range == nil then
		return
	end
	for _, spot in DUMMY_SPOTS do
		task.spawn(spawnDummy, range, spot, nil)
	end
	task.spawn(spawnDummy, range, PATROL[1], PATROL)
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

	range.Parent = Workspace
end

return DevRangeService
