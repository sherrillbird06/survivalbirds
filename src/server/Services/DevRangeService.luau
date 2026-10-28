--!strict
-- Studio-only movement test range, built when the place has no Workspace.Map
-- yet (until the M6 greybox). Obstacles cover each traversal case: steps you
-- walk over, low walls you vault, crates you mantle, and walls too tall to climb.

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CONCRETE = Color3.fromRGB(120, 122, 118)
local RUST = Color3.fromRGB(122, 74, 52)
local MOSS = Color3.fromRGB(78, 96, 62)

local DevRangeService = { priority = -10 } -- before players can spawn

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
