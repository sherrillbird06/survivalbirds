--!strict
-- What the road dresser needs from the kit to stand signs and signals up
-- (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §6.3).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local RoadKitLayout = require(ReplicatedStorage.Shared.Config.RoadKitLayout)

local SIDEWALK = 0.5 -- the sidewalk's top above the road's, where posts and masts stand
local SIGNS = { "SignStop", "SignYield", "SignSpeed", "SignNoEntry", "SignOneWay", "StreetBlade" }

local function piece(name: string): RoadKitLayout.Piece
	local entry = RoadKitLayout.PIECES[name]
	assert(entry, `{name} is not in the kit`)
	return entry
end

local function standsOnSidewalk(name: string)
	local colliders = piece(name).colliders
	assert(colliders and #colliders > 0, `{name} has no colliders`)
	local lowest = math.huge
	for _, box in colliders do
		local bottom = box.cframe.Position.Y - box.size.Y / 2
		lowest = math.min(lowest, bottom)
		assert(box.size.X > 0 and box.size.Y > 0 and box.size.Z > 0, `{name} has an empty collider`)
	end
	assert(math.abs(lowest - SIDEWALK) < 0.05, `{name}'s colliders start at {lowest}, not the sidewalk`)
end

return function(t: Spec.T)
	t.test("standing and bent signs collide from the sidewalk up", function()
		for _, name in SIGNS do
			standsOnSidewalk(name)
			standsOnSidewalk(name .. "Bent")
		end
	end)

	t.test("both signals collide from the sidewalk up, cabinet included", function()
		for _, name in { "SignalDead", "SignalHanging" } do
			standsOnSidewalk(name)
			for _, box in piece(name).colliders :: { RoadKitLayout.Box } do
				t.truthy(
					box.cframe.Position.Y - box.size.Y / 2 < SIDEWALK + 0.2,
					`{name} has a floating collider`
				)
			end
		end
	end)

	t.test("a fallen sign lies flat and doesn't block", function()
		for _, name in SIGNS do
			t.equal(piece(name .. "Fallen").colliders, nil, name .. "Fallen")
		end
	end)

	t.test("street blades carry Name1 and Name2 plates up high", function()
		for _, state in { "", "Bent", "Fallen" } do
			local names = piece("StreetBlade" .. state).names
			assert(names, `StreetBlade{state} has no name plates`)
			for _, plate in { "Name1", "Name2" } do
				local box = names[plate]
				assert(box, `StreetBlade{state} has no {plate}`)
				t.near(box.size.X, 3.6, 0.01, `{plate} length`)
				t.near(box.size.Y, 0.6, 0.01, `{plate} height`)
				if state == "" then
					t.truthy(box.cframe.Position.Y > 9, `{plate} is {box.cframe.Position.Y} up`)
				end
			end
		end
	end)
end
