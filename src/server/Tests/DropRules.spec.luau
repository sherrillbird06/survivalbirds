--!strict
-- DropRules: what a player may put on the ground for others, or trade to them. Only crafting
-- materials (owner, 2026-12-22); every other class of item is refused, and so is any class added
-- later.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Crafting = require(ReplicatedStorage.Shared.Config.Crafting)
local DropRules = require(ReplicatedStorage.Shared.Util.DropRules)

local KINDS: { Items.Kind } = { "Weapon", "Gear", "Clothing", "Ammo", "Material", "Consumable", "Quest" }

local function refused(t: Spec.T, itemId: string, kind: string)
	local template = Items.get(itemId)
	t.equal(template and template.kind, kind, `{itemId} is still what this case is about`)
	t.equal(DropRules.isDroppable(template), false, itemId)
	t.truthy(DropRules.refusal({ itemId = itemId }, false), `{itemId} is refused with a reason`)
end

local function allRefused(t: Spec.T, kind: Items.Kind)
	local list = Items.ofKind(kind)
	t.truthy(#list > 0, `there are {kind} items to check`)
	for _, template in list do
		t.equal(DropRules.isDroppable(template), false, template.id)
	end
end

return function(t: Spec.T)
	t.test("crafting materials can be dropped", function()
		for _, itemId in { "Scrap", "Cloth", "Chemicals", "Electronics" } do
			t.equal(DropRules.isDroppable(Items.get(itemId)), true, itemId)
			t.equal(DropRules.refusal({ itemId = itemId }, false), nil, itemId)
		end
	end)

	t.test("every material a recipe takes can be dropped", function()
		for _, recipe in Crafting.RECIPES do
			for itemId in recipe.inputs do
				local template = Items.get(itemId)
				if template and template.kind == "Material" then
					t.equal(DropRules.isDroppable(template), true, itemId)
				end
			end
		end
	end)

	t.test("weapons are refused", function()
		allRefused(t, "Weapon")
		refused(t, "R4Carbine", "Weapon")
		refused(t, "Knife", "Weapon")
		refused(t, "ScrapPistol", "Weapon") -- made at the bench, but still a gun
		refused(t, "Ashbreaker", "Weapon")
	end)

	t.test("gear is refused", function()
		allRefused(t, "Gear")
	end)

	t.test("clothing is refused", function()
		allRefused(t, "Clothing")
	end)

	t.test("ammo is refused", function()
		allRefused(t, "Ammo")
	end)

	t.test("consumables are refused", function()
		allRefused(t, "Consumable")
	end)

	t.test("quest items are refused", function()
		allRefused(t, "Quest")
	end)

	t.test("materials nothing is crafted from are refused", function()
		refused(t, "BunkerKeycard", "Material")
		refused(t, "Valuables", "Material")
	end)

	t.test("a schematic is refused, as is any kind nobody has allowed", function()
		local scrap = Items.get("Scrap") :: Items.ItemTemplate
		local schematic: any = table.clone(scrap) -- even with a real material's id
		schematic.kind = "Schematic"
		t.equal(DropRules.isDroppable(schematic), false)
	end)

	t.test("an item with no template is refused", function()
		t.equal(DropRules.isDroppable(nil), false)
		t.truthy(DropRules.refusal({ itemId = "NoSuchItem" }, false))
	end)

	t.test("issued kit and worn items are refused whatever they are", function()
		t.truthy(DropRules.refusal({ itemId = "Scrap", issued = true }, false), "issued")
		t.truthy(DropRules.refusal({ itemId = "Scrap" }, true), "worn")
	end)

	t.test("a trade between players takes exactly what a drop takes", function()
		for _, kind in KINDS do
			for _, template in Items.ofKind(kind :: Items.Kind) do
				local refusal = DropRules.tradeRefusal({ itemId = template.id }, false)
				t.equal(refusal == nil, DropRules.isDroppable(template), template.id)
			end
		end
		for _, itemId in { "Scrap", "Cloth", "Chemicals", "Electronics" } do
			t.equal(DropRules.tradeRefusal({ itemId = itemId }, false), nil, itemId)
		end
		-- made at the bench or one of a kind, so not in Items.ofKind
		for _, itemId in { "ScrapPistol", "ScrapCarbine", "PipeClub", "Ashbreaker", "NoSuchItem" } do
			t.truthy(DropRules.tradeRefusal({ itemId = itemId }, false), itemId)
		end
	end)

	t.test("issued kit and worn items can't be traded whatever they are", function()
		t.truthy(DropRules.tradeRefusal({ itemId = "Scrap", issued = true }, false), "issued")
		t.truthy(DropRules.tradeRefusal({ itemId = "Scrap" }, true), "worn")
	end)

	t.test("a drop request is one item id and nothing else", function()
		t.equal(DropRules.request("abc-123"), "abc-123")
		t.equal(DropRules.request(string.rep("a", 64)), string.rep("a", 64))
		t.equal(DropRules.request(string.rep("a", 65)), nil, "too long")
		t.equal(DropRules.request(""), nil, "empty")
		t.equal(DropRules.request("\255\254"), nil, "not text")
		t.equal(DropRules.request(nil), nil, "nothing")
		t.equal(DropRules.request(0 / 0), nil, "a number")
		t.equal(DropRules.request(true), nil, "a boolean")
		t.equal(DropRules.request({ itemId = "abc" }), nil, "a table")
		t.equal(DropRules.request(workspace), nil, "an instance")
	end)
end
