--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config.ZoneKit)
local ZoneKit = require(ReplicatedStorage.Shared.Util.ZoneKit)
local GlassConfig = require(ReplicatedStorage.Shared.Config.Glass)
local NightLights = require(ReplicatedStorage.Shared.Config.NightLights)
local Spec = require(script.Parent.Spec)
require(script.Parent.Parent.Util.CollisionGroups) -- registers the groups the rays below use

-- Rays only obey collision groups in the workspace itself, so pieces are tested there, high above the map.
local ALOFT = Vector3.new(0, 4000, 0)

return function(t: Spec.T)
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
		for name in Config.PIECES do
			local solid = ZoneKit.collides(name) or Config.COLLIDERS[name] ~= nil
			local loose = name == "Halt_Lamp_Bulb" or Config.CUT[Config.PIECES[name].sheet] == true
			t.equal(solid, not loose, name) -- nobody reaches the bulb, and paint is only paint
		end
	end)
	t.test("every collider lies on its own piece", function()
		for name, boxes in Config.COLLIDERS do
			local piece = Config.PIECES[name]
			for i, box in boxes do
				local over = (box.at - piece.middle):Abs() + box.size / 2 - piece.size / 2
				local worst = math.max(over.X, over.Z)
				t.truthy(worst < 0.35, `{name} box {i} sticks out {worst}`)
			end
		end
	end)
	t.test("the stair rail follows its slope; steps are exact; the rest are boxes", function()
		t.equal(ZoneKit.fidelity("Halt_StairRail_01"), Enum.CollisionFidelity.Hull)
		t.equal(ZoneKit.fidelity("Halt_LowRamp_01"), Enum.CollisionFidelity.Hull) -- as a box it is a ledge
		t.equal(ZoneKit.fidelity("Halt_Steps_01"), Enum.CollisionFidelity.PreciseConvexDecomposition)
		t.equal(ZoneKit.fidelity("Shelter_Tile_Side_01"), Enum.CollisionFidelity.PreciseConvexDecomposition)
		t.equal(ZoneKit.fidelity("Shelter_Tile_Side_02"), Enum.CollisionFidelity.PreciseConvexDecomposition)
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
		local solid = RaycastParams.new()
		solid.RespectCanCollide = true
		local torn = workspace:Raycast(ALOFT + Vector3.new(2.5, 2, 2.35), Vector3.new(-5, 0, 0), solid)
		put:Destroy()
		kit:Destroy()
		t.equal(body, true, "a body meets the standing panel")
		t.equal(gap, false, "and walks through the open one")
		t.truthy(torn ~= nil, "whose panel hangs out over the drop")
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
	t.test("every slab has the same plain deck to walk on, not its broken mesh", function()
		local count = 0
		for name in Config.PIECES do
			if string.match(name, "^Halt_Slab_") then
				count += 1
				t.truthy(Config.NO_COLLIDE[name], `{name}'s mesh collides`)
				t.equal(Config.COLLIDERS[name], Config.COLLIDERS.Halt_Slab_01, name)
			end
		end
		t.equal(count, 6)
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
	t.test("the track's colliders carry on from any piece into the next, at one gauge and height", function()
		local track = Config.TRACK
		local kit = Instance.new("Folder")
		local names = { "Halt_Track_01", "Halt_Track_02", "Halt_Track_03", "Halt_Track_04" }
		for _, name in names do
			local piece = Instance.new("MeshPart")
			piece.Name = name
			piece.Size = Config.PIECES[name].size
			piece.Parent = kit
			ZoneKit.dress(piece, Content.none)
		end
		local line = Instance.new("Model")
		for i, name in names do -- every other one turned end for end
			local at = CFrame.new(ALOFT + Vector3.new((i - 1) * track.segment, 0, 0))
			ZoneKit.place(kit, name, at * CFrame.Angles(0, i * math.pi, 0)).Parent = line
		end
		line.Parent = workspace
		local params = RaycastParams.new()
		params.RespectCanCollide = true
		local wrong: { string } = {}
		for step = 0, 158 do -- each half stud, just past the joints at 10, 30 and 50
			local x = -9.49 + step * 0.5
			for _, side in { -1, 1 } do
				local over = ALOFT + Vector3.new(x, 3, side * (track.gauge / 2 + 0.1))
				local head = workspace:Raycast(over, Vector3.new(0, -3, 0), params)
				local inner = workspace:Raycast(
					ALOFT + Vector3.new(x, track.railHead - 0.1, 0),
					Vector3.new(0, 0, side * 5),
					params
				)
				if not head or math.abs(head.Position.Y - ALOFT.Y - track.railHead) > 0.005 then
					table.insert(wrong, `head at {x}`)
				elseif not inner or math.abs(inner.Distance - track.gauge / 2) > 0.005 then
					table.insert(wrong, `gauge at {x}`)
				end
			end
		end
		-- and nothing solid stands where the car goes
		local car = CFrame.new(ALOFT + Vector3.new(30, track.railHead + track.car.Y / 2 + 0.02, 0))
		local met = workspace:GetPartBoundsInBox(car, track.car)
		line:Destroy()
		kit:Destroy()
		t.equal(table.concat(wrong, ", "), "")
		t.equal(#met, 0, "parts in the car's way")
		for _, name in names do -- the meshes themselves: no stone or spike stands over the rail
			local piece = Config.PIECES[name]
			t.near(piece.middle.Y + piece.size.Y / 2, track.railHead, 0.03, name)
		end
	end)
	t.test("the car's door sill meets the high platform as built, and steps reach the low one", function()
		local track = Config.TRACK
		local kit = Instance.new("Folder")
		for _, name in { "Halt_Trestle_01", "Halt_Slab_01" } do
			local piece = Instance.new("MeshPart")
			piece.Name = name
			piece.Size = Config.PIECES[name].size
			piece.Parent = kit
			ZoneKit.dress(piece, Content.none)
		end
		local middle = track.platformEdge + 6
		local trestle = ZoneKit.place(kit, "Halt_Trestle_01", CFrame.new(ALOFT + Vector3.new(0, 0, middle)))
		trestle.Parent = workspace
		local params = RaycastParams.new()
		params.RespectCanCollide = true
		local cap = workspace:Raycast(ALOFT + Vector3.new(0, 8, middle), Vector3.new(0, -8, 0), params)
		local seat = if cap then cap.Position.Y - ALOFT.Y else -1 -- the slab lies on the trestle as it stands
		local slab = ZoneKit.place(kit, "Halt_Slab_01", CFrame.new(ALOFT + Vector3.new(0, seat, middle)))
		slab.Parent = workspace
		local sill = track.railHead + track.doorSill
		local down = workspace:Raycast(
			ALOFT + Vector3.new(0, sill + 2, track.platformEdge + 0.5),
			Vector3.new(0, -4, 0),
			params
		)
		local across = workspace:Raycast(ALOFT + Vector3.new(0, sill - 0.5, 0), Vector3.new(0, 0, 9), params)
		trestle:Destroy()
		slab:Destroy()
		kit:Destroy()
		local deck = if down then down.Position.Y - ALOFT.Y else -1
		t.near(deck, track.railHead + track.platformHigh, 0.005)
		t.truthy(sill - deck >= 0 and sill - deck <= 0.5, `the step up is {sill - deck}`)
		local gap = (if across then across.Distance else -1) - track.car.Z / 2
		t.truthy(gap >= 0.2 and gap <= 0.4, `the gap is {gap}`)
		local risers = math.ceil((track.doorSill - track.platformLow) / track.doorStep)
		t.equal(risers, 5, "door steps down to a low platform")
	end)
	t.test("the low platform is 0.7 over the rail, and its door steps end a step under the sill", function()
		local track = Config.TRACK
		local kit = Instance.new("Folder")
		for _, name in { "Halt_Low_01", "Halt_DoorSteps_01" } do
			local piece = Instance.new("MeshPart")
			piece.Name = name
			piece.Size = Config.PIECES[name].size
			piece.Parent = kit
			ZoneKit.dress(piece, Content.none)
		end
		-- as they stand in a zone: the platform's edge and the steps' high end both face the track at z = 0
		local platform =
			ZoneKit.place(kit, "Halt_Low_01", CFrame.new(ALOFT + Vector3.new(0, 0, track.platformEdge + 4)))
		local low = track.railHead + track.platformLow
		local steps = ZoneKit.place(
			kit,
			"Halt_DoorSteps_01",
			CFrame.new(ALOFT + Vector3.new(0, low, track.platformEdge + 0.05))
		)
		platform.Parent, steps.Parent = workspace, workspace
		local params = RaycastParams.new()
		params.RespectCanCollide = true
		local function height(x: number, z: number): number
			local hit = workspace:Raycast(ALOFT + Vector3.new(x, 9, z), Vector3.new(0, -9, 0), params)
			return if hit then hit.Position.Y - ALOFT.Y else -1
		end
		local deck = height(6, track.platformEdge + 0.5)
		local rises: { number } = {}
		local last = deck
		for i = 1, 4 do
			local here = height(0, track.platformEdge + 0.05 + 3.6 - (i - 0.5) * 0.9)
			table.insert(rises, here - last)
			last = here
		end
		table.insert(rises, track.railHead + track.doorSill - last)
		platform:Destroy()
		steps:Destroy()
		kit:Destroy()
		t.near(deck, low, 0.005)
		for i, rise in rises do
			t.truthy(rise > 0.6 and rise <= track.doorStep, `step {i} rises {rise}`)
		end
	end)
	t.test("the crossing lies level with the rails and leaves the wheels their gap", function()
		local track = Config.TRACK
		for _, name in { "Halt_Crossing_01", "Halt_Crossing_02" } do
			for _, box in Config.COLLIDERS[name] do
				local top, near, far =
					box.at.Y + box.size.Y / 2,
					math.abs(box.at.Z) - box.size.Z / 2,
					math.abs(box.at.Z) + box.size.Z / 2
				t.truthy(top <= track.railHead, `{name} stands over the rail`)
				if box.at.Z == 0 then
					t.truthy(track.gauge / 2 - far >= 0.3, "room for a flange inside each rail")
				else
					t.truthy(near >= track.gauge / 2 + 0.25, "outside the rail's head")
				end
			end
			local piece = Config.PIECES[name]
			t.truthy(
				piece.middle.Y + piece.size.Y / 2 <= track.railHead + 0.06,
				`{name}: a plank stands proud`
			)
		end
	end)
	t.test("painted marks blend at their edges and never stop anything", function()
		local mark = Instance.new("MeshPart")
		mark.Name = "Mark_Train_Right_01"
		local skin = Instance.new("SurfaceAppearance")
		skin.Parent = mark
		ZoneKit.dress(mark, Content.none)
		t.equal(skin.AlphaMode, Enum.AlphaMode.Transparency)
		t.truthy(mark.Transparency > 0 and mark.Transparency < 0.05)
		t.equal(mark.CanCollide, false)
		t.equal(mark.CastShadow, false)
		mark:Destroy()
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
		t.truthy(spot ~= nil and spot:HasTag(NightLights.TAG)) -- so the client switches it at dusk
		t.truthy(bulb:FindFirstChild("Glow") ~= nil)
		t.equal(bulb.CastShadow, false)
		bulb:Destroy()
	end)
	t.test("a piece's collider turns and moves with it", function()
		local kit = Instance.new("Folder")
		local lamp = Instance.new("MeshPart")
		lamp.Name = "Halt_Lamp_01"
		lamp.Parent = kit
		local put = ZoneKit.place(kit, "Halt_Lamp_01", CFrame.new(50, 2, 30) * CFrame.Angles(0, 1, 0))
		local box = put:FindFirstChild("Collider") :: BasePart
		t.near(box.Position.X, 50, 1e-3)
		t.near(box.Position.Y, 11, 1e-3)
		t.equal(box.CanCollide, true)
		t.equal(box.Transparency, 1)
		local side = Config.COLLIDERS.Halt_Lamp_01[3] -- the battery's box, off the turning axis
		local want = (CFrame.new(50, 2, 30) * CFrame.Angles(0, 1, 0)):PointToWorldSpace(side.at)
		local found = false
		for _, child in put:GetChildren() do
			found = found or child:IsA("BasePart") and (child.Position - want).Magnitude < 1e-3
		end
		t.truthy(found, "the battery's box turned with the lamp")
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
