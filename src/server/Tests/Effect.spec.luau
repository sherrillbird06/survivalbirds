--!strict
-- The look's post effects come one of each, however many the place was saved with: a second
-- WorldGrade stacks its contrast on the sky's and crushes dark ground to black.

local Spec = require(script.Parent.Spec)

return function(t: Spec.T)
	-- `require` caches by instance: a fresh copy tests the module as it is now
	local function effect(): any
		return require((script.Parent.Parent.Services.MapService.Effect :: ModuleScript):Clone()) :: any
	end

	t.test("a saved effect is reused, not stacked", function()
		local lighting = Instance.new("Folder")
		local saved = Instance.new("ColorCorrectionEffect")
		saved.Name = "WorldGrade"
		saved.Parent = lighting
		local copy = Instance.new("ColorCorrectionEffect")
		copy.Name = "WorldGrade"
		copy.Parent = lighting
		local got = effect().one(lighting, "ColorCorrectionEffect", "WorldGrade")
		t.truthy(got == saved, "the first one kept")
		t.equal(#lighting:GetChildren(), 1, "the copy gone")
		lighting:Destroy()
	end)

	t.test("a missing effect is made", function()
		local lighting = Instance.new("Folder")
		local wrong = Instance.new("BlurEffect")
		wrong.Name = "WorldBloom"
		wrong.Parent = lighting
		local got = effect().one(lighting, "BloomEffect", "WorldBloom")
		t.truthy(got:IsA("BloomEffect"), "a bloom")
		t.equal(got.Name, "WorldBloom")
		t.equal(got.Parent, lighting)
		t.equal(#lighting:GetChildren(), 1, "the wrong kind replaced")
		lighting:Destroy()
	end)
end
