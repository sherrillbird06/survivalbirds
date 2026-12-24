--!strict
-- How a layered gunshot reaches you (Config/Audio GUNS and GUN, SoundController/Guns): which of
-- its distance versions you hear, how loud, how late, and the slap off a wall near the shooter.

local Audio = require(script.Parent.Parent.Config.Audio)

local GunSound = {}

-- 0 below the band around `centre`, 1 above it, rising across it.
local function across(distance: number, centre: number): number
	local half = Audio.GUN.crossfade * centre
	return math.clamp((distance - (centre - half)) / (2 * half), 0, 1)
end

-- How much of the close, mid and far versions you hear: one alone, or two of equal power as one
-- hands over to the next at GUN.mid and GUN.far studs.
function GunSound.versions(distance: number): (number, number, number)
	local toMid, toFar = across(distance, Audio.GUN.mid), across(distance, Audio.GUN.far)
	return math.sqrt(1 - toMid), math.sqrt(toMid * (1 - toFar)), math.sqrt(toFar)
end

-- How loud a shot is `distance` studs off (GUN.loudness, straight lines between its points).
function GunSound.loudness(distance: number): number
	local points = Audio.GUN.loudness
	for index = 2, #points do
		local near, far = points[index - 1], points[index]
		if distance <= far.at then
			local along = math.clamp((distance - near.at) / (far.at - near.at), 0, 1)
			return near.volume + (far.volume - near.volume) * along
		end
	end
	return 0
end

-- Seconds before a shot is heard: past GUN.delayFrom studs, it arrives at the speed of sound.
function GunSound.delay(distance: number): number
	return if distance > Audio.GUN.delayFrom then distance / Audio.GUN.soundSpeed else 0
end

-- The slap off the nearest wall: seconds to it and back, or nil when none is in GUN.slap's reach.
function GunSound.slap(walls: { number }): number?
	local slap = Audio.GUN.slap
	local nearest = math.huge
	for _, distance in walls do
		if distance >= slap.near and distance < nearest then
			nearest = distance
		end
	end
	return if nearest <= slap.reach then nearest * 2 / Audio.GUN.soundSpeed else nil
end

-- Whether a hit of yours this many studs off is heard as the far thwack (Audio.FAR_HIT).
function GunSound.farHit(distance: number): boolean
	return distance > Audio.FAR_HIT.from
end

-- Whether a case landing at `land` is heard, `last` being when the one before it landed: none within
-- GUN.casing.gap of it.
function GunSound.caseDue(last: number?, land: number): boolean
	return last == nil or math.abs(land - last) >= Audio.GUN.casing.gap
end

-- Which voice of a pool plays a sound this loud that will be heard from `start` (a far shot is on its
-- way for a while): a free one, one already holding its recording if it can. With none free the
-- quietest gives way (of equals, the one done soonest) if it's clearly quieter, or about as loud and
-- heard for GUN.settle already, so a far burst can't cut its own shots before they arrive. Never one
-- that starts with it: a shot doesn't cut its own layers. nil if none does.
export type Slot = { id: string, busyUntil: number, since: number, loud: number }
function GunSound.voice(pool: { Slot }, id: string, now: number, start: number, loud: number): number?
	local free: number?, quietest: number? = nil, nil
	for index, slot in pool do
		if slot.busyUntil <= now then
			if slot.id == id then
				return index
			end
			free = free or index
		elseif
			slot.since ~= start
			and (slot.loud < loud * 0.7 or (slot.loud <= loud * 1.1 and now - slot.since >= Audio.GUN.settle))
		then
			local best = if quietest then pool[quietest] else nil
			if
				best == nil
				or slot.loud < best.loud
				or (slot.loud == best.loud and slot.busyUntil < best.busyUntil)
			then
				quietest = index
			end
		end
	end
	return free or quietest
end

return table.freeze(GunSound)
