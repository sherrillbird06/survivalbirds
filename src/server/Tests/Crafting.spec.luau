--!strict
-- Makeshift guns (testers, 2026-12-02: "craft makeshift weapons until you get the good ones"):
-- bench-made from scrap, always Worn and rough, so a found gun is plainly better.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Crafting = require(ReplicatedStorage.Shared.Config.Crafting)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local Upkeep = require(ReplicatedStorage.Shared.Config.Upkeep)

return function(t: Spec.T)
	-- owner, 2026-12-22: ammo comes from raids and traders only
	t.test("no recipe makes ammo", function()
		for _, recipe in Crafting.RECIPES do
			local output = if recipe.output then Items.get(recipe.output) else nil
			t.truthy(output == nil or output.kind ~= "Ammo", `{recipe.id} doesn't make ammo`)
		end
		for _, template in Items.ofKind("Ammo") do
			t.equal(Crafting.get(template.id), nil, template.id)
		end
		t.truthy(Crafting.get("Filter") ~= nil, "filters are still made")
	end)

	t.test("makeshift guns are bench-made, worn and rough", function()
		for _, id in { "ScrapPistol", "ScrapCarbine" } do
			local recipe = Crafting.get(id)
			t.truthy(recipe ~= nil, `{id} has a recipe`)
			local r = recipe :: Crafting.Recipe
			t.truthy(r.bench, `{id} needs the bench`)
			t.equal(r.rarity, "Worn", id)
			t.equal(r.condition, 0.3, id)
			t.truthy(Upkeep.jamChance(r.condition :: number) > 0.02, `{id} jams from the first mag`)
			local template = Items.get(r.output or "")
			t.truthy(template ~= nil and template.kind == "Weapon", `{id} makes a weapon`)
			t.truthy(Weapons.get((template :: any).weaponId) ~= nil, `{id} has a gun to hold`)
		end
	end)

	t.test("cleaning a makeshift gun never makes it a good one", function()
		for _, id in { "ScrapPistol", "ScrapCarbine" } do
			local ceiling = Upkeep.ceiling(Items.get(id) :: any)
			t.equal(ceiling, 0.4, id)
			t.truthy(Upkeep.jamChance(ceiling) > 0, `{id} still jams at its best`)
		end
		t.equal(Upkeep.ceiling(Items.get("P9Sidearm") :: any), 1, "a found gun cleans up like new")
	end)

	t.test("cleaning and the bench never make a gun worse", function()
		t.equal(Upkeep.cleaned(0.55, 0.45, 0.4), 0.55, "a gun above its best stays where it is")
		t.equal(Upkeep.cleaned(0.3, 0.45, 0.4), 0.4, "a makeshift gun cleans up to its best")
		t.equal(Upkeep.cleaned(0.3, 0.45, 1), 0.75, "a found gun by the oil's worth")
		t.equal(Upkeep.serviced(0.55, 0.4), 0.55, "the bench doesn't knock it down either")
		t.equal(Upkeep.serviced(0.2, 0.4), 0.4)
		t.equal(Upkeep.serviced(0.2, 1), 1, "a found gun comes out new")
	end)

	t.test("the carbine costs more than the pistol", function()
		local pistol = Crafting.get("ScrapPistol") :: Crafting.Recipe
		local carbine = Crafting.get("ScrapCarbine") :: Crafting.Recipe
		t.truthy((carbine.inputs.Scrap or 0) > (pistol.inputs.Scrap or 0))
		t.equal((Items.get("ScrapPistol") :: any).slot, "Sidearm")
		t.equal((Items.get("ScrapCarbine") :: any).slot, "Primary")
	end)
end
