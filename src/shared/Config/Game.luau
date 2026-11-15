--!strict
-- Global game constants. Replicated to clients: nothing secret here, and the
-- server never trusts a client-reported value from this file.

return table.freeze({
	TITLE = "AFTERGROWTH",
	-- Quests, quest givers and the weekly Manhunt board. Off (owner's call, 2026-11-15): nothing
	-- tells you where to go; the world is there to work out with friends. The code stays, so
	-- turning this back on brings it all back.
	QUESTS = false,
	VERSION = "0.11.0",
	-- Main menu "Details" (newest first).
	PATCH_NOTES = table.freeze({
		"0.10.3  One rebuilt street sets the new art standard; thick fog across the map.",
		"0.10.2  Real glass: see through it, crack it, shatter it.",
		"0.10.1  A new city: real brick, deep windows, trees, grass and fog.",
		"0.10.0  Play on phones and tablets: touch controls for the game and every menu.",
		"0.9.3  The Skyharrow world boss, the Siltmaw in the river, Delvers under the metro.",
		"0.9.2  The city dressed: wrecks, containers, trees, street lamps, ivy and rubble.",
		"0.9.1  Longshanks, Shellbacks, Gloamcrawlers and feral hordes; the flashlight.",
		"0.9.0  Militia, Cultists and night Raiders; day and night; the season manhunt board.",
		"0.8.0  PvP: rogue agents, the Contested Zone, helicopter extraction, bounties.",
		"0.7.0  Character creator and safehouse wardrobes; main menu.",
		"0.6.0  The 4 km world: eleven districts, the metro, landmarks.",
		"0.5.0  Quests: two quest givers, world activities, Rust.",
		"0.4.0  Loot: rarities, gear stats, inventory and stash.",
		"0.3.x  Scavenger AI and the Ashjaw packs.",
	}),
	-- Top-right credit on the main menu until the score is recorded.
	MENU_MUSIC = "Menu theme: placeholder (score to come)",

	Data = table.freeze({
		STORE_NAME = "PlayerProfile",
		AUTOSAVE_SECONDS = 90,
	}),

	-- Day/night cycle (brief §5.4): one in-game day every `dayMinutes` real minutes,
	-- starting at `startHour`. Night runs from `nightFrom` to `nightTo` (hours).
	DAY_CYCLE = table.freeze({ dayMinutes = 30, startHour = 9, nightFrom = 19.5, nightTo = 5.5 }),

	-- Skill tracks that level through use (brief §3.3).
	SKILLS = table.freeze({ "Strength", "Endurance", "Marksmanship", "Scavenging", "Crafting", "Medicine" }),
})
