--!strict
-- The look's post effects come one of each, however many the place was saved with: a second
-- WorldGrade stacks its contrast on the sky's and crushes dark ground to black.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Effect = require(ReplicatedStorage.Shared.Util.Effect)
local Spec = require(script.Parent.Spec)

return function(t: Spec.T)
	t.test("a saved effect is reused, not stacked", function()
		local lighting = Instance.new("Folder")
		local saved = Instance.new("ColorCorrectionEffect")
		saved.Name = "WorldGrade"
		saved.Parent = lighting
		local copy = Instance.new("ColorCorrectionEffect")
		copy.Name = "WorldGrade"
		copy.Parent = lighting
		local got = Effect.one(lighting, "ColorCorrectionEffect", "WorldGrade")
		t.truthy(got == saved, "the first one kept")
		t.equal(#lighting:GetChildren(), 1, "the copy gone")
		lighting:Destroy()
	end)

	t.test("a missing effect is made", function()
		local lighting = Instance.new("Folder")
		local wrong = Instance.new("BlurEffect")
		wrong.Name = "WorldBloom"
		wrong.Parent = lighting
		local got = Effect.one(lighting, "BloomEffect", "WorldBloom")
		t.truthy(got:IsA("BloomEffect"), "a bloom")
		t.equal(got.Name, "WorldBloom")
		t.equal(got.Parent, lighting)
		t.equal(#lighting:GetChildren(), 1, "the wrong kind replaced")
		lighting:Destroy()
	end)

	t.test("only one sky, whatever it was called", function()
		local lighting = Instance.new("Folder")
		for _, name in { "Sky", "OldSky" } do
			local sky = Instance.new("Sky")
			sky.Name = name
			sky.Parent = lighting
		end
		local got = Effect.only(lighting, "Sky", "WorldSky")
		t.equal(#lighting:GetChildren(), 1)
		t.equal(got.Name, "WorldSky")
		lighting:Destroy()
	end)
end
