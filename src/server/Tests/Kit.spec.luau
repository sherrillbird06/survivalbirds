--!strict
-- Kit: the issued kit is handed out only when one is due (a new survivor, or after a death), and
-- then only the pieces that are missing.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Types = require(ReplicatedStorage.Shared.Types)
local Wearables = require(ReplicatedStorage.Shared.Config.Wearables)
local Kit = require(ReplicatedStorage.Shared.Util.Kit)

local function issued(itemId: string): Types.ItemInstance
	return { id = itemId, itemId = itemId, rarity = "Worn", level = 0, rolls = {}, issued = true }
end

return function(t: Spec.T)
	t.test("no kit while none is due", function()
		t.equal(#Kit.toGrant({}, false, Wearables.KIT), 0, "a rejoin with the filter burnt gets nothing")
	end)

	t.test("a due kit hands out only what's missing", function()
		local grant = Kit.toGrant({ issued("Shirt_Worn") }, true, Wearables.KIT)
		t.equal(#grant, #Wearables.KIT - 1)
		for _, entry in grant do
			t.truthy(entry.item ~= "Shirt_Worn", "the shirt isn't handed out twice")
		end
	end)

	t.test("a found piece doesn't stand in for an issued one", function()
		local found: Types.ItemInstance =
			{ id = "f", itemId = "Filter", rarity = "Standard", level = 0, rolls = {}, count = 3 }
		local grant = Kit.toGrant({ found }, true, Wearables.KIT)
		t.equal(#grant, #Wearables.KIT)
	end)
end
