--!strict
-- Districts that aren't street grids: the forested ridge (trees on the hills,
-- cabins, hunting stands over the sniping valley), the reservoir and its dam
-- (landmark, with a spillway "waterfall"), the rail yard (tracks, rail cars,
-- container rows, a depot) and the container port (stacks, gantry cranes,
-- piers into the sea).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Props = require(ReplicatedStorage.Shared.Config.Props)
local Buildings = require(script.Parent.Buildings)
local Dressing = require(script.Parent.Dressing)
local Kit = require(script.Parent.Kit)
local RoadBed = require(script.Parent.RoadBed)
local RoadDressing = require(script.Parent.RoadDressing)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)

type District = Map.District

local breathe = require(script.Parent.Breathe)

local Regions = {}

local terrainParams = RaycastParams.new()
terrainParams.FilterType = Enum.RaycastFilterType.Include
terrainParams.FilterDescendantsInstances = { Workspace.Terrain }
terrainParams.IgnoreWater = true

-- Height of the terrain surface at a point (0 if nothing is hit).
function Regions.groundY(x: number, z: number): number
	local hit = Workspace:Raycast(Vector3.new(x, 800, z), Vector3.new(0, -1000, 0), terrainParams)
	return if hit then hit.Position.Y else 0
end

local function free(x: number, z: number, radius: number): boolean
	return not Map.isWater(x, z, radius + 10) and not Map.isReserved(x, z, radius)
end

function Regions.forest(parent: Instance, district: District, rng: Random)
	local rect = district.rect
	local valleyZ = -2600
	-- trees, thinner in the valley so it stays a sniping lane
	for _ = 1, 1300 do
		breathe()
		local x = rng:NextNumber(rect.x0 + 20, rect.x1 - 20)
		local z = rng:NextNumber(rect.z0 + 20, rect.z1 - 20)
		local inValley = math.abs(z - valleyZ) < 180
		if free(x, z, 6) and (not inValley or rng:NextNumber() < 0.15) then
			Kit.tree(parent, Vector3.new(x, Regions.groundY(x, z) - 1, z), rng, true)
		end
	end
	-- undergrowth, drawn from Dressing's own random so the layout above stays put
	if Dressing.enabled() then
		for _ = 1, Props.DRESSING.forestFloor do
			breathe()
			local x = Dressing.rng:NextNumber(rect.x0 + 20, rect.x1 - 20)
			local z = Dressing.rng:NextNumber(rect.z0 + 20, rect.z1 - 20)
			if free(x, z, 3) then
				Dressing.undergrowth(parent, Vector3.new(x, Regions.groundY(x, z), z))
			end
		end
	end
	-- dirt road along the valley floor
	Kit.part(
		parent,
		"ValleyRoad",
		Vector3.new(rect.x1 - rect.x0, 0.6, 24),
		CFrame.new((rect.x0 + rect.x1) / 2, 0.3, valleyZ),
		Color3.fromRGB(110, 92, 70),
		Enum.Material.Ground,
		function(road)
			road:SetAttribute("AlongX", true)
			RoadDressing.carriageway(parent, RoadBed.lay(parent, road, "Track", Roads.AGE.Forest, {}))
		end
	)
	-- cabins
	for _ = 1, 14 do
		local x = rng:NextNumber(rect.x0 + 100, rect.x1 - 100)
		local z = rng:NextNumber(rect.z0 + 100, rect.z1 - 100)
		local y = Regions.groundY(x, z)
		if free(x, z, 20) and y < 30 then
			Kit.house(
				parent,
				x,
				z,
				rng:NextNumber(0, math.pi * 2),
				rng,
				Color3.fromRGB(120, 92, 70),
				rng:NextNumber() < 0.5
			)
		end
	end
	-- hunting stands looking over the valley (sniper spots)
	for x = rect.x0 + 600, rect.x1 - 400, 900 do
		for _, side in { -1, 1 } do
			local z = valleyZ + side * 260
			local y = Regions.groundY(x, z)
			local legs = Kit.part(
				parent,
				"StandLegs",
				Vector3.new(2, 18, 2),
				CFrame.new(x, y + 9, z),
				Kit.BARK,
				Enum.Material.Wood
			)
			legs.Name = "Stand"
			local deck = Kit.box(
				parent,
				"StandDeck",
				Vector3.new(8, 1, 8),
				x,
				z,
				Kit.BARK,
				Enum.Material.WoodPlanks,
				0,
				y + 18
			)
			Kit.sandbags(parent, x, z - side * 3, 0, deck.Position.Y + 0.5)
			local ladder = Instance.new("TrussPart")
			ladder.Name = "Ladder"
			ladder.Anchored = true
			ladder.Size = Vector3.new(2, 18, 2)
			ladder.CFrame = CFrame.new(x + 4, y + 9, z)
			ladder.Parent = parent
		end
	end
	for _ = 1, 6 do
		local x = rng:NextNumber(rect.x0 + 200, rect.x1 - 200)
		local z = valleyZ + rng:NextNumber(-60, 60)
		Kit.crate(parent, x, z, rng:NextNumber(0, math.pi))
	end
end

function Regions.reservoir(parent: Instance, district: District, rng: Random)
	local rect = district.rect
	local r = Map.RESERVOIR
	-- the dam across the reservoir mouth, a road on its crest, and the spillway
	local damZ = r.z1 + 30
	local width = (r.x1 - r.x0) + 280
	local dam = Kit.part(
		parent,
		"Dam",
		Vector3.new(width, r.level + 30, 60),
		CFrame.new(0, (r.level + 30) / 2 - 16, damZ),
		Kit.CONCRETE
	)
	-- the modelled faces, bay by bay: buttresses, lift lines and joints downstream, the stained
	-- upstream face, parapets and lamps on the crest; the spillway's gate section stays plain
	local bays = 0
	for x = -width / 2 + 20, width / 2 - 20, 40 do
		if
			math.abs(x) > 84
			and Kit.landmark(parent, "DamBay", CFrame.new(x, 0, damZ) * CFrame.Angles(0, math.pi, 0))
		then
			bays += 1
		end
	end
	if bays > 0 then
		dam.Color = Color3.fromRGB(140, 136, 128)
		dam.Material = Enum.Material.Concrete
	end
	Kit.part(
		parent,
		"DamRoad",
		Vector3.new(width, 1, 20),
		CFrame.new(0, r.level + 14.5, damZ),
		Kit.ASPHALT,
		Enum.Material.Asphalt,
		function(road)
			-- the deck's side shows along the dam, so it stays seen and the bed sits on it; it wears
			-- its own variant, not the yards' asphalt override
			road:SetAttribute("AlongX", true)
			road.MaterialVariant = "AG_RoadWorn"
			RoadDressing.carriageway(
				parent,
				RoadBed.lay(parent, road, "Service", Roads.AGE.Reservoir, {}, true)
			)
		end
	)
	local drop = r.level + 3
	local spillway = Kit.part(
		parent,
		"Spillway",
		Vector3.new(160, 1, math.sqrt(drop * drop + 70 * 70)),
		CFrame.new(0, r.level / 2 - 1, damZ + 65) * CFrame.Angles(math.atan2(drop, 70), 0, 0),
		Color3.fromRGB(150, 190, 210),
		Enum.Material.Glass
	)
	spillway.Transparency = 0.35
	spillway.CanCollide = false
	-- the stepped concrete chute under the falling water
	Kit.landmark(
		parent,
		"Spillway",
		CFrame.new(0, r.level / 2 - 1 + drop / 2, damZ + 30) * CFrame.Angles(0, math.pi, 0)
	)
	Kit.box(
		parent,
		"Turbine Hall",
		Vector3.new(80, 30, 50),
		260,
		damZ + 90,
		Kit.CONCRETE,
		Enum.Material.Concrete
	)
	for _ = 1, 500 do
		local x = rng:NextNumber(rect.x0 + 20, rect.x1 - 20)
		local z = rng:NextNumber(rect.z0 + 20, rect.z1 - 20)
		local inBasin = x > r.x0 - 150 and x < r.x1 + 150 and z < r.z1 + 160
		if not inBasin and free(x, z, 6) then
			Kit.tree(parent, Vector3.new(x, Regions.groundY(x, z) - 1, z), rng, true)
		end
	end
	Kit.crate(parent, 300, damZ + 130, 0)
end

local function tracks(parent: Instance, x0: number, x1: number, z: number)
	local rails = {}
	for _, offset in { -2.4, 2.4 } do
		table.insert(
			rails,
			Kit.part(
				parent,
				"Rail",
				Vector3.new(x1 - x0, 0.6, 0.6),
				CFrame.new((x0 + x1) / 2, 0.3, z + offset),
				Kit.STEEL,
				Enum.Material.Metal
			)
		)
	end
	-- the modelled bed (assets/blender/scripts/build_yards.py): ballast, sleepers and rails in 80s,
	-- the last one flush with the end; the greybox rails stay as the colliders
	local length = x1 - x0
	if Kit.asset(parent, "Yards", "TrackBay", CFrame.new(x0 + math.min(40, length / 2), 0, z)) then
		for _, rail in rails do
			rail.Transparency = 1
		end
		for k = 1, math.ceil(length / 80) - 1 do
			Kit.asset(parent, "Yards", "TrackBay", CFrame.new(x0 + math.min(40 + k * 80, length - 40), 0, z))
		end
	end
end

-- Rolling stock on a line: a boxcar, a tanker or a flatcar of pipes over the greybox car (kept as
-- its collider, cut down to the flatcar's load).
local WAGONS = { "RailBoxcar", "RailBoxcar", "RailBoxcar", "RailTanker", "RailFlatcar" }
local function wagon(parent: Instance, car: BasePart, rng: Random)
	local name = WAGONS[rng:NextInteger(1, #WAGONS)]
	if Kit.asset(parent, "Yards", name, CFrame.new(car.Position.X, 0.6, car.Position.Z)) then
		car.Transparency = 1
		if name == "RailFlatcar" then
			car.Size = Vector3.new(44, 7.4, 9)
			car.Position = Vector3.new(car.Position.X, 1 + 3.7, car.Position.Z)
		end
	end
end

function Regions.railYard(parent: Instance, district: District, rng: Random)
	local rect = district.rect
	local x0, x1 = rect.x0 + 40, rect.x1 - 40
	for band = 0, 2 do
		local bandZ = rect.z0 + 900 + band * 1900
		for line = 0, 7 do
			local z = bandZ + line * 26
			tracks(parent, x0, x1, z)
			-- rail cars standing on some lines
			for _ = 1, 5 do
				local x = rng:NextNumber(x0 + 60, x1 - 60)
				if free(x, z, 30) then
					local car = Kit.box(
						parent,
						"RailCar",
						Vector3.new(44, 10, 9),
						x,
						z,
						Kit.RUST,
						Enum.Material.CorrodedMetal,
						0,
						1
					)
					Kit.tag(car, "CoverObject")
					wagon(parent, car, rng)
				end
			end
		end
		-- container rows between the bands
		for row = 0, 3 do
			local z = bandZ + 300 + row * 60
			for x = x0 + 80, x1 - 80, 26 do
				if rng:NextNumber() < 0.6 and free(x, z, 14) then
					Kit.container(parent, x, z, math.pi / 2, rng)
					if rng:NextNumber() < 0.35 then
						Kit.container(parent, x, z, math.pi / 2, rng, 8.5)
					end
				end
			end
		end
	end
	-- a signal box beside each band of lines, its levers toward them
	for band = 0, 2 do
		local bandZ = rect.z0 + 900 + band * 1900
		local at = CFrame.new(x0 + 220, 0, bandZ - 26) * CFrame.Angles(0, math.pi, 0)
		if free(at.X, at.Z, 12) and Kit.asset(parent, "Yards", "SignalBox", at) then
			Kit.collider(parent, "SignalBox", Vector3.new(12.8, 15.6, 9.8), at * CFrame.new(0, 7.8, 0))
		end
	end
	-- the engine shed: a walk-in steel shed open at both ends, or the old block without the kit
	local shed = CFrame.new(rect.x0 + 400, 0, rect.z1 - 300)
	if Kit.asset(parent, "Yards", "EngineShed", shed) then
		for _, z in { -35, 35 } do
			Kit.collider(parent, "ShedWall", Vector3.new(200, 24, 1), shed * CFrame.new(0, 12, z))
		end
		for _, x in { -100, 100 } do
			for _, span in { { -35, -26 }, { -10, 10 }, { 26, 35 } } do
				Kit.collider(
					parent,
					"ShedWall",
					Vector3.new(1, 18, span[2] - span[1]),
					shed * CFrame.new(x, 9, (span[1] + span[2]) / 2)
				)
			end
			Kit.collider(parent, "ShedWall", Vector3.new(1, 6, 70), shed * CFrame.new(x, 21, 0))
		end
		Kit.collider(parent, "ShedRoof", Vector3.new(200, 1, 70), shed * CFrame.new(0, 24.5, 0))
		Kit.collider(parent, "ShedFloor", Vector3.new(200, 0.6, 70), shed * CFrame.new(0, 0.3, 0))
	else
		Kit.box(
			parent,
			"Depot",
			Vector3.new(200, 34, 70),
			rect.x0 + 400,
			rect.z1 - 300,
			Kit.CONCRETE,
			Enum.Material.Brick
		)
	end
	-- the goods shed: the district kit's warehouse (walk-in, searchable), or the old shell
	if
		Buildings.place(
			parent,
			"Warehouse",
			CFrame.new(rect.x0 + 800, 0, rect.z1 - 320) * CFrame.Angles(0, math.pi / 2, 0)
		) == nil
	then
		Kit.hollow(
			parent,
			Vector3.new(90, 30, 60),
			rect.x0 + 800,
			rect.z1 - 320,
			0,
			Kit.CONCRETE,
			Enum.Material.Brick
		)
	end
	for _ = 1, 10 do
		local x = rng:NextNumber(x0, x1)
		local z = rng:NextNumber(rect.z0 + 100, rect.z1 - 100)
		if free(x, z, 4) then
			Kit.crate(parent, x, z, rng:NextNumber(0, math.pi))
		end
	end
end

local function crane(parent: Instance, x: number, z: number)
	local parts = {}
	for _, dz in { -18, 18 } do
		table.insert(
			parts,
			Kit.part(
				parent,
				"CraneLeg",
				Vector3.new(4, 70, 4),
				CFrame.new(x, 35, z + dz),
				Color3.fromRGB(190, 150, 40),
				Enum.Material.Metal
			)
		)
	end
	table.insert(
		parts,
		Kit.part(
			parent,
			"CraneBoom",
			Vector3.new(160, 6, 44),
			CFrame.new(x + 40, 72, z),
			Color3.fromRGB(190, 150, 40),
			Enum.Material.Metal
		)
	)
	-- the modelled ship-to-shore crane, its boom out over the water (+X)
	if Kit.asset(parent, "Yards", "GantryCrane", CFrame.new(x, 0, z) * CFrame.Angles(0, math.pi, 0)) then
		for _, part in parts do
			part.Transparency = 1
		end
		-- it stands on four legs 16 apart, not the greybox's two
		parts[1]:Destroy()
		parts[2]:Destroy()
		for _, dx in { -8, 8 } do
			for _, dz in { -18, 18 } do
				Kit.collider(parent, "CraneLeg", Vector3.new(3.2, 66, 3.2), CFrame.new(x + dx, 33, z + dz))
			end
		end
	end
end

function Regions.port(parent: Instance, district: District, rng: Random)
	local rect = district.rect
	local shore = Map.SEA.x0
	-- container stacks on the yard
	for x = rect.x0 + 120, shore - 160, 28 do
		for z = rect.z0 + 150, rect.z1 - 150, 70 do
			if rng:NextNumber() < 0.55 and free(x, z, 14) then
				local levels = rng:NextInteger(1, 3)
				for level = 0, levels - 1 do
					Kit.container(parent, x, z, 0, rng, level * 8.5)
				end
			end
		end
	end
	-- quay edge, piers and cranes along the shore
	Kit.part(
		parent,
		"Quay",
		Vector3.new(24, 6, rect.z1 - rect.z0),
		CFrame.new(shore + 10, -2, (rect.z0 + rect.z1) / 2),
		Kit.CONCRETE
	)
	-- the quay's edge: bollards, fenders and ladders along its water face
	for z = rect.z0 + 20, rect.z1 - 20, 40 do
		Kit.asset(parent, "Yards", "QuayEdge", CFrame.new(shore + 22, 0, z) * CFrame.Angles(0, math.pi, 0))
	end
	for z = rect.z0 + 300, rect.z1 - 300, 700 do
		local pier =
			Kit.part(parent, "Pier", Vector3.new(420, 3, 40), CFrame.new(shore + 200, -0.9, z), Kit.CONCRETE)
		-- timber decking on piles in 40s; the slab, run out to the last bay's end, stays as the collider
		if Kit.asset(parent, "Yards", "PierBay", CFrame.new(shore + 10, 0, z)) then
			for x = shore + 50, shore + 410, 40 do
				Kit.asset(parent, "Yards", "PierBay", CFrame.new(x, 0, z))
			end
			pier.Size = Vector3.new(440, 3, 40)
			pier.Position = Vector3.new(shore + 210, -0.9, z)
			pier.Transparency = 1
		end
		crane(parent, shore - 40, z + 200)
	end
	-- the port's sheds: the district kit's warehouse (walk-in, searchable), or the old shell
	for _, z in { rect.z0 + 600, rect.z0 + 2000, rect.z0 + 3400 } do
		if Buildings.place(parent, "Warehouse", CFrame.new(rect.x0 + 300, 0, z)) == nil then
			Kit.hollow(
				parent,
				Vector3.new(140, 34, 80),
				rect.x0 + 300,
				z,
				math.pi / 2,
				Kit.STEEL,
				Enum.Material.CorrodedMetal
			)
		end
	end
	for _ = 1, 8 do
		local x = rng:NextNumber(rect.x0 + 100, shore - 100)
		local z = rng:NextNumber(rect.z0 + 100, rect.z1 - 100)
		if free(x, z, 4) then
			Kit.crate(parent, x, z, 0)
		end
	end
end

return Regions
