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

-- The tail falls off as the crack's share to this power: below 1, so slower than the crack (a far
-- shot is mostly tail), but not so slow that a distant fight rings as loud as a near one.
local FALLOFF = 0.75

-- The share of a shot's crack that reaches `distance` studs, as the world's emitters roll it off
-- (InverseTapered): full within `near`, then near / distance, tapered to nothing at `rollOff`.
function ShotTail.crack(distance: number, near: number, rollOff: number): number
	if distance <= near then
		return 1
	end
	local reach = if rollOff > 0 then math.clamp(distance / rollOff, 0, 1) else 1
	return near / distance * (1 - reach)
end

-- How loud a shot's tail plays `distance` studs from where it was fired: the crack's share to the
-- power FALLOFF, so it adds length to a far shot, not loudness.
function ShotTail.gain(distance: number, near: number, rollOff: number): number
	return Audio.TAIL.volume * ShotTail.crack(distance, near, rollOff) ^ FALLOFF
end

return ShotTail
