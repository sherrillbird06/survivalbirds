--!strict
-- Build.streamWhole: the Suburbs' map models stream whole (docs/superpowers/plans/
-- 2026-12-16-suburbs-frame-time.md). A Default-mode model reaches every client as an empty shell
-- wherever its parts are; the Suburbs held 82,426 of them, the biggest cost in its frame.

local ServerScriptService = game:GetService("ServerScriptService")
local Spec = require(script.Parent.Spec)
local Build = require(ServerScriptService.Server.Services.MapService.Build)

local function model(parent: Instance, name: string, mode: Enum.ModelStreamingMode?): Model
	local m = Instance.new("Model")
	m.Name = name
	if mode then
		m.ModelStreamingMode = mode
	end
	local p = Instance.new("Part")
	p.Anchored = true
	p.Parent = m
	m.Parent = parent
	return m
end

return function(t: Spec.T)
	t.test("every default model under the map streams whole; the map and set modes stay", function()
		local map = Instance.new("Model")
		map.Name = "Map"
		local district = Instance.new("Folder")
		district.Parent = map
		local house = model(district, "House")
		local bush = model(house, "BushLow")
		local fence = model(district, "FenceBoard")
		local kept = model(district, "Zone", Enum.ModelStreamingMode.Persistent)
		local mine = model(district, "Mine", Enum.ModelStreamingMode.PersistentPerPlayer)
		local changed = Build.streamWhole(map)
		t.equal(changed, 3, "the house, its bush and the fence")
		for _, m in { house, bush, fence } do
			t.equal(m.ModelStreamingMode, Enum.ModelStreamingMode.Atomic, m.Name)
		end
		t.equal(kept.ModelStreamingMode, Enum.ModelStreamingMode.Persistent, "a persistent model")
		t.equal(mine.ModelStreamingMode, Enum.ModelStreamingMode.PersistentPerPlayer, "a per-player one")
		t.equal(
			map.ModelStreamingMode,
			Enum.ModelStreamingMode.Default,
			"the map itself never streams as one"
		)
		map:Destroy()
	end)

	t.test("only the Suburbs streams whole until the owner says the rest", function()
		t.equal(Build.WHOLE.Suburbs, true)
		t.equal(Build.WHOLE.North, nil)
		t.equal(Build.WHOLE.SouthEast, nil)
	end)
end
