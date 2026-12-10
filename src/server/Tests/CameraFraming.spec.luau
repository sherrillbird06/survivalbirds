--!strict
-- The over-the-shoulder framing from the owner's 2026-12-10 clips: the camera close behind and low,
-- so the character fills the lower left (docs/superpowers/plans/2026-12-10-gun-hit-feel.md, Task 1).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Camera = require(ReplicatedStorage.Shared.Config.Camera)

return function(t: Spec.T)
	t.test("the shoulder camera sits close and low, as in the clips", function()
		local offset = Camera.SHOULDER_OFFSET
		t.truthy(offset.Z >= 4 and offset.Z <= 5, `distance behind {offset.Z}, wanted 4 to 5`)
		t.truthy(offset.Y < 1, `height {offset.Y}, wanted below 1`)
		t.truthy(offset.X >= 1.9 and offset.X <= 2.4, `shoulder side {offset.X}, wanted 1.9 to 2.4`)
	end)
end
