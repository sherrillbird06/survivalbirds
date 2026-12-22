--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config.ZoneKit)
local ZoneKit = require(ReplicatedStorage.Shared.Util.ZoneKit)
local GlassConfig = require(ReplicatedStorage.Shared.Config.Glass)
local Spec = require(script.Parent.Spec)
require(script.Parent.Parent.Util.CollisionGroups) -- registers the groups the rays below use

-- Rays only obey collision groups in the workspace itself, so pieces are tested there, high above the map.
local ALOFT = Vector3.new(0, 4000, 0)

return function(t: Spec.T)
	t.test("no sapling stands over 14 studs", function()
		for name, piece in Config.PIECES do
			if string.match(name, "^Sapling") then
				t.truthy(piece.size.Y <= 14, `{name} is {piece.size.Y}`)
			end
		end
	end)
	t.test("plants never collide; walls do", function()
		t.equal(ZoneKit.collides("Weed_Nettle_01"), false)
		t.equal(ZoneKit.collides("Tree_Birch_01"), false)
		t.equal(ZoneKit.collides("Shelter_Wall_01"), true)
	end)
	t.test("the lists name real pieces", function()
		local lists: { { [string]: any } } = {
			Config.NO_COLLIDE,
			Config.NO_SHADOW,
			Config.PRECISE,
			Config.HULL,
			Config.COLLIDERS,
			Config.SEE_THROUGH,
		}
		for _, list in lists do
			for name in list do
				t.truthy(Config.PIECES[name] ~= nil, `{name} is not in the kit`)
			end
		end
	end)
	t.test("nothing solid is left without a collider", function()
		-- weeds and saplings are pushed through; the far tree and the bulb are never touched
		local open = { "^Weed_", "^Sapling_", "_Far$", "_Bulb$" }
		for name in Config.PIECES do
			local passable = false
			for _, pattern in open do
				passable = passable or string.match(name, pattern) ~= nil
			end
			local solid = ZoneKit.collides(name) or Config.COLLIDERS[name] ~= nil
			t.equal(solid, not passable, name)
		end
	end)
	t.test("the stair rail follows its slope; steps are exact; the rest are boxes", function()
		t.equal(ZoneKit.fidelity("Halt_StairRail_01"), Enum.CollisionFidelity.Hull)
		t.equal(ZoneKit.fidelity("Halt_Steps_01"), Enum.CollisionFidelity.PreciseConvexDecomposition)
		t.equal(ZoneKit.fidelity("Shelter_Wall_01"), Enum.CollisionFidelity.Box)
	end)
	t.test("a railing stops a player but not a shot", function()
		local kit = Instance.new("Folder")
		local fence = Instance.new("MeshPart")
		fence.Name = "Halt_Fence_03"
		fence.Parent = kit
		ZoneKit.dress(fence, Content.none)
		t.equal(fence.CanCollide, false, "its boxes stand in for it")
		t.equal(fence.Anchored, true)
		local put = ZoneKit.place(kit, "Halt_Fence_03", CFrame.new(ALOFT))
		put.Parent = workspace

		local function stopped(x: number, group: string): boolean
			local params = RaycastParams.new()
			params.CollisionGroup = group
			params.RespectCanCollide = true
			return workspace:Raycast(ALOFT + Vector3.new(x, 2, -5), Vector3.new(0, 0, 10), params) ~= nil
		end
		local body, gap, shot =
			stopped(7.5, "Default"), stopped(2.5, "Default"), stopped(7.5, GlassConfig.BULLETS)
		put:Destroy()
		kit:Destroy()
		t.equal(body, true, "a body meets the standing panel")
		t.equal(gap, false, "and walks through the missing one")
		t.equal(shot, false, "a shot passes between the pickets")

		local whole = Instance.new("MeshPart")
		whole.Name = "Halt_Fence_01"
		ZoneKit.dress(whole, Content.none)
		t.equal(whole.CanCollide, true)
		t.equal(whole.CollisionGroup, Config.RAILING)
		whole:Destroy()
	end)
	t.test("the underside of the platform is open between a trestle's columns", function()
		local kit = Instance.new("Folder")
		local trestle = Instance.new("MeshPart")
		trestle.Name = "Halt_Trestle_01"
		trestle.Size = Config.PIECES.Halt_Trestle_01.size
		trestle.Parent = kit
		ZoneKit.dress(trestle, Content.none)
		local put = ZoneKit.place(kit, "Halt_Trestle_01", CFrame.new(ALOFT))
		put.Parent = workspace
		local params = RaycastParams.new()
		params.RespectCanCollide = true
		local along = Vector3.new(10, 0, 0)
		local between = workspace:Raycast(ALOFT + Vector3.new(-5, 2, 0), along, params)
		local column = workspace:Raycast(ALOFT + Vector3.new(-5, 2, 3.05), along, params)
		put:Destroy()
		kit:Destroy()
		t.truthy(between == nil, "between the columns")
		t.truthy(column ~= nil, "at a column")
	end)
	t.test("the deck is flat at 0.7 over its bearing, joints and all", function()
		local kit = Instance.new("Folder")
		local slab = Instance.new("MeshPart")
		slab.Name = "Halt_Slab_01"
		slab.Size = Config.PIECES.Halt_Slab_01.size
		slab.Parent = kit
		ZoneKit.dress(slab, Content.none)
		local first = ZoneKit.place(kit, "Halt_Slab_01", CFrame.new(ALOFT))
		local second = ZoneKit.place(kit, "Halt_Slab_01", CFrame.new(ALOFT + Vector3.new(5, 0, 0)))
		first.Parent, second.Parent = workspace, workspace
		local params = RaycastParams.new()
		params.RespectCanCollide = true
		local heights: { number } = {}
		for _, x in { 0, 1.7, 2.5, 5 } do -- the middle, a lifting eye, the joint, the next slab
			local hit = workspace:Raycast(ALOFT + Vector3.new(x, 3, 4.4), Vector3.new(0, -6, 0), params)
			table.insert(heights, if hit then hit.Position.Y - ALOFT.Y else -1)
		end
		first:Destroy()
		second:Destroy()
		kit:Destroy()
		for _, height in heights do
			t.near(height, 0.7, 0.005)
		end
	end)
	t.test("a piece with stand-in boxes never collides itself", function()
		for name in Config.COLLIDERS do
			t.equal(ZoneKit.collides(name), false, name)
		end
	end)
	t.test("a railing whose group was lost gets it back when placed", function()
		local kit = Instance.new("Folder")
		local fence = Instance.new("MeshPart")
		fence.Name = "Halt_Fence_01"
		fence.Parent = kit
		local put = ZoneKit.place(kit, "Halt_Fence_01", CFrame.new(ALOFT))
		t.equal(put.CollisionGroup, Config.RAILING)
		put:Destroy()
		kit:Destroy()
	end)
	t.test("the bulb lights the platform and casts no shadow", function()
		local bulb = Instance.new("MeshPart")
		bulb.Name = "Halt_Lamp_Bulb"
		ZoneKit.dress(bulb, Content.none)
		local spot = bulb:FindFirstChildOfClass("SpotLight")
		t.truthy(spot ~= nil and spot.Range <= 60)
		t.truthy(bulb:FindFirstChild("Glow") ~= nil)
		t.equal(bulb.CastShadow, false)
		bulb:Destroy()
	end)
	t.test("a tree's collider turns and moves with it", function()
		local kit = Instance.new("Folder")
		local tree = Instance.new("MeshPart")
		tree.Name = "Tree_Birch_01"
		tree.Parent = kit
		local put = ZoneKit.place(kit, "Tree_Birch_01", CFrame.new(50, 2, 30) * CFrame.Angles(0, 1, 0))
		local box = put:FindFirstChild("Collider") :: BasePart
		t.near(box.Position.X, 50, 1e-3)
		t.near(box.Position.Y, 14, 1e-3)
		t.equal(box.CanCollide, true)
		t.equal(box.Transparency, 1)
		put:Destroy()
		kit:Destroy()
	end)
	t.test("a piece is placed by its foot", function()
		local kit = Instance.new("Folder")
		local slab = Instance.new("MeshPart")
		slab.Name = "Halt_Slab_01"
		slab.Parent = kit
		local put = ZoneKit.place(kit, "Halt_Slab_01", CFrame.new(10, 4.1, 0))
		t.near(put.Position.Y, 4.1 + Config.PIECES.Halt_Slab_01.middle.Y, 1e-3)
		put:Destroy()
		kit:Destroy()
	end)
end
