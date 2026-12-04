--!strict
-- Masks: which of the owner's six gas masks each rarity wears, its visor frame and its hood.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local Masks = require(ReplicatedStorage.Shared.Config.Masks)

return function(t: Spec.T)
	t.test("every rarity wears its own mask", function()
		local seen: { [string]: boolean } = {}
		for _, rarity in Rarities.LIST do
			local asset = Masks.forRarity(rarity.id).asset
			t.truthy(not seen[asset], `{rarity.id} shares {asset}`)
			seen[asset] = true
		end
		t.equal(#Masks.ASSETS, 6)
		t.equal(Masks.forRarity("Worn").asset, "MaskGM41Shakhta", "the issued kit's GM-41")
		t.equal(Masks.forRarity("Exotic").asset, "MaskPV9Panorama")
		t.equal(Masks.forRarity("Nonsense").asset, "MaskGM41Shakhta", "unknown falls back to Worn")
	end)

	t.test("the visor frame follows the mask", function()
		t.equal(Masks.visorOf("MaskPV9Panorama"), "Panoramic")
		t.equal(Masks.visorOf("MaskPV12Dvoyka"), "Panoramic")
		t.equal(Masks.visorOf("MaskIMPSavan"), "None")
		t.equal(Masks.visorOf("MaskGM41Shakhta"), "Round")
		t.equal(Masks.visorOf("MaskIMPStrannik"), "Round")
		t.equal(Masks.visorOf(nil), "None")
	end)

	t.test("only the IMP masks are hooded", function()
		for _, rarity in Rarities.LIST do
			local mask = Masks.forRarity(rarity.id)
			local imp = string.find(mask.asset, "IMP") ~= nil
			t.equal(mask.hood, imp, mask.asset)
		end
	end)

	t.test("a mask without glass has nothing to fog or wipe", function()
		t.equal(Masks.hasGlass("MaskIMPSavan"), false, "the Savan's shroud")
		t.equal(Masks.hasGlass("MaskGM41Shakhta"), true)
		t.equal(Masks.hasGlass("MaskPV9Panorama"), true)
		t.equal(Masks.hasGlass(nil), false, "no mask model yet")
	end)

	t.test("a mask goes on with the hands", function()
		local at = Masks.SWAP_AT
		t.truthy(
			type(at) == "number" and at >= 0.3 and at <= 0.7,
			`swapped as the hands reach the face ({at})`
		)
	end)
end
