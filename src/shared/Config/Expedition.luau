--!strict
-- The expedition loop's rules (ExpeditionService): what a death, a logout and a fresh start cost.
--
--   * Dying outside a safe zone drops everything you carried (PvpService). The pile lies where you
--     fell for DEATH_DROP_SECONDS, open to anyone: you're told which district it's in when you're
--     back on your feet, and you can go and get it, if nobody has got there first.
--   * Logging out on the surface brings you back where you left, not to the Undercroft: leaving the
--     game is not a way home. Logging out within COMBAT_LOG_SECONDS of being hurt or hurting
--     someone counts as dying there: your pack stays where you stood.
--   * Nobody is left with nothing: every respawn hands out the issued kit (Config/Wearables).

local Expedition = {}

Expedition.DEATH_DROP_SECONDS = 900
Expedition.COMBAT_LOG_SECONDS = 15

return table.freeze(Expedition)
