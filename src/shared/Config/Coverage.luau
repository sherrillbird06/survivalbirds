--!strict
-- The coverage audit's grid and its target (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md
-- §8): how big a cell is, how finely it's sampled, how far in from an area's edge counts, how much
-- of the ground may stand empty, and which parts are ground rather than things on it.

local Coverage = {}

Coverage.CELL = 256 -- studs a side; one grid symbol
Coverage.SUB = 32 -- studs a side; 8 x 8 subcells a cell
Coverage.BORDER = 200 -- studs in from an area's edge before the ground counts

-- At most this share of cells may be empty ("."), and at most this share empty or sparse (".", ",").
Coverage.TARGET = { empty = 0.05, sparse = 0.20 }

-- Ground, not things on it: these never mark a subcell.
Coverage.IGNORE = {
	Road = true,
	RoadBed = true,
	ValleyRoad = true,
	DamRoad = true,
	Sidewalk = true,
	Crosswalk = true,
	Bridge = true,
	BridgeWall = true,
	Collider = true,
} :: { [string]: true }

-- Names starting with these are ground too (the Road kit's wear, kerbs and walks).
Coverage.IGNORE_PREFIXES = { "Road", "Kerb", "Walk" }

return Coverage
