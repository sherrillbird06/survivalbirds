--!strict
-- Map dressing that each client draws instead of the server holding it (the one-map plan, job W0.2).
-- The bake (MapService/Capture) takes plants, litter, road dressing and wall grime that nothing can
-- touch, hit or find, writes each one as a record into a small anchor per CELL, and keeps one
-- template per kind of piece. Clients redraw the records near the camera (DressingController), so
-- every player sees the same pieces in the same places while the server holds a few thousand
-- anchors instead of hundreds of thousands of parts.
--
-- A piece is moved only when its own name is in PARTS, or its nearest model's name is in MODELS
-- (road kit pieces whose parts have plain names like "Tar"), and nothing in the game can tell it's
-- gone: no collision, no queries, no touches, anchored, no tags or attributes on it or between it
-- and its district, only surface children (SKIN). Names in KEEP and anything under a KEEP_UNDER
-- folder stay on the server: the repo's checks read them (check_roads, check_trees).

local Dressing = {}

Dressing.CELL = 128 -- studs a side of one anchor's square
Dressing.FOLDER = "Dressing" -- under Workspace.Map: the anchors
Dressing.TEMPLATES = "DressingTemplates" -- under ReplicatedStorage: one piece per kind
Dressing.CELL_TAG = "DressingCell" -- on every anchor (clients follow it as cells stream in and out)
Dressing.CLIENT_FOLDER = "Dressing" -- the client's own folder in Workspace for the pieces it draws
Dressing.CHUNK = 100000 -- characters per StringValue on an anchor
Dressing.MAX_RECORDS = 1000 -- records per anchor; a fuller cell gets more anchors

-- How far from the camera a piece is drawn, by its largest side. Big pieces (road slabs, hedges)
-- reach the streaming radius, as they did when the server held them; small ones go sooner.
Dressing.SMALL = 2 -- studs: at or under this, drawn within NEAR
Dressing.LARGE = 20 -- studs: at or over this, drawn within FAR
Dressing.NEAR = 150
Dressing.MID = 300
Dressing.FAR = 640
-- a house's furniture: as near as InteriorController drew it (Config/HouseInteriors.SHOW), so the
-- draw calls it saved stay saved
Dressing.INTERIOR = require(script.Parent.HouseInteriors).SHOW
Dressing.HYSTERESIS = 16 -- studs past its radius before a drawn piece is put away (no flicker)

Dressing.BUDGET_MS = 2 -- client milliseconds a frame for drawing and putting away pieces
-- after joining, respawning or a long move, while the view fills (PC and console first)
Dressing.CATCHUP_MS = 8
Dressing.CATCHUP_SECONDS = 6
Dressing.JUMP = 256 -- studs the camera moves in one frame that count as a long move

Dressing.SKIN = table.freeze({ SurfaceAppearance = true, Texture = true, Decal = true } :: { [string]: true })

-- Plants, litter and wall grime, by the part's own name.
Dressing.PARTS = table.freeze({
	-- ground plants and shrubs (Fill, yards, verges)
	BushLow = true,
	BushA = true,
	BushB = true,
	Bush = true,
	Tussock = true,
	TussockDry = true,
	Foxtail = true,
	Dock = true,
	Tuft = true,
	GrassTall = true,
	GrassLow = true,
	Nettle = true,
	Blades = true,
	Fern = true,
	FernA = true,
	FernB = true,
	Thistle = true,
	Parsley = true,
	BrambleA = true,
	YardHedge = true,
	IvyLeaf = true,
	IvyStem = true,
	Ivy = true,
	Leaves = true,
	Leaf = true,
	LeafDark = true,
	Twig = true,
	Bark = true,
	-- trees outside Fill.Trees (yards and verges)
	TreeBroad = true,
	TreeSlim = true,
	TreeDead = true,
	Sapling = true,
	Birch = true,
	BirchA = true,
	BirchB = true,
	SpruceA = true,
	SpruceB = true,
	SpruceC = true,
	OakA = true,
	OakB = true,
	OakC = true,
	SnagA = true,
	SnagB = true,
	-- litter and loose stone
	Litter = true,
	Rubble = true,
	Stone = true,
	-- wall and roof grime on houses
	Grime = true,
	Weather = true,
	Weather2 = true,
	RoofWeather = true,
	RoofWeather2 = true,
} :: { [string]: true })

-- Road dressing and plant kit models: every part inside one of these models (whatever its own name).
-- Carriageway details (drifts, drains, potholes, cracks) and trash bags are not here: they carry
-- the rain and flies tags, which the weather and life controllers follow, so they stay.
Dressing.MODELS = table.freeze({
	KerbBroken = true,
	KerbDropped = true,
	KerbCorner = true,
	WalkHeave = true,
	WalkTreeGrate = true,
	StreetBladeBent = true,
	Sapling = true,
	BushA = true,
	BushB = true,
	BirchA = true,
	BirchB = true,
	OakA = true,
	OakB = true,
	OakC = true,
	SnagA = true,
} :: { [string]: true })

-- Kept on the server whatever the lists say.
Dressing.KEEP = table.freeze({ RoadBed = true } :: { [string]: true }) -- check_roads reads them
Dressing.KEEP_UNDER = table.freeze({ Trees = true } :: { [string]: true }) -- check_trees: Map.Fill.Trees

return table.freeze(Dressing)
