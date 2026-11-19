--!strict
-- How wounds heal (RecoveryService). Roblox's own regeneration is switched off (a near-dead
-- survivor used to be back to full in under two minutes, anywhere, for free).
--   * In a safe zone (the Undercroft, the safehouses): rest heals you to full, a few points a second.
--   * On the surface: once you've gone LIGHT_DELAY seconds without being hurt, light wounds close by
--     themselves, slowly, but only up to LIGHT_CAP of your health. Past that it takes a medkit.

local Recovery = {}

Recovery.SAFE_RATE = 3 -- health per second while in a safe zone
Recovery.LIGHT_RATE = 0.4 -- health per second on the surface
Recovery.LIGHT_CAP = 0.5 -- share of max health light wounds heal back to
Recovery.LIGHT_DELAY = 8 -- seconds unhurt before they start to
Recovery.TICK = 1

return table.freeze(Recovery)
