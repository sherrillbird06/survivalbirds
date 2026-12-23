-- Studio step (Edit DataModel): grows a zone's plants by cause (Config/ZonePlants, Util/ZonePlants) from
-- the kit setup_zone_plants.luau made. It reads which ground is where from the terrain's own slots
-- (Config/TerrainPalette), stays off anything built, and puts the plants in Workspace.ZonePlants and
-- their full versions in ReplicatedStorage.ZonePlants for ZonePlantsController. Run it again after moving
-- something: it clears only what it placed. SITE is the zone: what people built, and where they walk.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Shared = ReplicatedStorage.Shared
local Config = require(Shared.Config.ZonePlants)
local Pieces = require(Shared.Config.ZonePlantPieces)
local Palette = require(Shared.Util.TerrainPalette)
local ZonePlants = require(Shared.Util.ZonePlants)

assert(not workspace:FindFirstChild("Map"), "this place holds a baked map: open the zone's own test place")

-- The O0 test plot: 140 studs of platform south of the track, a fence along its back, steps at its ends.
local SITE = {
	seed = 7,
	low = Vector2.new(-146, -46), -- north of this the plot shows every ground bare
	high = Vector2.new(146, 146),
	lines = {
		{ kind = "Fence", from = Vector3.new(-70, 0, 17.4), to = Vector3.new(70, 0, 17.4), side = -1 },
		{ kind = "Roof", from = Vector3.new(-70, 4.8, 5.3), to = Vector3.new(70, 4.8, 5.3), side = -1 },
		-- the joint at the railing's foot, broken where the board and the two shelters stand on it
		{ kind = "Joint", from = Vector3.new(-70, 4.8, 15.9), to = Vector3.new(-53, 4.8, 15.9), side = 1 },
		{ kind = "Joint", from = Vector3.new(-39, 4.8, 15.9), to = Vector3.new(-9.5, 4.8, 15.9), side = 1 },
		{ kind = "Joint", from = Vector3.new(1.5, 4.8, 15.9), to = Vector3.new(14, 4.8, 15.9), side = 1 },
		{ kind = "Joint", from = Vector3.new(30, 4.8, 15.9), to = Vector3.new(70, 4.8, 15.9), side = 1 },
		-- clear of the ballast, which ends at 8, and round the back of the low platform
		{ kind = "Kerb", from = Vector3.new(-146, 0, -9), to = Vector3.new(9.5, 0, -9), side = 1 },
		{ kind = "Kerb", from = Vector3.new(97, 0, -9), to = Vector3.new(146, 0, -9), side = 1 },
		{ kind = "Fence", from = Vector3.new(10, 0, -13.4), to = Vector3.new(19.6, 0, -13.4), side = 1 },
		{ kind = "Fence", from = Vector3.new(40.4, 0, -13.4), to = Vector3.new(76, 0, -13.4), side = 1 },
		{ kind = "Fence", from = Vector3.new(19.6, 0, -21.4), to = Vector3.new(40.4, 0, -21.4), side = 1 },
		{ kind = "Fence", from = Vector3.new(80.4, 0, 35.8), to = Vector3.new(91.6, 0, 35.8), side = -1 }, -- behind the ticket office
	},
	paths = { -- from the steps out to the road
		{ from = Vector2.new(84, 11), to = Vector2.new(104, 30), half = 2 },
		{ from = Vector2.new(104, 30), to = Vector2.new(112, 146), half = 2 },
		{ from = Vector2.new(-84, 11), to = Vector2.new(-98, 34), half = 1.5 },
		{ from = Vector2.new(-98, 34), to = Vector2.new(-146, 60), half = 1.5 },
		{ from = Vector2.new(95, 21), to = Vector2.new(88, 25), half = 2 }, -- to the ticket office
		{ from = Vector2.new(85, 12), to = Vector2.new(90, 7), half = 2 }, -- to the crossing and the ramp
		{ from = Vector2.new(90, -7), to = Vector2.new(78, -9), half = 2 },
	},
}

local kit = ServerStorage:FindFirstChild("ZonePlantKit")
assert(kit, "no plant kit: import it and run setup_zone_plants.luau")

local names: { [number]: { name: string, wet: boolean } } = {}
for _, entry in Palette.plan() do
	names[entry.slot] = { name = entry.name, wet = entry.wet }
end

local missing = {}
for name in Pieces do
	if not kit:FindFirstChild(name) then
		table.insert(missing, name)
	end
end
table.sort(missing)
assert(#missing == 0, `the plant kit is missing {table.concat(missing, ", ")}`)

local old = workspace:FindFirstChild("ZonePlants")

-- What the ground is at a spot, read one 4-stud voxel at a time and kept.
local RESOLUTION = 4
local terrain = workspace.Terrain
local down = RaycastParams.new()
down.IgnoreWater = false
down.FilterDescendantsInstances = if old then { old } else {} -- its trunks aren't buildings
local slots: { [string]: number } = {}
local reads = 0
local function slotAt(point: Vector3): number
	local cell = Vector3.new(point.X // RESOLUTION, (point.Y - 0.5) // RESOLUTION, point.Z // RESOLUTION)
	local key = `{cell.X},{cell.Y},{cell.Z}`
	local known = slots[key]
	if known then
		return known
	end
	local low = cell * RESOLUTION
	local region = Region3.new(low, low + Vector3.one * RESOLUTION)
	local read = terrain:ReadVoxelChannels(region, RESOLUTION, { "SolidMaterialIndex" })
	local slot = read.SolidMaterialIndex[1][1][1]
	slots[key] = slot
	reads += 1
	if reads % 400 == 0 then
		task.wait()
	end
	return slot
end

local site = {
	seed = SITE.seed,
	low = SITE.low,
	high = SITE.high,
	lines = SITE.lines,
	paths = SITE.paths,
	ground = function(x: number, z: number)
		local hit = workspace:Raycast(Vector3.new(x, 200, z), Vector3.yAxis * -400, down)
		if hit == nil or hit.Instance ~= terrain or hit.Material == Enum.Material.Water then
			return nil -- built on, or under water
		end
		local ground = names[slotAt(hit.Position)]
		return if ground then { name = ground.name, wet = ground.wet, y = hit.Position.Y } else nil
	end,
}

local plan = ZonePlants.plan(site)
if old then
	old:Destroy() -- only once there is something to put in its place
end
local zone = Instance.new("Folder")
zone.Name = "ZonePlants"
zone.Parent = workspace
local counts: { [string]: number } = {}
for i, item in plan do
	ZonePlants.put(kit, item).Parent = zone
	local kind = string.match(item.piece, "^%a+")
	counts[kind] = (counts[kind] or 0) + 1
	if i % 500 == 0 then
		task.wait()
	end
end

local templates = ReplicatedStorage:FindFirstChild(Config.TEMPLATES) or Instance.new("Folder")
templates.Name = Config.TEMPLATES
templates:ClearAllChildren()
templates:SetAttribute(Config.MEADOW, nil) -- every plant here is in the place
for _, part in kit:GetChildren() do
	if ZonePlants.far(part.Name) then
		part:Clone().Parent = templates
	end
end
templates.Parent = ReplicatedStorage

local report = {}
for kind, count in counts do
	table.insert(report, `{count} {kind}`)
end
table.sort(report)
return `{#plan} pieces: {table.concat(report, ", ")}`
