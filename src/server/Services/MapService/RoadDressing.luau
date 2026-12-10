--!strict
-- Dresses the road network with the road kit (docs/superpowers/specs/2026-12-09-environment-
-- overhaul-design.md §6.3, assets/blender/Road_Kit.md).
--   carriageway  what each piece of road has shed (RoadBed's `Details` on a piece's first bed):
--                potholes, broken slabs, manholes and drains over the holes RoadBed cut, and the
--                patches, cracks, stains and gutter drifts on the bed, in that bed's frame

local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Benchmark = require(ReplicatedStorage.Shared.Config.Benchmark)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local RoadBed = require(script.Parent.RoadBed)

local RoadDressing = {}

-- What lies on the bed is lifted by kind, and a little more by turn, so two that overlap never
-- share a height and flicker (a patch is 0.03 proud, stains and crack tar lower).
local LIFT: { [string]: number } = { Patch = 0, Tyre = 0.002, Oil = 0.004, Crack = 0.006, Drift = 0 }
local STEP = 0.0015
local YIELD_EVERY = 250

local function kit(): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	return assets and assets:FindFirstChild("RoadKit")
end

local function benchmarked(at: Vector3): boolean
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	if not Benchmark.ENABLED or not (assets and assets:FindFirstChild("Benchmark")) then
		return false
	end
	local c = Benchmark.CLEAR
	local dx, dz = at.X - Benchmark.CENTER.X, at.Z - Benchmark.CENTER.Z
	return dx > c.x0 and dx < c.x1 and dz > c.z0 and dz < c.z1
end

-- Lays every detail on `beds` into a "RoadDetail" folder in `parent` and returns the pieces.
function RoadDressing.carriageway(parent: Instance, beds: { BasePart }): { Model }
	local source = kit()
	local laid: { Model } = {}
	if not source then
		return laid
	end
	local folder: Instance? = parent:FindFirstChild("RoadDetail")
	if not folder then
		local made = Instance.new("Folder")
		made.Name = "RoadDetail"
		made.Parent = parent
		folder = made
	end
	assert(folder, "RoadDetail folder")
	local turn = 0
	for _, bed in beds do
		local details = bed:GetAttribute("Details")
		if type(details) ~= "string" then
			continue
		end
		local frame = RoadBed.frame(bed)
		for _, detail in HttpService:JSONDecode(details) do
			local name, scale = RoadBed.piece(detail)
			local template = name and source:FindFirstChild(name)
			if not (template and template:IsA("Model")) then
				continue
			end
			local at = frame:PointToWorldSpace(Vector3.new(detail.across, 0, detail.along))
			if Map.isReserved(at.X, at.Z, 0) or benchmarked(at) then
				continue
			end
			turn += 1
			local lift = if RoadBed.hole(detail) then 0 else (LIFT[detail.kind] or 0) + (turn % 3) * STEP
			local model = template:Clone()
			if scale ~= 1 then
				model:ScaleTo(scale)
			end
			model:PivotTo(
				frame * CFrame.new(detail.across, lift, detail.along) * CFrame.Angles(0, detail.yaw, 0)
			)
			-- the lip round a hole is the bed's own surface
			for _, part in model:GetDescendants() do
				if part.Name == "Bed" and part:IsA("BasePart") then
					part.Material = bed.Material
					part.MaterialVariant = bed.MaterialVariant
					part.Color = bed.Color
				end
			end
			model.Parent = folder
			table.insert(laid, model)
			if turn % YIELD_EVERY == 0 then
				task.wait()
			end
		end
	end
	return laid
end

return RoadDressing
