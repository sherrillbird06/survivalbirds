--!strict
-- The Field Manual: the main menu's tutorial, read section by section (CLAUDE.md "NEW RULES: the
-- finish pass"). Loading screens carry no tips. Voice: plain words, one short sentence a line,
-- no colon or dash, 16 words at most. tools/check_manual.py checks it.

export type Section = { title: string, lines: { string } }

local SECTIONS: { Section } = {
	{
		title = "HOW A RAID WORKS",
		lines = {
			"Board a train in the Undercroft to reach a zone.",
			"Search buildings to find loot.",
			"Take your time, because a raid has no timer.",
			"Find a train station out there to get home.",
			"Wait at the station to catch the next train.",
			"Listen for the call to know when a train arrives.",
			"Get home alive to keep new schematics and clothing.",
		},
	},
	{
		title = "DEATH",
		lines = {
			"Stay alive to keep what you carry.",
			"Dying loses everything outside your secure pouch.",
			"Use the pouch to protect your smallest valuables.",
		},
	},
	{
		title = "OTHER PLAYERS",
		lines = {
			"Watch every player, because anyone can attack you outside the station.",
			"Join up to make a party of four or fewer.",
			"Expect other players to be in a zone when you arrive.",
			"Drop crafting materials to share them with others.",
			"Trade only crafting materials with other players.",
			"Keep your guns and gear, because you cannot trade them.",
		},
	},
	{
		title = "AIR AND RADIATION",
		lines = {
			"Wear a gas mask with a filter to breathe bad air.",
			"Carry spare filters to stay out longer.",
			"Hold T to check your filter.",
			"Press B to wipe your mask.",
			"Leave bad air quickly to limit slow radiation damage.",
		},
	},
	{
		title = "NIGHT AND MUTANTS",
		lines = {
			"Expect mutants to come out at night.",
			"Go out at night to find better loot.",
			"Prepare well to face the boss in each zone.",
			"Shine your flashlight to scare off some creatures.",
		},
	},
	{
		title = "GUNS",
		lines = {
			"Press R to reload.",
			"Hold R to check your magazine.",
			"Press R to clear a jam.",
			"Take cover to survive gunfire.",
			"Press Q or E to peek around corners.",
		},
	},
	{
		title = "MELEE",
		lines = {
			"Hold F, or L1 on a controller, to block melee hits from the front only.",
		},
	},
	{
		title = "SNEAKING",
		lines = {
			"Crouch to move quietly.",
			"Lie prone to move without a sound.",
			"Press L to turn your flashlight off and stay hidden.",
		},
	},
	{
		title = "WORKBENCH",
		lines = {
			"Use the workbench to upgrade your gear.",
			"Bring home a schematic to craft something new.",
			"Craft filters to stay ready for bad air.",
			"Find or buy ammo, because you cannot craft it.",
		},
	},
	{
		title = "THE UNDERCROFT",
		lines = {
			"Come here to rest, because the station is safe.",
			"Sell loot to traders for money.",
			"Buy from traders to restock before a raid.",
			"Take fetch quests to earn money, gear or ammo.",
			"Visit your room to see your collection.",
			"Return before dusk to get in before the gate shuts.",
		},
	},
}

for _, section in SECTIONS do
	table.freeze(section.lines)
	table.freeze(section)
end

return table.freeze({ SECTIONS = table.freeze(SECTIONS) })
