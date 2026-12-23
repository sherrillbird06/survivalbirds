--!strict
-- Mover: a hinged leaf turns about its hinge (the hinge itself never moves), eases from rest to
-- rest, and a gate shut across its gap lies along the fence line.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Mover = require(ReplicatedStorage.Shared.Util.Mover)
local Interact = require(ReplicatedStorage.Shared.Config.Interact)

return function(t: Spec.T)
	t.test("the ease starts and ends at rest and is half way at the middle", function()
		t.near(Mover.ease(0), 0, 1e-9)
		t.near(Mover.ease(1), 1, 1e-9)
		t.near(Mover.ease(0.5), 0.5, 1e-9)
		t.truthy(Mover.ease(0.1) < 0.1, "slow out of rest")
		t.near(Mover.ease(-1), 0, 1e-9)
		t.near(Mover.ease(2), 1, 1e-9)
	end)

	t.test("the hinge stays put while the leaf turns about it", function()
		local base = CFrame.new(10, 0, 5) * CFrame.Angles(0, math.rad(30), 0)
		local hinge = Interact.GATE.hinge
		for _, degrees in { -55, -20, 0, 40 } do
			local turned = Mover.turned(base, hinge, degrees)
			t.near(((turned * hinge) - (base * hinge)).Magnitude, 0, 1e-4, `hinge at {degrees}`)
		end
		t.near((Mover.turned(base, hinge, 0).Position - base.Position).Magnitude, 0, 1e-4, "no turn, no move")
	end)

	t.test("a gate shut lies along its gap (the model's +X) where it hung open at 55 degrees", function()
		local open = math.rad(55)
		local leaf = Vector3.new(math.cos(open), 0, -math.sin(open)) -- build_town.py: the leaf's run, model space
		local shut = Mover.turned(CFrame.identity, Vector3.zero, Interact.GATE.shutTurn)
		local run = shut:VectorToWorldSpace(leaf)
		t.near(run.X, 1, 1e-4, "along the gap")
		t.near(run.Z, 0, 1e-4)
	end)

	t.test(
		"a leaf whose handle swings away from the body is pushed, one that comes toward it pulled",
		function()
			local body = Vector3.new(0, 3, 6)
			t.truthy(Mover.pushes(body, Vector3.new(1, 2.9, 4), Vector3.new(2, 2.9, 1)), "away: pushed")
			t.truthy(not Mover.pushes(body, Vector3.new(2, 2.9, 1), Vector3.new(1, 2.9, 4)), "toward: pulled")
			t.truthy(
				not Mover.pushes(body, Vector3.new(1, 0, 4), Vector3.new(1, 9, 4)),
				"only the ground distance counts"
			)
		end
	)

	t.test(
		"a hand on a leaf stands to the handle's left, faced straight on, the handle at its right hand",
		function()
			local handle = Vector3.new(10, 2.9, 0)
			local stand, toward = Mover.handStand(Vector3.new(10, 3, 2), handle, 0.6)
			t.near(stand.X, 9.4, 1e-4, "0.6 to the left (facing -Z, the left is -X)")
			t.near(stand.Z, 2, 1e-4, "as far out")
			t.near(stand.Y, 3, 1e-4)
			local facing = (toward - stand).Unit
			t.near(facing.Z, -1, 1e-4, "faced along the way it looked at the handle")
			t.near(facing.X, 0, 1e-4)
		end
	)

	t.test("between eases from one turn to the other", function()
		t.near(Mover.between(0, -55, 0), 0, 1e-9)
		t.near(Mover.between(0, -55, 1), -55, 1e-9)
		t.near(Mover.between(-55, 0, 0.5), -27.5, 1e-9)
	end)
end
