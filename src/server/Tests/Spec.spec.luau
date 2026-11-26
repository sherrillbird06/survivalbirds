--!strict
-- The spec runner checks itself.

local Spec = require(script.Parent.Spec)

return function(t: Spec.T)
	t.test("equal passes on equal values", function()
		t.equal(2 + 2, 4)
		t.equal("a", "a")
	end)

	t.test("equal fails on different values", function()
		local ok = pcall(function()
			t.equal(1, 2, "one is two")
		end)
		t.equal(ok, false, "a mismatch should error")
	end)

	t.test("near accepts within tolerance", function()
		t.near(0.1 + 0.2, 0.3, 1e-9)
		local ok = pcall(function()
			t.near(1, 1.5, 0.1)
		end)
		t.equal(ok, false, "outside the tolerance should error")
	end)
end
