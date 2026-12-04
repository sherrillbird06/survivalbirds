--!strict
-- ClothingMaps: the baked clothes worn on the body parts (docs/superpowers/specs/
-- 2026-12-03-clothing-loading-melee-design.md §1).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local ClothingMaps = require(ReplicatedStorage.Shared.Config.ClothingMaps)
local Appearance = require(ReplicatedStorage.Shared.Config.Appearance)
local Items = require(ReplicatedStorage.Shared.Config.Items)

local ARMS = { "LeftUpperArm", "LeftLowerArm", "RightUpperArm", "RightLowerArm" }
local LEGS = { "LeftUpperLeg", "LeftLowerLeg", "RightUpperLeg", "RightLowerLeg" }

return function(t: Spec.T)
	t.test("each body part reads its own atlas", function()
		t.equal(ClothingMaps.atlasOf("UpperTorso"), "Torso")
		t.equal(ClothingMaps.atlasOf("LowerTorso"), "Torso")
		t.equal(ClothingMaps.atlasOf("LeftHand"), "LeftArm")
		t.equal(ClothingMaps.atlasOf("RightLowerArm"), "RightArm")
		t.equal(ClothingMaps.atlasOf("RightFoot"), "RightLeg")
		t.equal(ClothingMaps.atlasOf("Head"), nil, "the head wears no baked cloth")
	end)

	t.test("a jacket covers the upper torso and the arms, trousers the lower torso and the legs", function()
		local top = ClothingMaps.layers({ "Telogreika" })
		t.truthy(top.UpperTorso ~= nil, "upper torso")
		for _, part in ARMS do
			t.truthy(top[part] ~= nil, part)
		end
		for _, part in LEGS do
			t.equal(top[part], nil, `a jacket alone leaves {part} bare`)
		end
		local bottom = ClothingMaps.layers({ "PaddedTrousers" })
		t.truthy(bottom.LowerTorso ~= nil, "lower torso")
		t.equal(bottom.UpperTorso, nil, "trousers alone leave the chest bare")
		for _, part in LEGS do
			t.truthy(bottom[part] ~= nil, part)
		end
	end)

	t.test("a jacket worn over trousers is the outer layer where both reach", function()
		local both = ClothingMaps.layers({ "PaddedTrousers", "Telogreika" })
		local hips = both.LowerTorso
		t.truthy(hips ~= nil, "the hips are covered")
		t.equal(#(hips or {}), 2)
		t.equal((hips or {})[1], "PaddedTrousers", "trousers underneath")
		t.equal((hips or {})[2], "Telogreika", "the jacket over them")
		t.equal(#(both.LeftUpperLeg or {}), 1)
		t.equal(#(both.UpperTorso or {}), 1)
	end)

	t.test("unknown garments and a garment listed twice add nothing", function()
		local layers = ClothingMaps.layers({ "Telogreika", "NoSuchCoat", "Telogreika" })
		t.equal(#(layers.UpperTorso or {}), 1)
	end)

	t.test("every garment covers parts that have an atlas", function()
		for id, garment in ClothingMaps.GARMENTS do
			t.truthy(#garment.covers > 0, id)
			for _, part in garment.covers do
				t.truthy(ClothingMaps.atlasOf(part) ~= nil, `{id}: {part}`)
			end
		end
	end)

	t.test("trousers carry the boots: they reach the feet", function()
		for _, id in { "PaddedTrousers", "CargoKhaki", "RagsPants" } do
			local bottom = ClothingMaps.layers({ id })
			t.truthy(bottom.LeftFoot ~= nil and bottom.RightFoot ~= nil, id)
		end
	end)

	t.test("every clothing item's jacket and trousers are baked", function()
		for _, item in Items.ofKind("Clothing") do
			local look = (item :: any).look
			if look then
				for _, slot in { "jacket", "pants" } do
					local style = look[slot]
					if style then
						t.truthy(ClothingMaps.garmentFor(style) ~= nil, `{item.id}: {slot} {style}`)
					end
				end
			end
		end
	end)

	t.test("every mapped style is a real appearance style and a known garment", function()
		for style, garment in ClothingMaps.BY_STYLE do
			t.truthy(ClothingMaps.GARMENTS[garment] ~= nil, `{style} -> {garment}`)
			local found = Appearance.style("jacket", style)
				or Appearance.style("coat", style)
				or Appearance.style("pants", style)
			t.truthy(found ~= nil, `{style} is an appearance style`)
		end
		t.equal(ClothingMaps.garmentFor("QuiltedOlive"), "Telogreika")
		t.equal(ClothingMaps.garmentFor(nil), nil)
	end)
end
