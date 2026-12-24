--!strict
-- The Undercroft (owner's call, 2026-11-16): the one place with clean air, an old metro station
-- far under the Haven safehouse turned into a market. Everyone spawns here; nobody can be hurt
-- here; traders sell ammo, filters and supplies and buy loot; townsfolk hand out fetch jobs;
-- players trade with each other. Trains bring you home; a train or the
-- stairwell to Haven takes you out.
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
	-- the departures board (TravelService), relative to ORIGIN: on the south wall under the
	-- station's name, a few steps from the spawn, facing the platform
	BOARD = Vector3.new(60, 5.75, -27.75),
	BOARD_FACING = Vector3.new(0, 0, 1),

	-- The station's layout (Util/HubLayout; docs/superpowers/specs/2026-12-04-undercroft-station-design.md).
	-- The hall's columns and the ceiling's cross-beams over them, every COLUMN_STEP along x.
	COLUMN_X0 = -80,
	COLUMN_STEP = 16,
	COLUMN_COUNT = 11,
	COLUMN_Z = 10.6,
	-- the brick station front along the north wall, an arched bay on each stall
	FRONT_Z = 27.6,
	BAY_WIDTH = 18,
	REPAIRS_X = 54, -- the repairs stall's bay, with nobody behind its counter
	-- the cast-iron canopy over the market: its columns, and its roof from `high` at the brick down
	-- to `low` at z = `front`
	CANOPY = { z = 16, xs = { -72, -36, 0, 36, 72 }, front = 12, low = 12.5, high = 15 },
	-- the tiled tunnels off both ends of the track bed, closed at their far ends
	-- (the east one's roof has fallen in from `collapse` studs past its mouth: the kit's Collapse)
	TUNNEL = { length = 48, width = 20, crown = 12, collapse = 39 },
	-- the south platform's furniture: the clock post, benches, a litter bin, and the lock-up's
	-- chain-link fence round the stash, the wardrobe and the bench (open toward the platform between
	-- gap.x0 and gap.x1; its front runs are whole 4-stud panels)
	CLOCK = Vector3.new(40, 0, -12),
	BIN = Vector3.new(36, 0, -25),
	BENCHES = { Vector3.new(-24, 0, -20), Vector3.new(-48, 0, -20), Vector3.new(56, 0, -20) },
	LOCKUP = { x0 = -10, x1 = 24, z0 = -28, z1 = -21, gap = { x0 = 2, x1 = 8 } },
	LIGHT_BUDGET = 60, -- light instances in the whole hub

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
