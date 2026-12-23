--!strict
-- Five years of growth, placed by cause: soil, water and light, and nobody walking there. Give `plan` a
-- site (its ground, the edges people built and the paths they walk) and it says which piece of the plant
-- kit stands where: the same site and seed always give the same plan. `dress` and `put` turn that into parts;
-- scripts/studio/place_zone_plants.luau reads the site from a place and calls them, and ZonePlantsController
-- shows the full version of what the camera is near.

local Shared = script.Parent.Parent
local Config = require(Shared.Config.ZonePlants)
local Pieces = require(Shared.Config.ZonePlantPieces)

export type Ground = { name: string, wet: boolean, y: number }
export type Line = {
	kind: string, -- one of Config.LINES
	from: Vector3, -- along its foot (a roof: along its edge)
	to: Vector3,
	side: number, -- the open side: 1 is left of from -> to, -1 is right
	height: number?, -- of a wall
}
-- half: half its width; tread: studs from its edge until growth is full again, if not Config.TREAD
export type Path = { from: Vector2, to: Vector2, half: number, tread: number? }
export type Site = {
	seed: number,
	low: Vector2,
	high: Vector2,
	ground: (x: number, z: number) -> Ground?, -- nil where something is built
	lines: { Line },
	paths: { Path },
	sward: boolean?, -- false leaves out the low grass between the weeds
	dice: number?, -- the plants' own dice, if not `seed`: squares of one field share its patches and drifts
	grows: { [string]: boolean }?, -- only these: Tree, Thicket, Sapling, Weed, Litter, Sward; nil is all
	rest: (() -> ())?, -- called often, for a caller that spreads the work over frames
}
export type Placement = { piece: string, frame: CFrame, scale: number } -- frame: at the piece's foot

type Spot = { x: number, z: number, room: number }
type Weights = { [string]: number }

local ZonePlants = {}

local UP = Vector3.yAxis
local NORTH = -Vector3.zAxis
local SIDES = table.freeze({ Vector2.xAxis, -Vector2.xAxis, Vector2.yAxis, -Vector2.yAxis })

-- Weighted pick, in a fixed order so a seed always gives the same one.
local function pick(weights: Weights, rng: Random): string
	local names, total = {}, 0
	for name, weight in weights do
		table.insert(names, name)
		total += weight
	end
	table.sort(names)
	local roll = rng:NextNumber() * total
	for _, name in names do
		roll -= weights[name]
		if roll <= 0 then
			return name
		end
	end
	return names[#names]
end

local function any(list: { string }, rng: Random): string
	return list[rng:NextInteger(1, #list)]
end

local function toSegment(x: number, z: number, ax: number, az: number, bx: number, bz: number): number
	local dx, dz = bx - ax, bz - az
	local long = dx * dx + dz * dz
	local t = if long > 0 then math.clamp(((x - ax) * dx + (z - az) * dz) / long, 0, 1) else 0
	return math.sqrt((x - ax - dx * t) ^ 2 + (z - az - dz * t) ^ 2)
end

local function fromLine(line: Line, x: number, z: number): number
	return toSegment(x, z, line.from.X, line.from.Z, line.to.X, line.to.Z)
end

-- Studs from the nearest path's edge; below 0 is on it.
local function fromPath(site: Site, x: number, z: number): number
	local nearest = math.huge
	for _, path in site.paths do
		nearest =
			math.min(nearest, toSegment(x, z, path.from.X, path.from.Y, path.to.X, path.to.Y) - path.half)
	end
	return nearest
end

-- How far growth has recovered from the paths round a spot, 0 on one to 1.
local function untrodden(site: Site, x: number, z: number): number
	local least = 1
	for _, path in site.paths do
		local off = toSegment(x, z, path.from.X, path.from.Y, path.to.X, path.to.Y) - path.half
		least = math.min(least, off / (path.tread or Config.TREAD))
	end
	return math.max(least, 0)
end

-- Whether a wide plant `half` studs across from its stem stands clear of paths, walls and anything built.
local function open(site: Site, x: number, z: number, half: number): boolean
	if fromPath(site, x, z) < math.max(2, half) then
		return false
	end
	for _, line in site.lines do
		if line.kind == "Wall" and fromLine(line, x, z) < half then
			return false
		end
	end
	for turn = 0, 7 do
		local angle = turn * math.pi / 4
		if site.ground(x + math.cos(angle) * half, z + math.sin(angle) * half) == nil then
			return false
		end
	end
	return true
end

-- Whether anything can root at a spot: soil there, and soil MARGIN studs to each side of it.
local function rooted(site: Site, x: number, z: number): Ground?
	local here = site.ground(x, z)
	if here == nil or (Config.SOIL[here.name] or 0) <= 0 then
		return nil
	end
	for _, step in SIDES do
		local beside = site.ground(x + step.X * Config.MARGIN, z + step.Y * Config.MARGIN)
		if beside and (Config.SOIL[beside.name] or 0) <= 0 then
			return nil
		end
	end
	return here
end

-- Whether a small plant reaching `half` studs from its stem stays over soil and off the paths.
local function within(site: Site, x: number, z: number, half: number): boolean
	if fromPath(site, x, z) < half then
		return false
	end
	for _, step in SIDES do
		local under = site.ground(x + step.X * half, z + step.Y * half)
		if under == nil or (Config.SOIL[under.name] or 0) <= 0 then
			return false
		end
	end
	return true
end

-- How much grows at a spot, 0 to 1, and how damp and sheltered an edge keeps it, 0 to 1.
function ZonePlants.growth(site: Site, ground: Ground, x: number, z: number): (number, number)
	local soil = Config.SOIL[ground.name] or 0
	if soil <= 0 then
		return 0, 0
	end
	local clear = untrodden(site, x, z)
	if clear <= 0 then
		return 0, 0
	end
	local edge, damp = 0, if ground.wet then 0.5 else 0
	for _, line in site.lines do
		local near = 1 - fromLine(line, x, z) / Config.EDGE
		if near > 0 then
			local kind = Config.LINES[line.kind]
			edge = math.max(edge, kind.boost * near)
			damp = math.max(damp, near * (if kind.water then 1 elseif line.kind == "Wall" then 0.8 else 0.4))
		end
	end
	local offset = site.seed * 0.713
	local patch = math.noise(x / Config.PATCH, z / Config.PATCH, offset) * 1.3
		+ math.noise(x / 5, z / 5, offset + 9) * 0.35
	-- soil decides how much of the ground the patches cover; an edge fills them in
	local value = soil * math.clamp(0.62 + patch, 0, 1) + edge + (if ground.wet then Config.WET * soil else 0)
	return math.clamp(value, 0, 1) * clear, damp
end

local function place(
	plan: { Placement },
	piece: string,
	x: number,
	y: number,
	z: number,
	rng: Random,
	scale: number
)
	table.insert(plan, {
		piece = piece,
		frame = CFrame.new(x, y, z) * CFrame.Angles(0, rng:NextNumber(0, math.pi * 2), 0),
		scale = scale,
	})
end

-- A jittered spot in every cell of the site.
local function eachCell(
	site: Site,
	kind: string,
	cell: number,
	rng: Random,
	visit: (x: number, z: number) -> ()
)
	if site.grows and not site.grows[kind] then
		return
	end
	local wide, long = cell, cell
	if site.dice then -- a square of a field: its cells fill it exactly, so that no strip is left bare at the seam
		local span = site.high - site.low
		wide = span.X / math.max(math.round(span.X / cell), 1)
		long = span.Y / math.max(math.round(span.Y / cell), 1)
	end
	for x = site.low.X, site.high.X - wide / 2, wide do
		for z = site.low.Y, site.high.Y - long / 2, long do
			if site.rest then
				site.rest()
			end
			local px, pz = x + rng:NextNumber() * wide, z + rng:NextNumber() * long
			if px < site.high.X and pz < site.high.Y then
				visit(px, pz)
			end
		end
	end
end

-- Standing plants, kept in squares so that a spot is only checked against the ones round it.
local SQUARE = 8
local function newField()
	local squares: { [string]: { Spot } } = {}
	local field = {}
	function field.free(x: number, z: number, room: number, reach: number): boolean
		local span = math.ceil(reach / SQUARE)
		local cx, cz = x // SQUARE, z // SQUARE
		for ix = cx - span, cx + span do
			for iz = cz - span, cz + span do
				local square: { Spot } = squares[`{ix},{iz}`] or {}
				for _, other in square do
					if (other.x - x) ^ 2 + (other.z - z) ^ 2 < math.max(room, other.room) ^ 2 then
						return false
					end
				end
			end
		end
		return true
	end
	function field.add(x: number, z: number, room: number)
		local key = `{x // SQUARE},{z // SQUARE}`
		local square: { Spot } = squares[key] or {}
		squares[key] = square
		table.insert(square, { x = x, z = z, room = room })
	end
	return field
end

local function sized(kind: Config.Kind, rng: Random): (string, number)
	return pick(kind.pieces, rng), rng:NextNumber(kind.scale[1], kind.scale[2])
end

-- Weeds, by kind in drifts, damp spots first to nettle and burdock.
local function weedAt(site: Site, ground: Ground, damp: number, x: number, z: number, rng: Random): string?
	local suited = Config.WEEDS[ground.name]
	if suited == nil then
		return nil
	end
	local weights: Weights = {}
	local n = 0
	for _, name in { "Burdock", "Goldenrod", "Mugwort", "Nettle", "OatGrass" } do
		n += 1
		local likes = suited[name]
		if likes then
			local drift = math.noise(x / Config.DRIFT, z / Config.DRIFT, site.seed * 1.37 + n * 17.3)
			local wet = 1 + damp * ((Config.DAMP[name] or 1) - 1)
			weights[name] = likes * wet * math.exp(drift * 7)
		end
	end
	return pick(weights, rng)
end

-- What lies along a line: weeds in its joint, leaves blown against it, moss at its foot and, on a wall
-- that faces north, moss, drips and lichen on its face.
local function alongLine(site: Site, plan: { Placement }, line: Line, rng: Random)
	local kind = Config.LINES[line.kind]
	assert(kind, `no line kind called {line.kind}`)
	local flat = (line.to - line.from) * Vector3.new(1, 0, 1)
	local long = flat.Magnitude
	if long < 0.5 then
		return
	end
	local way = flat.Unit
	local out = UP:Cross(way) * line.side
	local function at(along: number): Vector3
		return line.from:Lerp(line.to, along / long)
	end
	-- whether people walk over any of a piece centred `along` the line
	local function walked(along: number, half: number, deep: number): boolean
		for step = -4, 4 do
			local spot = at(along + half * step / 4)
			if fromPath(site, spot.X, spot.Z) < deep / 2 then
				return true
			end
		end
		return false
	end
	-- a piece that lies along the line, its back to it
	local function run(list: { string }, share: number, off: number)
		local along = rng:NextNumber(0, 3)
		while along < long do
			local piece = any(list, rng)
			local scale = rng:NextNumber(0.85, 1.1)
			local half = Pieces[piece].size.X * scale / 2
			if along + half * 2 > long then
				break
			end
			local deep = Pieces[piece].size.Z * scale
			if rng:NextNumber() < share and not walked(along + half, half, deep) then
				local spot = at(along + half) + out * off
				table.insert(plan, {
					piece = piece,
					frame = CFrame.fromMatrix(spot, UP:Cross(-out), UP, -out),
					scale = scale,
				})
			end
			along += half * 2 + rng:NextNumber(0, 2)
		end
	end
	run(Config.STRIPS, kind.strips, 0)
	run(Config.HEAPS, kind.leaves, 0.05)
	local north = out:Dot(NORTH)
	run(Config.MOSS_EDGES, kind.moss * (if north > 0.5 then 1.5 elseif north > -0.5 then 0.8 else 0.25), 0)
	local height = line.height
	if height == nil then
		return
	end
	local function onFace(list: { string }, each: number, low: number, high: number)
		for _ = 1, math.floor(long * each + rng:NextNumber()) do
			local piece = any(list, rng)
			local size = Pieces[piece].size
			local scale = math.min(rng:NextNumber(0.7, 1.15), height / size.Z, long / size.X)
			local tall, half = size.Z * scale, size.X * scale / 2
			local up = math.clamp(
				rng:NextNumber(low, high) * height,
				tall / 2,
				math.max(tall / 2, height - tall / 2)
			)
			table.insert(plan, {
				piece = piece,
				frame = CFrame.fromMatrix(
					at(rng:NextNumber(half, math.max(half, long - half))) + Vector3.yAxis * up,
					out:Cross(UP),
					out,
					Vector3.yAxis
				),
				scale = scale,
			})
		end
	end
	if north > 0.5 then
		onFace(Config.MOSS_PATCHES, Config.PER_WALL.patch, 0, 0.4) -- damp rises from the ground
		onFace(Config.DRIPS, Config.PER_WALL.drip, 1, 1) -- and runs down from the coping
	end
	onFace(Config.LICHENS, Config.PER_WALL.lichen, 0.3, 1)
end

-- Studs a piece reaches to each side of its middle.
function ZonePlants.half(piece: string, scale: number): number
	local size = Pieces[piece].size
	return math.max(size.X, size.Z) * scale / 2
end

-- Everything that grows on a site. Big plants choose their places first.
function ZonePlants.plan(site: Site): { Placement }
	local rng = Random.new(site.dice or site.seed)
	local plan: { Placement } = {}
	local field = newField()

	local trees: { Vector2 } = {}
	eachCell(site, "Tree", Config.TREE_GAP, rng, function(x, z)
		local ground = rooted(site, x, z)
		local old = if ground then Config.OLD[ground.name] else nil
		if ground == nil or old == nil or rng:NextNumber() > Config.TREES then
			return
		end
		if fromPath(site, x, z) < Config.TREE_CLEAR then
			return
		end
		for _, line in site.lines do
			if fromLine(line, x, z) < Config.TREE_CLEAR then
				return
			end
		end
		if not field.free(x, z, Config.TREE_GAP, Config.TREE_GAP) then
			return
		end
		local piece, scale = sized(Config.KINDS[pick(old, rng)], rng)
		place(plan, piece, x, ground.y, z, rng, scale)
		field.add(x, z, 2.5) -- weeds grow up to the trunk
		table.insert(trees, Vector2.new(x, z))
	end)

	eachCell(site, "Thicket", Config.THICKET_CELL, rng, function(x, z)
		local ground = rooted(site, x, z)
		if ground == nil or ground.name ~= "SiltBank" or not ground.wet then
			return
		end
		if rng:NextNumber() > Config.THICKETS or not field.free(x, z, 9, 9) then
			return
		end
		local piece, scale = sized(Config.KINDS.Thicket, rng)
		if not open(site, x, z, ZonePlants.half(piece, scale)) then
			return
		end
		place(plan, piece, x, ground.y, z, rng, scale)
		field.add(x, z, Pieces[piece].size.X * scale * 0.3)
	end)

	eachCell(site, "Sapling", Config.SAPLING_CELL, rng, function(x, z)
		local ground = rooted(site, x, z)
		if ground == nil then
			return
		end
		local young = if ground.name == "SiltBank" and ground.wet
			then Config.YOUNG_WET_SILT
			else Config.YOUNG[ground.name]
		if young == nil or rng:NextNumber() > ZonePlants.growth(site, ground, x, z) * Config.SAPLINGS then
			return
		end
		if not field.free(x, z, 3, 9) then
			return
		end
		local piece, scale = sized(Config.KINDS[pick(young, rng)], rng)
		if not open(site, x, z, ZonePlants.half(piece, scale)) then
			return
		end
		place(plan, piece, x, ground.y, z, rng, scale)
		field.add(x, z, 1.6)
	end)

	eachCell(site, "Weed", Config.CELL, rng, function(x, z)
		local ground = rooted(site, x, z)
		if ground == nil then
			return
		end
		local growth, damp = ZonePlants.growth(site, ground, x, z)
		if rng:NextNumber() > growth ^ 1.5 or not field.free(x, z, Config.GAP, 9) then
			return
		end
		local name = weedAt(site, ground, damp, x, z, rng)
		if name then
			local piece, scale = sized(Config.KINDS[name], rng)
			place(plan, piece, x, ground.y, z, rng, scale * (0.65 + 0.35 * growth)) -- poorer spots, smaller plants
			field.add(x, z, Config.GAP)
		end
	end)

	-- leaves lie where the trees drop them
	eachCell(site, "Litter", Config.LITTER_CELL, rng, function(x, z)
		local ground = site.ground(x, z)
		if ground == nil or #trees == 0 or fromPath(site, x, z) < 4 then
			return
		end
		local nearest = math.huge
		for _, tree in trees do
			nearest = math.min(nearest, (tree - Vector2.new(x, z)).Magnitude)
		end
		if rng:NextNumber() < 1.1 - nearest / 22 and rooted(site, x, z) then
			place(plan, any(Config.SCATTER, rng), x, ground.y, z, rng, rng:NextNumber(0.8, 1.15))
		end
	end)

	for _, line in site.lines do
		alongLine(site, plan, line, rng)
	end

	if site.sward == false then
		return plan
	end
	-- low grass fills in last, from its own dice, so it never moves what is already standing
	local dice = Random.new((site.dice or site.seed) + 1)
	eachCell(site, "Sward", Config.SWARD_CELL, dice, function(x, z)
		local ground = rooted(site, x, z)
		local share = if ground then Config.SWARD[ground.name] else nil
		if ground == nil or share == nil then
			return
		end
		local clear = untrodden(site, x, z)
		local growth = ZonePlants.growth(site, ground, x, z)
		if
			dice:NextNumber() > share * clear * (0.45 + 0.55 * growth) or not field.free(x, z, Config.GAP, 9)
		then
			return
		end
		local piece, scale = sized(Config.KINDS.LowGrass, dice)
		if not within(site, x, z, ZonePlants.half(piece, scale)) then
			return
		end
		place(plan, piece, x, ground.y, z, dice, scale)
		field.add(x, z, Config.GAP)
	end)
	return plan
end

local function nearer(scale: number?): number
	return if scale then math.min(scale / Config.SMALL, 1) else 1
end

-- The plain version a piece changes to and the studs from the camera where it does; nil for moss, leaves
-- and weed strips, which only have the one, and for a piece the kit doesn't know. A small one, by its
-- `scale`, looks as plain from nearer and changes sooner, though never within CLOSE studs.
function ZonePlants.far(piece: string, scale: number?): (string?, number?)
	local reach = Config.FAR[string.match(piece, "^%a+_%a+") or ""]
		or Config.FAR[string.match(piece, "^%a+") or ""]
	if reach == nil or Pieces[piece] == nil or Pieces[piece .. "_Far"] == nil then
		return nil, nil
	end
	return piece .. "_Far", math.max(reach * nearer(scale), Config.CLOSE)
end

-- The size and place of a piece's part. A mesh part sits on its middle, a plant on its foot.
function ZonePlants.fit(item: Placement): (Vector3, CFrame)
	local piece = Pieces[item.piece]
	return piece.size * item.scale, item.frame * CFrame.new(piece.middle * item.scale)
end

export type Level = "full" | "held" | "none" -- held: the part the place holds (a far version, or cover)

-- How far away a piece is drawn at all: cover to one distance, each weed and sapling to its own; nil for the rest
-- and for a piece the kit doesn't know.
function ZonePlants.limit(piece: string, foot: Vector3, scale: number?): number?
	if Pieces[piece] == nil then
		return nil
	end
	local kind = string.match(piece, "^%a+") or ""
	local thin = Config.THIN[kind]
	local _, reach = ZonePlants.far(piece, scale)
	if thin and reach then
		local share = ((foot.X * 12.9898 + foot.Z * 78.233) % 1) ^ thin.power
		return reach + thin.past + thin.spread * share * nearer(scale)
	end
	return Config.GONE[kind]
end

-- What to show of a piece `away` studs from the camera, given what is shown now. It changes to more at
-- the distance itself and to less HYSTERESIS past it.
function ZonePlants.level(away: number, reach: number?, limit: number?, now: Level): Level
	local slack = Config.HYSTERESIS
	if reach and away <= reach + (if now == "full" then slack else 0) then
		return "full"
	elseif limit and away > limit + (if now ~= "none" then slack else 0) then
		return "none"
	end
	return "held"
end

-- What an import can't carry. A plant's faces already have their backs, except on full-grown trees, moss
-- and lichen.
function ZonePlants.dress(part: MeshPart)
	local kind = string.match(part.Name, "^%a+")
	part.Material = Enum.Material.SmoothPlastic
	part.Color = Color3.new(1, 1, 1)
	part.DoubleSided = kind == "Tree"
	part.Anchored = true
	part.CanCollide, part.CanTouch, part.CanQuery = false, false, false
	part.CastShadow = kind == "Tree" or kind == "Sapling" or kind == "Thicket"
end

-- A part for a placement, not parented yet. A plant is put down as its far version, which is all the
-- server holds; ZonePlantsController draws the full one near the camera. A tree gets a trunk to bump into.
function ZonePlants.put(kit: Instance, item: Placement): MeshPart
	local name = ZonePlants.far(item.piece) or item.piece
	local source = kit:FindFirstChild(name)
	assert(source and source:IsA("MeshPart"), `the plant kit has no {name}`)
	local part = source:Clone()
	part.Size, part.CFrame = ZonePlants.fit({ piece = name, frame = item.frame, scale = item.scale })
	part:SetAttribute("Piece", item.piece)
	part:SetAttribute("Foot", item.frame)
	part:SetAttribute("Scale", item.scale)
	part:AddTag(Config.TAG)
	local thick = Config.TRUNKS[string.match(item.piece, "^Tree_%a+") or ""]
	if thick then
		local trunk = Instance.new("Part")
		trunk.Name = "Trunk"
		trunk.Shape = Enum.PartType.Cylinder
		trunk.Size = Vector3.new(Config.TRUNK_TALL, thick * 2, thick * 2) * item.scale
		trunk.CFrame = item.frame
			* CFrame.new(0, Config.TRUNK_TALL * item.scale / 2, 0)
			* CFrame.Angles(0, 0, math.pi / 2)
		trunk.Material = Enum.Material.Wood
		trunk.Transparency = 1
		trunk.Anchored, trunk.CanTouch, trunk.CastShadow = true, false, false
		trunk.Parent = part
	end
	return part
end

return table.freeze(ZonePlants)
