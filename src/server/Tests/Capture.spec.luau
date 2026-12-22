--!strict
-- MapService/Capture: which pieces the bake hands to the clients, and what it leaves (the one-map
-- plan, job W0.2). A piece moves only if nothing in the game can tell it's gone.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Spec = require(script.Parent.Spec)
local Capture = require(ServerScriptService.Server.Services.MapService.Capture)
local Build = require(ServerScriptService.Server.Services.MapService.Build)
local Config = require(ReplicatedStorage.Shared.Config.Dressing)
local Dressing = require(ReplicatedStorage.Shared.Util.Dressing)

local function piece(parent: Instance, name: string, at: Vector3): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Size = Vector3.new(2, 1, 3)
	p.Position = at
	p.Parent = parent
	return p
end

local function folder(parent: Instance, name: string): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function model(parent: Instance, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	return m
end

local function newMap(): (Model, Folder)
	local map = Instance.new("Model")
	map.Name = "Map"
	return map, folder(map, "Suburbs")
end

return function(t: Spec.T)
	t.test("a plant nothing can touch, hit or find qualifies", function()
		local map, district = newMap()
		t.equal(Capture.qualifies(piece(district, "BushLow", Vector3.zero), map), true)
		map:Destroy()
	end)

	t.test("anything the game can touch, hit, find or move stays", function()
		local map, district = newMap()
		local solid = piece(district, "BushLow", Vector3.zero)
		solid.CanCollide = true
		local queried = piece(district, "BushLow", Vector3.zero)
		queried.CanQuery = true
		local touched = piece(district, "BushLow", Vector3.zero)
		touched.CanTouch = true
		local loose = piece(district, "BushLow", Vector3.zero)
		loose.Anchored = false
		local tagged = piece(district, "BushLow", Vector3.zero)
		CollectionService:AddTag(tagged, "Flies")
		local marked = piece(district, "BushLow", Vector3.zero)
		marked:SetAttribute("Loot", 1)
		local fitted = piece(district, "BushLow", Vector3.zero)
		Instance.new("Attachment").Parent = fitted
		local cases: { [string]: BasePart } = {
			solid = solid,
			queried = queried,
			touched = touched,
			loose = loose,
			tagged = tagged,
			marked = marked,
			fitted = fitted,
		}
		for label, part in cases do
			t.equal(Capture.qualifies(part, map), false, label)
		end
		map:Destroy()
	end)

	t.test("only listed names move; road kit parts move by their model's name", function()
		local map, district = newMap()
		t.equal(Capture.qualifies(piece(district, "Crate", Vector3.zero), map), false, "not on the lists")
		t.equal(Capture.qualifies(piece(district, "Bed", Vector3.zero), map), false, "furniture's name")
		local kerb = model(district, "KerbBroken")
		t.equal(Capture.qualifies(piece(kerb, "Bed", Vector3.zero), map), true, "a broken kerb's part")
		local drift = model(district, "RoadDrift")
		t.equal(Capture.qualifies(piece(drift, "Bed", Vector3.zero), map), false, "carriageway details stay")
		map:Destroy()
	end)

	t.test("the checks' parts stay: RoadBed and Map.Fill.Trees", function()
		local map, district = newMap()
		t.equal(Capture.qualifies(piece(district, "RoadBed", Vector3.zero), map), false, "road bed")
		local trees = folder(folder(map, "Fill"), "Trees")
		local tree = model(trees, "OakA")
		t.equal(Capture.qualifies(piece(tree, "Bark", Vector3.zero), map), false, "a Fill tree")
		map:Destroy()
	end)

	t.test("a house's plants move, but nothing under a tagged or marked model does", function()
		local map, district = newMap()
		local house = model(district, "House")
		house:SetAttribute("Kind", "A")
		CollectionService:AddTag(house, "TownHouse")
		t.equal(Capture.qualifies(piece(house, "IvyLeaf", Vector3.zero), map), true, "house ivy")
		local odd = model(district, "House")
		CollectionService:AddTag(odd, "Flies")
		t.equal(
			Capture.qualifies(piece(odd, "IvyLeaf", Vector3.zero), map),
			false,
			"a house with another tag"
		)
		local cart = model(district, "KerbBroken")
		cart:SetAttribute("Moves", true)
		t.equal(Capture.qualifies(piece(cart, "Tar", Vector3.zero), map), false, "marked model")
		map:Destroy()
	end)

	t.test("a plain house's looks all move, its colliders and search spots stay (W0.3)", function()
		local map, district = newMap()
		local house = model(district, "House")
		house:SetAttribute("Kind", "TownBoard")
		CollectionService:AddTag(house, "TownHouse")
		t.equal(Capture.qualifies(piece(house, "WallA", Vector3.zero), map), true, "a wall mesh")
		t.equal(Capture.qualifies(piece(house, "Furn", Vector3.zero), map), true, "furniture")
		local swing = model(house, "YardSwing")
		t.equal(Capture.qualifies(piece(swing, "Frame", Vector3.zero), map), true, "a yard prop's part")
		local collider = piece(house, "Collider", Vector3.zero)
		collider.CanCollide = true
		collider.CanQuery = true
		t.equal(Capture.qualifies(collider, map), false, "a collider")
		local spot = piece(house, "SearchSpot", Vector3.zero)
		spot:AddTag("LootCrate")
		t.equal(Capture.qualifies(spot, map), false, "a search spot")
		local shed = model(district, "Shed")
		t.equal(Capture.qualifies(piece(shed, "WallA", Vector3.zero), map), false, "a wall outside a house")
		map:Destroy()
	end)

	t.test("furniture draws as near as before; a yard prop by its whole size", function()
		local map, district = newMap()
		local house = model(district, "House")
		local furn = piece(house, "Furn", Vector3.zero)
		furn.Size = Vector3.new(24, 20, 18)
		t.equal(Capture.radius(furn, house, house), Config.INTERIOR, "furniture")
		local wall = piece(house, "WallA", Vector3.zero)
		wall.Size = Vector3.new(28, 22, 21)
		t.equal(Capture.radius(wall, house, house), Config.FAR, "a wall")
		local swing = model(house, "YardSwing")
		local seat = piece(swing, "Seat", Vector3.zero)
		seat.Size = Vector3.new(2, 0.3, 1)
		local frame = piece(swing, "Frame", Vector3.new(0, 4, 0))
		frame.Size = Vector3.new(8, 8, 0.4)
		t.equal(Capture.radius(seat, swing, house), Config.MID, "the seat goes with the frame")
		local gutter = piece(house, "Gutter", Vector3.zero)
		gutter.Size = Vector3.new(0.5, 0.5, 1)
		t.equal(Capture.radius(gutter, house, house), Config.FAR, "a small house piece goes with the house")
		map:Destroy()
	end)

	t.test("run moves pieces into records, keeps one template a kind, and clears empty models", function()
		local map, district = newMap()
		local a = piece(district, "BushLow", Vector3.new(10, 2, 10))
		a.Color = Color3.fromRGB(80, 90, 50)
		local b = piece(district, "BushLow", Vector3.new(300, 4, 10))
		b.Size = Vector3.new(4, 2, 6)
		local litter = Instance.new("MeshPart")
		litter.Name = "Litter"
		litter.Anchored = true
		litter.CanCollide = false
		litter.CanQuery = false
		litter.CanTouch = false
		litter.Position = Vector3.new(20, 0, 20)
		litter.Parent = district
		local look = Instance.new("SurfaceAppearance")
		look.Color = Color3.fromRGB(200, 180, 160)
		look.Parent = litter
		local drift = model(district, "KerbBroken")
		piece(drift, "Tar", Vector3.new(30, 0, 30))
		local keep = piece(district, "Crate", Vector3.new(40, 0, 40))
		-- a baked place's own templates are set aside and put back
		local real = ReplicatedStorage:FindFirstChild(Config.TEMPLATES)
		if real then
			real.Parent = nil
		end
		local ok, problem = pcall(function()
			local report = Capture.run(map)
			t.equal(report.pieces, 4)
			t.equal(report.largest, 3, "cell 0,0 holds three")
			t.equal(report.templates, 3, "bush, litter, tar")
			t.equal(report.cells, 2, "two cells: x 0-127 and x 256-383")
			t.equal(report.emptied, 1, "the kerb model")
			t.equal(keep.Parent, district, "the crate stays")
			t.equal(drift.Parent, nil, "the empty kerb model is gone")
			t.equal(a.Parent, nil, "the bush is gone")
			local templates = ReplicatedStorage:FindFirstChild(Config.TEMPLATES)
			t.truthy(templates, "templates folder")
			local cells = map:FindFirstChild(Config.FOLDER)
			t.truthy(cells, "cells folder")
			local anchor = (cells :: Instance):FindFirstChild(Dressing.cellName(0, 0))
			t.truthy(anchor and CollectionService:HasTag(anchor, Config.CELL_TAG), "tagged anchor")
			local value = (anchor :: Instance):FindFirstChild("R1") :: StringValue
			t.equal((anchor :: Instance):GetAttribute("Records"), 3)
			t.equal((anchor :: Instance):GetAttribute("Chunks"), 1)
			local records = Dressing.decode(value.Value)
			t.equal(#records, 3, "bush, litter, tar in cell 0,0")
			local tinted
			for _, record in records do
				if record.tint then
					tinted = record
				end
			end
			t.truthy(tinted, "the litter's tint")
			t.equal(tinted.tint, Color3.fromRGB(200, 180, 160))
		end)
		map:Destroy()
		local made = ReplicatedStorage:FindFirstChild(Config.TEMPLATES)
		if made and made ~= real then
			made:Destroy()
		end
		if real then
			real.Parent = ReplicatedStorage
		end
		assert(ok, problem)
	end)

	t.test("only the Suburbs hands its dressing to the clients for now", function()
		t.equal(Build.CLIENT_DRESSING.Suburbs, true)
		t.equal(Build.CLIENT_DRESSING.North, nil)
		t.equal(Build.CLIENT_DRESSING.SouthEast, nil)
	end)
end
