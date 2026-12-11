--!strict
-- How worn a road is, where, and what it's lost
-- (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §6.1-6.2). Pure: numbers in,
-- numbers out; randomness comes in as a Random.
--
-- A road's condition (0 sound to 1 failing) drifts along it on two octaves of noise round its
-- district's age, so no two stretches of a long road are equally damaged. The condition picks a
-- piece's surface and how much of its paint is left, and how many potholes, patches, cracks,
-- stains and drifts it has shed. Coordinates on a road are `along` and `across` its own frame,
-- from its centre.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Roads = require(ReplicatedStorage.Shared.Config.Roads)

export type Wear = Roads.Wear
export type Rect2 = { a0: number, b0: number, a1: number, b1: number }
export type Piece = { from: number, to: number }
export type Detail = { kind: string, along: number, across: number, size: number, yaw: number }

local RoadCondition = {}

-- The condition of the road at (x, z) in a district of `age`.
function RoadCondition.at(x: number, z: number, age: number): number
	local drift = math.noise(x / 520, z / 520, 0.13) * 0.5 + math.noise(x / 90, z / 90, 0.71) * 0.15
	return math.clamp(age * 0.8 + drift, 0, 1)
end

-- A class's surface for a condition: four bins, at 0.3, 0.55 and 0.8.
function RoadCondition.surface(class: Roads.Class, condition: number): string
	local list = Roads.SURFACES[class]
	local index = if condition < 0.3 then 1 elseif condition < 0.55 then 2 elseif condition < 0.8 then 3 else 4
	return list[index]
end

-- Whether the street lamp at (x, z) still burns (design §6.10): about one in Roads.LIT_LAMPS.share on
-- City and Arterial streets in better condition than `below`. The same lamp always answers the
-- same; RoadDressing keeps an area to `max`.
function RoadCondition.lampBurns(x: number, z: number, class: Roads.Class, condition: number): boolean
	local lit = Roads.LIT_LAMPS
	if condition >= lit.below or (class ~= "City" and class ~= "Arterial") then
		return false
	end
	return Random.new(math.floor(x * 7 + z * 13 + 0.5)):NextNumber() < lit.share
end

-- How much paint is left.
function RoadCondition.wear(condition: number): Wear
	if condition < 0.35 then
		return "Crisp"
	elseif condition < 0.7 then
		return "Faded"
	end
	return "Gone"
end

-- Contiguous pieces over [-length/2, length/2], each at most `max` long and, but for the last
-- remainder, at least 0.6 x max.
function RoadCondition.pieces(length: number, max: number, seed: number): { Piece }
	local rng = Random.new(seed)
	local pieces: { Piece } = {}
	local at, stop = -length / 2, length / 2
	while stop - at > max do
		local left = stop - at
		local size = if left >= 1.2 * max
			then rng:NextNumber(0.6 * max, math.min(max, left - 0.6 * max))
			else 0.6 * max
		table.insert(pieces, { from = at, to = at + size })
		at += size
	end
	table.insert(pieces, { from = at, to = stop })
	return pieces
end

-- `rect` minus every hole, as rects that don't overlap.
function RoadCondition.cut(rect: Rect2, holes: { Rect2 }): { Rect2 }
	local pieces = { rect }
	for _, hole in holes do
		local next: { Rect2 } = {}
		for _, r in pieces do
			local a0, a1 = math.max(r.a0, hole.a0), math.min(r.a1, hole.a1)
			local b0, b1 = math.max(r.b0, hole.b0), math.min(r.b1, hole.b1)
			if a1 - a0 <= 1e-9 or b1 - b0 <= 1e-9 then
				table.insert(next, r) -- the hole misses this piece
				continue
			end
			-- full-width strips before and after the hole along the road, then the sides beside it
			local parts = {
				{ a0 = r.a0, b0 = r.b0, a1 = a0, b1 = r.b1 },
				{ a0 = a1, b0 = r.b0, a1 = r.a1, b1 = r.b1 },
				{ a0 = a0, b0 = r.b0, a1 = a1, b1 = b0 },
				{ a0 = a0, b0 = b1, a1 = a1, b1 = r.b1 },
			}
			for _, part in parts do
				if part.a1 - part.a0 > 1e-9 and part.b1 - part.b0 > 1e-9 then
					table.insert(next, part)
				end
			end
		end
		pieces = next
	end
	return pieces
end

-- How many of something to place for an expected count: the whole part, and the fraction by chance.
local function count(expected: number, rng: Random): number
	local whole = math.floor(expected)
	return whole + (if rng:NextNumber() < expected - whole then 1 else 0)
end

-- What a piece of road from `from` to `to` along it, `width` wide, has shed at `condition`:
-- potholes, broken slabs, patches, cracks, tyre marks and oil by area; manholes down the centre
-- band and drains at both edges at fixed spacing; drifts of leaves and grit in the gutters.
-- Potholes and broken slabs are real holes, and the kit's holes run past their size (a pothole's
-- crumbled rim), so they keep 1.5 studs clear of the piece's ends and of the kerbs.
function RoadCondition.details(
	condition: number,
	from: number,
	to: number,
	width: number,
	rng: Random
): { Detail }
	local details: { Detail } = {}
	local length, half = to - from, width / 2
	local area = length * width
	local function add(kind: string, along: number, across: number, size: number, yaw: number)
		table.insert(details, { kind = kind, along = along, across = across, size = size, yaw = yaw })
	end
	for _, kind in Roads.DETAIL_ORDER do
		local n = count(Roads.DETAIL_RATES[kind] * area / 1000 * condition, rng)
		for _ = 1, n do
			if kind == "Pothole" or kind == "Broken" then
				local size = if kind == "Broken"
					then Roads.BROKEN_SIZE
					else Roads.POTHOLE_SIZES[rng:NextInteger(1, #Roads.POTHOLE_SIZES)]
				local margin = 1.5 + size / 2
				if length > 2 * margin and half > margin then
					local along = rng:NextNumber(from + margin, to - margin)
					local across = rng:NextNumber(-(half - margin), half - margin)
					add(kind, along, across, size, rng:NextInteger(0, 3) * math.pi / 2)
				end
			elseif kind == "Patch" then
				local size = rng:NextNumber(4, 10)
				if length > size then
					local along = rng:NextNumber(from + size / 2, to - size / 2)
					local across = rng:NextNumber(-(half - size / 2), half - size / 2)
					add(
						kind,
						along,
						across,
						size,
						rng:NextInteger(0, 1) * math.pi / 2 + rng:NextNumber(-0.05, 0.05)
					)
				end
			elseif kind == "Crack" then
				local size = rng:NextNumber(6, 14)
				add(
					kind,
					rng:NextNumber(from, to),
					rng:NextNumber(-half * 0.8, half * 0.8),
					size,
					rng:NextNumber(0, math.pi)
				)
			elseif kind == "Tyre" then
				local lane = if rng:NextNumber() < 0.5 then -half / 2 else half / 2
				add(
					kind,
					rng:NextNumber(from, to),
					lane + rng:NextNumber(-3, 3),
					rng:NextNumber(10, 20),
					rng:NextNumber(-0.15, 0.15)
				)
			else -- Oil
				local lane = if rng:NextNumber() < 0.5 then -half / 2 else half / 2
				add(
					kind,
					rng:NextNumber(from, to),
					lane + rng:NextNumber(-2, 2),
					rng:NextNumber(3, 6),
					rng:NextNumber(0, math.pi)
				)
			end
		end
	end
	-- covers at fixed spacing from the road's centre, so they line up across pieces
	for k = math.ceil((from + 2) / Roads.MANHOLE_EVERY), math.floor((to - 2) / Roads.MANHOLE_EVERY) do
		add("Manhole", k * Roads.MANHOLE_EVERY, (if k % 2 == 0 then 1 else -1) * width / 4, 3, 0)
	end
	-- gullies alternate sides, each side every DRAIN_EVERY; edge pieces have the kerb face at their
	-- origin and the road on their -X
	local every = Roads.DRAIN_EVERY
	for _, side in { 1, -1 } do
		local offset = if side > 0 then every / 4 else every * 3 / 4
		for k = math.ceil((from + 1.5 - offset) / every), math.floor((to - 1.5 - offset) / every) do
			add("Drain", k * every + offset, side * half, 3, if side > 0 then 0 else math.pi)
		end
	end
	for _ = 1, count(length * 2 / Roads.DRIFT_EVERY * condition, rng) do
		local side = if rng:NextNumber() < 0.5 then -1 else 1
		add(
			"Drift",
			rng:NextNumber(from, to),
			side * half,
			rng:NextNumber(4, 8),
			(if side > 0 then 0 else math.pi) + rng:NextNumber(-0.2, 0.2)
		)
	end
	return details
end

return RoadCondition
