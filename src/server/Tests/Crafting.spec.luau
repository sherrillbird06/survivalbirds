--!strict
-- Makeshift guns (testers, 2026-12-02: "craft makeshift weapons until you get the good ones"):
-- bench-made from scrap, always Worn and rough, so a found gun is plainly better.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Crafting = require(ReplicatedStorage.Shared.Config.Crafting)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)

return function(t: Spec.T)
	t.test("makeshift guns are bench-made, worn and rough", function()
		for _, id in { "ScrapPistol", "ScrapCarbine" } do
			local recipe = Crafting.get(id)
			t.truthy(recipe ~= nil, `{id} has a recipe`)
			local r = recipe :: Crafting.Recipe
			t.truthy(r.bench, `{id} needs the bench`)
			t.equal(r.rarity, "Worn", id)
			t.equal(r.condition, 0.55, id)
			local template = Items.get(r.output or "")
			t.truthy(template ~= nil and template.kind == "Weapon", `{id} makes a weapon`)
			t.truthy(Weapons.get((template :: any).weaponId) ~= nil, `{id} has a gun to hold`)
		end
	end)

	t.test("the carbine costs more than the pistol", function()
		local pistol = Crafting.get("ScrapPistol") :: Crafting.Recipe
		local carbine = Crafting.get("ScrapCarbine") :: Crafting.Recipe
		t.truthy((carbine.inputs.Scrap or 0) > (pistol.inputs.Scrap or 0))
		t.equal((Items.get("ScrapPistol") :: any).slot, "Sidearm")
		t.equal((Items.get("ScrapCarbine") :: any).slot, "Primary")
	end)
end
