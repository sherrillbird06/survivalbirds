--!strict
-- The grid of weather cells over the camera (WeatherController): which cells let rain and ash fall,
-- worked out from where the roofs are, so nothing falls under a roof. Cells and their corners are
-- numbered row by row from 1; `side` is the grid's width in cells.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SkyConfig = require(ReplicatedStorage.Shared.Config.Sky)

local WeatherGrid = {}

-- Corner (i, j) of the shared lattice of (side + 1)² corners, 0-based.
function WeatherGrid.corner(side: number, i: number, j: number): number
	return i * (side + 1) + j + 1
end

-- Cell (i, j), 0-based.
function WeatherGrid.cell(side: number, i: number, j: number): number
	return i * side + j + 1
end

-- Which cells are open to the sky: those with no roof over any corner or over the middle.
function WeatherGrid.open(side: number, corners: { boolean }, middles: { boolean }): { boolean }
	local corner, cell = WeatherGrid.corner, WeatherGrid.cell
	local open = table.create(side * side, false)
	for i = 0, side - 1 do
		for j = 0, side - 1 do
			local shut = corners[corner(side, i, j)]
				or corners[corner(side, i + 1, j)]
				or corners[corner(side, i, j + 1)]
				or corners[corner(side, i + 1, j + 1)]
				or middles[cell(side, i, j)]
			open[cell(side, i, j)] = not shut
		end
	end
	return open
end

-- Which cells are open with every neighbour open too, for what drifts further than a cell before it
-- lands (ash). Past the grid's edge counts as open.
function WeatherGrid.clear(side: number, open: { boolean }): { boolean }
	local cell = WeatherGrid.cell
	local clear = table.create(side * side, false)
	for i = 0, side - 1 do
		for j = 0, side - 1 do
			local ok = true
			for di = -1, 1 do
				for dj = -1, 1 do
					local ni, nj = i + di, j + dj
					if ni >= 0 and ni < side and nj >= 0 and nj < side and not open[cell(side, ni, nj)] then
						ok = false
					end
				end
			end
			clear[cell(side, i, j)] = ok
		end
	end
	return clear
end

-- The furthest a particle sent down from `height` studs up can drift sideways before it lands, in
-- full wind: the slowest way down, the widest angle out and the wind pushing all the way.
function WeatherGrid.reach(def: SkyConfig.Particle, height: number): number
	local tilt = math.rad(math.max(def.spread.X, def.spread.Y))
	local down = def.speed.Min * math.cos(tilt)
	local time = if def.fall > 0
		then (-down + math.sqrt(down * down + 2 * def.fall * height)) / def.fall
		else height / down
	return def.speed.Max * math.sin(tilt) * time + 0.5 * def.drift * time * time
end

return table.freeze(WeatherGrid)
