--!strict
-- The Suburbs houses' furniture is drawn only near the camera (docs/superpowers/plans/
-- 2026-12-17-suburbs-house-drawing.md): the range with its two-way margin, which meshes count
-- as furniture, and the bake tag that lets clients find the houses.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Spec = require(script.Parent.Spec)
local Build = require(ServerScriptService.Server.Services.MapService.Build)
local Config = require(ReplicatedStorage.Shared.Config.HouseInteriors)
local HouseInteriors = require(ReplicatedStorage.Shared.Util.HouseInteriors)

local function mesh(parent: Instance, name: string): MeshPart
	local part = Instance.new("MeshPart")
	part.Name = name
	part.Parent = parent
	return part
end

local function house(parent: Instance, kind: string?): Model
	local model = Instance.new("Model")
	model.Name = "House"
	if kind then
		model:SetAttribute("Kind", kind)
	end
	model.Parent = parent
	return model
end

return function(t: Spec.T)
	t.test("furniture shows near, hides far, with a margin so it doesn't flicker", function()
		t.equal(Config.SHOW, 100, "shown inside 100 studs")
		t.equal(Config.HIDE, 120, "hidden past 120 studs")
		t.equal(HouseInteriors.visible(0, true), true, "inside the house")
		t.equal(HouseInteriors.visible(100, true), true, "at the show range")
		t.equal(HouseInteriors.visible(119, true), true, "shown stays shown to the hide range")
		t.equal(HouseInteriors.visible(121, true), false, "past the hide range")
		t.equal(HouseInteriors.visible(101, false), false, "hidden stays hidden to the show range")
		t.equal(HouseInteriors.visible(99, false), true, "inside the show range")
		t.equal(HouseInteriors.visible(0, false), true, "teleported inside")
	end)

	t.test("only the house's own furniture meshes are picked", function()
		local folder = Instance.new("Folder")
		local model = house(folder, "TownRender")
		local furn = mesh(model, "Furn")
		local mattress = mesh(model, "Mattress")
		mesh(model, "Render") -- the walls
		mesh(model, "Room") -- the rooms' dark box: hiding it lets you see through the windows
		mesh(model, "Cloth") -- curtains, seen from the street
		local yard = Instance.new("Model")
		yard.Parent = model
		mesh(yard, "Box") -- a yard prop that happens to share a name
		local collider = Instance.new("Part")
		collider.Name = "Furn"
		collider.Parent = model
		local picked = HouseInteriors.parts(model)
		t.equal(#picked, 2, "Furn and Mattress")
		t.truthy(table.find(picked, furn), "Furn")
		t.truthy(table.find(picked, mattress), "Mattress")
		folder:Destroy()
	end)

	t.test("no wall, room or exterior mesh is ever called furniture", function()
		for _, name in
			{ "Render", "Clapboard", "Trim", "Door", "Glass", "Room", "WallA", "WallB", "Floor", "Ceiling" }
		do
			t.equal(Config.NAMES[name], nil, name)
		end
		for _, name in { "PaintWhite", "Inside", "Cloth", "Shingles", "IvyLeaf", "Steel", "Dark" } do
			t.equal(Config.NAMES[name], nil, name)
		end
	end)

	t.test("the bake tags every house with a kind, nothing else", function()
		local map = Instance.new("Model")
		local district = Instance.new("Folder")
		district.Parent = map
		local a = house(district, "TownRender")
		local b = house(district, "TownTerraceRuin")
		local bare = house(district, nil)
		local yard = Instance.new("Model")
		yard.Name = "YardShed"
		yard.Parent = a
		t.equal(Build.tagHouses(map), 2, "two houses")
		t.equal(a:HasTag(Config.TAG), true, "a house")
		t.equal(b:HasTag(Config.TAG), true, "a ruin")
		t.equal(bare:HasTag(Config.TAG), false, "a model only named House")
		t.equal(yard:HasTag(Config.TAG), false, "its yard")
		map:Destroy()
	end)

	t.test("the bake draws a house's foliage at Performance and its furniture without shadows", function()
		local map = Instance.new("Model")
		local model = house(map, "TownRender")
		local ivy = mesh(model, "IvyLeaf")
		local furn = mesh(model, "Furn")
		local walls = mesh(model, "Render")
		local bush = Instance.new("Model")
		bush.Name = "BushA"
		bush.Parent = model
		local leaf = mesh(bush, "Leaf")
		local shed = Instance.new("Model")
		shed.Name = "YardShed"
		shed.Parent = model
		local plank = mesh(shed, "Plank")
		local loose = Instance.new("Model") -- a bush outside any house
		loose.Name = "BushA"
		loose.Parent = map
		local wild = mesh(loose, "Leaf")
		local foliage, furniture = Build.lightenHouse(model)
		t.equal(foliage, 2, "the ivy and the bush leaf")
		t.equal(furniture, 1, "the furniture")
		local Performance, Automatic = Enum.RenderFidelity.Performance, Enum.RenderFidelity.Automatic
		t.equal(ivy.RenderFidelity, Performance, "house ivy")
		t.equal(leaf.RenderFidelity, Performance, "yard bush")
		t.equal(furn.CastShadow, false, "furniture shadow")
		t.equal(walls.RenderFidelity, Automatic, "walls keep their detail")
		t.equal(walls.CastShadow, true, "walls keep their shadow")
		t.equal(ivy.CastShadow, true, "ivy keeps its shadow")
		t.equal(plank.RenderFidelity, Automatic, "the shed keeps its detail")
		t.equal(furn.RenderFidelity, Automatic, "furniture keeps its detail")
		t.equal(wild.RenderFidelity, Automatic, "a bush outside a house is not this step's")
		local other = house(map, "TownTerrace")
		local stem = mesh(other, "IvyStem")
		local hedge = Instance.new("Model")
		hedge.Name = "YardHedge"
		hedge.Parent = other
		local core = mesh(hedge, "HedgeCore")
		core.CanCollide = true
		Build.tagHouses(map)
		t.equal(stem.RenderFidelity, Performance, "tagging a house lightens it")
		t.equal(core.RenderFidelity, Performance, "the hedge too")
		t.equal(core.CanCollide, true, "the hedge keeps its collider")
		t.equal(wild.RenderFidelity, Automatic, "tagging the map leaves it alone too")
		map:Destroy()
	end)

	t.test("foliage names are plants only", function()
		for _, name in { "IvyLeaf", "IvyStem" } do
			t.equal(Config.FOLIAGE[name], true, name)
		end
		for _, name in { "BushA", "BushB", "BushLow", "YardHedge" } do
			t.equal(Config.YARD_FOLIAGE[name], true, name)
		end
		for _, name in { "Render", "Room", "Glass", "Door", "Furn" } do
			t.equal(Config.FOLIAGE[name], nil, name)
		end
		for _, name in { "YardShed", "YardPool", "SnagA", "RockA" } do
			t.equal(Config.YARD_FOLIAGE[name], nil, name)
		end
	end)

	t.test("only the Suburbs tags its houses", function()
		t.equal(Build.INTERIORS.Suburbs, true)
		t.equal(Build.INTERIORS.North, nil)
		t.equal(Build.INTERIORS.SouthEast, nil)
	end)
end
