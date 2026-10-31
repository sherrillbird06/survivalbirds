--!strict
-- How generated buildings are skinned (M10 realism pass). Walls take a PBR
-- MaterialVariant (default.project.json; drawn by assets/textures/build_materials.py)
-- and real window panels from ReplicatedStorage.Assets.CityKit (built by
-- assets/blender/scripts/build_city_kit.py): meshes that stand off the wall, one
-- per stretch of wall, stretched to fit. Office towers are a curtain wall texture.

export type Wall = { variant: string, material: Enum.Material, color: Color3 }
export type Kind = "Panels" | "House" | "Industrial" | "Curtain"
export type StyleFacade = {
	kind: Kind,
	walls: { Wall }?,
	storefronts: number?, -- chance a building's street face gets shops
}

local function wall(variant: string, material: Enum.Material, r: number, g: number, b: number): Wall
	return { variant = variant, material = material, color = Color3.fromRGB(r, g, b) }
end

local BRICK = Enum.Material.Brick
local CONCRETE = Enum.Material.Concrete
local PLASTER = Enum.Material.Plaster

local Facades = {}

-- By city style (Config/Map CITY keys).
Facades.STYLES = table.freeze({
	Downtown = {
		kind = "Panels",
		storefronts = 0.6,
		walls = {
			wall("AG_BrickRed", BRICK, 255, 255, 255),
			wall("AG_BrickRed", BRICK, 214, 206, 200),
			wall("AG_BrickBrown", BRICK, 255, 255, 255),
			wall("AG_Plaster", PLASTER, 214, 204, 184),
			wall("AG_WallConcrete", CONCRETE, 226, 222, 212),
		},
	},
	Financial = { kind = "Curtain", walls = { wall("AG_WallConcrete", CONCRETE, 130, 132, 134) } },
	Hospital = {
		kind = "Panels",
		walls = {
			wall("AG_Plaster", PLASTER, 255, 252, 244),
			wall("AG_WallConcrete", CONCRETE, 255, 255, 250),
		},
	},
	Contested = {
		kind = "Panels",
		storefronts = 0.5,
		walls = {
			wall("AG_BrickBrown", BRICK, 196, 190, 186),
			wall("AG_WallConcrete", CONCRETE, 176, 172, 166),
			wall("AG_BrickRed", BRICK, 170, 160, 154),
		},
	},
	Suburbs = { kind = "House" },
	Industrial = {
		kind = "Industrial",
		walls = {
			wall("AG_WallConcrete", CONCRETE, 214, 208, 196),
			wall("AG_BrickBrown", BRICK, 220, 212, 206),
		},
	},
} :: { [string]: StyleFacade })

Facades.BAY = 12 -- studs per window bay and per floor
Facades.PANEL_WIDTH = 4 -- bays in the widest panel (see Dressing.facade)
Facades.STOREFRONT_HEIGHT = 12
Facades.CAP_HEIGHT = 0.8 -- parapet slab over the roof edge
Facades.ROOF_CLUTTER = 3 -- AC units, vents and tanks on a roof (up to)
Facades.ROOF_CLUTTER_CHANCE = 0.55
Facades.BROKEN_TOP_CHANCE = 0.35 -- a tower without a crown ends in bare columns

Facades.CURTAIN = table.freeze({ texture = "rbxassetid://97640861918389", tile = Vector2.new(48, 48) })

-- Water and soot stains down a wall; the tile is as tall as the wall.
Facades.WEATHERING = table.freeze({
	texture = "rbxassetid://87504082431026",
	tile = 96,
	sideChance = 0.6,
})

-- Road markings; one tile is `length` studs along the road, the road's width across.
Facades.ROAD = table.freeze({
	alongU = "rbxassetid://82439695135073",
	alongV = "rbxassetid://127430768238873",
	length = 40,
})
Facades.CROSSWALK = table.freeze({ texture = "rbxassetid://111470201261658", depth = 9 })

return table.freeze(Facades)
