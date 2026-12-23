--!strict
-- The Suburbs bake's trims (docs/superpowers/plans/2026-12-21-suburbs-60fps.md): bushes outside the
-- houses at Performance, wrapper models taken apart, the area's streaming radius; and which house
-- meshes the client's far tier hides (InteriorController).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Spec = require(script.Parent.Spec)
local Build = require(ServerScriptService.Server.Services.MapService.Build)
local Config = require(ReplicatedStorage.Shared.Config.HouseInteriors)
local HouseInteriors = require(ReplicatedStorage.Shared.Util.HouseInteriors)

local function model(parent: Instance, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	return m
end

local function mesh(parent: Instance, name: string, size: Vector3?): MeshPart
	local part = Instance.new("MeshPart")
	part.Name = name
	part.Anchored = true
	part.Size = size or Vector3.new(8, 8, 8)
	part.Parent = parent
	return part
end

return function(t: Spec.T)
	t.test("bushes anywhere on the map draw at Performance, nothing else does", function()
		local map = model(Instance.new("Folder"), "MapTrimSpec")
		local leaf = mesh(model(map, "BushA"), "Leaf")
		local plank = mesh(model(map, "YardShed"), "Plank")
		t.equal(Build.lightenBushes(map), 1, "one leaf")
		t.equal(leaf.RenderFidelity, Enum.RenderFidelity.Performance, "the bush")
		t.equal(plank.RenderFidelity, Enum.RenderFidelity.Automatic, "the shed")
		map:Destroy()
	end)

	t.test("a live build that can't set RenderFidelity leaves the bushes to the bake", function()
		local map = model(Instance.new("Folder"), "MapTrimSpec")
		local leaf = mesh(model(map, "BushA"), "Leaf")
		Build.fidelityWritable = false
		local set = Build.lightenBushes(map)
		Build.fidelityWritable = nil
		t.equal(set, 0, "nothing set")
		t.equal(leaf.RenderFidelity, Enum.RenderFidelity.Automatic, "the bush as it was")
		t.equal(Build.canSetFidelity(), true, "the Edit DataModel can")
		map:Destroy()
	end)

	t.test("a plain wrapper goes; its parts stay as they were, the mesh named after it", function()
		local map = model(Instance.new("Folder"), "MapTrimSpec")
		local district = Instance.new("Folder")
		district.Parent = map
		local fence = model(district, "FenceBoard")
		fence.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
		local wood = mesh(fence, "Wood")
		wood.CFrame = CFrame.new(10, 4, -7) * CFrame.Angles(0, 0.6, 0)
		wood:AddTag("CoverObject")
		local skin = Instance.new("SurfaceAppearance")
		skin.Parent = wood
		local solid = Instance.new("Part")
		solid.Name = "Collider"
		solid.Parent = fence
		local at, size = wood.CFrame, wood.Size
		t.equal(Build.flatten(map), 1, "one wrapper")
		t.equal(wood.Parent, district, "moved up")
		t.equal(wood.Name, "FenceBoard", "named after its model")
		t.equal(wood.CFrame, at, "where it stood")
		t.equal(wood.Size, size, "its size")
		t.equal(wood:HasTag("CoverObject"), true, "its tag")
		t.equal(skin.Parent, wood, "its look")
		t.equal(solid.Parent, district, "its collider too")
		t.equal(solid.Name, "Collider", "a collider keeps its name")
		t.equal(solid.CanCollide, true, "and stays solid")
		t.equal(fence.Parent, nil, "the model is gone")
		map:Destroy()
	end)

	t.test("a model something may look up stays a model", function()
		local map = model(Instance.new("Folder"), "MapTrimSpec")
		local kept: { Model } = {}
		local function keep(name: string): Model
			local m = model(map, name)
			mesh(m, "Body")
			table.insert(kept, m)
			return m
		end
		keep("Puddle"):AddTag("AG_Puddle")
		keep("House"):SetAttribute("Kind", "TownRender")
		keep("Zone").ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		local pole = keep("Pole")
		Instance.new("Attachment").Parent = pole:FindFirstChildOfClass("MeshPart")
		local lamp = keep("LampPost")
		Instance.new("PointLight").Parent = lamp:FindFirstChildOfClass("MeshPart")
		local fill = Instance.new("Folder")
		fill.Name = "Fill"
		fill.Parent = map
		local trees = Instance.new("Folder")
		trees.Name = "Trees"
		trees.Parent = fill
		local birch = model(trees, "BirchA")
		mesh(birch, "Bark")
		table.insert(kept, birch)
		t.equal(Build.flatten(map), 0, "none taken apart")
		for _, m in kept do
			t.truthy(m.Parent, m.Name)
		end
		map:Destroy()
	end)

	t.test("wrappers inside a house go into the house; wrappers round wrappers go too", function()
		local map = model(Instance.new("Folder"), "MapTrimSpec")
		local house = model(map, "House")
		house:SetAttribute("Kind", "TownRender")
		local outer = model(house, "YardSet")
		local bin = mesh(model(outer, "YardBin"), "Box")
		t.equal(Build.flatten(map), 2, "both wrappers")
		t.equal(bin.Parent, house, "in the house")
		t.equal(#HouseInteriors.parts(house), 0, "a yard box never becomes furniture")
		map:Destroy()
	end)

	t.test("the far tier takes the inside faces and the yard's small things only", function()
		local house = model(Instance.new("Folder"), "House")
		local function soft(name: string, size: Vector3?): MeshPart
			local part = mesh(house, name, size)
			part.CanCollide = false
			part.CanQuery = false
			return part
		end
		local want = {
			soft("Ceiling"),
			soft("Inside"),
			soft("YardToys", Vector3.new(2, 1, 2)),
			soft("BushLow", Vector3.new(4, 3, 4)),
		}
		soft("YardShed", Vector3.new(9, 8, 7))
		soft("Render")
		soft("WallA")
		soft("Room")
		soft("Grime") -- on the outside walls
		soft("Furn")
		soft("Door", Vector3.new(3, 4, 0.4))
		mesh(house, "YardKennel", Vector3.new(3, 3.6, 3.8)) -- solid: cover stays seen
		local shot = soft("YardBin", Vector3.new(2, 4, 2))
		shot.CanQuery = true -- stops a round, so it stays seen too
		local far = HouseInteriors.far(house)
		t.equal(#far, #want, "only those")
		for _, part in want do
			t.truthy(table.find(far, part), part.Name)
		end
	end)

	t.test("a bush model in a yard is flattened, then found by the far tier", function()
		local map = model(Instance.new("Folder"), "MapTrimSpec")
		local house = model(map, "House")
		house:SetAttribute("Kind", "TownRender")
		local leaf = mesh(model(house, "BushLow"), "Leaf", Vector3.new(4, 3, 4))
		leaf.CanCollide = false
		leaf.CanQuery = false
		t.equal(Build.flatten(map), 1, "the bush's wrapper")
		t.equal(HouseInteriors.far(house)[1], leaf, "its leaves")
	end)

	t.test("a sight's zoom counts as standing nearer, a wide view doesn't push away", function()
		t.near(HouseInteriors.zoom(Config.FOV), 1, 1e-6, "the plain view")
		t.equal(HouseInteriors.zoom(90), 1, "a wide view")
		local scoped = HouseInteriors.zoom(Config.FOV * 0.2) -- the K-91's sight
		t.truthy(230 * scoped < Config.SHOW, "a house at 230 studs is drawn whole through it")
	end)

	t.test("each tier has its own range and margin", function()
		local show, hide = Config.FAR_SHOW, Config.FAR_HIDE
		t.truthy(show > Config.HIDE, "further than the furniture")
		t.equal(HouseInteriors.visible(show + 1, true, show, hide), true, "shown stays shown in the margin")
		t.equal(HouseInteriors.visible(show + 1, false, show, hide), false, "hidden stays hidden")
		t.equal(HouseInteriors.visible(hide + 1, true, show, hide), false, "past the range")
		t.equal(HouseInteriors.visible(show, false, show, hide), true, "back in range")
	end)

	t.test("only the Suburbs is trimmed, and its radius is inside the budget's", function()
		t.equal(Build.TRIM.Suburbs, true)
		t.equal(Build.TRIM.North, nil)
		t.equal(Build.TRIM.SouthEast, nil)
		t.equal(Build.STREAM_RADIUS.Suburbs, 512)
		t.equal(Build.STREAM_RADIUS.North, nil)
		t.equal(Build.STREAM_RADIUS.SouthEast, nil)
		t.equal(Build.STREAM_RADIUS_DEFAULT, 640, "as default.project.json")
	end)
end
