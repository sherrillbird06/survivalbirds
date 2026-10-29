--!strict
-- World activities (brief §4.1, §6): repeatable events in fixed places that
-- any player can join. Completing one fires EventCompleted for every player in
-- its zone, which quests count (Clear, Defend, Activity objectives).
--
--   Hold     start it at the ActivityStart prompt, then survive `waves` inside the zone
--   Capture  a control point: captured when no `hostileFaction` member is left in the
--            zone while a player stands in it; resets after `cooldown`

export type Wave = { roles: { string } }

export type Activity = {
	id: string,
	kind: "Hold" | "Capture",
	title: string, -- banner title, e.g. "WATER PURIFIER DEFENSE"
	zone: string,
	hostileFaction: string,
	cooldown: number, -- seconds before it can run again
	-- Hold only
	waves: { Wave }?,
	spawnRadius: number?, -- waves spawn on a ring this far from the zone center
	waveDelay: number?, -- seconds between waves
	abandonAfter: number?, -- seconds with no player in the zone before it fails
}

local ACTIVITIES: { [string]: Activity } = {
	PurifierHold = {
		id = "PurifierHold",
		kind = "Hold",
		title = "Water Purifier Defense",
		zone = "Purifier",
		hostileFaction = "Scavengers",
		cooldown = 60,
		waves = {
			{ roles = { "Rusher", "Rusher", "Flanker" } },
			{ roles = { "Rusher", "Suppressor", "Flanker", "Flanker" } },
			{ roles = { "Rusher", "Rusher", "Suppressor", "Flanker", "Sniper" } },
		},
		spawnRadius = 42,
		waveDelay = 6,
		abandonAfter = 20,
	},
	CampCapture = {
		id = "CampCapture",
		kind = "Capture",
		title = "Scavenger Camp",
		zone = "ScavCamp",
		hostileFaction = "Scavengers",
		cooldown = 90,
	},
}

local Activities = {}

Activities.START_TAG = "ActivityStart" -- part with an ActivityId attribute; its prompt starts a Hold

function Activities.get(id: string): Activity?
	return ACTIVITIES[id]
end

function Activities.all(): { [string]: Activity }
	return ACTIVITIES
end

return table.freeze(Activities)
