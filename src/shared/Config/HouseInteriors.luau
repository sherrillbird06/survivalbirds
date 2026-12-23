--!strict
-- The Suburbs houses' furniture, drawn only near the camera (InteriorController; plan
-- docs/superpowers/plans/2026-12-17-suburbs-house-drawing.md). Every house mesh costs a draw call
-- for each house kind in view, and furniture nobody can see from the street was about a sixth of
-- the Suburbs' draw calls. Walls, the rooms' dark box, curtains and window paint always stay drawn:
-- without them you see through the windows. A second, further tier (FAR_*) drops small detail too.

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

-- Bushes outside the house lots (the fill's and the verges'), drawn at Performance the same way
-- (Build.lightenBushes; docs/superpowers/plans/2026-12-21-suburbs-60fps.md).
HouseInteriors.BUSHES = table.freeze({
	Bush = true,
	BushA = true,
	BushB = true,
	BushLow = true,
	Sapling = true,
} :: { [string]: true })

HouseInteriors.SHOW = 100 -- studs from the camera to the house: furniture comes back inside this
HouseInteriors.HIDE = 120 -- and goes past this (the gap stops it flickering at the edge)
HouseInteriors.CHECK = 0.25 -- seconds between checks

-- The second tier: what nobody can make out on a house across the street and further. Its rooms'
-- inside faces, handles and gutter weeds, and the yard's small things (the bake names each yard mesh
-- after its model: YardBin, BushLow, RockA). Never anything a shot or a body can hit: cover is seen
-- as far as it stops a round. The walls' grime stays: it is on the outside.
HouseInteriors.FAR_NAMES = table.freeze({
	Inside = true,
	Inside2 = true,
	Ceiling = true,
	Floor = true,
	Steel = true,
	Blades = true,
	IvyStem = true,
} :: { [string]: true })
HouseInteriors.FAR_YARD = table.freeze({ "^Yard", "^Bush", "^Rock" }) -- name patterns
HouseInteriors.FAR_YARD_SIZE = 5 -- studs: a yard mesh smaller than this every way
HouseInteriors.FAR_SHOW = 200 -- studs from the camera to the house, as SHOW and HIDE
HouseInteriors.FAR_HIDE = 220
HouseInteriors.FOV = 70 -- degrees: the view these ranges are for; a sight's zoom brings houses nearer
HouseInteriors.ZOOM_STEP = 0.1 -- a zoom change this big (a share) checks at once

return HouseInteriors
