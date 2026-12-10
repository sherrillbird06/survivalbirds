--!strict
-- Which sounds the clips play from their own markers (Config/Clips MARKER_SOUNDS), and which event
-- sounds stand down for them (Clips.VOICED). SoundController plays them.

local Clips = require(script.Parent.Parent.Config.Clips)

local ClipSounds = {}

-- The sound a clip marker plays, or nil for a silent one.
function ClipSounds.soundFor(marker: string): string?
	return Clips.MARKER_SOUNDS[marker]
end

-- Whether this weapon's clips voice the event sound `what` (Swing, Draw, Holster, Bolt) from
-- their markers, so the event itself plays nothing.
function ClipSounds.voiced(weaponId: string, what: string): boolean
	local voices = Clips.VOICED[weaponId]
	return voices ~= nil and voices[what] == true
end

return table.freeze(ClipSounds)
