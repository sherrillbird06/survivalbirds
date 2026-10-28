--!strict
-- Global game constants. Replicated to clients: nothing secret here, and the
-- server never trusts a client-reported value from this file.

return table.freeze({
	TITLE = "AFTERGROWTH",
	VERSION = "0.1.0",

	Data = table.freeze({
		STORE_NAME = "PlayerProfile",
		AUTOSAVE_SECONDS = 90,
	}),

	-- Skill tracks that level through use (brief §3.3).
	SKILLS = table.freeze({ "Strength", "Endurance", "Marksmanship", "Scavenging", "Crafting", "Medicine" }),
})
