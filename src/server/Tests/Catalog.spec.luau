--!strict
-- The clothing catalog: every template is wearable, rolls known effects, is found somewhere, and
-- dresses the body in styles that exist.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local LootTables = require(ReplicatedStorage.Shared.Config.LootTables)
local Appearance = require(ReplicatedStorage.Shared.Config.Appearance)

local STATS = { armor = true, radResist = true, concealment = true, carry = true }

return function(t: Spec.T)
	t.test("every clothing template is valid", function()
		local clothing = Items.ofKind("Clothing")
		t.truthy(#clothing >= 25, `a catalog, not a handful ({#clothing})`)
		for _, template in clothing do
			local id = template.id
			t.truthy(template.slot ~= nil and table.find(Items.WEAR_SLOTS, template.slot) ~= nil, `{id} slot`)
			local slots = Items.slotsOf(template)
			t.truthy(table.find(slots, template.slot :: string) ~= nil, `{id} slots include its slot`)
			for _, slot in slots do
				t.truthy(table.find(Items.WEAR_SLOTS, slot) ~= nil, `{id} slot {slot}`)
			end
			local effects: { Items.Effect } = template.effects or {}
			for _, effect in effects do
				t.truthy(STATS[effect.stat] == true, `{id} effect {effect.stat}`)
				t.truthy(effect.min <= effect.max, `{id} {effect.stat} range`)
			end
			t.truthy(template.pool ~= nil, `{id} pool`)
			t.truthy(template.look ~= nil, `{id} look`)
			local look: { [string]: string } = template.look or {}
			for key, style in look do
				t.truthy(Appearance.style(key, style) ~= nil, `{id} look {key}={style}`)
			end
		end
	end)

	t.test("every pool used by a loot table has items", function()
		local used = 0
		for _, tableId in LootTables.ids() do
			local lootTable = LootTables.get(tableId) :: LootTables.LootTable
			for _, entry in lootTable.entries do
				local pool = string.match(entry.item, "^Clothing:(.+)$")
				if pool then
					used += 1
					t.truthy(#Items.clothingIn(pool) > 0, `{tableId} names pool {pool}`)
				end
			end
		end
		t.truthy(used >= 6, `clothing is found in loot ({used} entries)`)
	end)
end
