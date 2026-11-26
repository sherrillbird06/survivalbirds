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
end
