--!strict
-- The Suburbs houses' furniture, drawn only near the camera (InteriorController; plan
-- docs/superpowers/plans/2026-12-17-suburbs-house-drawing.md). Every house mesh costs a draw call
-- for each house kind in view, and furniture nobody can see from the street was about a sixth of
-- the Suburbs' draw calls. Walls, rooms, floors, ceilings, curtains and window paint stay drawn:
-- without them you see through the windows.

local HouseInteriors = {}

HouseInteriors.TAG = "TownHouse" -- set by the bake on every Suburbs house (Build.tagHouses)

-- The house meshes built only by build_town.py's furniture (sofas, beds, wardrobes, shelves,
-- books, boxes, kitchen, fridge, washer, bathroom, pictures, the floor litter). Kept to names
-- that never appear on an outside wall.
HouseInteriors.NAMES = table.freeze({
	Furn = true,
	FurnLight = true,
	Fabric = true,
	FabricB = true,
	Mattress = true,
	Carpet = true,
	Box = true,
	Cabinet = true,
	Worktop = true,
	Screen = true,
	BookA = true,
	BookB = true,
	Appliance = true,
	Ceramic = true,
	Picture = true,
	Clutter = true,
} :: { [string]: true })

-- Foliage the bake draws at RenderFidelity Performance (Build.lightenHouse; CLAUDE.md: Performance
-- for clutter and foliage). Up close it looks the same; past 250 studs Roblox draws it with far
-- fewer triangles: about 0.9M fewer at Driveways (docs/superpowers/plans/
-- 2026-12-17-suburbs-triangles.md). The house's own ivy meshes:
HouseInteriors.FOLIAGE = table.freeze({
	IvyLeaf = true,
	IvyStem = true,
} :: { [string]: true })
-- and the yard models inside the house that are plants (every mesh in them):
HouseInteriors.YARD_FOLIAGE = table.freeze({
	BushA = true,
	BushB = true,
	BushLow = true,
	YardHedge = true, -- the ivy grown over the front fence; its collider is a separate box
} :: { [string]: true })

HouseInteriors.SHOW = 100 -- studs from the camera to the house: furniture comes back inside this
HouseInteriors.HIDE = 120 -- and goes past this (the gap stops it flickering at the edge)
HouseInteriors.CHECK = 0.25 -- seconds between checks

return HouseInteriors
