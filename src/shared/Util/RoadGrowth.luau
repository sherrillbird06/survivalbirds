--!strict
-- Where a road's grown over (docs/superpowers/specs/2026-12-04-overgrowth-design.md): the chance a
-- plant grows at a point on a road, for FoliageController's road layer, and where trees stand
-- along a road's verges, for MapService/Fill. Pure: numbers in, numbers out.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local RoadCondition = require(ReplicatedStorage.Shared.Util.RoadCondition)

local RoadGrowth = {}

-- The chance a plant grows at (x, z) on a road whose district is `growth` grown over (0..1),
-- `edge` of the way from its crown (0) to a kerb (1). Two octaves of noise lay patches across
-- the carriageway; the kerbs and gutters go first.
function RoadGrowth.cover(growth: number, x: number, z: number, edge: number): number
	if growth <= 0 then
		return 0
	end
	local patch = math.noise(x / 46, z / 46, 0.37) * 0.8
		+ math.noise(x / 11, z / 11, 0.81) * 0.35
		+ edge * 0.45
	return math.clamp((patch + growth * 1.4 - 0.75) * 1.6, 0, 1)
end

-- A district's growth on a road in `condition` (RoadCondition.at): a failing road has more of its
-- surface broken open to roots, a sound one less.
function RoadGrowth.scaled(growth: number, condition: number): number
	return math.clamp(growth * (0.6 + 0.8 * condition), 0, 1)
end

-- A district's `growth` on its road at (x, z), the district `age` (Roads.AGE): scaled by the
-- road's condition there.
function RoadGrowth.at(growth: number, x: number, z: number, age: number): number
	return RoadGrowth.scaled(growth, RoadCondition.at(x, z, age))
end

-- How far across a road part `point` is: 0 on the line down its middle, 1 at (or past) either
-- long side. Read in the part's own frame, so it holds whichever way the road runs or tilts.
function RoadGrowth.edge(frame: CFrame, size: Vector3, point: Vector3): number
	local here = frame:PointToObjectSpace(point)
	local across = if size.X >= size.Z
		then math.abs(here.Z) / (size.Z / 2)
		else math.abs(here.X) / (size.X / 2)
	return math.clamp(across, 0, 1)
end

export type VergeTree = { along: number, side: number, out: number }

-- Trees down both verges of a road `length` long, about `spacing` apart on each side, the sides
-- staggered by half a spacing, one in five left out. `along` from the road's middle, `side` ±1,
-- `out` studs beyond the road's edge.
function RoadGrowth.vergeTrees(length: number, spacing: number, rng: Random): { VergeTree }
	local trees: { VergeTree } = {}
	for _, side in { 1, -1 } do
		local along = -length / 2 + (if side == 1 then spacing / 2 else spacing)
		while along < length / 2 - spacing / 4 do
			local at = along + rng:NextNumber(-0.15, 0.15) * spacing
			local out = rng:NextNumber(6, 14)
			if rng:NextNumber() >= 0.2 then
				table.insert(
					trees,
					{ along = math.clamp(at, -length / 2, length / 2), side = side, out = out }
				)
			end
			along += spacing
		end
	end
	table.sort(trees, function(a, b)
		return a.along < b.along
	end)
	return trees
end

return RoadGrowth
