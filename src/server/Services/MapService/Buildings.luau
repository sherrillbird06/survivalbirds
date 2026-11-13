--!strict
-- The modelled city buildings (assets/blender/scripts/build_city_buildings.py,
-- ReplicatedStorage.Assets.CityBuildings): brick walk-ups and concrete office blocks built by the
-- benchmark street's own code, put on the street-grid lots instead of a box with panels. City
-- picks the one that fits a lot and comes nearest the height it rolled; the building stands on
-- one body collider, which is also what the roof dressing, ladders and loot treat as "the box".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Layout = require(ReplicatedStorage.Shared.Config.CityBuildingsLayout)

local Buildings = {}

local FIT = 1.06 -- how far a building may overhang its lot (studs per stud of lot)

local function source(): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	return assets and assets:FindFirstChild("CityBuildings")
end

function Buildings.ready(): boolean
	local kit = source()
	return kit ~= nil and #kit:GetChildren() > 0
end

-- The building that fits a `side` x `depth` lot and comes nearest `height`, or nil if none fits.
function Buildings.pick(side: number, depth: number, height: number, rng: Random): string?
	local best: string? = nil
	local bestScore = math.huge
	for name, info in Layout.BUILDINGS do
		local size = info.size
		if size.X <= side * FIT and size.Z <= depth * FIT then
			-- nearest height first; a bigger footprint wins a near tie, a little noise breaks the rest
			local score = math.abs(size.Y - height) - (size.X + size.Z) * 0.05 + rng:NextNumber(0, 6)
			if score < bestScore then
				best = name
				bestScore = score
			end
		end
	end
	return best
end

-- Places building `name` on its lot, front to the frame's -Z, and returns its body collider.
function Buildings.place(parent: Instance, name: string, frame: CFrame): BasePart?
	local kit = source()
	local template = kit and kit:FindFirstChild(name)
	local info = Layout.BUILDINGS[name]
	if template == nil or not template:IsA("Model") or info == nil then
		return nil
	end
	local model = template:Clone()
	model.Name = "CityBuilding"
	model:SetAttribute("Kind", name)
	model:PivotTo(frame)
	local body = Instance.new("Part")
	body.Name = "Building"
	body.Anchored = true
	body.Transparency = 1
	body.CastShadow = false
	body.CanTouch = false
	body.Size = info.size
	body.CFrame = frame * CFrame.new(0, info.size.Y / 2, 0)
	body.Parent = model
	model.Parent = parent
	return body
end

return Buildings
