--!strict
-- A shot's tail (Config/Audio TAIL, SoundController/Tail): which space the listener is in, and how
-- much of a shot's tail reaches them from where it was fired.

local STREETS: { [string]: boolean } = {
	Downtown = true,
	Financial = true,
	Hospital = true,
	Contested = true,
	Industrial = true,
	Port = true,
	RailYard = true,
}

local Audio = require(script.Parent.Parent.Config.Audio)

export type Space = "Enclosed" | "Street" | "Open"

local ShotTail = {}

-- The Undercroft (the hub area) and anywhere with a roof overhead are enclosed; the city's districts
-- are streets; the forest, reservoir, suburbs and land between districts are open.
function ShotTail.space(area: string, style: string?, roofed: boolean): Space
	if area == "Hub" or roofed then
		return "Enclosed"
	end
	if style and STREETS[style] then
		return "Street"
	end
	return "Open"
end

-- How loud a shot's tail plays, `distance` studs from where it was fired, with the shot heard to
-- `rollOff` studs. It falls off slower than the crack does, so a far shot is mostly tail.
function ShotTail.gain(distance: number, rollOff: number): number
	local reach = if rollOff > 0 then math.clamp(distance / rollOff, 0, 1) else 1
	return Audio.TAIL.volume * math.sqrt(1 - reach)
end

return ShotTail
