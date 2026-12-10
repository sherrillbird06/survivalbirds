--!strict
-- The fixed capture set (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §8): twelve
-- spots an area, framed the same way before and after every milestone so the shots compare.
--
-- `eye` and `look` are world X and Z; their Y is height above the ground there, which the capture
-- script finds with a ray (the Ridge has hills). Every area has one spot per district, its three
-- emptiest squares from the 2026-12-09 audit (the design's appendix), a road looking along it, a
-- building front, a junction and a border view; the North adds the Financial plaza the owner
-- called out.

export type Spot = { name: string, eye: Vector3, look: Vector3 }

local CaptureSpots = {}

local function spot(name: string, ex: number, ez: number, lx: number, ly: number, lz: number): Spot
	return { name = name, eye = Vector3.new(ex, 6, ez), look = Vector3.new(lx, ly, lz) }
end

CaptureSpots.LIST = {
	North = {
		spot("Ridge", -6272, -2432, -5800, 6, -2700),
		spot("Reservoir", 1664, -6272, 200, 4, -6272),
		spot("Financial", -1344, -3456, -900, 20, -3300),
		spot("RailYard", 4224, -6016, 5400, 4, -6016),
		spot("FinancialPlaza", -2300, -3700, -1900, 6, -3500),
		spot("EmptyReservoirMeadow", 2432, -5504, 2000, 6, -6000),
		spot("EmptyRailYardLot", 5248, -2944, 6000, 6, -3300),
		spot("EmptyRidgeForest", -4736, -1664, -4300, 6, -2000),
		spot("RoadAlong", -1100, -3008, -300, 6, -3008),
		spot("BuildingFront", -1344, -3200, -1220, 18, -3200),
		spot("Junction", -1338, -3330, -1344, 2, -3400),
		spot("BorderFinancialRail", 3072, -2600, 3072, 6, -3600),
	},
	Suburbs = {
		spot("Suburbs", -6200, 4000, -5600, 10, 4300),
		spot("EmptyBlockA", -5504, 3200, -5100, 6, 3500),
		spot("EmptyBlockB", -3712, 896, -3400, 6, 1200),
		spot("EmptyBlockC", -4736, 4736, -4400, 6, 5000),
		spot("RoadAlong", -5440, 2000, -5440, 6, 2900),
		spot("HouseFront", -4864, 2624, -4864, 8, 2760),
		spot("Junction", -5050, 2684, -5056, 2, 2610),
		spot("BorderEast", -3200, 3500, -3200, 6, 4500),
		spot("BackFences", -5300, 1664, -4700, 6, 1664),
		spot("CrossStreet", -6208, 5800, -6208, 6, 5000),
		spot("NorthEdge", -5000, -832, -4000, 6, -832),
		spot("Driveways", -4288, 3800, -4150, 6, 3900),
	},
	SouthEast = {
		spot("Downtown", 528, 500, 528, 6, 100),
		spot("Industrial", 4500, 1500, 5000, 6, 1200),
		spot("Hospital", -1000, 4600, -1000, 20, 5000),
		spot("Contested", 3000, 4480, 3500, 6, 4480),
		spot("Port", 6000, 4000, 6500, 6, 4500),
		spot("EmptyBorderCorridor", 2176, 2944, 1500, 6, 2944),
		spot("EmptyIndustrialEdge", 3072, 1200, 3072, 6, 400),
		spot("EmptyIndustrialLot", 4224, 2432, 4800, 6, 2200),
		spot("RoadAlong", 2176, 3500, 2176, 6, 4300),
		spot("BuildingFront", 1100, -16, 1100, 15, 60),
		spot("Junction", 1110, 620, 1104, 2, 545),
		spot("BorderRiverBank", 1392, 2520, 2400, 2, 2620),
	},
} :: { [string]: { Spot } }

return CaptureSpots
