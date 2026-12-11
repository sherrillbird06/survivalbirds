--!strict
-- Lays a road's visible surface (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md
-- §6.1-6.3): the road part stays as the invisible collider, and its top is covered by beds, one
-- per piece of up to Roads.SEGMENT studs, each wearing its class's surface for the condition
-- there and as much paint as it has left. Beds are cut round the junction squares (each gets a
-- bed of its own, RoadBed.square, which RoadDressing.junction marks) and round the holes its
-- potholes and broken patches need, and carry what the piece has shed in a `Details` attribute
-- for RoadDressing.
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

local CRACKS = { "RoadCrackA", "RoadCrackB", "RoadCrackC" }
-- The kit piece each kind is laid as, and the length along the road the kit made it at (a detail's
-- size over it scales the piece); kinds with no length are laid at the kit's size.
local PIECES: { [string]: string } = {
	Broken = "RoadBroken",
	Manhole = "RoadManhole",
	Drain = "RoadDrain",
	Patch = "RoadPatch",
	Tyre = "RoadTyre",
	Oil = "RoadOil",
	Drift = "RoadDrift",
}
local LENGTHS: { [string]: number } = { Patch = 6, Crack = 10, Tyre = 14, Oil = 4, Drift = 6 }
-- the kinds that are holes in the bed, not laid on it
local CUTS = { Pothole = true, Broken = true, Manhole = true, Drain = true }

-- The marking kinds of `class` whose lines cross a bed from `b0` to `b1` across a road `width`
-- wide (a bed beside a hole needn't carry the lines that miss it).
function RoadBed.lines(class: Roads.Class, b0: number, b1: number, width: number): { string }
	local s0, s1 = (b0 + width / 2) / width, (b1 + width / 2) / width
	local out = {}
	for _, kind in LINES[class] do
		local shares: { number } = Roads.MARK_LINES[kind] or {}
		for _, share in shares do
			if share + Roads.MARK_REACH > s0 and share - Roads.MARK_REACH < s1 then
				table.insert(out, kind)
				break
			end
		end
	end
	return out
end

-- The road-kit piece a detail is laid as and the scale it's laid at, or nil for a kind the kit
-- hasn't got. A crack's kind (A, B or C) follows from its size, as the bed stores it.
function RoadBed.piece(detail: Detail): (string?, number)
	if detail.kind == "Pothole" then
		local index = table.find(Roads.POTHOLE_SIZES, detail.size)
		return if index then POTHOLES[index] else nil, 1
	end
	local length = LENGTHS[detail.kind]
	local scale = if length then detail.size / length else 1
	if detail.kind == "Crack" then
		return CRACKS[math.floor(detail.size * 1000 + 0.5) % #CRACKS + 1], scale
	end
	return PIECES[detail.kind], scale
end

-- A rect in a piece's own frame, scaled and turned onto the road at `detail`.
local function placed(r: Rect2, detail: Detail, scale: number): Rect2
	local c, s = math.cos(detail.yaw), math.sin(detail.yaw)
	local a0, a1, b0, b1 = math.huge, -math.huge, math.huge, -math.huge
	for _, corner in { { r.a0, r.b0 }, { r.a0, r.b1 }, { r.a1, r.b0 }, { r.a1, r.b1 } } do
		local ca, cb = corner[1] * scale, corner[2] * scale
		local a = detail.along + ca * c - cb * s
		local b = detail.across + ca * s + cb * c
		a0, a1, b0, b1 = math.min(a0, a), math.max(a1, a), math.min(b0, b), math.max(b1, b)
	end
	return { a0 = a0, b0 = b0, a1 = a1, b1 = b1 }
end

-- The hole a detail needs in the bed, in the road frame, or nil.
function RoadBed.hole(detail: Detail): Rect2?
	if not CUTS[detail.kind] then
		return nil
	end
	local name, scale = RoadBed.piece(detail)
	local entry = name and RoadKitLayout.PIECES[name]
	local hole = entry and entry.hole
	return if hole then placed(hole, detail, scale) else nil
end

-- What a detail covers on the road, in the road frame (a point if the kit hasn't its piece).
function RoadBed.footprint(detail: Detail): Rect2
	local name, scale = RoadBed.piece(detail)
	local entry = name and RoadKitLayout.PIECES[name]
	if not entry then
		return { a0 = detail.along, b0 = detail.across, a1 = detail.along, b1 = detail.across }
	end
	return placed(entry.footprint, detail, scale)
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
		local details = RoadCondition.details(condition, span.from, span.to, width, rng)
		local function clear(detail: Detail, area: Rect2?): boolean
			if banned[detail.kind] then
				return false
			end
			for _, s in skip do
				if (area and overlaps(area, s)) or within(s, detail.along, detail.across) then
					return false
				end
			end
			for _, h in holes do
				if area and overlaps(area, h) then
					return false
				end
			end
			return true
		end
		-- the holes first, covers before the wear (they're laid at fixed spacing), none over
		-- another; then what lies on the bed, none over a hole
		for _, covers in { true, false } do
			for _, detail in details do
				local hole = RoadBed.hole(detail)
				local cover = detail.kind == "Manhole" or detail.kind == "Drain"
				if hole and cover == covers and clear(detail, hole) then
					table.insert(kept, detail)
					table.insert(holes, hole)
				end
			end
		end
		for _, detail in details do
			if RoadBed.hole(detail) then
				continue
			end
			-- on its own piece (whose holes are known) and on the road; a gutter drift banks up
			-- against the kerb, so it may lean past it
			local foot = RoadBed.footprint(detail)
			local on = foot.a0 >= span.from - 1e-6
				and foot.a1 <= span.to + 1e-6
				and (detail.kind == "Drift" or (foot.b0 >= -width / 2 - 1e-6 and foot.b1 <= width / 2 + 1e-6))
			if on and clear(detail, foot) then
				table.insert(kept, detail)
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

-- Covers `road` with beds and returns them. `skip` is in the road's frame (the junction squares). `keepVisible`: a bridge deck stays seen, the bed just over it.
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
			bed.CastShadow = false -- flat on the road (design §7: small pieces cast none)
			bed.Material = BASE[piece.variant] or Enum.Material.Asphalt
			bed.MaterialVariant = piece.variant
			bed:AddTag(Roads.RAIN.tag) -- wet in the rain (WeatherController)
			bed.Color = Color3.fromRGB(shade, shade, shade)
			bed.Size = Vector3.new(r.a1 - r.a0, depth, r.b1 - r.b0)
			bed.CFrame = frame * CFrame.new((r.b0 + r.b1) / 2, lift - depth / 2, (r.a0 + r.a1) / 2) * TURN
			for _, kind in RoadBed.lines(class, r.b0, r.b1, width) do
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

-- Lays the bed of the junction square x0..x1, z0..z1 where `road` (the one along X) crosses
-- another: one bed of the surface its condition gives, no lines. Nil inside the benchmark street.
function RoadBed.square(
	parent: Instance,
	road: BasePart,
	rect: { x0: number, z0: number, x1: number, z1: number },
	class: Roads.Class,
	age: number,
	keepVisible: boolean?
): BasePart?
	local cx, cz = (rect.x0 + rect.x1) / 2, (rect.z0 + rect.z1) / 2
	local frame = roadFrame(road)
	local bench = benchmarkSkip(frame)
	if bench then
		local p = frame:PointToObjectSpace(Vector3.new(cx, frame.Position.Y, cz))
		if p.Z > bench.a0 and p.Z < bench.a1 and p.X > bench.b0 and p.X < bench.b1 then
			return nil
		end
	end
	local condition = RoadCondition.at(cx, cz, age)
	local variant = RoadCondition.surface(class, condition)
	local lift = if keepVisible then LIFT else 0
	local depth = if keepVisible then THICKNESS else math.min(road.Size.Y, MAX_DEPTH)
	local shade = 255 - Random.new(math.floor(cx * 13 + cz * 7) + 1):NextInteger(0, 12)
	local bed = Instance.new("Part")
	bed.Name = "RoadBed"
	bed.Anchored = true
	bed.CanCollide = false
	bed.CanQuery = false
	bed.CanTouch = false
	bed.CastShadow = false
	bed.Material = BASE[variant] or Enum.Material.Asphalt
	bed.MaterialVariant = variant
	bed:AddTag(Roads.RAIN.tag)
	bed.Color = Color3.fromRGB(shade, shade, shade)
	bed.Size = Vector3.new(rect.x1 - rect.x0, depth, rect.z1 - rect.z0)
	bed.CFrame = CFrame.new(cx, frame.Position.Y + lift - depth / 2, cz)
	bed:SetAttribute("Condition", round(condition))
	bed:SetAttribute("Junction", true)
	bed.Parent = parent
	return bed
end

return RoadBed
