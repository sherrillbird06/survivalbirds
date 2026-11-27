--!strict
-- Outfit: what an NPC wears, picked slot by slot from its faction's `wear`.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Outfit = require(ReplicatedStorage.Shared.Util.Outfit)

return function(t: Spec.T)
	t.test("pick never fills a slot twice", function()
		local wear: Outfit.Wear = {
			Head = { chance = 0.6, ids = { "Helmet_Steel", "Beanie_Olive" } },
			Top = { chance = 0.5, ids = { "FieldShirt" } },
			Outerwear = { chance = 0.5, ids = { "Greatcoat", "OZK", "Hazmat" } },
			Bottom = { chance = 0.7, ids = { "Trousers_Field", "Trousers_Work" } },
		}
		local rng = Random.new(11)
		for _ = 1, 200 do
			local picks = Outfit.pick(wear, rng)
			local seen: { [string]: boolean } = {}
			for slot, itemId in picks do
				local template = Items.get(itemId) :: Items.ItemTemplate
				local slots = Items.slotsOf(template)
				t.truthy(table.find(slots, slot) ~= nil, `{itemId} isn't worn in {slot}`)
				if not seen[itemId] then
					seen[itemId] = true
					for _, covered in slots do
						t.equal(picks[covered], itemId, `{itemId} fills {covered}`)
					end
				end
			end
		end
	end)

	t.test("a one-piece blocks the slots it covers", function()
		local rng = Random.new(5)
		for _ = 1, 200 do
			local suit = Outfit.pick({
				Outerwear = { chance = 1, ids = { "OZK" } },
				Bottom = { chance = 1, ids = { "Trousers_Work" } },
			}, rng)
			t.equal(suit.Outerwear, "OZK")
			t.equal(suit.Bottom, "OZK", "the suit's trousers, not a second pair")
			local capped = Outfit.pick({
				Head = { chance = 1, ids = { "Beanie_Olive" } },
				Outerwear = { chance = 1, ids = { "Hazmat" } },
			}, rng)
			t.equal(capped.Head, "Beanie_Olive")
			t.equal(capped.Outerwear, nil, "the hazmat suit needs the head free")
		end
	end)

	t.test("a worn piece keeps its faction rarity", function()
		local wear: Outfit.Wear = {
			Mask = { chance = 1, ids = { "Gear_Lantern_Mask" }, rarities = { "HighEnd" } },
			Top = { chance = 1, ids = { "FieldShirt" } },
		}
		local rng = Random.new(3)
		local dressed = Outfit.dressed(Outfit.pick(wear, rng), wear, rng)
		t.equal(dressed.Mask.item, "Gear_Lantern_Mask")
		t.equal(dressed.Mask.rarity, "HighEnd")
		t.equal(dressed.Top.item, "FieldShirt")
		-- no rarity recorded: it rolls its rarity when it drops, as clothing always has
		t.equal(dressed.Top.rarity, nil, "a slot without rarities has none")
	end)

	t.test("a masked NPC wears its rarity's mask model", function()
		t.equal(
			Outfit.maskModel({ Mask = { item = "Gear_Ridgeback_Mask", rarity = "HighEnd" } }),
			"MaskPV12Dvoyka"
		)
		t.equal(Outfit.maskModel({ Top = { item = "FieldShirt" } }), nil, "no gas mask, no model")
		t.equal(
			Outfit.maskModel({ Mask = { item = "Gear_Lantern_Mask" } }),
			"MaskGM41SBokovoy",
			"no rarity: the Standard mask, as its look is dressed"
		)
	end)

	t.test("a one-piece has one rarity", function()
		local wear: Outfit.Wear = {
			Outerwear = { chance = 1, ids = { "OZK" }, rarities = { "Worn", "Superior", "Exotic" } },
			Bottom = { chance = 0, ids = { "Trousers_Work" }, rarities = { "Standard" } },
		}
		local rng = Random.new(9)
		local seen: { [string]: boolean } = {}
		for _ = 1, 100 do
			local dressed = Outfit.dressed(Outfit.pick(wear, rng), wear, rng)
			t.equal(dressed.Bottom.item, "OZK")
			t.equal(dressed.Bottom.rarity, dressed.Outerwear.rarity, "the suit's trousers are the suit's")
			local rarity = dressed.Outerwear.rarity
			t.truthy(rarity ~= nil and rarity ~= "Standard", "the suit's rarity comes from its own entry")
			seen[rarity or "none"] = true
		end
		t.truthy(seen.Worn and seen.Superior and seen.Exotic, "each listed rarity turns up")
	end)
end
