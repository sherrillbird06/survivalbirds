--!strict
-- The coverage audit's maths (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §8):
-- which subcells a footprint touches, how a cell's cover reads as a symbol, where the ground
-- counts, and how an area scores against the target. Pure: numbers in, numbers out.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config.Coverage)
local Map = require(ReplicatedStorage.Shared.Config.Map)

export type Score = { empty: number, sparse: number, cells: number }
export type Target = { empty: number, sparse: number }

local Coverage = {}

-- True when a part of this name is ground (a road, a kerb, a sidewalk) rather than a thing on it.
function Coverage.ignored(name: string): boolean
	if Config.IGNORE[name] then
		return true
	end
	for _, prefix in Config.IGNORE_PREFIXES do
		if string.sub(name, 1, #prefix) == prefix then
			return true
		end
	end
	return false
end

-- The first and last index of the `sub`-stud subcells, counted from `origin`, that the interval
-- a0..a1 touches.
function Coverage.span(a0: number, a1: number, origin: number, sub: number): (number, number)
	return math.floor((a0 - origin) / sub), math.floor((a1 - origin) / sub)
end

-- The first and last index of the `sub`-stud subcells, counted from `origin`, whose centre lies in
-- a0..a1; first > last when it holds none. The audit samples each subcell at its centre, as a ray
-- from above would, so a small prop doesn't fill a whole subcell.
function Coverage.centres(a0: number, a1: number, origin: number, sub: number): (number, number)
	return math.ceil((a0 - origin) / sub - 0.5), math.floor((a1 - origin) / sub - 0.5)
end

-- A cell's symbol from its covered and water subcells out of `samples`.
function Coverage.symbol(covered: number, water: number, samples: number): string
	if water > samples / 2 then
		return "~"
	end
	local share = covered / samples
	if covered <= 0 then
		return "."
	elseif share < 0.05 then
		return ","
	elseif share < 0.15 then
		return ":"
	elseif share < 0.35 then
		return "+"
	end
	return "#"
end

-- True when (x, z) is ground the audit counts: inside `rect` shrunk by the border, and not in a
-- site's keep-out.
function Coverage.playable(rect: Map.Rect, x: number, z: number): boolean
	local b = Config.BORDER
	if x < rect.x0 + b or x > rect.x1 - b or z < rect.z0 + b or z > rect.z1 - b then
		return false
	end
	return not Map.isReserved(x, z, 0)
end

-- The shares of empty (".") and of empty or sparse (".", ",") cells among the cells that aren't
-- water.
function Coverage.score(symbols: { string }): Score
	local cells, empty, sparse = 0, 0, 0
	for _, symbol in symbols do
		if symbol ~= "~" then
			cells += 1
			if symbol == "." then
				empty += 1
				sparse += 1
			elseif symbol == "," then
				sparse += 1
			end
		end
	end
	if cells == 0 then
		return { empty = 0, sparse = 0, cells = 0 }
	end
	return { empty = empty / cells, sparse = sparse / cells, cells = cells }
end

-- True when a score is within the target on both counts.
function Coverage.meets(score: Score, target: Target): boolean
	return score.empty <= target.empty and score.sparse <= target.sparse
end

return Coverage
