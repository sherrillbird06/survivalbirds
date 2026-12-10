--!strict
-- How long putting a weapon away takes. Only a gun with its own Holster clip takes any time, and
-- only when the hands end up empty: a swap to another weapon stays quick (its draw covers it).

local Clips = require(script.Parent.Parent.Config.Clips)

local Holster = {}

-- Seconds to keep `weaponId` in hand while it's put away, or 0 to put it away at once. `clips`
-- stands in for Clips.WEAPONS (the specs pass their own).
function Holster.delay(
	weaponId: string?,
	toEmptyHands: boolean,
	clips: { [string]: { [string]: string } }?
): number
	if weaponId == nil or not toEmptyHands then
		return 0
	end
	local sets: { [string]: { [string]: string } } = clips or Clips.WEAPONS :: any
	local set = sets[weaponId]
	if set == nil or set.Holster == nil then
		return 0
	end
	return Clips.HOLSTER_TIME[weaponId] or 0
end

return table.freeze(Holster)
