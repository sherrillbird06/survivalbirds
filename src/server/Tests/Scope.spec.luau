--!strict
-- The scoped sight's view: a black ring that fades in over the last of the aim
-- (docs/superpowers/plans/2026-12-10-gun-hit-feel.md, Task 3).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Scope = require(ReplicatedStorage.Shared.Util.Scope)

return function(t: Spec.T)
	t.test("the scope fades in over the last stretch of the aim", function()
		t.near(Scope.alpha(0.85, 0.85), 0, 1e-6, "at the threshold")
		t.near(Scope.alpha(1, 0.85), 1, 1e-6, "fully aimed")
		t.near(Scope.alpha(0.925, 0.85), 0.5, 1e-6, "halfway")
		t.near(Scope.alpha(0.3, 0.85), 0, 1e-6, "barely aimed")
	end)

	t.test("the ring's stroke covers the screen's corners", function()
		for _, viewport in { Vector2.new(1920, 1080), Vector2.new(1280, 720), Vector2.new(800, 1280) } do
			local diameter, stroke = Scope.ring(viewport)
			local short = math.min(viewport.X, viewport.Y)
			t.near(diameter, 0.92 * short, 1e-6, `diameter at {viewport}`)
			t.truthy(diameter / 2 + stroke >= viewport.Magnitude / 2, `corners covered at {viewport}`)
		end
	end)
end
