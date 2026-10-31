--!strict
-- District dressing kit (brief §8; assets/blender/Props_Kit.md). Each prop is a
-- Model under ReplicatedStorage.Assets.Props, one MeshPart per material, built
-- by assets/blender/scripts/build_props.py. This table gives every part its
-- Roblox material and colour; the Studio import step bakes it into the saved
-- models and MapService/Dressing reapplies it at startup, so a look change
-- needs no re-import. `tint` parts take the greybox piece's colour (car paint,
-- container livery) or one from TINTS. `collide` keeps the mesh solid with that
-- collision fidelity (baked at import); every other part is visual only, since
-- the dressed greybox part stays behind as the invisible collider, cover and
-- hit surface.

export type Look = {
	material: Enum.Material,
	color: Color3?,
	tint: boolean?,
	transparency: number?,
	collide: ("Hull" | "Box")?,
	shadow: boolean?, -- false: no shadow (grass)
	variant: string?, -- MaterialVariant over the material (default.project.json)
	pane: boolean?, -- breakable glass (Config/Glass)
	reflectance: number?,
}

local M = Enum.Material
local rgb = Color3.fromRGB

local GLASS: Look = {
	material = M.SmoothPlastic,
	color = rgb(120, 134, 138),
	transparency = 0.6,
	reflectance = 0.3,
	pane = true,
}
local DARK: Look = { material = M.Rubber, color = rgb(30, 30, 32) }
local METAL: Look = { material = M.Metal, color = rgb(60, 62, 64) }
local TRUNK: Look = { material = M.Wood, color = rgb(78, 60, 46) }
local CONCRETE: Look = { material = M.Concrete, color = rgb(118, 116, 110), collide = "Hull" }

local Props = {}

Props.LOOKS = table.freeze({
	CarSedan = {
		Body = { material = M.Metal, tint = true, variant = "AG_RustPaint" },
		Glass = GLASS,
		Dark = DARK,
	},
	CarWagon = {
		Body = { material = M.Metal, tint = true, variant = "AG_RustPaint" },
		Glass = GLASS,
		Dark = DARK,
	},
	CarPolice = {
		Body = { material = M.Metal, color = rgb(40, 40, 46), variant = "AG_RustPaint" },
		Doors = { material = M.Metal, color = rgb(206, 206, 198), variant = "AG_RustPaint" },
		LightBar = { material = M.SmoothPlastic, color = rgb(150, 26, 26) },
		Glass = GLASS,
		Dark = DARK,
	},
	Barrier = { Concrete = { material = M.Concrete, color = rgb(122, 122, 116) } },
	Sandbags = { Bags = { material = M.Fabric, color = rgb(86, 90, 58) } },
	Container = { Body = { material = M.Metal, tint = true, variant = "AG_RustPaint" } },
	TreeOak = { Trunk = TRUNK, Leaves = { material = M.LeafyGrass, color = rgb(70, 96, 54) } },
	TreePine = { Trunk = TRUNK, Leaves = { material = M.LeafyGrass, color = rgb(52, 78, 46) } },
	TreeDead = { Trunk = { material = M.Wood, color = rgb(88, 78, 68) } },
	Crate = { Body = { material = M.WoodPlanks, color = rgb(96, 98, 64) }, Trim = METAL },
	Barrel = { Body = { material = M.CorrodedMetal, tint = true, collide = "Hull" } },
	Dumpster = { Body = { material = M.Metal, tint = true, collide = "Hull" }, Trim = METAL },
	StreetLamp = {
		Pole = { material = M.Metal, color = rgb(70, 74, 76), collide = "Hull" },
	},
	Rubble = {
		Concrete = CONCRETE,
		Brick = { material = M.Brick, color = rgb(120, 62, 48), collide = "Hull" },
	},
	Rebar = { Concrete = CONCRETE, Rods = { material = M.CorrodedMetal, color = rgb(110, 60, 40) } },
	Bush = { Leaves = { material = M.LeafyGrass, color = rgb(62, 88, 48) } },
	Grass = { Grass = { material = M.Grass, color = rgb(96, 110, 58), shadow = false } },
	Vines = { Vines = { material = M.LeafyGrass, color = rgb(74, 104, 58) } },
	Fungus = {
		Caps = { material = M.SmoothPlastic, color = rgb(170, 156, 124) },
		Pods = { material = M.Neon, color = rgb(52, 120, 104) }, -- faint glow in the dark
	},
} :: { [string]: { [string]: Look } })

-- Paint for tinted props that don't dress a coloured greybox piece.
Props.TINTS = table.freeze({
	Barrel = { rgb(122, 74, 52), rgb(46, 84, 120), rgb(150, 120, 40), rgb(70, 90, 60) },
	Dumpster = { rgb(52, 84, 60), rgb(46, 70, 104), rgb(90, 90, 86) },
} :: { [string]: { Color3 } })

-- How the map generator scatters the kit (MapService/Dressing). Chances and
-- counts are per building or per block, before the district's overgrowth factor.
Props.DRESSING = table.freeze({
	vineChance = 0 --[[ paused: user asked for no vines for now ]], -- ivy climbing a building's wall
	mossChance = 0.12, -- moss over a low roof
	greenery = 3, -- bushes, grass and fungus at a building's foot (up to)
	fungusChance = 0.04, -- of each of those being a spore fungus cluster
	lampSpacing = 200, -- street lamps along each block's two road edges
	fallenLampChance = 0.15,
	dumpsterChance = 0.4, -- per block
	barrelChance = 0.35, -- per block
	roadGrass = 3, -- grass clumps breaking through each block's kerbs
	ruinRubble = 3, -- rubble and rebar heaps around a collapsed building
	pineChance = 0.75, -- of forest trees
	forestFloor = 1600, -- bushes, grass and fungus across the ridge forest
	deadTreeChance = 0.2, -- of the other trees
})

-- Overgrowth factor per city style: nature has taken downtown and the suburbs back the most.
Props.OVERGROWTH = table.freeze({
	Downtown = 1.3,
	Financial = 0.6,
	Hospital = 1,
	Contested = 0.8,
	Suburbs = 1.4,
	Industrial = 0.6,
} :: { [string]: number })

return table.freeze(Props)
