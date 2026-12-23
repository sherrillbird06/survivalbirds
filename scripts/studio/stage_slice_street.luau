-- Studio step (Edit DataModel, via execute_luau): stages the stand-in slice street for piece 2's
-- animation work in a light test place (a `rojo build` with Map.AREA = "Hub"), since the baked
-- Suburbs needs ~7 GB free. Three lots along one side of a road, built with the game's own
-- TownSection (the same houses, fences and gates the Suburbs bake places): a TownRender, the job-1
-- house (TownTerrace) in the middle, a TownBungalow, picket fronts with their gates at the path,
-- close boards down the sides and across the back. The ground is a grey test slab, never shipped.
-- Run: return loadstring(HttpService:GetAsync("http://127.0.0.1:8767/scripts/studio/stage_slice_street.luau", true))()

local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")

local TownSection = require(ServerScriptService.Server.Services.MapService.TownSection) :: any

local ORIGIN = Vector3.new(3000, 0, 0) -- far from the Undercroft
local STEP = 52 -- a suburb lot's width (lot.max + gap)
local KINDS = { "TownRender", "TownTerrace", "TownBungalow" }

local old = Workspace:FindFirstChild("SliceStreet")
if old then
	old:Destroy()
end
local street = Instance.new("Folder")
street.Name = "SliceStreet"

local ground = Instance.new("Part")
ground.Name = "TestGround"
ground.Anchored = true
ground.Size = Vector3.new(260, 2, 160)
ground.CFrame = CFrame.new(ORIGIN + Vector3.new(0, -1, 30))
ground.Color = Color3.fromRGB(92, 90, 84)
ground.Material = Enum.Material.Concrete
ground.Parent = street

local rng = Random.new(17)
local zRow, zFront = 22, 0 -- house centres 22 in from the road edge, fronts toward -Z
local s = 1
local streetDir = Vector3.new(0, 0, -s)
local zFence = ORIGIN.Z + zFront + s * 1.5
local zHouse = ORIGIN.Z + zRow - s * 12.5
local zBack = ORIGIN.Z + zRow + s * 44
local report = {}
for i, kind in KINDS do
	local x = ORIGIN.X + (i - 2) * STEP
	local frame = CFrame.new(x, 0, ORIGIN.Z + zRow) -- front to -Z, as City's near row (yaw pi + pi)
	local house = TownSection.house(street, kind, frame, rng)
	if house then
		house.Name = if kind == "TownTerrace" then "Job1House" else "House"
	end
	local x0, x1 = x - STEP / 2 + 1, x + STEP / 2 - 1
	local door = TownSection.frontDoor(kind, frame)
	local g0 = math.clamp(door.X - 2.4, x0 + 3, x1 - 8)
	local g1 = g0 + 4.8
	TownSection.fence(
		street,
		Vector3.new(x0, 0, zFence),
		Vector3.new(g0, 0, zFence),
		"Picket",
		streetDir,
		rng
	)
	TownSection.fence(
		street,
		Vector3.new(g1, 0, zFence),
		Vector3.new(x1, 0, zFence),
		"Picket",
		streetDir,
		rng
	)
	local gate = TownSection.gate(street, Vector3.new(g0, 0, zFence), Vector3.new(g1, 0, zFence), streetDir)
	if gate then
		gate:AddTag("AG_Gate") -- the slice's gates open and shut (GateService)
	end
	TownSection.fence(street, Vector3.new(x0, 0, zBack), Vector3.new(x1, 0, zBack), "Board", -streetDir, rng)
	for _, sx in { x0, x1 } do
		local outward = Vector3.new(if sx < x then -1 else 1, 0, 0)
		TownSection.fence(
			street,
			Vector3.new(sx, 0, zFence),
			Vector3.new(sx, 0, zHouse),
			"Picket",
			outward,
			rng
		)
		TownSection.fence(
			street,
			Vector3.new(sx, 0, zHouse),
			Vector3.new(sx, 0, zBack),
			"Board",
			outward,
			rng
		)
	end
	table.insert(report, `{kind} at {x}, door {door}`)
end
street.Parent = Workspace
return table.concat(report, " | ")
