--!strict
-- The Undercroft (owner's call, 2026-11-16): the one place with clean air, an old metro station
-- far under the Haven safehouse turned into a market. Everyone spawns here; nobody can be hurt
-- here; traders sell ammo, filters and supplies and buy loot; townsfolk hand out fetch jobs;
-- players trade with each other. A hatch at Haven goes down, the stairwell comes back up.
-- HubService builds it at server start.

export type Spot = { id: string, at: Vector3, facing: Vector3 } -- `at` is relative to ORIGIN

return table.freeze({
	ORIGIN = Vector3.new(-3500, -400, 260), -- the platform floor at the hall's middle
	LENGTH = 180, -- along X
	WIDTH = 56, -- along Z
	HEIGHT = 26,
	BED_WIDTH = 16, -- the sunken track bed down the middle
	BED_DEPTH = 4,

	-- the way in from the surface: a hatch this far from the Haven safehouse's centre
	SURFACE_HATCH = Vector3.new(30, 0, -40),
	-- where you come out of the stairwell, relative to ORIGIN
	SPAWN = Vector3.new(70, 0, -18),
	-- the trains' board on the platform by the dead train car, relative to ORIGIN (TravelService)
	BOARD = Vector3.new(-20, 4, 12.5),

	-- traders behind their counters on the north platform (Config/Traders)
	TRADERS = {
		{ id = "Supplier", at = Vector3.new(-54, 0, 21), facing = Vector3.new(0, 0, -1) },
		{ id = "Gunsmith", at = Vector3.new(-18, 0, 21), facing = Vector3.new(0, 0, -1) },
		{ id = "Fence", at = Vector3.new(18, 0, 21), facing = Vector3.new(0, 0, -1) },
	} :: { Spot },
	-- townsfolk with jobs (Config/QuestGivers), out on the platforms
	GIVERS = {
		{ id = "Tinker", at = Vector3.new(50, 0, 18), facing = Vector3.new(0, 0, -1) },
		{ id = "Medic", at = Vector3.new(-40, 0, -18), facing = Vector3.new(0, 0, 1) },
		{ id = "Warden", at = Vector3.new(-78, 0, -12), facing = Vector3.new(1, 0, 0) },
	} :: { Spot },
})
