--!strict
-- WearSlots: putting things on across slots, one-pieces included.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local WearSlots = require(ReplicatedStorage.Shared.Util.WearSlots)

local function count(map: { [string]: string }): number
	local n = 0
	for _ in map do
		n += 1
	end
	return n
end

return function(t: Spec.T)
	t.test("occupy fills every slot of a one-piece", function()
		local map, off = WearSlots.occupy({}, "suit", { "Top", "Bottom" })
		t.equal(map.Top, "suit")
		t.equal(map.Bottom, "suit")
		t.equal(#off, 0)
	end)

	t.test("occupy takes off a shirt and trousers under coveralls", function()
		local map, off = WearSlots.occupy({ Top = "shirt", Bottom = "trousers", Head = "cap" }, "coveralls", {
			"Top",
			"Bottom",
		})
		t.equal(map.Top, "coveralls")
		t.equal(map.Bottom, "coveralls")
		t.equal(map.Head, "cap", "an unrelated slot stays")
		t.equal(#off, 2)
		t.truthy(table.find(off, "shirt"), "the shirt came off")
		t.truthy(table.find(off, "trousers"), "the trousers came off")
	end)

	t.test("occupy over a one-piece clears all of its slots", function()
		local map, off = WearSlots.occupy({ Top = "coveralls", Bottom = "coveralls" }, "shirt", { "Top" })
		t.equal(map.Top, "shirt")
		t.equal(map.Bottom, nil, "the coveralls came off the legs too")
		t.equal(#off, 1)
		t.equal(off[1], "coveralls")
	end)

	t.test("occupy leaves the map it was given alone", function()
		local before = { Top = "shirt" }
		WearSlots.occupy(before, "coat", { "Top" })
		t.equal(before.Top, "shirt")
	end)

	t.test("release clears every slot", function()
		local map = WearSlots.release({ Top = "suit", Bottom = "suit", Head = "cap" }, "suit")
		t.equal(map.Top, nil)
		t.equal(map.Bottom, nil)
		t.equal(map.Head, "cap")
		t.equal(count(map), 1)
	end)
end
