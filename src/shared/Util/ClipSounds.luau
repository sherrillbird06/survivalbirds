--!strict
-- Which sounds the clips play from their own markers (Config/Clips MARKER_SOUNDS), and which event
-- sounds stand down for them (Clips.VOICED). SoundController plays them.

local Audio = require(script.Parent.Parent.Config.Audio)
local Clips = require(script.Parent.Parent.Config.Clips)

local ClipSounds = {}

-- Every marker that can sound.
local markers: { string } = {}
for marker in Clips.MARKER_SOUNDS do
	table.insert(markers, marker)
end
for _, own in Clips.HANDLED do
	for _, marker in own do
		if table.find(markers, marker) == nil then
			table.insert(markers, marker)
		end
	end
end
ClipSounds.MARKERS = table.freeze(markers)

-- Whether this gun's reload and jam clearing play its own handling sounds (every one imported).
function ClipSounds.handled(weaponId: string): boolean
	local own = Clips.HANDLED[weaponId]
	if own == nil then
		return false
	end
	for _, marker in own do
		if #Audio.SOUNDS[`{weaponId}_{marker}`].ids == 0 then
			return false
		end
	end
	return true
end

-- The sound a marker plays in this weapon's clips (nil: the body's own), or nil for a silent one.
function ClipSounds.soundFor(marker: string, weaponId: string?): string?
	if weaponId and ClipSounds.handled(weaponId) and table.find(Clips.HANDLED[weaponId], marker) then
		return `{weaponId}_{marker}`
	end
	return Clips.MARKER_SOUNDS[marker]
end

-- Whether this weapon's clips voice the event sound `what` (Swing, Draw, Holster, Bolt) from
-- their markers, so the event itself plays nothing.
function ClipSounds.voiced(weaponId: string, what: string): boolean
	local voices = Clips.VOICED[weaponId]
	return voices ~= nil and voices[what] == true
end

return table.freeze(ClipSounds)
