--!strict
-- The weeds and low grass of a whole zone's open ground, grown a square at a time round the camera instead of
-- being held as parts: a zone has over half a million, and none is drawn past about 110 studs. The same square
-- always grows the same plants, so every player sees the same cover. Trees, saplings and thickets are parts
-- in the place (scripts/studio/build_suburbs_piece.luau); ZonePlantsController calls this for the rest.

local ZonePlants = require(script.Parent.ZonePlants)

export type Box = { low: Vector2, high: Vector2 }
export type Clearing = { at: Vector2, room: number }
export type Field = {
	seed: number,
	low: Vector2,
	high: Vector2,
	ground: (x: number, z: number) -> (string?, boolean), -- nil where nothing can root
	height: (x: number, z: number) -> number, -- the lie of the land, for where no sculpted ground is loaded
	paths: { ZonePlants.Path },
	planted: { Box }, -- where the place holds every plant itself
	clear: { Clearing }?, -- its trees: nothing grows within `room` studs of one
}

local ZoneMeadow = {}

ZoneMeadow.SQUARE = 64 -- studs across
ZoneMeadow.LOOK = 120 -- studs from the camera a square is grown within: past the furthest weed
ZoneMeadow.DROP = 24 -- studs further before it is let go, so that turning back costs nothing
ZoneMeadow.GRID = 2 -- studs between the spots whose ground is looked up; the rest use the nearest

local GROWS = table.freeze({ Weed = true, Sward = true })

function ZoneMeadow.box(field: Field, i: number, j: number): Box
	local low = field.low + Vector2.new(i, j) * ZoneMeadow.SQUARE
	return { low = low, high = (low + Vector2.one * ZoneMeadow.SQUARE):Min(field.high) }
end

-- Studs from a spot to a square's nearest edge; 0 inside it.
function ZoneMeadow.away(field: Field, i: number, j: number, spot: Vector2): number
	local box = ZoneMeadow.box(field, i, j)
	return (spot:Max(box.low):Min(box.high) - spot).Magnitude
end

-- The squares to grow round a spot, nearest first.
function ZoneMeadow.round(field: Field, spot: Vector2): { { i: number, j: number, away: number } }
	local size = ZoneMeadow.SQUARE
	local from = (spot - field.low - Vector2.one * ZoneMeadow.LOOK) / size
	local to = (spot - field.low + Vector2.one * ZoneMeadow.LOOK) / size
	local span = (field.high - field.low) / size
	local squares = {}
	for i = math.max(math.floor(from.X), 0), math.min(math.floor(to.X), math.ceil(span.X) - 1) do
		for j = math.max(math.floor(from.Y), 0), math.min(math.floor(to.Y), math.ceil(span.Y) - 1) do
			local away = ZoneMeadow.away(field, i, j, spot)
			if away <= ZoneMeadow.LOOK then
				table.insert(squares, { i = i, j = j, away = away })
			end
		end
	end
	table.sort(squares, function(a, b)
		return a.away < b.away
	end)
	return squares
end

-- How high the ground stands under a plant, and whether that is the sculpted tiles `params` looks at or, where
-- none has loaded, only the lie of the land.
function ZoneMeadow.stand(field: Field, params: RaycastParams, foot: Vector3): (number, boolean)
	local y = field.height(foot.X, foot.Z)
	local hit = workspace:Raycast(Vector3.new(foot.X, y + 3, foot.Z), Vector3.yAxis * -6, params)
	return if hit then hit.Position.Y else y, hit ~= nil
end

local BARE: ZonePlants.Ground = { name = "", wet = false, y = 0 } -- looked up, and nothing roots there

local function touches(path: ZonePlants.Path, box: Box): boolean
	local reach = Vector2.one * (path.half + (path.tread or 9))
	local low, high = path.from:Min(path.to) - reach, path.from:Max(path.to) + reach
	return low.X < box.high.X and high.X > box.low.X and low.Y < box.high.Y and high.Y > box.low.Y
end

-- What grows in a square, its feet at height 0: the caller stands each plant on the ground it finds there.
-- `rest` is called often, for a caller that spreads the work over frames.
function ZoneMeadow.plan(field: Field, i: number, j: number, rest: (() -> ())?): { ZonePlants.Placement }
	local box = ZoneMeadow.box(field, i, j)
	local paths = {}
	for _, path in field.paths do
		if touches(path, box) then
			table.insert(paths, path)
		end
	end
	local clear: { Clearing } = {}
	for _, tree in field.clear or {} :: { Clearing } do
		if (tree.at:Max(box.low):Min(box.high) - tree.at).Magnitude < tree.room then
			table.insert(clear, tree)
		end
	end
	local grid = ZoneMeadow.GRID
	local known: { [number]: ZonePlants.Ground } = {} -- by number: two equal Vector2s are different keys
	local function ground(x: number, z: number): ZonePlants.Ground?
		for _, planted in field.planted do
			if x > planted.low.X and x < planted.high.X and z > planted.low.Y and z < planted.high.Y then
				return nil
			end
		end
		for _, tree in clear do
			if (tree.at.X - x) ^ 2 + (tree.at.Y - z) ^ 2 < tree.room ^ 2 then
				return nil
			end
		end
		local gx, gz = math.round(x / grid), math.round(z / grid)
		local key = gx * 65536 + gz
		local found = known[key]
		if found == nil then
			local name, wet = field.ground(gx * grid, gz * grid)
			found = if name then { name = name, wet = wet, y = 0 } else BARE
			known[key] = found
		end
		return if found == BARE then nil else found
	end
	return ZonePlants.plan({
		seed = field.seed,
		dice = field.seed + i * 1009 + j * 9176,
		low = box.low,
		high = box.high,
		ground = ground,
		lines = {},
		paths = paths,
		grows = GROWS,
		rest = rest,
	})
end

return table.freeze(ZoneMeadow)
