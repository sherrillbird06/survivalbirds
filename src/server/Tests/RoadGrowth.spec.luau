--!strict
-- Where a road's grown over and where its verge trees stand
-- (docs/superpowers/specs/2026-12-04-overgrowth-design.md).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local FillConfig = require(ReplicatedStorage.Shared.Config.Fill)
local Foliage = require(ReplicatedStorage.Shared.Config.Foliage)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local RoadGrowth = require(ReplicatedStorage.Shared.Util.RoadGrowth)
local RoadCondition = require(ReplicatedStorage.Shared.Util.RoadCondition)
local WorldLook = require(ReplicatedStorage.Shared.Config.WorldLook)

-- The mean cover over a 200 x 200 grid of road at a given growth and edge.
local function mean(growth: number, edge: number): number
	local sum, n = 0, 0
	for x = -1000, 1000, 10 do
		for z = 3000, 5000, 10 do
			sum += RoadGrowth.cover(growth, x, z, edge)
			n += 1
		end
	end
	return sum / n
end

return function(t: Spec.T)
	t.test("cover stays within 0..1 and repeats", function()
		for x = -400, 400, 37 do
			for z = -400, 400, 41 do
				for _, edge in { 0, 0.5, 1 } do
					local a = RoadGrowth.cover(0.7, x, z, edge)
					t.truthy(a >= 0 and a <= 1, `cover {a} at {x}, {z}`)
					t.equal(RoadGrowth.cover(0.7, x, z, edge), a, `the same cover at {x}, {z}`)
				end
			end
		end
	end)

	t.test("nothing grows where growth is 0", function()
		for x = -400, 400, 23 do
			for z = -400, 400, 29 do
				t.equal(RoadGrowth.cover(0, x, z, 1), 0, `cover at {x}, {z}`)
			end
		end
	end)

	t.test("kerbs grow more than the crown", function()
		local kerb, crown = mean(0.6, 1), mean(0.6, 0)
		t.truthy(kerb > crown + 0.15, `kerb {kerb} against crown {crown}`)
	end)

	t.test("wild roads grow more than downtown", function()
		local wild, downtown = mean(0.85, 0.5), mean(0.4, 0.5)
		t.truthy(wild > downtown + 0.2, `wild {wild} against downtown {downtown}`)
	end)

	t.test("edge reads the part's own frame", function()
		local size = Vector3.new(24, 0.6, 200)
		for _, yaw in { 0, math.pi / 2 } do
			local frame = CFrame.new(100, 0.3, -50) * CFrame.Angles(0, yaw, 0)
			t.near(RoadGrowth.edge(frame, size, frame.Position), 0, 1e-6, `crown at yaw {yaw}`)
			t.near(RoadGrowth.edge(frame, size, frame * Vector3.new(12, 0, 40)), 1, 1e-6, `kerb at yaw {yaw}`)
			t.near(
				RoadGrowth.edge(frame, size, frame * Vector3.new(-6, 0, -70)),
				0.5,
				1e-6,
				`half way at yaw {yaw}`
			)
			t.near(
				RoadGrowth.edge(frame, size, frame * Vector3.new(30, 0, 0)),
				1,
				1e-6,
				`past the kerb at yaw {yaw}`
			)
		end
		-- a road running along X: its long axis is X, so across is Z
		local along = Vector3.new(200, 0.6, 24)
		t.near(
			RoadGrowth.edge(CFrame.identity, along, Vector3.new(80, 0, 12)),
			1,
			1e-6,
			"kerb of a road along X"
		)
	end)

	t.test("verge trees keep their spacing and sides", function()
		local trees = RoadGrowth.vergeTrees(1000, 60, Random.new(5))
		t.truthy(#trees >= 10, `{#trees} trees on 1000 studs`)
		local last: { [number]: number } = {}
		local sides = { [-1] = 0, [1] = 0 }
		for _, tree in trees do
			t.truthy(math.abs(tree.along) <= 500, `along {tree.along}`)
			t.truthy(tree.side == 1 or tree.side == -1, `side {tree.side}`)
			t.truthy(tree.out >= 6 and tree.out <= 14, `out {tree.out}`)
			local before = last[tree.side]
			if before then
				t.truthy(tree.along - before >= 0.7 * 60, `gap {tree.along - before} on side {tree.side}`)
			end
			last[tree.side] = tree.along
			sides[tree.side] += 1
		end
		t.truthy(sides[-1] > 0 and sides[1] > 0, "trees on both sides")
	end)

	t.test("every grown-over style is a district's style", function()
		local styles: { [string]: boolean } = {}
		for _, district in Map.DISTRICTS do
			styles[district.style] = true
		end
		local any = false
		for style, growth in Foliage.ROAD_GROWTH do
			any = true
			t.truthy(styles[style] == true, `{style} is a district style`)
			t.truthy(growth >= 0 and growth <= 1, `{style} growth {growth}`)
		end
		t.truthy(any, "some styles grow")
	end)

	t.test("the road biome keeps to the cap", function()
		t.truthy(Foliage.ROAD.perCell > 0 and Foliage.ROAD.perCell <= 40, `perCell {Foliage.ROAD.perCell}`)
		for _, entry in Foliage.ROAD.plants do
			local kit = entry.kit or "Groundcover"
			t.truthy(kit == "Groundcover" or kit == "Flora", `{entry.name} from {kit}`)
		end
		t.truthy(
			Foliage.ROAD_PARTS.Road == true and Foliage.ROAD_PARTS.Sidewalk == true,
			"roads and sidewalks grow"
		)
	end)

	t.test("paving grows like a road", function()
		for _, name in { "Pavement", "Asphalt", "Concrete" } do
			t.truthy(Foliage.PAVED_TERRAIN[name] == true, `{name} terrain grows the road layer`)
			t.truthy(Foliage.BIOMES[name] == nil, `{name} has no biome of its own`)
		end
		t.truthy(Foliage.PAVED_TERRAIN.Grass == nil, "grass keeps its own biome")
	end)

	t.test("trees root in soil and broken paving", function()
		for _, name in { "Grass", "LeafyGrass", "Mud", "Ground", "Pavement", "Concrete", "Asphalt" } do
			t.truthy(FillConfig.TREE_GROUND[name] == true, `trees root in {name}`)
		end
		for _, name in { "Rock", "Sand", "Water", "Slate" } do
			t.truthy(FillConfig.TREE_GROUND[name] == nil, `no trees in {name}`)
		end
	end)

	t.test("tree config stays in budget", function()
		local planted = 0
		for style, tuning in FillConfig.STYLES do
			local trees = tuning.trees
			if trees then
				planted += 1
				t.truthy(trees.verge == nil or trees.verge >= 40, `{style} verge spacing {trees.verge}`)
				t.truthy(trees.lots >= 0 and trees.lots <= 600, `{style} lot trees {trees.lots}`)
				t.truthy(#trees.kinds > 0, `{style} has tree kinds`)
				for _, kind in trees.kinds do
					t.truthy(kind.kit == "Wild" or kind.kit == "Flora", `{kind.name} from {kind.kit}`)
					t.truthy(
						kind.weight > 0 and kind.scale[1] > 0 and kind.scale[2] >= kind.scale[1],
						`{kind.name} weight and scale`
					)
				end
			end
		end
		t.truthy(planted >= 8, `{planted} styles plant trees`)
		for _, id in Areas.SURFACE do
			local most = #Areas.LIST[id].districts * FillConfig.TREE_CAP
			t.truthy(most <= 2500, `{id} holds at most {most} trees`)
		end
	end)

	t.test("paved ground is weathered", function()
		local variants = WorldLook.GROUND_VARIANTS :: { [Enum.Material]: string }
		t.truthy(variants ~= nil, "ground variants")
		for style, material in WorldLook.PAVED do
			local variant = variants[material]
			t.truthy(
				variant ~= nil and string.sub(variant, 1, 3) == "AG_",
				`{style}'s {material.Name} is weathered`
			)
		end
		t.equal(variants[Enum.Material.Mud], "AG_ForestFloor")
		for _, style in { "Industrial", "Port", "RailYard" } do
			t.equal(WorldLook.PAVED[style], Enum.Material.Asphalt, `{style} is old asphalt`)
		end
	end)

	t.test("growth follows the road's condition", function()
		for _, p in { Vector2.new(120, -340), Vector2.new(-2200, 900), Vector2.new(1500, 1500) } do
			for _, age in { 0, 0.5, 1 } do
				local expected = RoadGrowth.scaled(0.6, RoadCondition.at(p.X, p.Y, age))
				t.near(RoadGrowth.at(0.6, p.X, p.Y, age), expected, 1e-9, `at {p} aged {age}`)
			end
			-- a failing district's road is more grown over than a new one's at the same spot
			t.truthy(RoadGrowth.at(0.6, p.X, p.Y, 1) > RoadGrowth.at(0.6, p.X, p.Y, 0), `{p}`)
		end
		t.equal(RoadGrowth.at(0, 0, 0, 1), 0, "no growth stays none")
	end)
end
