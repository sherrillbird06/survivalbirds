--!strict
-- The tips: one on each loading screen (ReplicatedFirst/LoadingScreen), and all of them grouped on
-- the main menu's Field Manual page. Voice (SHEET: LOADING SCREENS AND FIELD MANUAL): one short
-- sentence, "Do X to do Y.", no colon or dash, 16 words at most. tools/check_tips.py checks it.

export type Group = { title: string, tips: { string } }

local GROUPS: { Group } = {
	{
		title = "AIR",
		tips = {
			"Load a filter to make your gas mask work.",
			"Carry spare filters to stay out longer.",
			"Hold T to check your filter.",
			"Go to a metro station to breathe clean air.",
			"Press B to wipe your mask.",
		},
	},
	{
		title = "LOOT AND DEATH",
		tips = {
			"Search dirtier areas to find better loot.",
			"Get home alive to keep what you carry.",
			"Go underground before you log out to stay safe.",
			"Finish your fight before logging out to avoid dying.",
		},
	},
	{
		title = "WEAPONS",
		tips = {
			"Press R to clear a jam.",
			"Hold R to check your magazine.",
			"Use gun oil to keep a worn gun working.",
			"Visit the workbench to repair a worn gun.",
			"Bring scrap to the workbench to build a gun.",
		},
	},
	{
		title = "FIGHTING",
		tips = {
			"Take cover to survive gunfire.",
			"Press Q or E to peek around corners.",
		},
	},
	{
		title = "STEALTH",
		tips = {
			"Crouch to move quietly.",
			"Lie prone to move without a sound.",
			"Press L to turn off your flashlight and hide.",
			"Shine your flashlight to scare off some creatures.",
			"Wear dull clothes to hide better.",
		},
	},
	{
		title = "HEALTH",
		tips = {
			"Use a medkit to heal your wounds.",
			"Rest in a safe zone to recover.",
		},
	},
	{
		title = "THE UNDERCROFT AND BEYOND",
		tips = {
			"Board a train to reach another area.",
			"Sell junk to traders for money.",
			"Leave other players alone to avoid a bounty.",
		},
	},
}

local list: { string } = {}
for _, group in GROUPS do
	for _, tip in group.tips do
		table.insert(list, tip)
	end
	table.freeze(group.tips)
	table.freeze(group)
end

return table.freeze({
	GROUPS = table.freeze(GROUPS),
	LIST = table.freeze(list),
})
