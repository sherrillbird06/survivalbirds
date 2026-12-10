--!strict
-- Lays a road's visible surface (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md
-- §6.1-6.3): the road part stays as the invisible collider, and its top is covered by beds, one
-- per piece of up to Roads.SEGMENT studs, each wearing its class's surface for the condition
-- there and as much paint as it has left. Beds are cut round the junctions the crossing road
-- lays and round the holes its potholes and broken patches need, and carry what the piece has
-- shed in a `Details` attribute for RoadDressing.
--
-- A road's frame has its origin on the top face's centre, Z along the road and X across it, like
-- the road kit's pieces; `along` and `across` are studs in it. A bed is turned so its own X runs
-- along the road (marking Textures repeat along U), so `RoadBed.frame(bed)` gives the road frame
-- at a bed's centre for placing pieces.

local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Benchmark = require(ReplicatedStorage.Shared.Config.Benchmark)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local RoadKitLayout = require(ReplicatedStorage.Shared.Config.RoadKitLayout)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)
local RoadCondition = require(ReplicatedStorage.Shared.Util.RoadCondition)

type Rect2 = RoadCondition.Rect2
type Detail = RoadCondition.Detail

export type Piece = {
	from: number,
	to: number,
	condition: number,
	variant: string,
	wear: Roads.Wear,
	rects: { Rect2 },
	holes: { Rect2 },
	details: { Detail },
}
export type Plan = { pieces: { Piece } }

local RoadBed = {}

local THICKNESS = 0.2 -- a bed over a visible deck; over a hidden road it fills the road's depth,
-- so no gap opens under its edge where no kerb hides it (up to MAX_DEPTH)
local MAX_DEPTH = 0.6
local LIFT = 0.02 -- a bed over a visible deck sits this far above it
local TURN = CFrame.Angles(0, -math.pi / 2, 0) -- road frame to bed: the bed's X runs along the road
local POTHOLES = { "RoadPotholeS", "RoadPotholeM", "RoadPotholeL" }
local BASE: { [string]: Enum.Material } = {
	AG_RoadSound = Enum.Material.Asphalt,
	AG_RoadWorn = Enum.Material.Asphalt,
	AG_RoadCracked = Enum.Material.Asphalt,
	AG_RoadFailing = Enum.Material.Asphalt,
	AG_RoadSlab = Enum.Material.Concrete,
	AG_RoadSlabPatched = Enum.Material.Concrete,
	AG_RoadGravel = Enum.Material.Pebble,
	AG_RoadDirt = Enum.Material.Ground,
}
-- The markings each class carries, in Roads.MARKS kinds.
local LINES: { [Roads.Class]: { string } } = {
	Arterial = { "centre", "dashed", "edge" },
	City = { "centre", "edge" },
	Residential = { "edge" },
	Service = {},
	Track = {},
}

-- The road-kit piece a hole-cutting detail is laid as.
function RoadBed.holePiece(detail: Detail): string?
	if detail.kind == "Broken" then
		return "RoadBroken"
	elseif detail.kind == "Pothole" then
		local index = table.find(Roads.POTHOLE_SIZES, detail.size)
		return if index then POTHOLES[index] else nil
	end
	return nil
end

-- The hole a detail needs in the bed, in the road frame, or nil.
function RoadBed.hole(detail: Detail): Rect2?
	local name = RoadBed.holePiece(detail)
	local entry = name and RoadKitLayout.PIECES[name]
	local hole = entry and entry.hole
	if not hole then
		return nil
	end
	local c, s = math.cos(detail.yaw), math.sin(detail.yaw)
	local a0, a1, b0, b1 = math.huge, -math.huge, math.huge, -math.huge
	for _, corner in
		{ { hole.a0, hole.b0 }, { hole.a0, hole.b1 }, { hole.a1, hole.b0 }, { hole.a1, hole.b1 } }
	do
		local a = detail.along + corner[1] * c - corner[2] * s
		local b = detail.across + corner[1] * s + corner[2] * c
		a0, a1, b0, b1 = math.min(a0, a), math.max(a1, a), math.min(b0, b), math.max(b1, b)
	end
	return { a0 = a0, b0 = b0, a1 = a1, b1 = b1 }
end

local function overlaps(p: Rect2, q: Rect2): boolean
	return math.min(p.a1, q.a1) - math.max(p.a0, q.a0) > 1e-9
		and math.min(p.b1, q.b1) - math.max(p.b0, q.b0) > 1e-9
end

local function within(r: Rect2, a: number, b: number): boolean
	return a >= r.a0 and a <= r.a1 and b >= r.b0 and b <= r.b1
end

-- Slab roads break at whole pairs of slabs, so the joints run on from bed to bed.
local function slabPieces(length: number, seed: number): { RoadCondition.Piece }
	local rng = Random.new(seed)
	local run = Roads.SLAB_RUN
	local pieces: { RoadCondition.Piece } = {}
	local at, stop = -length / 2, length / 2
	while stop - at > Roads.SEGMENT do
		local size = if rng:NextNumber() < 0.5 then run else math.floor(Roads.SEGMENT / run) * run
		table.insert(pieces, { from = at, to = at + size })
		at += size
	end
	table.insert(pieces, { from = at, to = stop })
	return pieces
end

-- Where a road `length` by `width`, its top centre at `frame` (Z along), lays its beds: pieces,
-- each with its condition, surface, wear, the rects left after `skip` and its holes, its holes,
-- and the details it keeps (none on a skip). Pure but for reading `frame`.
function RoadBed.plan(
	frame: CFrame,
	length: number,
	width: number,
	class: Roads.Class,
	age: number,
	skip: { Rect2 },
	seed: number
): Plan
	local banned = Roads.NOT_ON[class] or {}
	local rng = Random.new(Map.SEED + Roads.SEED_OFFSET + seed)
	local spans: { RoadCondition.Piece } = if class == "Service"
		then slabPieces(length, seed)
		else RoadCondition.pieces(length, Roads.SEGMENT, seed)
	local pieces: { Piece } = {}
	for _, span in spans do
		local centre = frame:PointToWorldSpace(Vector3.new(0, 0, (span.from + span.to) / 2))
		local condition = RoadCondition.at(centre.X, centre.Z, age)
		local holes: { Rect2 } = {}
		local kept: { Detail } = {}
		for _, detail in RoadCondition.details(condition, span.from, span.to, width, rng) do
			if banned[detail.kind] then
				continue
			end
			local hole = RoadBed.hole(detail)
			local clear = true
			for _, s in skip do
				if (hole and overlaps(hole, s)) or within(s, detail.along, detail.across) then
					clear = false
				end
			end
			if clear then
				table.insert(kept, detail)
				if hole then
					table.insert(holes, hole)
				end
			end
		end
		local rect = { a0 = span.from, b0 = -width / 2, a1 = span.to, b1 = width / 2 }
		local cuts = table.clone(skip)
		for _, hole in holes do
			table.insert(cuts, hole)
		end
		table.insert(pieces, {
			from = span.from,
			to = span.to,
			condition = condition,
			variant = RoadCondition.surface(class, condition),
			wear = RoadCondition.wear(condition),
			rects = RoadCondition.cut(rect, cuts),
			holes = holes,
			details = kept,
		})
	end
	return { pieces = pieces }
end

-- The road frame at a bed's centre (Z along the road, X across, origin on the bed's top).
function RoadBed.frame(bed: BasePart): CFrame
	return bed.CFrame * CFrame.new(0, bed.Size.Y / 2, 0) * TURN:Inverse()
end

-- A road part's frame: origin on its top face's centre, Z along the road (its `AlongX` attribute,
-- or else its longer side).
local function roadFrame(road: BasePart): (CFrame, number, number)
	local top = road.CFrame * CFrame.new(0, road.Size.Y / 2, 0)
	local alongX = road:GetAttribute("AlongX")
	if alongX == nil then
		alongX = road.Size.X > road.Size.Z
	end
	if alongX then
		return top * CFrame.Angles(0, math.pi / 2, 0), road.Size.X, road.Size.Z
	end
	return top, road.Size.Z, road.Size.X
end

-- The benchmark street's rect in a road's frame, if the benchmark replaces the city there.
local function benchmarkSkip(frame: CFrame): Rect2?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	if not Benchmark.ENABLED or not (assets and assets:FindFirstChild("Benchmark")) then
		return nil
	end
	local clear = Benchmark.CLEAR
	local a0, a1, b0, b1 = math.huge, -math.huge, math.huge, -math.huge
	for _, corner in
		{ { clear.x0, clear.z0 }, { clear.x0, clear.z1 }, { clear.x1, clear.z0 }, { clear.x1, clear.z1 } }
	do
		local world = Benchmark.CENTER + Vector3.new(corner[1], 0, corner[2])
		local p = frame:PointToObjectSpace(Vector3.new(world.X, frame.Position.Y, world.Z))
		a0, a1, b0, b1 = math.min(a0, p.Z), math.max(a1, p.Z), math.min(b0, p.X), math.max(b1, p.X)
	end
	return { a0 = a0, b0 = b0, a1 = a1, b1 = b1 }
end

local function round(value: number): number
	return math.floor(value * 1000 + 0.5) / 1000
end

-- Covers `road` with beds and returns them. `skip` is in the road's frame (junction squares the
-- crossing road lays). `keepVisible`: a bridge deck stays seen, the bed just over it.
function RoadBed.lay(
	parent: Instance,
	road: BasePart,
	class: Roads.Class,
	age: number,
	skip: { Rect2 },
	keepVisible: boolean?
): { BasePart }
	local frame, length, width = roadFrame(road)
	local skips = table.clone(skip)
	local bench = benchmarkSkip(frame)
	if bench then
		table.insert(skips, bench)
	end
	local seed = math.floor(road.Position.X * 13 + road.Position.Z * 7)
	local plan = RoadBed.plan(frame, length, width, class, age, skips, seed)
	if not keepVisible then
		road.Transparency = 1
		road.CastShadow = false
	end
	local marks = road:FindFirstChild("Marks")
	if marks then
		marks:Destroy()
	end
	local tint = Random.new(seed + 1)
	local lift = if keepVisible then LIFT else 0
	local depth = if keepVisible then THICKNESS else math.min(road.Size.Y, MAX_DEPTH)
	local beds: { BasePart } = {}
	for _, piece in plan.pieces do
		local shade = 255 - tint:NextInteger(0, 12)
		local lead: BasePart? = nil
		for _, r in piece.rects do
			local bed = Instance.new("Part")
			bed.Name = "RoadBed"
			bed.Anchored = true
			bed.CanCollide = false
			bed.CanQuery = false
			bed.CanTouch = false
			bed.Material = BASE[piece.variant] or Enum.Material.Asphalt
			bed.MaterialVariant = piece.variant
			bed.Color = Color3.fromRGB(shade, shade, shade)
			bed.Size = Vector3.new(r.a1 - r.a0, depth, r.b1 - r.b0)
			bed.CFrame = frame * CFrame.new((r.b0 + r.b1) / 2, lift - depth / 2, (r.a0 + r.a1) / 2) * TURN
			for _, kind in LINES[class] do
				local texture = Instance.new("Texture")
				texture.Name = "Marks"
				texture.Face = Enum.NormalId.Top
				texture.Texture = (Roads.MARKS[piece.wear] :: any)[kind]
				texture.StudsPerTileU = Roads.MARK_TILE
				texture.StudsPerTileV = width
				-- V = 0 is the bed's +Z end (its -across side) and U = 0 its +X end (its far end
				-- along), so the lines sit across the whole road and the dashes run on
				texture.OffsetStudsU = -r.a1 % Roads.MARK_TILE
				texture.OffsetStudsV = r.b0 + width / 2
				texture.Parent = bed
			end
			if not lead then
				lead = bed
				local centreA, centreB = (r.a0 + r.a1) / 2, (r.b0 + r.b1) / 2
				local list = {}
				for _, d in piece.details do
					table.insert(list, {
						kind = d.kind,
						along = round(d.along - centreA),
						across = round(d.across - centreB),
						size = round(d.size),
						yaw = round(d.yaw),
					})
				end
				bed:SetAttribute("Details", HttpService:JSONEncode(list))
				bed:SetAttribute("Condition", round(piece.condition))
			end
			bed.Parent = parent
			table.insert(beds, bed)
		end
	end
	return beds
end

return RoadBed
