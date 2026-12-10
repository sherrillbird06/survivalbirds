--!strict
-- The hit flinch's kick: the body as before, and a headshot snaps the neck back
-- (docs/superpowers/plans/2026-12-10-gun-hit-feel.md, Task 2).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Pose = require(ReplicatedStorage.Shared.Util.Pose)
local Spring = require(ReplicatedStorage.Shared.Util.Spring)

return function(t: Spec.T)
	t.test("a body shot kicks the body as before and leaves the neck alone", function()
		local body, neck = Pose.flinchKick(Vector3.new(0, 0, 1), 0.5, false)
		t.near(body.X, 0.85 * 34 * 22, 1e-3, "bent back (Vector3 is single precision)")
		t.near(body.Y, 0, 1e-6, "no twist")
		t.near(body.Z, 0, 1e-6, "no tip")
		t.equal(neck, 0, "neck")
	end)

	t.test("a headshot snaps the neck about 14 degrees and lets it settle", function()
		local _, kick = Pose.flinchKick(Vector3.new(0, 0, 1), 0.5, true)
		local spring = Spring.new(0, Pose.NECK_SPRING.frequency, Pose.NECK_SPRING.damping)
		spring.velocity = kick
		local peak, at60 = 0, math.huge
		for frame = 1, 60 do
			spring:step(1 / 60)
			peak = math.max(peak, math.abs(spring.position))
			if frame == 36 then
				at60 = math.abs(spring.position)
			end
		end
		t.truthy(peak >= 10 and peak <= 18, `peak {peak} degrees, wanted 10 to 18`)
		t.truthy(at60 < 1, `still {at60} degrees at 0.6 s`)
	end)
end
