--!strict
-- The loading screen's tips (ReplicatedFirst/LoadingScreen): one shown at a time, changed every
-- ROTATE_SECONDS, never the same one twice running. Each is a sentence or two about how the game
-- really works, short enough for two lines under the progress bar.

local Hints = {}

Hints.MAX_LENGTH = 120
Hints.ROTATE_SECONDS = 7

Hints.LIST = table.freeze({
	"A gas mask only works with a filter in it. When one runs out, the next in your pack goes in by itself.",
	"Hold T to read your watch: it shows how long your filter has left and how bad the air is.",
	"The air is clean around the metro stations and gates. Catch your breath there.",
	"The worse the air, the better the pickings. The hot districts hide the best loot.",
	"Die on the surface and you drop all you carried. The pile waits where you fell, for a while.",
	"Logging out on the surface leaves you there. Logging out mid-fight counts as dying.",
	"Every gun wears as it fires. A worn gun can jam: press R to clear it.",
	"Gun oil keeps a worn gun going in the field. The workbench brings it back properly.",
	"Hold R to check your magazine and feel how the gun is holding up.",
	"Tap F to parry a blow, hold F to block. Block too long and your guard breaks.",
	"Guns can't be blocked. Close the distance or find cover.",
	"Watchers notice you over time. Crouch, move slowly and keep to the dark.",
	"Sprinting is loud. A crouched walk is nearly silent, and lying prone is silent.",
	"Your flashlight (L) gives you away, and some creatures can't stand its beam.",
	"Wounds close slowly on the surface, and only so far. Rest in a safe zone or use a medkit.",
	"Attack a player outside the Contested Zone and you go rogue, with a bounty on your head.",
	"Gear found in the Contested Zone is contaminated until it leaves by helicopter.",
	"The Undercroft Line runs trains up to every area. Pick your stop on the platform's board.",
	"Press B to wipe the glass of your mask clean.",
	"Scrap and parts become makeshift guns at the Undercroft workbench. Crude, but they shoot.",
	"The traders in the Undercroft buy what you bring back. Sell what you can't use.",
	"Each week of the season brings a scout card, and some weeks a target worth hunting.",
	"Q and E lean you round a corner without stepping out of cover.",
	"What you wear matters: drab clothes and a dark night hide you better.",
})

-- The hint after `current`: any other one, picked with `pick(lo, hi)` (an inclusive random integer).
function Hints.nextIndex(current: number, pick: (lo: number, hi: number) -> number): number
	local count = #Hints.LIST
	if count < 2 then
		return 1
	end
	-- pick among the others, then step over the current one
	local at = pick(1, count - 1)
	return if at >= current then at + 1 else at
end

return table.freeze(Hints)
