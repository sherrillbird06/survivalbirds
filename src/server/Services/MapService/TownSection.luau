--!strict
-- The town houses (assets/blender/scripts/build_houses.py, ReplicatedStorage.Assets.Town) on the
-- suburb lots, and the fences round the lots. Seven house types (rendered and clapboard two-storey
-- houses, a wide villa, a bungalow, a terraced pair, a farmhouse with a veranda, a timber lodge),
-- each kept, damaged (roof broken in, a window burnt out) or a ruin (an end fallen in on a heap of
-- rubble); their weathering and ivy come with the model.
--
-- Each house is turned to its road, painted from a palette, and walkable through every room on
-- TownLayout's colliders (stair ramp included): its doors stand open. Its drawers, wardrobes,
-- cupboards, fridge, shelves, boxes and bathroom cabinet can be searched (LootService, tag
-- "LootCrate"), up to six spots a house. (Boarding most of them up to
-- save parts was tried; the planks looked a mess and players want in.) Fences run post to post:
-- pickets across the front with a gate at the path and down the front yards' sides, close boards
-- down the back gardens and across the back.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local TownLayout = require(ReplicatedStorage.Shared.Config.TownLayout)
local TownYard = require(script.Parent.TownYard)

local TownSection = {}

local KINDS =
	{ "TownRender", "TownBoard", "TownRenderWide", "TownBungalow", "TownTerrace", "TownFarm", "TownLodge" }
local WEIGHTS = { 3, 3, 2, 2, 2, 1, 1 }
-- each house's state: kept, damaged, a ruin (the suburbs are the gentlest district)
local STATES = { "", "Damaged", "Ruin" }
local STATE_WEIGHTS = { 9, 8, 3 }
local PIECE = 24 -- a fence piece's length, studs
local HEIGHT = { Picket = 3.6, Board = 6.4, Wall = 3.5, Chain = 6.2 }
local PIECES = {
	Picket = { "FencePicket", "FencePicketB", "FencePost" },
	Board = { "FenceBoard", "FenceBoardB", "FenceBoardPost" },
	Wall = { "FenceWall", "FenceWallB", "FenceWallPost" },
	Chain = { "FenceChain", "FenceChainB", "FenceChainPost" },
}
local DAMAGED_CHANCE = 0.3

local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end

-- Faded paint, per mesh name (the importer names each mesh after its look).
-- (no green tints: they read as camo)
local PALETTE: { [string]: { Color3 } } = {
	Render = {
		rgb(214, 210, 200),
		rgb(222, 208, 180),
		rgb(192, 192, 186),
		rgb(208, 188, 176),
		rgb(200, 196, 190),
		rgb(214, 196, 156),
	},
	Clapboard = {
		rgb(186, 182, 172),
		rgb(156, 172, 184),
		rgb(198, 188, 162),
		rgb(150, 150, 146),
		rgb(178, 148, 128),
		rgb(204, 202, 194),
	},
	Timber = { rgb(104, 84, 64), rgb(88, 74, 60), rgb(116, 96, 72), rgb(80, 72, 64) },
	Trim = { rgb(206, 200, 188), rgb(214, 204, 176), rgb(196, 190, 176) },
	Door = { rgb(84, 64, 50), rgb(58, 68, 86), rgb(104, 44, 38), rgb(52, 72, 56), rgb(150, 146, 136) },
	Shingles = { rgb(84, 82, 80), rgb(96, 80, 70), rgb(70, 74, 80), rgb(60, 58, 56) },
	WallA = { rgb(126, 128, 112), rgb(146, 136, 114), rgb(116, 124, 128), rgb(136, 128, 104) },
	WallB = { rgb(146, 132, 120), rgb(156, 146, 124), rgb(132, 140, 122), rgb(128, 118, 124) },
	Carpet = { rgb(112, 66, 56), rgb(70, 82, 70), rgb(96, 84, 64) },
	Fabric = { rgb(150, 128, 104), rgb(136, 110, 106), rgb(126, 132, 108) },
	FabricB = { rgb(118, 130, 134), rgb(140, 124, 110), rgb(110, 118, 98) },
}

local function source(): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	return assets and assets:FindFirstChild("Town")
end

local function template(name: string): Model?
	local town = source()
	local model = town and town:FindFirstChild(name)
	return if model and model:IsA("Model") then model else nil
end

function TownSection.ready(): boolean
	return template("TownRender") ~= nil and template("FencePicket") ~= nil
end

local function weighted<T>(rng: Random, items: { T }, weights: { number }): T
	local total = 0
	for _, w in weights do
		total += w
	end
	local roll = rng:NextNumber() * total
	for i, w in weights do
		roll -= w
		if roll <= 0 then
			return items[i]
		end
	end
	return items[1]
end

-- A house type and state for a lot, e.g. "TownFarmDamaged" (the kept state has no suffix).
function TownSection.pick(rng: Random): string
	local kind = weighted(rng, KINDS, WEIGHTS)
	local state = weighted(rng, STATES, STATE_WEIGHTS)
	if state ~= "" and template(kind .. state) and TownLayout.HOUSES[kind .. state] then
		return kind .. state
	end
	return kind
end

-- A lot's fences: what runs across the front (and down the front yard), what closes the back.
function TownSection.lotStyles(rng: Random): ("Picket" | "Wall" | "Chain", "Board" | "Chain")
	local front: "Picket" | "Wall" | "Chain" =
		weighted(rng, { "Picket", "Wall", "Chain" } :: { any }, { 5, 3, 1 })
	local back: "Board" | "Chain" = weighted(rng, { "Board", "Chain" } :: { any }, { 4, 1 })
	if template(PIECES[front][1]) == nil then
		front = "Picket"
	end
	if template(PIECES[back][1]) == nil then
		back = "Board"
	end
	return front, back
end

-- Half the footprint (X, Z) of a house kind, wall-plate height in Y.
function TownSection.half(kind: string): Vector3
	return TownLayout.HOUSES[kind].half
end

local function collider(parent: Instance, size: Vector3, at: CFrame)
	local part = Instance.new("Part")
	part.Name = "Collider"
	part.Anchored = true
	part.Transparency = 1
	part.CastShadow = false
	part.CanTouch = false
	part.Size = size
	part.CFrame = at
	part.Parent = parent
end

-- Search spot kinds (Config/TownLayout LOOT): the loot table and the prompt's name.
local SEARCH: { [string]: { table: string, label: string } } = {
	fridge = { table = "House", label = "Fridge" },
	cupboards = { table = "House", label = "Cupboards" },
	cabinet = { table = "House", label = "Cabinet" },
	shelves = { table = "House", label = "Shelves" },
	boxes = { table = "House", label = "Boxes" },
	drawers = { table = "HouseWardrobe", label = "Drawers" },
	wardrobe = { table = "HouseWardrobe", label = "Wardrobe" },
	cabinet_bath = { table = "HouseMedicine", label = "Bathroom Cabinet" },
}

-- An invisible spot in front of a piece of furniture, tagged so LootService gives it a Search
-- prompt; its front faces into the room, where the loot drops.
local function searchSpot(parent: Instance, kind: string, position: Vector3, facing: Vector3, size: Vector2)
	local search = SEARCH[kind]
	if search == nil then
		return
	end
	local part = Instance.new("Part")
	part.Name = "SearchSpot"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part.Size = Vector3.new(size.X, size.Y, 0.2)
	part.CFrame = CFrame.lookAt(position, position + facing)
	part:SetAttribute("LootTable", search.table)
	part:SetAttribute("ObjectText", search.label)
	part:SetAttribute("NeedsSight", true)
	part:AddTag("LootCrate")
	part.Parent = parent
end

-- a timber lodge keeps its trim stained dark, not painted
local LODGE_TRIM = { rgb(74, 60, 46), rgb(62, 52, 42), rgb(90, 72, 54) }

local function paint(model: Model, rng: Random, kind: string)
	local picks: { [string]: Color3 } = {}
	for key, list in PALETTE do
		picks[key] = list[rng:NextInteger(1, #list)]
	end
	if string.find(kind, "Lodge", 1, true) then
		picks.Trim = LODGE_TRIM[rng:NextInteger(1, #LODGE_TRIM)]
	end
	for _, part in model:GetDescendants() do
		if part:IsA("MeshPart") then
			local color = picks[part.Name]
			if color then
				part.Color = color
			end
		end
	end
end

-- Places a house of `kind` at `frame` (its front to the frame's -Z). Returns the model, named
-- "House" so the fill's gardens find it.
function TownSection.house(parent: Instance, kind: string, frame: CFrame, rng: Random): Model?
	local source_ = template(kind)
	local info = TownLayout.HOUSES[kind]
	if source_ == nil or info == nil then
		return nil
	end
	local placed = source_:Clone()
	placed.Name = "House"
	placed:SetAttribute("Kind", kind)
	placed:PivotTo(frame)
	paint(placed, rng, kind)
	for _, entry in TownLayout.COLLIDERS do
		if entry.asset == kind then
			collider(
				placed,
				entry.size,
				frame * CFrame.new(entry.position) * CFrame.Angles(entry.pitch or 0, 0, 0)
			)
		end
	end
	for _, entry in TownLayout.LOOT do
		if entry.asset == kind then
			searchSpot(
				placed,
				entry.kind,
				frame * entry.position,
				frame:VectorToWorldSpace(entry.facing),
				entry.size
			)
		end
	end
	TownYard.dress(placed, kind, frame)
	placed.Parent = parent
	return placed
end

-- Where a house's front door opens, in the world.
function TownSection.frontDoor(kind: string, frame: CFrame): Vector3
	return frame * TownLayout.HOUSES[kind].front
end

-- Stretches a placed fence piece along its own X to `factor` of its length.
local function stretch(model: Model, factor: number)
	local pivot = model:GetPivot()
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local rel = pivot:ToObjectSpace(part.CFrame)
			local axis = rel.Rotation:VectorToObjectSpace(Vector3.xAxis)
			local scale = Vector3.one
				+ Vector3.new(math.abs(axis.X), math.abs(axis.Y), math.abs(axis.Z)) * (factor - 1)
			part.Size = part.Size * scale
			part.CFrame = pivot * CFrame.new(rel.X * factor, rel.Y, rel.Z) * rel.Rotation
		end
	end
end

-- A fence from `a` to `b` (on the ground), its face toward `face`: whole pieces stretched to fit,
-- a post closing the far end, one collider along it.
function TownSection.fence(
	parent: Instance,
	a: Vector3,
	b: Vector3,
	style: "Picket" | "Board" | "Wall" | "Chain",
	face: Vector3,
	rng: Random
)
	local span = b - a
	local length = span.Magnitude
	if length < 1.5 then
		return
	end
	local dir = span.Unit
	-- the pieces face their +Z, which is dir x up: start from the other end to turn them round
	if dir:Cross(Vector3.yAxis):Dot(face) < 0 then
		a, b = b, a
		dir = -dir
	end
	local count = math.max(1, math.floor(length / PIECE + 0.5))
	local each = length / count
	for k = 0, count - 1 do
		local damaged = rng:NextNumber() < DAMAGED_CHANCE
		local source_ = template(PIECES[style][if damaged then 2 else 1])
		if source_ then
			local piece = source_:Clone()
			piece:PivotTo(CFrame.fromMatrix(a + dir * (each * k), dir, Vector3.yAxis))
			stretch(piece, each / PIECE)
			piece.Parent = parent
		end
	end
	local post = template(PIECES[style][3])
	if post then
		local copy = post:Clone()
		copy:PivotTo(CFrame.fromMatrix(b, dir, Vector3.yAxis))
		copy.Parent = parent
	end
	local height = HEIGHT[style]
	local across = dir:Cross(Vector3.yAxis)
	collider(
		parent,
		Vector3.new(length, height, 0.6),
		CFrame.fromMatrix((a + b) / 2 + Vector3.yAxis * (height / 2) + across * 0.3, dir, Vector3.yAxis)
	)
end

-- A picket gate hanging open across the gap from `g0` to `g1` in a fence that faces `face`; returns
-- it, so a street whose gates open and shut can tag it (Config/Interact GATE_TAG).
function TownSection.gate(parent: Instance, g0: Vector3, g1: Vector3, face: Vector3): Model?
	local source_ = template("FenceGate")
	if source_ == nil then
		return nil
	end
	local dir = (g1 - g0).Unit
	if dir:Cross(Vector3.yAxis):Dot(face) < 0 then
		g0 = g1
		dir = -dir
	end
	local copy = source_:Clone()
	copy:PivotTo(CFrame.fromMatrix(g0, dir, Vector3.yAxis))
	copy.Parent = parent
	return copy
end

return TownSection
