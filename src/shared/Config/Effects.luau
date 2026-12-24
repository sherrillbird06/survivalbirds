--!strict
-- What a round does to what it hits. Each surface decides its dust, flying bits, sparks
-- and mark, and picks its sound in Config/Audio. A new material only needs a row here.

export type SurfaceName = "Concrete" | "Metal" | "Wood" | "Dirt"
export type Surface = {
	dust: number,
	color: Color3,
	chips: number,
	chipColor: Color3,
	sparks: number,
	markSize: number,
}

local rgb = Color3.fromRGB
local M = Enum.Material

local Effects = {}

Effects.TEXTURES = table.freeze({
	smoke = "rbxassetid://139360461374937",
	spark = "rbxassetid://76337206025453",
	chip = "rbxassetid://104674780971487",
	blood1 = "rbxassetid://105486446760439",
	blood2 = "rbxassetid://119470666566598",
	hole = "rbxassetid://100904240560882",
	holeMetal = "rbxassetid://127429426240658",
})

Effects.SURFACES = table.freeze({
	Concrete = {
		dust = 4,
		color = rgb(176, 170, 158),
		chips = 6,
		chipColor = rgb(120, 116, 108),
		sparks = 5,
		markSize = 0.75,
	},
	Metal = {
		dust = 1,
		color = rgb(120, 118, 114),
		chips = 0,
		chipColor = rgb(80, 80, 80),
		sparks = 14,
		markSize = 0.5,
	},
	Wood = {
		dust = 2,
		color = rgb(150, 124, 92),
		chips = 6,
		chipColor = rgb(112, 84, 56),
		sparks = 0,
		markSize = 0.65,
	},
	Dirt = {
		dust = 5,
		color = rgb(94, 80, 60),
		chips = 3,
		chipColor = rgb(60, 50, 38),
		sparks = 0,
		markSize = 0.7,
	},
} :: { [string]: Surface })

local BY_MATERIAL: { [Enum.Material]: SurfaceName } = {
	[M.Metal] = "Metal",
	[M.DiamondPlate] = "Metal",
	[M.CorrodedMetal] = "Metal",
	[M.Foil] = "Metal",
	[M.Wood] = "Wood",
	[M.WoodPlanks] = "Wood",
	[M.Grass] = "Dirt",
	[M.LeafyGrass] = "Dirt",
	[M.Ground] = "Dirt",
	[M.Mud] = "Dirt",
	[M.Sand] = "Dirt",
	[M.Fabric] = "Dirt",
}

function Effects.surfaceOf(material: Enum.Material?): SurfaceName
	local surface: SurfaceName = material and BY_MATERIAL[material] or "Concrete"
	return surface
end

Effects.BLOOD_MIST = rgb(92, 10, 10)
Effects.BLOOD_WALL_REACH = 10 -- studs behind a body hit that a wall still gets marked
Effects.HOLE_POOL = 60
Effects.BLOOD_POOL = 200
-- One round through a body: drops and mist where it went in, a thrown spray out of the far side, and
-- marks this wide (studs) on the floor under it and the wall behind it.
Effects.BLOOD = table.freeze({
	mist = 7,
	drops = 8,
	spray = 14,
	floor = NumberRange.new(1.8, 3.4),
	wall = NumberRange.new(2.8, 4.8),
	flecks = 3, -- small marks scattered round the big one
	fleck = NumberRange.new(0.4, 1.1),
	scatter = 1.6, -- studs
})
-- The muzzle flash (Config/Weapons flash scales it): burning gas, not a star. A hot core, torn puffs of
-- flame and a soft glow round both.
Effects.FLASH = table.freeze({
	hot = rgb(255, 232, 190),
	gas = rgb(255, 205, 140),
	flame = rgb(255, 150, 62),
	ember = rgb(255, 120, 40), -- a spark going out
	light = rgb(255, 184, 112),
	-- studs across at size 1
	core = 0.5,
	tongue = 0.55,
	glow = 2.1,
	lightRange = 14,
	lightBrightness = 1.8,
	lightSeconds = 0.05,
	default = table.freeze({ size = 1, sparks = 7, smoke = 1 }),
})

Effects.TRACER = table.freeze({
	speed = 1100, -- studs per second
	length = 14,
	width = 0.055,
	transparency = 0.15,
	color = rgb(255, 232, 186),
	minDistance = 10,
	startAhead = 1.5, -- it appears this far from the muzzle, just clear of the flash
	pool = 24,
})

return table.freeze(Effects)
