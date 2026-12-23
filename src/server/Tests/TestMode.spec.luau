--!strict
-- The tester kit (Config/TestMode): who gets it, what it offers, and that it's off in the repo.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local TestMode = require(script.Parent.Parent.Config.TestMode)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local Game = require(ReplicatedStorage.Shared.Config.Game)

return function(t: Spec.T)
	t.test("the switch is off in the repo (turn it off before a release)", function()
		t.equal(TestMode.ENABLED, false)
	end)

	t.test("with the switch off nobody is a tester, listed or in Studio", function()
		t.equal(TestMode.allows(TestMode.TESTERS[1], false, false, Areas.UNIVERSE_ID), false)
		t.equal(TestMode.allows(TestMode.TESTERS[1], true, false, Areas.UNIVERSE_ID), false)
	end)

	t.test("with it on: listed ids on live servers, anyone in Studio", function()
		t.equal(TestMode.allows(TestMode.TESTERS[1], false, true, Areas.UNIVERSE_ID), true)
		t.equal(TestMode.allows(1, false, true, Areas.UNIVERSE_ID), false, "a normal player")
		t.equal(TestMode.allows(-1, false, true, Areas.UNIVERSE_ID), false)
		t.equal(TestMode.allows(-1, true, true, 0), true, "a Studio test player")
	end)

	t.test("live, it only works in the Aftergrowth test game", function()
		t.equal(Areas.UNIVERSE_ID, 10774291668)
		t.equal(
			TestMode.allows(TestMode.TESTERS[1], false, true, Areas.UNIVERSE_ID + 1),
			false,
			"another game"
		)
		t.equal(TestMode.allows(TestMode.TESTERS[1], false, true, 0), false)
	end)

	t.test("testers never share the real save", function()
		t.truthy(TestMode.STORE_NAME ~= Game.Data.STORE_NAME)
	end)

	t.test("a bad multiplier can't stop or flood encounters", function()
		t.equal(TestMode.cleanScale(3), 3)
		t.equal(TestMode.cleanScale(0), 1)
		t.equal(TestMode.cleanScale(-4), 1)
		t.equal(TestMode.cleanScale(0 / 0), 1)
		t.equal(TestMode.cleanScale(math.huge), 10)
	end)

	t.test("a normal player near a tester keeps the normal encounter rate", function()
		local at = Vector3.new(100, 0, 100)
		t.equal(TestMode.shared(at, {}), false, "nobody else")
		t.equal(
			TestMode.shared(at, { at + Vector3.new(569, 0, 0) }),
			true,
			"a group could turn up between them"
		)
		t.equal(TestMode.shared(at, { at + Vector3.new(571, 0, 0) }), false)
		t.equal(TestMode.shared(at, { at + Vector3.new(849, 0, 0) }, 850), true, "by a fixed spawn")
	end)

	t.test("the menu has every gun and melee weapon the code defines, each with its ammo", function()
		local listed: { [string]: boolean } = {}
		for _, template in Items.weapons() do
			local def = Weapons.get(template.weaponId or "")
			t.truthy(def, `{template.id} has a weapon`)
			t.truthy(table.find(Items.WEAPON_SLOTS, template.slot or ""), `{template.id} has a slot`)
			if def then
				listed[def.id] = true
				if not def.melee then
					local ammo = Items.ammoFor(def.caliber)
					t.truthy(ammo, `{template.id} has ammo`)
					t.truthy(def.reserveMax > 0, `{template.id} carries spare rounds`)
				end
			end
		end
		for _, def in Weapons.all() do
			t.truthy(listed[def.id], `{def.id} is in the menu`)
		end
		for _, id in
			{
				"K91Rifle",
				"P9Sidearm",
				"R4Carbine",
				"ScrapPistol",
				"ScrapCarbine",
				"ScrapMachete",
				"PipeClub",
				"Knife",
				"Ashbreaker",
			}
		do
			local template = Items.get(id)
			t.truthy(template and table.find(Items.weapons(), template), id)
		end
	end)
end
