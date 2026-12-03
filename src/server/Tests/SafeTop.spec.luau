--!strict
-- SafeTop: menus drawn for a big screen are scaled down on a phone, and their top-left content
-- then slides under Roblox's top-bar buttons. The shift keeps it clear, only when it would collide.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local SafeTop = require(ReplicatedStorage.Shared.Util.SafeTop)

return function(t: Spec.T)
	t.test("a phone-sized menu moves down below the top bar", function()
		-- content 60 units from the top, drawn at 0.55 on a phone, a 58 px top bar
		local shift = SafeTop.shift(60, 0.55, 58)
		t.truthy(shift > 0, "it moves")
		t.near((60 + shift) * 0.55, 58 + SafeTop.GAP, 0.001, "its top lands just under the bar")
	end)

	t.test("a big screen is left alone", function()
		t.equal(SafeTop.shift(60, 1.25, 58), 0)
		t.equal(SafeTop.shift(60, 1.1, 58), 0)
	end)

	t.test("no top bar, no shift", function()
		t.equal(SafeTop.shift(60, 0.55, 0), 0)
	end)
end
