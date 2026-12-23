--!strict
-- Player-state colour corrections combined into the camera's one (PlayerGrade).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GradeLayers = require(ReplicatedStorage.Shared.Util.GradeLayers)
local Spec = require(script.Parent.Spec)

return function(t: Spec.T)
	t.test("no layers change nothing", function()
		local grade = GradeLayers.combine({})
		t.equal(grade.tint, Color3.new(1, 1, 1))
		t.equal(grade.saturation, 0)
		t.equal(grade.contrast, 0)
		t.equal(grade.brightness, 0)
	end)

	t.test("layers stack like one effect after another", function()
		local grade = GradeLayers.combine({
			Hurt = { saturation = -0.5, brightness = -0.1, tint = Color3.new(1, 0.5, 0.5) },
			Sick = { saturation = -0.5, contrast = 0.2, tint = Color3.new(0.5, 1, 0.5) },
		})
		t.near(grade.saturation, -0.75, 1e-6)
		t.near(grade.contrast, 0.2, 1e-6)
		t.near(grade.brightness, -0.1, 1e-6)
		t.near(grade.tint.R, 0.5, 1e-6)
		t.near(grade.tint.G, 0.5, 1e-6)
		t.near(grade.tint.B, 0.25, 1e-6)
	end)
end
