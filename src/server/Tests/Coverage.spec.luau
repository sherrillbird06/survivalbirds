--!strict
-- How much of the ground has anything on it: the coverage grid's maths
-- (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §8).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local CaptureSpots = require(ReplicatedStorage.Shared.Config.CaptureSpots)
local Coverage = require(ReplicatedStorage.Shared.Util.Coverage)

return function(t: Spec.T)
	t.test("span covers the subcells an interval touches", function()
		local a, b = Coverage.span(0, 10, 0, 32)
		t.equal(a, 0, "first of 0..10")
		t.equal(b, 0, "last of 0..10")
		a, b = Coverage.span(30, 70, 0, 32)
		t.equal(a, 0, "first of 30..70")
		t.equal(b, 2, "last of 30..70")
	end)

	t.test("centres picks the subcells whose centre an interval holds", function()
		local a, b = Coverage.centres(0, 10, 0, 32)
		t.truthy(a > b, "0..10 holds no centre")
		a, b = Coverage.centres(30, 70, 0, 32)
		t.equal(a, 1, "first centre in 30..70")
		t.equal(b, 1, "last centre in 30..70")
		a, b = Coverage.centres(-100, 100, 0, 32)
		t.equal(a, -3, "first centre in -100..100")
		t.equal(b, 2, "last centre in -100..100")
	end)

	t.test("symbols follow the thresholds", function()
		t.equal(Coverage.symbol(0, 0, 64), ".", "nothing")
		t.equal(Coverage.symbol(2, 0, 64), ",", "under 5%")
		t.equal(Coverage.symbol(5, 0, 64), ":", "under 15%")
		t.equal(Coverage.symbol(20, 0, 64), "+", "under 35%")
		t.equal(Coverage.symbol(30, 0, 64), "#", "35% and up")
		t.equal(Coverage.symbol(0, 40, 64), "~", "mostly water")
	end)

	t.test("water is not counted", function()
		local score = Coverage.score({ "~", ".", "#", "#" })
		t.equal(score.cells, 3, "cells")
		t.near(score.empty, 1 / 3, 1e-9, "empty share")
		t.near(score.sparse, 1 / 3, 1e-9, "sparse share counts the empty too")
	end)

	t.test("the border is not playable", function()
		local rect = { x0 = 0, z0 = 0, x1 = 2048, z1 = 2048 }
		t.equal(Coverage.playable(rect, 100, 1000), false, "inside the border")
		t.equal(Coverage.playable(rect, 1000, 1000), true, "the middle")
	end)

	t.test("ignored names", function()
		for _, name in { "Road", "RoadPotholeM", "KerbCorner", "Sidewalk", "WalkHeave", "RoadBed" } do
			t.equal(Coverage.ignored(name), true, name)
		end
		t.equal(Coverage.ignored("CarSedan"), false, "CarSedan")
	end)

	t.test("meets compares against the target", function()
		local target = { empty = 0.05, sparse = 0.20 }
		t.equal(Coverage.meets({ empty = 0.04, sparse = 0.19, cells = 10 }, target), true, "under both")
		t.equal(Coverage.meets({ empty = 0.06, sparse = 0.19, cells = 10 }, target), false, "too empty")
		t.equal(Coverage.meets({ empty = 0.04, sparse = 0.21, cells = 10 }, target), false, "too sparse")
	end)

	t.test("capture spots stand in their areas", function()
		for _, area in { "North", "Suburbs", "SouthEast" } do
			local spots: { CaptureSpots.Spot } = CaptureSpots.LIST[area] or {}
			t.equal(#spots, 12, `{area} has 12 spots`)
			local rect = Areas.LIST[area].rect :: any
			for i, spot in spots do
				local inside = spot.eye.X > rect.x0
					and spot.eye.X < rect.x1
					and spot.eye.Z > rect.z0
					and spot.eye.Z < rect.z1
				t.truthy(inside, `{area} {i} {spot.name} inside the area`)
			end
		end
	end)
end
