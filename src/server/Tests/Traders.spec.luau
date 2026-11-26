--!strict
-- Traders: found clothing sells like gear, by rarity.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Traders = require(ReplicatedStorage.Shared.Config.Traders)

return function(t: Spec.T)
	t.test("found clothing sells by rarity", function()
		local worn = Traders.sellPrice("Greatcoat", "Clothing", "Worn", 1)
		local high = Traders.sellPrice("Greatcoat", "Clothing", "HighEnd", 1)
		t.truthy(worn ~= nil and worn > 0, "a trader takes it")
		t.truthy(high ~= nil and worn ~= nil and high > worn, "rarer pays more")
	end)
end
