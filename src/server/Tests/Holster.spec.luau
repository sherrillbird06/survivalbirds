--!strict
-- Putting a gun away to empty hands takes its holster clip's time; a swap stays quick
-- (docs/superpowers/plans/2026-12-10-animations.md, Task 2).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Holster = require(ReplicatedStorage.Shared.Util.Holster)

return function(t: Spec.T)
	local authored = {
		R4Carbine = { Holster = "rbxassetid://1" },
		P9Sidearm = { Holster = "rbxassetid://2" },
	}

	t.test("nothing in hand, or a swap, puts nothing away", function()
		t.equal(Holster.delay(nil, true, authored), 0)
		t.equal(Holster.delay("R4Carbine", false, authored), 0, "a swap is quick")
	end)

	t.test("a weapon with no holster clip goes at once", function()
		t.equal(Holster.delay("Knife", true, authored), 0)
		t.equal(Holster.delay("R4Carbine", true, {}), 0, "not uploaded yet")
	end)

	t.test("a gun with its clip takes the clip's time to put away", function()
		t.near(Holster.delay("R4Carbine", true, authored), 0.5, 1e-6, "the rifle onto the back")
		t.near(Holster.delay("P9Sidearm", true, authored), 0.4, 1e-6, "the pistol into the holster")
	end)
end
