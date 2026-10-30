--!strict
-- Thrown weapons (brief §5.1: militia grenades, cultist fire). A "Blast"
-- explodes after its fuse and hurts everyone in `radius` with line of sight,
-- falling off with distance. A "Fire" bursts on landing into a burning patch
-- that hurts anyone standing in it. Studs and seconds; damage is health
-- points before armor.

export type Throwable = {
	id: string,
	displayName: string,
	kind: "Blast" | "Fire",
	color: Color3,
	size: number, -- projectile diameter
	flightTime: { min: number, max: number }, -- seconds in the air, by distance
	fuse: number?, -- Blast: seconds from the throw
	radius: number,
	damage: number, -- Blast: at the center; Fire: per tick
	burnTime: number?, -- Fire: how long the patch burns
	tick: number?, -- Fire: seconds between damage ticks
}

local THROWABLES: { [string]: Throwable } = {
	Frag = {
		id = "Frag",
		displayName = "Frag grenade",
		kind = "Blast",
		color = Color3.fromRGB(62, 72, 52),
		size = 0.8,
		flightTime = { min = 0.7, max = 1.5 },
		fuse = 2.6, -- time to see it land and run
		radius = 14,
		damage = 60,
	},
	Firebomb = {
		id = "Firebomb",
		displayName = "Firebomb",
		kind = "Fire",
		color = Color3.fromRGB(120, 90, 50),
		size = 0.9,
		flightTime = { min = 0.6, max = 1.3 },
		radius = 9,
		damage = 6,
		burnTime = 7,
		tick = 0.5,
	},
}

local Throwables = {}

-- Throw distance band for NPCs (too close hurts themselves, too far misses).
Throwables.MIN_RANGE = 14
Throwables.MAX_RANGE = 45

function Throwables.get(id: string): Throwable?
	return THROWABLES[id]
end

return table.freeze(Throwables)
