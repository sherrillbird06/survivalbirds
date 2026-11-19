--!strict
-- The expedition loop's rules (ExpeditionService): what a death, a logout and a fresh start cost.
--
--   * Dying outside a safe zone drops everything you carried (PvpService). The pile lies where you
--     fell for DEATH_DROP_SECONDS, open to anyone: you're told which district it's in when you're
--     back on your feet, and you can go and get it, if nobody has got there first.
--   * Logging out on the surface brings you back where you left, not to the Undercroft: leaving the
--     game is not a way home. Logging out within COMBAT_LOG_SECONDS of being hurt or hurting
--     someone counts as dying there: your pack stays where you stood.
--   * Nobody is left with nothing: every respawn gives a worn mask and a filter if you have none
--     (Config/Radiation), and a survivor with no gun in the pack or the stash is slipped an old
--     pistol and a magazine, at most once every DOLE_COOLDOWN seconds.

local Expedition = {}

Expedition.DEATH_DROP_SECONDS = 900
Expedition.COMBAT_LOG_SECONDS = 15
Expedition.DOLE_COOLDOWN = 1200
local DOLE: { { item: string, rarity: string?, count: number? } } = {
	{ item = "P9Sidearm", rarity = "Worn" },
	{ item = "Ammo9mm", count = 12 },
}
Expedition.DOLE = table.freeze(DOLE)

return table.freeze(Expedition)
