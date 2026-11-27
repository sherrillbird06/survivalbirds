--!strict
-- GearLooks: what worn items put on the body, outer layers over inner ones.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local GearLooks = require(ReplicatedStorage.Shared.Config.GearLooks)

local function piece(id: string, itemId: string, rarity: string?): GearLooks.WornPiece
	return { id = id, template = Items.get(itemId) :: Items.ItemTemplate, rarity = rarity or "Standard" }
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

	t.test("the mask follows its rarity", function()
		t.equal(
			GearLooks.dress({ Mask = piece("m", "Gear_Lantern_Mask", "Worn") }).gasMask,
			"MaskGM41ShakhtaBaked"
		)
		t.equal(
			GearLooks.dress({ Mask = piece("m", "Gear_Lantern_Mask", "Exotic") }).gasMask,
			"MaskPV9PanoramaBaked"
		)
	end)

	t.test("a gas mask hides the face pieces under it", function()
		local bare = GearLooks.dress({ Face = piece("b", "Balaclava") })
		t.equal(bare.faceCover, "KnitBalaclavaBlack", "without a mask the balaclava shows")
		local masked = GearLooks.dress({
			Face = piece("b", "Balaclava"),
			Mask = piece("m", "Gear_Lantern_Mask", "Worn"),
		})
		-- "None", not left out: an NPC's look has its outfit's face cover to take off too
		t.equal(masked.faceCover, "None")
		t.equal(masked.eyewear, "None")
		t.equal(masked.gasMask, "MaskGM41ShakhtaBaked")
	end)
end
