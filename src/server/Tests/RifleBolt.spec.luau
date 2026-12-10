--!strict
-- The K-91's bolt is a moving part, so its clips can work it (docs/superpowers/plans/
-- 2026-12-10-animations.md, Task 3).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local WeaponModel = require(ReplicatedStorage.Shared.Util.WeaponModel)

return function(t: Spec.T)
	t.test("the K-91's bolt rides on a motor from the handle, its knob with it", function()
		local def = Weapons.get("K91Rifle")
		t.truthy(def ~= nil, "the K-91 exists")
		if def == nil then
			return
		end
		local tool = WeaponModel.buildTool(def)
		local handle = tool:FindFirstChild("Handle")
		local bolt = tool:FindFirstChild("Bolt")
		local knob = tool:FindFirstChild("BoltKnob")
		t.truthy(bolt ~= nil and bolt:IsA("BasePart"), "a part named Bolt")
		local motor = bolt and bolt:FindFirstChildOfClass("Motor6D")
		t.truthy(
			motor ~= nil and motor.Part0 == handle and motor.Part1 == bolt,
			"joined to the handle by a Motor6D"
		)
		t.equal(motor and motor.Name, "Bolt", "named for the clips' pose")
		local weld = knob and knob:FindFirstChildOfClass("WeldConstraint")
		t.truthy(weld ~= nil and (weld.Part0 == bolt or weld.Part1 == bolt), "the knob moves with the bolt")
		local welded = bolt and bolt:FindFirstChildOfClass("WeldConstraint")
		t.truthy(welded == nil, "the bolt isn't also welded fast to the handle")
		tool:Destroy()
	end)
end
