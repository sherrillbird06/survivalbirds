--!strict
-- PvP rules (brief §6). Safe zones never allow player damage. In the open
-- world, attacking a player who isn't rogue makes you Rogue: marked for every
-- player, a bounty on your head, part of your loot dropped on death. Inside
-- the Contested Zone PvP is always on, and gear found there is contaminated
-- until it is extracted by helicopter. Studs and seconds.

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

	EXTRACTION = {
		callTime = 90, -- helicopter inbound after the flare
		window = 20, -- the rope hangs this long; attach before it leaves
		cooldown = 60, -- before the same landing can be called again
		radius = 20, -- from the pad center to attach loot (the pad is 34 studs across)
		alertRange = 900, -- players this close (or anywhere in the zone) see it called
		wave = { "Rusher", "Flanker", "Suppressor" }, -- squad the flare draws in
		waveFaction = "Scavengers",
		waveDelay = 30, -- seconds after the call
		waveDistance = 80, -- how far from the pad the squad appears
	},
})
