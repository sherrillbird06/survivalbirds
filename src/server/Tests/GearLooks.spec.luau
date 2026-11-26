--!strict
-- GearLooks: what worn items put on the body, outer layers over inner ones.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local GearLooks = require(ReplicatedStorage.Shared.Config.GearLooks)

local function piece(id: string, itemId: string): GearLooks.WornPiece
	return { id = id, template = Items.get(itemId) :: Items.ItemTemplate, rarity = "Standard" }
end

return function(t: Spec.T)
	t.test("outerwear dresses over the top", function()
		local look = GearLooks.dress({ Top = piece("a", "Shirt_Worn"), Outerwear = piece("b", "Telogreika") })
		t.equal(look.jacket, "QuiltedOlive")
	end)

	t.test("a one-piece that fills the head dresses over the top", function()
		local hazmat = piece("b", "Hazmat")
		local look = GearLooks.dress({
			Top = piece("a", "Shirt_Worn"),
			Head = hazmat,
			Outerwear = hazmat,
			Bottom = hazmat,
		})
		t.equal(look.jacket, "Hazmat")
		t.equal(look.pants, "HazmatPants")
		t.equal(look.headwear, "HoodUpOlive")
	end)
end
