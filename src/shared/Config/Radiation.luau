--!strict
-- The fallout (owner's call, 2026-11-16): the whole surface and the tunnels are irradiated.
-- Outside the Undercroft you breathe through a gas mask (any item in the Mask slot), and a mask
-- only works while it has a filter in it. Filters burn down while you're out; when one runs out
-- the next in your pack goes in by itself. With no mask, or no filter left, the dose climbs and
-- it starts to kill you. Back underground the dose bleeds away. RadiationService runs it;
-- HudController/Radiation draws it.

return table.freeze({
	-- the item a mask breathes through
	FILTER_ITEM = "Filter",
	-- how long one filter lasts, in seconds outside
	FILTER_SECONDS = 300,

	-- dose, 0..MAX_DOSE: how fast it climbs unprotected, and falls once protected or underground
	MAX_DOSE = 100,
	DOSE_PER_SECOND = 6,
	DECAY_PROTECTED = 1.5,
	DECAY_SAFE = 8,
	-- damage per second once the dose passes SICK_AT, rising to MAX_DAMAGE at a full dose
	SICK_AT = 25,
	MAX_DAMAGE = 9,

	-- places with clean air (zone ids): the Undercroft (and its stand-in on the dev range)
	CLEAN_ZONES = table.freeze({ "Undercroft" }),

	-- every respawn: if you have no mask, a worn one; if you have no filters, one
	RESPAWN_MASK = "Gear_Lantern_Mask",
	RESPAWN_FILTERS = 1,
})
