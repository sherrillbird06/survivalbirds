--!strict
-- Puts the benchmark street in the generated map (Config/Benchmark): clears the city
-- from its rect, then adds the modelled street with its invisible colliders and
-- breakable panes. Does nothing in a place built without Assets.Benchmark.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Benchmark = require(ReplicatedStorage.Shared.Config.Benchmark)
local Layout = require(ReplicatedStorage.Shared.Config.BenchmarkLayout)
local GlassConfig = require(ReplicatedStorage.Shared.Config.Glass)
local Kit = require(script.Parent.Kit)

local BenchmarkStreet = {}

local function inside(position: Vector3): boolean
	local rect = Benchmark.CLEAR
	local offset = position - Benchmark.CENTER
	return offset.X > rect.x0 and offset.X < rect.x1 and offset.Z > rect.z0 and offset.Z < rect.z1
end

local function clear(district: Instance)
	for _, child in district:GetChildren() do
		if not Benchmark.KEEP[child.Name] then
			local position = if child:IsA("BasePart")
				then child.Position
				elseif child:IsA("Model") then child:GetPivot().Position
				else nil
			if position and inside(position) then
				child:Destroy()
			end
		end
	end
end

function BenchmarkStreet.build(map: Instance)
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local source = assets and assets:FindFirstChild("Benchmark")
	if not Benchmark.ENABLED or source == nil or not source:IsA("Model") then
		return
	end
	for _, district in map:GetChildren() do
		clear(district)
	end
	local street = source:Clone()
	street.Name = "BenchmarkStreet"
	street:PivotTo(CFrame.new(Benchmark.CENTER))
	for _, part in street:GetChildren() do
		if part:IsA("BasePart") and CollectionService:HasTag(part, GlassConfig.TAG) then
			part.CollisionGroup = GlassConfig.GROUP -- car windows; groups aren't there at import
		end
	end
	for _, entry in Layout.COLLIDERS do
		local part = Instance.new("Part")
		part.Name = entry.name .. "Collider"
		part.Anchored = true
		part.Transparency = 1
		part.CastShadow = false
		part.CanTouch = false
		part.Size = entry.size
		part.CFrame = CFrame.new(Benchmark.CENTER + entry.position)
		if entry.tag then
			CollectionService:AddTag(part, entry.tag)
		end
		part.Parent = street
	end
	for _, entry in Layout.PANES do
		Kit.pane(street, entry.size, CFrame.new(Benchmark.CENTER + entry.position))
	end
	street.Parent = map
end

return BenchmarkStreet
