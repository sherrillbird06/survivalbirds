--!strict
-- Items: the wear slots and clothing lookups.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)

return function(t: Spec.T)
	t.test("slotsOf defaults to the single slot", function()
		local pistol = Items.get("P9Sidearm")
		t.truthy(pistol, "P9Sidearm exists")
		local slots = Items.slotsOf(pistol :: Items.ItemTemplate)
		t.equal(#slots, 1)
		t.equal(slots[1], "Sidearm")
	end)

	t.test("slotsOf returns every slot of a one-piece", function()
		local coveralls: Items.ItemTemplate = {
			id = "TestCoveralls",
			displayName = "Test coveralls",
			kind = "Clothing",
			description = "",
			icon = "CVR",
			weight = 1,
			slot = "Top",
			slots = { "Top", "Bottom" },
		}
		local slots = Items.slotsOf(coveralls)
		t.equal(#slots, 2)
		t.equal(slots[1], "Top")
		t.equal(slots[2], "Bottom")
	end)

	t.test("the guns take the owner's rounds, and every gun has a round in the game", function()
		local want: { [string]: { caliber: string, mag: number } } = {
			P9Sidearm = { caliber = "9x18mm", mag = 9 }, -- a Makarov PM
			R4Carbine = { caliber = "5.45x39mm", mag = 30 }, -- an AKS-74U
			K91Rifle = { caliber = "7.62x54mmR", mag = 5 }, -- a Mosin
		}
		for id, gun in want do
			local def = Weapons.get(id) :: Weapons.WeaponDef
			t.equal(def.caliber, gun.caliber, id)
			t.equal(def.magSize, gun.mag, id)
		end
		for _, def in Weapons.all() do
			if not def.melee then
				t.truthy(Items.ammoFor(def.caliber), `{def.id} has rounds`)
			end
		end
	end)

	t.test("clothingIn filters by pool", function()
		local civilian = Items.clothingIn("Civilian")
		t.truthy(#civilian > 0, "the worn shirt and trousers are civilian")
		for _, template in civilian do
			t.equal(template.kind, "Clothing", template.id)
			t.equal(template.pool, "Civilian", template.id)
		end
		t.equal(#Items.clothingIn("NoSuchPool"), 0)
	end)

	t.test("WEAR_SLOTS has eleven entries", function()
		t.equal(#Items.WEAR_SLOTS, 11)
		for _, slot in Items.WEAR_SLOTS do
			t.truthy(Items.SLOT_NAMES[slot], `{slot} has a display name`)
		end
		t.equal(Items.SLOT_NAMES.Mask, "Gas mask")
		t.equal(Items.SLOT_NAMES.Chest, "Vest")
		t.equal(Items.SLOT_NAMES.Holster, "Belt")
		t.equal(Items.SLOT_NAMES.Backpack, "Pack")
	end)
end
