--!strict
-- The grid of weather cells over the camera (WeatherController): which cells let rain and ash fall,
-- so nothing falls under a roof.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local SkyConfig = require(ReplicatedStorage.Shared.Config.Sky)
local WeatherGrid = require(ReplicatedStorage.Shared.Util.WeatherGrid)

local function all(n: number, value: boolean): { boolean }
	local list = {}
	for index = 1, n do
		list[index] = value
	end
	return list
end

return function(t: Spec.T)
	t.test("a roofed corner closes the four cells round it", function()
		local side = 3
		local corners = all((side + 1) ^ 2, false)
		corners[WeatherGrid.corner(side, 1, 1)] = true
		local open = WeatherGrid.open(side, corners, all(side * side, false))
		for i = 0, side - 1 do
			for j = 0, side - 1 do
				local shut = i <= 1 and j <= 1
				t.equal(open[WeatherGrid.cell(side, i, j)], not shut, `cell {i},{j}`)
			end
		end
	end)

	t.test("a roof over a cell's middle closes only that cell", function()
		local side = 3
		local middles = all(side * side, false)
		middles[WeatherGrid.cell(side, 2, 0)] = true
		local open = WeatherGrid.open(side, all((side + 1) ^ 2, false), middles)
		for i = 0, side - 1 do
			for j = 0, side - 1 do
				t.equal(open[WeatherGrid.cell(side, i, j)], not (i == 2 and j == 0), `cell {i},{j}`)
			end
		end
	end)

	t.test("a cell is clear only when it and every neighbour is open", function()
		local side = 5
		local open = all(side * side, true)
		open[WeatherGrid.cell(side, 2, 2)] = false
		open[WeatherGrid.cell(side, 0, 4)] = false -- on the edge: what's past it counts as open
		local clear = WeatherGrid.clear(side, open)
		for i = 0, side - 1 do
			for j = 0, side - 1 do
				local near = (math.abs(i - 2) <= 1 and math.abs(j - 2) <= 1) or (i <= 1 and j >= 3)
				t.equal(clear[WeatherGrid.cell(side, i, j)], not near, `cell {i},{j}`)
			end
		end
	end)

	t.test("nothing drifts further than its shelter allows before it lands", function()
		local config = SkyConfig.PARTICLES
		for name, def in config.emitters do
			if def.carrier == "High" then
				local reach = WeatherGrid.reach(def, config.high + config.eye)
				local limit = if def.shelter == "neighbours" then config.cellSize else config.eaves
				t.truthy(reach <= limit, `{name} drifts {reach} studs, its limit is {limit}`)
			end
		end
	end)
end
