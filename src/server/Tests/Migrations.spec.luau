--!strict
-- Profile migrations: v3 drops the customizer's picks and records what each survivor has seen.

local Spec = require(script.Parent.Spec)

-- `require` caches by instance: a fresh copy tests the module as it is now
local Migrations =
	require((script.Parent.Parent.Services.DataService.Migrations :: ModuleScript):Clone()) :: any

local function sortedKeys(map: { [string]: any }?): string
	local keys = {}
	local entries: { [string]: any } = map or {}
	for key in entries do
		table.insert(keys, key)
	end
	table.sort(keys)
	return table.concat(keys, ",")
end

return function(t: Spec.T)
	t.test("a v2 profile loses its picked look and has seen what it owns", function()
		local data: { [string]: any } = {
			version = 2,
			characters = {
				{ appearance = { jacket = "Hoodie", skin = 4 }, equipped = { Top = "a" }, created = false },
			},
			inventory = { { id = "a", itemId = "Shirt_Worn" }, { id = "b", itemId = "Filter", count = 2 } },
			stash = { { id = "c", itemId = "P9Sidearm" }, { id = "d", itemId = "Filter" } },
		}
		t.equal(Migrations.run(data), true)
		t.equal(data.version, 3)
		t.equal(next(data.characters[1].appearance), nil, "appearance empty")
		t.equal(data.characters[1].created, true)
		t.equal(data.characters[1].equipped.Top, "a", "what's worn stays worn")
		t.equal(sortedKeys(data.seen), "Filter,P9Sidearm,Shirt_Worn")
	end)

	t.test("a fresh v1 profile reaches v3 having seen nothing", function()
		local data: { [string]: any } = {}
		t.equal(Migrations.run(data), true)
		t.equal(data.version, 3)
		t.equal(next(data.characters[1].appearance), nil, "appearance empty")
		t.equal(data.characters[1].created, true)
		t.equal(sortedKeys(data.seen), "")
	end)
end
