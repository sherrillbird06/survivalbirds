--!strict
-- Util/ZonePlants: five years of growth, placed by cause. Plants come up where there is soil, water and
-- light and nobody walks: thick along kerbs, fences and drains, bare on paths, nothing on rail ballast.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config.ZonePlants)
local Pieces = require(ReplicatedStorage.Shared.Config.ZonePlantPieces)
local Spec = require(script.Parent.Spec)
local ZonePlants = require(ReplicatedStorage.Shared.Util.ZonePlants)

local BOX = { low = Vector2.new(-60, -60), high = Vector2.new(60, 60) }

local function site(ground: (x: number, z: number) -> (string?, boolean?), more: any?): ZonePlants.Site
	local extra = more or {}
	return {
		seed = extra.seed or 1,
		low = BOX.low,
		high = BOX.high,
		ground = function(x: number, z: number): ZonePlants.Ground?
			local name, wet = ground(x, z)
			return if name then { name = name, wet = wet == true, y = 0 } else nil
		end,
		lines = extra.lines or {},
		paths = extra.paths or {},
	}
end

local function all(name: string, wet: boolean?): (number, number) -> (string?, boolean?)
	return function()
		return name, wet
	end
end

local function family(name: string): string
	return (string.match(name, "^(%a+)")) or ""
end

local function count(plan: { ZonePlants.Placement }, keep: (ZonePlants.Placement) -> boolean): number
	local n = 0
	for _, item in plan do
		if keep(item) then
			n += 1
		end
	end
	return n
end

local function standing(item: ZonePlants.Placement): boolean
	local kind = family(item.piece)
	return kind == "Weed" or kind == "Sapling" or kind == "Thicket" or kind == "Tree"
end

return function(t: Spec.T)
	t.test("nothing grows on ballast, on paving, or where something is built", function()
		for _, name in { "Ballast", "OldAsphalt", "ConcreteSlab" } do
			t.equal(#ZonePlants.plan(site(all(name))), 0, name)
		end
		t.equal(#ZonePlants.plan(site(function()
			return nil
		end)), 0, "built")
	end)

	t.test("no plant leans over ballast from the meadow beside it", function()
		local plan = ZonePlants.plan(site(function(_, z)
			return if math.abs(z) < 6 then "Ballast" else "RuderalMeadow"
		end))
		t.truthy(#plan > 50, "plants beside the track")
		for _, item in plan do
			t.truthy(math.abs(item.frame.Position.Z) >= 6 + Config.MARGIN, item.piece)
		end
	end)

	t.test("a path stays bare, and growth thickens away from it", function()
		local path = { from = Vector2.new(0, -80), to = Vector2.new(0, 80), half = 3 }
		local plan = ZonePlants.plan(site(all("RuderalMeadow"), { paths = { path } }))
		local near, far = 0, 0
		for _, item in plan do
			local across = math.abs(item.frame.Position.X)
			t.truthy(across > 3, item.piece)
			if across < 6 then
				near += 1
			elseif across > 20 and across < 23 then
				far += 1
			end
		end
		t.truthy(far > near * 1.5, `{near} beside the path, {far} further out`)
	end)

	t.test("a narrow strip can stay bare with growth right up to it", function()
		local strip = { from = Vector2.new(0, -80), to = Vector2.new(0, 80), half = 0.9, tread = 0.6 }
		local plan = ZonePlants.plan(site(all("RuderalMeadow"), { paths = { strip } }))
		local beside = 0
		for _, item in plan do
			local across = math.abs(item.frame.Position.X)
			t.truthy(across > 0.9, item.piece)
			beside += if across < 4 then 1 else 0
		end
		t.truthy(beside > 40, `{beside} plants within 4 studs of the strip`)
	end)

	t.test("leaves lie under trees but not where people walk", function()
		local path = { from = Vector2.new(-80, 0), to = Vector2.new(80, 0), half = 3 }
		local leaves = 0
		for seed = 1, 6 do
			local plan = ZonePlants.plan(site(all("ForestLitter"), { seed = seed, paths = { path } }))
			for _, item in plan do
				if string.find(item.piece, "^Litter") then
					leaves += 1
					local tree = math.huge
					for _, other in plan do
						if family(other.piece) == "Tree" then
							tree = math.min(tree, (other.frame.Position - item.frame.Position).Magnitude)
						end
					end
					t.truthy(tree < 24.3, `{item.piece} is {tree} studs from a tree`)
					local half = Pieces[item.piece].size.Magnitude * item.scale / 2
					t.truthy(math.abs(item.frame.Position.Z) > 3 + half * 0.5, `{item.piece} on the path`)
				end
			end
		end
		t.truthy(leaves > 20, `{leaves} patches of leaves`)
	end)

	t.test("what lies along a line leaves a gap where a path crosses it", function()
		local path = { from = Vector2.new(0, -80), to = Vector2.new(0, 80), half = 3 }
		for _, kind in { "Kerb", "Drain", "Wall" } do
			local line = {
				kind = kind,
				from = Vector3.new(-60, 0, 0),
				to = Vector3.new(60, 0, 0),
				side = 1,
			}
			local laid = 0
			for seed = 1, 8 do
				local where = site(all("OldAsphalt"), { seed = seed, lines = { line }, paths = { path } })
				for _, item in ZonePlants.plan(where) do
					laid += 1
					local half = Pieces[item.piece].size.X * item.scale / 2
					local across = math.abs(item.frame.Position.X)
					t.truthy(across - half >= 2, `{kind}: {item.piece} reaches {across - half}`)
				end
			end
			t.truthy(laid > 20, `{kind}: {laid} pieces`)
		end
	end)

	t.test("no sapling is placed over 14 studs tall, and no thicket over 18", function()
		for kind, about in Config.KINDS do
			for name in about.pieces do
				local most = if family(name) == "Sapling"
					then 14
					elseif family(name) == "Thicket" then 18
					else nil
				local tall = Pieces[name].size.Y * about.scale[2]
				t.truthy(most == nil or tall <= most, `{kind}: {name} grows to {tall}`)
			end
		end
	end)
	t.test("saplings and thickets keep their branches out of walls and off paths", function()
		local path = { from = Vector2.new(30, -80), to = Vector2.new(30, 80), half = 2 }
		local wide = 0
		for seed = 1, 6 do
			local where = site(function(_, z)
				if math.abs(z) < 6 then
					return nil -- a building across the middle
				end
				return "SiltBank", true
			end, { seed = seed, paths = { path } })
			for _, item in ZonePlants.plan(where) do
				local kind = family(item.piece)
				if kind == "Thicket" or kind == "Sapling" then
					wide += 1
					local half = ZonePlants.half(item.piece, item.scale)
					local at = item.frame.Position
					t.truthy(math.abs(at.Z) - half >= 6, `{item.piece} is in the wall`)
					t.truthy(math.abs(at.X - 30) - half >= 1.99, `{item.piece} hangs over the path`)
				end
			end
		end
		t.truthy(wide > 20, `{wide} saplings and thickets`)
	end)

	t.test("a wall of any height can be planned", function()
		for step = 0, 600 do
			local line = {
				kind = "Wall",
				from = Vector3.new(-20, 0, 0),
				to = Vector3.new(20, 0, 0),
				side = 1,
				height = 1 + step * 0.0137,
			}
			ZonePlants.plan({
				seed = step,
				low = Vector2.zero,
				high = Vector2.zero,
				ground = function()
					return nil
				end,
				lines = { line },
				paths = {},
			})
		end
	end)

	t.test("weeds are denser along a kerb, a fence and a drain than in the open", function()
		for _, kind in { "Kerb", "Fence", "Drain" } do
			local line = { kind = kind, from = Vector3.new(-60, 0, 0), to = Vector3.new(60, 0, 0), side = 1 }
			local plan = ZonePlants.plan(site(all("Trampled"), { lines = { line } }))
			local beside = count(plan, function(item)
				return family(item.piece) == "Weed" and math.abs(item.frame.Position.Z) < 5
			end) / 10
			local open = count(plan, function(item)
				return family(item.piece) == "Weed" and math.abs(item.frame.Position.Z) > 20
			end) / 80
			t.truthy(beside > open * 3, `{kind}: {beside} a stud of depth against {open}`)
		end
	end)

	t.test("thickets and willows stand on wet silt and nowhere else", function()
		local function wetlovers(plan: { ZonePlants.Placement }): number
			return count(plan, function(item)
				return family(item.piece) == "Thicket" or string.find(item.piece, "Willow") ~= nil
			end)
		end
		t.truthy(wetlovers(ZonePlants.plan(site(all("SiltBank", true)))) > 3, "wet silt")
		for _, name in { "SiltBank", "RuderalMeadow", "ForestLitter", "WetMud" } do
			t.equal(wetlovers(ZonePlants.plan(site(all(name)))), 0, name)
		end
		t.equal(wetlovers(ZonePlants.plan(site(all("RuderalMeadow", true)))), 0, "wet meadow")
	end)

	t.test("one seed always gives one plan", function()
		local function print_(seed: number): string
			local out = {}
			for _, item in ZonePlants.plan(site(all("DryMeadow"), { seed = seed })) do
				table.insert(out, `{item.piece}{item.frame.Position}{item.scale}`)
			end
			return table.concat(out)
		end
		t.equal(print_(5), print_(5))
		t.truthy(print_(5) ~= print_(6), "another seed")
	end)

	t.test("standing plants vary in size and keep room between them", function()
		local plan = ZonePlants.plan(site(all("RuderalMeadow")))
		local low, high, kinds = math.huge, 0, {}
		local list: { ZonePlants.Placement } = {}
		for _, item in plan do
			t.truthy(Pieces[item.piece], item.piece)
			if standing(item) then
				local tall = Pieces[item.piece].size.Y * item.scale
				low, high = math.min(low, tall), math.max(high, tall)
				kinds[item.piece] = true
				table.insert(list, item)
			end
		end
		local different = 0
		for _ in kinds do
			different += 1
		end
		t.truthy(different >= 6, `{different} different plants`)
		t.truthy(high > low * 3, `{low} to {high} studs`)
		for i, a in list do
			for j = i + 1, #list do
				local gap = (a.frame.Position - list[j].frame.Position).Magnitude
				if gap < 3 then -- the widest any two must keep
					local both = family(a.piece) == "Sapling" and family(list[j].piece) == "Sapling"
					local least = if both then 3 else Config.GAP
					t.truthy(gap >= least, `{a.piece} and {list[j].piece} are {gap} apart`)
				end
			end
		end
	end)

	-- a site's low grass, and everything that stood there before it
	local function swardOf(ground: (x: number, z: number) -> (string?, boolean?), more: any?)
		local whole = site(ground, more)
		local bare = table.clone(whole)
		bare.sward = false
		local plan, before = ZonePlants.plan(whole), ZonePlants.plan(bare)
		return table.move(plan, #before + 1, #plan, 1, {}), before, plan
	end

	-- the share of spots 2 studs apart, x from 12 to 56, that some weed's leaves hang over
	local function cover(plan: { ZonePlants.Placement }): number
		local list: { { number } } = {}
		for _, item in plan do
			if family(item.piece) == "Weed" then
				local foot = item.frame.Position
				table.insert(list, { foot.X, foot.Z, ZonePlants.half(item.piece, item.scale) ^ 2 })
			end
		end
		local covered, tried = 0, 0
		for x = 12, 56, 2 do
			for z = -56, 56, 2 do
				tried += 1
				for _, weed in list do
					if (weed[1] - x) ^ 2 + (weed[2] - z) ^ 2 < weed[3] then
						covered += 1
						break
					end
				end
			end
		end
		return covered / tried
	end

	t.test("low grass covers the meadows where the engine's blades were", function()
		for _, name in { "RuderalMeadow", "DryMeadow" } do
			local _, before, plan = swardOf(all(name))
			local without, with = cover(before), cover(plan)
			t.truthy(with > 0.7, `{name}: {with} covered`)
			t.truthy(with > without + 0.1, `{name}: {without} covered without it, {with} with`)
		end
		t.equal(#(swardOf(all("Trampled"))), 0, "none on trodden ground")
	end)

	t.test("low grass keeps its leaves off paths and ballast", function()
		local path = { from = Vector2.new(0, -80), to = Vector2.new(0, 80), half = 2 }
		local sward = swardOf(function(_, z)
			return if z < -20 then "Ballast" else "RuderalMeadow"
		end, { paths = { path } })
		t.truthy(#sward > 100, `{#sward} pieces`)
		for _, item in sward do
			local foot, half = item.frame.Position, ZonePlants.half(item.piece, item.scale)
			t.truthy(math.abs(foot.X) - path.half >= half - 1e-3, "over the path")
			t.truthy(foot.Z + 20 >= half - 1e-3, "over the ballast")
		end
	end)

	t.test("low grass never moves what already stands", function()
		local _, before, plan = swardOf(all("RuderalMeadow"))
		t.truthy(#before > 100, "plants before it")
		for i, item in before do
			local now = plan[i]
			t.truthy(
				now.piece == item.piece and now.frame == item.frame and now.scale == item.scale,
				item.piece
			)
		end
	end)

	t.test("a small plant changes and goes sooner than a full-sized one, but never close by", function()
		local foot = Vector3.new(3, 0, 8)
		local half = Config.SMALL / 2
		t.equal(select(2, ZonePlants.far("Tree_Birch_01", 1)), Config.FAR.Tree)
		t.near(select(2, ZonePlants.far("Tree_Birch_01", half)) :: number, Config.FAR.Tree / 2, 1e-6)
		for name in Pieces do
			local _, reach = ZonePlants.far(name, 0.05)
			t.truthy(not reach or reach >= Config.CLOSE, `{name} changes at {reach}`)
		end
		local whole = ZonePlants.limit("Weed_OatGrass_03", foot) :: number
		local small = ZonePlants.limit("Weed_OatGrass_03", foot, half) :: number
		t.truthy(small < whole, `{small} against {whole}`)
	end)

	t.test("full growth stays under its ceiling", function()
		local plan = ZonePlants.plan(site(all("RuderalMeadow")))
		local each = count(plan, function(item)
			return family(item.piece) == "Weed"
		end) / 1.44
		t.truthy(each > 500 and each <= Config.MOST_WEEDS, `{each} weeds on 100 x 100 studs`)
	end)

	t.test("weed strips run along a joint, inside its ends", function()
		local line = { kind = "Joint", from = Vector3.new(-30, 1, 10), to = Vector3.new(30, 1, 10), side = 1 }
		local plan = ZonePlants.plan(site(all("ConcreteSlab"), { lines = { line } }))
		t.truthy(#plan >= 3, "strips")
		for _, item in plan do
			t.equal(family(item.piece), "WeedLine")
			local half = Pieces[item.piece].size.X * item.scale / 2
			local at = item.frame.Position
			t.near(at.Z, 10, 0.2)
			t.near(at.Y, 1, 0.001)
			t.truthy(math.abs(at.X) + half <= 30.5, `end at {math.abs(at.X) + half}`)
			t.near(math.abs(item.frame.XVector.X), 1, 0.001, "along the joint")
		end
	end)

	t.test("moss grows on the north side of a wall and faces away from it", function()
		-- the open side of the first is north (-Z), of the second south
		local function mossOn(side: number): number
			local line = {
				kind = "Wall",
				from = Vector3.new(-40, 0, 0),
				to = Vector3.new(40, 0, 0),
				side = side,
				height = 9,
			}
			local n = 0
			for _, item in ZonePlants.plan(site(all("ConcreteSlab"), { lines = { line } })) do
				if string.find(item.piece, "^Moss_[PD]") then
					n += 1
					t.near(item.frame.YVector.Z, -1, 0.001, "out of the wall")
					t.near(item.frame.ZVector.Y, 1, 0.001, "drips hang down")
					local half = Pieces[item.piece].size.Z * item.scale / 2
					t.truthy(item.frame.Position.Y - half >= -0.01, `{item.piece} below the ground`)
					t.truthy(item.frame.Position.Y + half <= 9.01, `{item.piece} over the top`)
				end
			end
			return n
		end
		t.truthy(mossOn(1) >= 3, "north side")
		t.equal(mossOn(-1), 0, "south side")
	end)

	t.test("dead leaves heap against the line, on its open side", function()
		local line = { kind = "Kerb", from = Vector3.new(-60, 0, 0), to = Vector3.new(60, 0, 0), side = 1 }
		local heaps = 0
		for _, item in ZonePlants.plan(site(all("OldAsphalt"), { lines = { line } })) do
			if string.find(item.piece, "^Litter_Drift") then
				heaps += 1
				t.near(item.frame.ZVector.Z, 1, 0.001, "its back to the kerb")
				t.near(item.frame.Position.Z, 0, 0.2)
			end
		end
		t.truthy(heaps >= 2, `{heaps} heaps`)
	end)

	t.test("full-grown trees stand clear of lines and of each other", function()
		local line = { kind = "Fence", from = Vector3.new(-60, 0, 0), to = Vector3.new(60, 0, 0), side = 1 }
		local trees: { Vector3 } = {}
		for _, item in ZonePlants.plan(site(all("ForestLitter"), { lines = { line } })) do
			if family(item.piece) == "Tree" then
				t.truthy(math.abs(item.frame.Position.Z) >= Config.TREE_CLEAR, "clear of the fence")
				for _, other in trees do
					t.truthy((other - item.frame.Position).Magnitude >= Config.TREE_GAP, "apart")
				end
				table.insert(trees, item.frame.Position)
			end
		end
		t.truthy(#trees >= 3, `{#trees} trees`)
	end)

	t.test("weeds, saplings and trees each swap to their far version at their own distance", function()
		local far, reach = ZonePlants.far("Weed_Nettle_01")
		t.equal(far, "Weed_Nettle_01_Far")
		t.equal(reach, 30, "a nettle keeps its own distance")
		t.equal(select(2, ZonePlants.far("Weed_Burdock_01")), 20)
		t.equal(select(2, ZonePlants.far("Sapling_Birch_02")), 35)
		t.equal(select(2, ZonePlants.far("Thicket_Willow_01")), 35)
		t.equal(select(2, ZonePlants.far("Tree_Birch_01")), 60)
		t.equal((ZonePlants.far("Moss_Edge_01")), nil, "moss has none")
		for name in Pieces do
			local low = ZonePlants.far(name)
			t.truthy(low == nil or Pieces[low], `{name} has no far version`)
		end
	end)

	t.test(
		"a plant shows in full near, as its far version beyond, and changes back a little later",
		function()
			local slack = Config.HYSTERESIS
			t.equal(ZonePlants.level(30, 30, 100, "held"), "full")
			t.equal(ZonePlants.level(31, 30, 100, "held"), "held")
			t.equal(ZonePlants.level(31, 30, 100, "full"), "full")
			t.equal(ZonePlants.level(31 + slack, 30, 100, "full"), "held")
			t.equal(ZonePlants.level(101, 30, 100, "held"), "held")
			t.equal(ZonePlants.level(101 + slack, 30, 100, "held"), "none")
			t.equal(ZonePlants.level(101, 30, 100, "none"), "none")
			t.equal(ZonePlants.level(99, 30, 100, "none"), "held")
			t.equal(ZonePlants.level(9000, 250, nil, "held"), "held", "a tree is never dropped")
			t.equal(ZonePlants.level(5, nil, 100, "none"), "held", "cover has no full version")
		end
	)

	t.test("weeds and saplings thin out with distance, each plant at its own", function()
		for _, piece in { "Weed_Nettle_01", "Sapling_Birch_02" } do
			local thin = Config.THIN[family(piece)]
			local from = select(2, ZonePlants.far(piece)) :: number + thin.past
			local near = 0
			for i = 1, 400 do
				local foot = Vector3.new(i * 3.71 % 90 - 45, 0, i * 7.13 % 110 - 55)
				local limit = ZonePlants.limit(piece, foot) :: number
				t.truthy(limit >= from and limit <= from + thin.spread, `{piece} limit {limit}`)
				t.equal(ZonePlants.limit(piece, foot), limit, "the same every time")
				if limit < from + thin.spread / 2 then
					near += 1
				end
			end
			local due = 400 * 0.5 ^ (1 / thin.power) -- the share of even dice whose power is under a half
			t.near(near, due, 60, `{piece}: {near} of 400 gone half way`)
		end
		t.equal(ZonePlants.limit("Tree_Birch_01", Vector3.zero), nil, "a tree is never dropped")
	end)

	t.test("a plant shows as its far version for a while before it goes", function()
		for name in Pieces do
			for _, scale in { 0.2, 0.5, 1 } do
				local _, reach = ZonePlants.far(name, scale)
				for i = 1, 40 do
					local limit = ZonePlants.limit(name, Vector3.new(i * 3.71, 0, i * 1.93), scale)
					t.truthy(
						not reach or not limit or limit >= reach + Config.HYSTERESIS,
						`{name} at {scale}`
					)
				end
			end
		end
	end)

	t.test("every piece either has a far version or stops being drawn", function()
		for name in Pieces do
			if not string.find(name, "_Far$") then
				t.truthy(ZonePlants.far(name) or ZonePlants.limit(name, Vector3.zero), name)
			end
		end
	end)

	t.test("a piece the kit doesn't know is never shown or measured", function()
		t.equal((ZonePlants.far("Weed_Gone_01")), nil)
		t.equal(select(2, ZonePlants.far("Weed_Gone_01")), nil)
		t.equal(ZonePlants.limit("Weed_Gone_01", Vector3.zero), nil)
	end)

	t.test("a placed plant is its far version on the ground, with a trunk only on trees", function()
		local kit = Instance.new("Folder")
		for _, name in { "Weed_Nettle_01_Far", "Tree_Lime_01_Far" } do
			local part = Instance.new("MeshPart")
			part.Name = name
			part.Parent = kit
		end
		local foot = CFrame.new(3, 1, 4) * CFrame.Angles(0, 1, 0)
		local weed = ZonePlants.put(kit, { piece = "Weed_Nettle_01", frame = foot, scale = 0.8 })
		t.equal(weed.Name, "Weed_Nettle_01_Far")
		t.equal(weed:GetAttribute("Piece"), "Weed_Nettle_01")
		t.equal(weed:GetAttribute("Foot"), foot)
		t.near(weed:GetAttribute("Scale") :: number, 0.8, 0.001)
		t.truthy(weed:HasTag(Config.TAG), "tagged for the controller")
		local far = { piece = "Weed_Nettle_01_Far", frame = foot, scale = 0.8 }
		t.near((weed.Position - select(2, ZonePlants.fit(far)).Position).Magnitude, 0, 0.001)
		t.near(weed.Size.Y, Pieces.Weed_Nettle_01_Far.size.Y * 0.8, 0.001)
		t.equal(weed:FindFirstChild("Trunk"), nil)
		local tree = ZonePlants.put(kit, { piece = "Tree_Lime_01", frame = foot, scale = 1 })
		local trunk = tree:FindFirstChild("Trunk") :: Part
		t.truthy(trunk and trunk.CanCollide and trunk.Transparency == 1, "trunk")
		t.near(trunk.Position.Y - trunk.Size.X / 2, 1, 0.001, "stands on the ground")
	end)

	t.test("nobody bumps into a plant or has a shot stopped by one; only big plants cast shadows", function()
		for name in Pieces do
			local part = Instance.new("MeshPart")
			part.Name = name
			ZonePlants.dress(part)
			t.equal(part.CanCollide or part.CanTouch or part.CanQuery, false, name)
			local kind = family(name)
			t.equal(part.CastShadow, kind == "Tree" or kind == "Sapling" or kind == "Thicket", name)
			t.equal(part.Anchored, true, name)
			part:Destroy()
		end
	end)

	t.test("a piece's foot goes where it is placed, whatever its size", function()
		local frame = CFrame.new(5, 2, 7) * CFrame.Angles(0, math.pi / 2, 0)
		local size, middle = ZonePlants.fit({ piece = "Weed_Nettle_01", frame = frame, scale = 0.5 })
		t.near(size.Y, Pieces.Weed_Nettle_01.size.Y / 2, 0.001)
		local own = Pieces.Weed_Nettle_01.middle / 2 -- turned a quarter with the plant
		t.near((middle.Position - Vector3.new(5 + own.Z, 2 + own.Y, 7 - own.X)).Magnitude, 0, 0.001)
	end)
end
