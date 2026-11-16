--!strict
-- Vault 7, the keycard bunker (BunkerService), after Deadfall's: a pre-war military bunker in the
-- Contested Zone behind a blast door. Swipe a Vault Keycard (rare: militia, named enemies, the
-- Skyharrow, the Contested Zone, crates) at the reader and the door stands open for a little
-- while, for anyone close enough to get in; the whole server hears it go. Inside are the best
-- lockers on the map, restocked when a card opens the door if they've had time to fill again,
-- and the hottest air there is (Config/Radiation HOT_ZONES: level 4, filters burn four times as
-- fast). You can always let yourself out from inside.

local Bunker = {}

Bunker.KEYCARD = "BunkerKeycard"
Bunker.NAME = "Vault 7"
Bunker.ZONE = "Bunker" -- the inside (Config/Radiation HOT_ZONES)
Bunker.LOOT_TABLE = "Bunker"
Bunker.OPEN_SECONDS = 25 -- the door stays open this long after a swipe
Bunker.RESTOCK_SECONDS = 900 -- lockers fill again at most this often (checked when a card opens it)

-- Where it is. The entrance is set on the ground found there; the inside is built far below and
-- reached through the door.
Bunker.ENTRANCE = Vector3.new(3300, 0, 6250) -- the Contested Zone, south of the landings
Bunker.INSIDE = Vector3.new(3300, -420, 6250)
Bunker.DEV_ENTRANCE = Vector3.new(40, 0, -70) -- the dev range's stand-in
Bunker.DEV_INSIDE = Vector3.new(40, -160, -70)

return table.freeze(Bunker)
