--!strict
-- The foggy-street dressing on the modelled city (MapService/CityDressing): growth over the
-- facades, graffiti on the ground floors, crowd-control barriers at the crossings, skybridges
-- between tall buildings facing each other across a road. Pieces come from
-- ReplicatedStorage.Assets.CityDressing (assets/blender/scripts/build_city_dressing.py).

local CityDressing = {}

-- per building
CityDressing.IVY_RISE = { chance = 0.75, most = 3 } -- climbing from the foot of a wall
CityDressing.IVY_HANG = { chance = 0.4, most = 2 } -- spilling down from the cornice
CityDressing.GRAFFITI = { chance = 0.55, most = 2, size = Vector2.new(11, 5.5), height = { 4.5, 7.5 } }

-- original tags (assets/textures/build_graffiti_tex.py), drawn as Decals
CityDressing.TAGS = table.freeze({
	"rbxassetid://120389750020355", -- TURN BACK
	"rbxassetid://97421758513759", -- ASHFALL
	"rbxassetid://110513770922198", -- NO SAFE ZONE
	"rbxassetid://83181533050360", -- WE WERE HERE
})

-- per crossing: a line of barriers across part of a road, some knocked flat
CityDressing.BARRIERS = { chance = 0.45, count = { 3, 7 }, fallen = 0.25 }

-- between buildings across a road
CityDressing.SKYBRIDGE = {
	chance = 0.3,
	minHeight = 50, -- both buildings at least this tall
	gap = { 30, 95 }, -- face to face, studs
	aligned = 8, -- how far off line the two may stand
	length = 60, -- the piece's own length, stretched to the gap
}

return table.freeze(CityDressing)
