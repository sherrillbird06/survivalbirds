--!strict
-- Global game constants. Replicated to clients: nothing secret here, and the
-- server never trusts a client-reported value from this file.

return table.freeze({
	TITLE = "AFTERGROWTH",
	-- Quests and quest givers. Back on (owner's call, 2026-11-16) for small jobs only: the
	-- Undercroft's townsfolk (Config/QuestGivers ACTIVE) want things fetched and pests thinned.
	-- The old surface storyline's givers stay out of the world.
	QUESTS = true,
	-- The weekly Manhunt board. Off: the only jobs are the Undercroft's fetch-and-carry work.
	SEASON = false,
	VERSION = "0.19.0",
	-- Main menu "Details" (newest first).
	PATCH_NOTES = table.freeze({
		"0.19.0  The Undercroft rebuilt as a lit metro station: ochre columns under a beamed ceiling, fluorescent strips (two that stutter), tiled tunnels, the old brick station front over the market under a glazed iron canopy, and a platform clock that keeps the world's time.",
		"0.18.0  Days you can feel: amber golden hours, crisp grey middays, moonlit nights. Weather shared across the world: rain, storms with lightning and thunder, fog, dust storms, ash falls, and radioactive fallout with a siren.",
		"0.17.0  Baked clothes, flush gas masks, loading screens with hints, the Scrap Machete and Pipe Club; every move animated on the whole body: swings, crits, the guard, draws, the watch, the mask, running and crouching.",
		"0.14.0  The world is split into places: trains from the Undercroft up to the North, the Suburbs and the South-east, gates back down.",
		"0.13.0  Everything you wear is found: clothing with real effects, gear by rarity, six real gas masks; rebuilt Ashjaw and Shellback, boss looks, controller buttons.",
		"0.12.0  The fallout: radiation and gas masks, the Undercroft, traders, open PvP; Vault 7, the metro, the yards and the port rebuilt.",
		"0.11.2  Town houses rebuilt inside and out; new fences and garden walls.",
		"0.11.1  Real grass and plants, moving in the wind.",
		"0.11.0  The whole map filled out to the new street's standard; modelled suburb houses.",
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

	-- Day/night cycle (Util/DayCycle): one in-game day every `minutes` real minutes. The phases share
	-- it by `share`, so dawn and dusk pass slowly and the night quickly; each starts at the clock
	-- hour `from`, where the sun crosses +6 (day) or -12 degrees (night) at `latitude`.
	-- Creatures and raiders keep the night from `nightFrom` to `nightTo` (hours).
	DAY_CYCLE = table.freeze({
		minutes = 48,
		latitude = 52,
		phases = table.freeze({
			table.freeze({ name = "Dawn", from = 5.088, share = 4 }),
			table.freeze({ name = "Day", from = 6.456, share = 30 }),
			table.freeze({ name = "Dusk", from = 17.544, share = 4 }),
			table.freeze({ name = "Night", from = 18.912, share = 10 }),
		}),
		overcastShare = 0.65, -- how many days are overcast; the rest are clear
		skyBlend = 90, -- seconds one day's sky takes to turn into the next, from dawn
		seed = 20261222,
		nightFrom = 19.5,
		nightTo = 5.5,
	}),

	-- Skill tracks that level through use (brief §3.3).
	SKILLS = table.freeze({ "Strength", "Endurance", "Marksmanship", "Scavenging", "Crafting", "Medicine" }),
})
