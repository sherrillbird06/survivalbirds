--!strict
-- PvP rules (brief §6). Safe zones never allow player damage. In the open
-- world, attacking a player who isn't rogue makes you Rogue: marked for every
-- player, a bounty on your head, part of your loot dropped on death. Inside
-- the Contested Zone PvP is always on, and gear found there is contaminated
-- until it is home: a train to the Undercroft (Config/Trains). Studs and seconds.

return table.freeze({
	SAFE_ZONES = table.freeze({ "Safehouse", "Clinic", "Shelter", "Undercroft" }), -- zone ids (Services/MapService/Sites)
	CONTESTED_ZONE = "Contested", -- district id; also its zone id

	ROGUE = {
		duration = 120, -- after the last attack on a non-rogue player; paused inside safe zones
		bounty = 100, -- scrip on a fresh rogue's head
		bountyPerKill = 150, -- added for each non-rogue player killed while rogue
		bountyXp = 150, -- XP for killing a rogue, on top of the scrip
		lootLoss = 0.5, -- share of carried, unequipped loot a rogue drops on death
		markerRange = 600, -- other players see the rogue marker this close
	},

	CONTAMINATED = {
		limit = 6, -- contaminated items one player can carry
		dropLifetime = 180, -- dropped contaminated / rogue loot stays this long for anyone to take
	},
})
