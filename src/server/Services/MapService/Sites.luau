--!strict
-- Hand-placed sites on the generated map, built from tagged parts the game's
-- systems already read (brief §8): the two safehouses (spawn, stash, ammo,
-- quest givers), the radio tower, the water purifier activity, the Fuel Depot
-- control point, Rust's yard, the hospital and its annex, the Contested Zone
-- helipads, every zone volume (districts, sites, metro), and the enemy spawn
-- markers from Config.Map.SPAWNS.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local NightLights = require(ReplicatedStorage.Shared.Config.NightLights)
local Theme = require(ReplicatedStorage.Shared.Config.Theme)
local Kit = require(script.Parent.Kit)
local Regions = require(script.Parent.Regions)
local Buildings = require(script.Parent.Buildings)
local Dressing = require(script.Parent.Dressing)

local watchtower = Kit.watchtower

local Sites = {}

local function zone(parent: Instance, zoneId: string, center: Vector3, size: Vector3)
	Kit.marker(parent, `Zone_{zoneId}`, size, CFrame.new(center), function(part: Part)
		part:SetAttribute("ZoneId", zoneId)
		Kit.tag(part, "Zone")
	end)
end

-- Spot facing +X (toward the yard's open side) for a giver or a station.
local function pad(parent: Instance, name: string, position: Vector3, facing: Vector3): Part
	local part = Kit.marker(
		parent,
		name,
		Vector3.new(3, 0.2, 3),
		CFrame.lookAt(position + Vector3.yAxis * 0.1, position + Vector3.yAxis * 0.1 + facing)
	)
	return part
end

-- Square compound wall with a gate on each side.
local function compound(
	parent: Instance,
	center: Vector3,
	side: number,
	height: number,
	color: Color3
): { Part }
	local walls = {}
	local gate = 24
	for _, dir in { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis } do
		local across = Vector3.new(math.abs(dir.Z), 0, math.abs(dir.X))
		local piece = (side - gate) / 2
		for _, s in { -1, 1 } do
			local position = center
				+ dir * (side / 2)
				+ across * s * (gate / 2 + piece / 2)
				+ Vector3.yAxis * (height / 2)
			local size = if dir.X ~= 0 then Vector3.new(2, height, piece) else Vector3.new(piece, height, 2)
			table.insert(
				walls,
				Kit.part(parent, "CompoundWall", size, CFrame.new(position), color, Enum.Material.Concrete)
			)
		end
	end
	return walls
end

local function stations(
	parent: Instance,
	center: Vector3,
	giverId: string?,
	giverOffset: Vector3
): { [string]: Part }
	local stash = Kit.box(
		parent,
		"StashLocker",
		Vector3.new(2, 6, 4),
		center.X - 40,
		center.Z - 30,
		Kit.STEEL,
		Enum.Material.DiamondPlate
	)
	Kit.tag(stash, "StashStation")
	local ammo = Kit.box(
		parent,
		"AmmoCrate",
		Vector3.new(4, 2.5, 3),
		center.X - 40,
		center.Z + 30,
		Kit.OLIVE,
		Enum.Material.Wood
	)
	Kit.tag(ammo, "AmmoStation")
	local bench = Kit.box(
		parent,
		"Workbench",
		Vector3.new(5, 3, 2.4),
		center.X - 34,
		center.Z + 30,
		Kit.OLIVE,
		Enum.Material.WoodPlanks
	)
	Kit.tag(bench, "Workbench")
	if giverId then
		local spot = pad(parent, `Giver_{giverId}`, center + giverOffset, Vector3.xAxis)
		spot:SetAttribute("GiverId", giverId)
		Kit.tag(spot, "QuestGiver")
	end
	Kit.crate(parent, center.X + 30, center.Z - 36, 0)
	-- wardrobe (character customizer), away from the other prompts
	local wardrobe = Kit.box(
		parent,
		"Wardrobe",
		Vector3.new(4, 8, 1),
		center.X + 45,
		center.Z + 10,
		Kit.STEEL,
		Enum.Material.Glass
	)
	wardrobe.Transparency = 0.2
	Kit.tag(wardrobe, "WardrobeStation")
	return { stash = stash, bench = bench, wardrobe = wardrobe }
end

-- A warm lamp on a modelled piece's Lamp part.
local function lampOn(model: Model?, range: number)
	local bulb = model and model:FindFirstChild("Lamp")
	if bulb and bulb:IsA("BasePart") then
		local glow = Instance.new("PointLight")
		glow.Color = NightLights.LAMP
		glow.Range = range
		glow.Brightness = 1.6
		-- no shadows: a light inside a modelled kit piece (box collision hull) is otherwise snuffed out
		glow.Shadows = false
		glow:AddTag(NightLights.TAG)
		glow.Parent = bulb
	end
end

-- Haven's compound in the hub kit (assets/blender/scripts/build_hub.py): scrap walls over the
-- greybox (kept as their colliders), a timber gate frame with a lamp and a board in each gap,
-- lamp posts, and the stations dressed. Nothing happens without the kit.
local function havenDress(
	parent: Instance,
	center: Vector3,
	side: number,
	walls: { Part },
	posts: { [string]: Part }
)
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	if assets == nil or assets:FindFirstChild("Hub") == nil then
		return
	end
	local function facing(at: Vector3): CFrame
		-- local -Z out of the compound
		local out = at - center
		local dir = if math.abs(out.X) > math.abs(out.Z)
			then Vector3.new(math.sign(out.X), 0, 0)
			else Vector3.new(0, 0, math.sign(out.Z))
		return CFrame.lookAt(Vector3.new(at.X, 0, at.Z), Vector3.new(at.X, 0, at.Z) + dir)
	end
	for _, wall in walls do
		wall.Transparency = 1
		local frame = facing(wall.Position)
		local length = math.max(wall.Size.X, wall.Size.Z)
		local bays = math.max(1, math.floor(length / 26 + 0.5))
		for k = 0, bays - 1 do
			Kit.asset(
				parent,
				"Hub",
				"ScrapWall",
				frame * CFrame.new(-length / 2 + (k + 0.5) * length / bays, 0, 0)
			)
		end
	end
	for _, dir in { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis } do
		local at = center + dir * (side / 2)
		local frame = facing(at)
		local gate = Kit.asset(parent, "Hub", "HavenGate", frame)
		lampOn(gate, 26)
		for _, x in { -12.6, 12.6 } do
			Kit.collider(parent, "GatePost", Vector3.new(1.4, 14, 1.4), frame * CFrame.new(x, 7, 0))
		end
		local board = gate and gate:FindFirstChild("Board")
		if board and board:IsA("BasePart") then
			local gui = Instance.new("SurfaceGui")
			gui.Face = Enum.NormalId.Front
			gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
			gui.PixelsPerStud = 30
			gui.LightInfluence = 1
			local text = Instance.new("TextLabel")
			text.BackgroundTransparency = 1
			text.Size = UDim2.fromScale(0.9, 0.8)
			text.Position = UDim2.fromScale(0.05, 0.1)
			text.Text = "HAVEN"
			text.TextScaled = true
			text.FontFace = Theme.FONT_BOLD
			text.TextColor3 = Color3.fromRGB(230, 214, 180)
			text.Parent = gui
			gui.Parent = board
		end
	end
	for _, offset in
		{
			Vector3.new(30, 0, 30),
			Vector3.new(-30, 0, 30),
			Vector3.new(30, 0, -30),
			Vector3.new(-30, 0, -30),
			Vector3.new(0, 0, 62),
			Vector3.new(0, 0, -62),
			Vector3.new(62, 0, 0),
			Vector3.new(-62, 0, 0),
		}
	do
		local at = CFrame.lookAt(center + offset, center)
		lampOn(Kit.asset(parent, "Hub", "LampPost", at), 30)
		Kit.collider(parent, "LampPost", Vector3.new(0.5, 11, 0.5), at * CFrame.new(0, 5.5, 0))
	end
	-- the stations: a locker pair over the stash, the bench, the wardrobe
	local stash = posts.stash
	for _, z in { -1.2, 1.2 } do
		Kit.asset(
			parent,
			"Hub",
			"StashLocker",
			CFrame.new(stash.Position.X, 0, stash.Position.Z + z) * CFrame.Angles(0, -math.pi / 2, 0)
		)
	end
	stash.Transparency = 1
	local bench = posts.bench
	Kit.asset(
		parent,
		"Hub",
		"Workbench",
		CFrame.new(bench.Position.X, 0, bench.Position.Z) * CFrame.Angles(0, math.pi, 0)
	)
	bench.Transparency = 1
	local wardrobe = posts.wardrobe
	Kit.asset(
		parent,
		"Hub",
		"Wardrobe",
		CFrame.new(wardrobe.Position.X, 0, wardrobe.Position.Z) * CFrame.Angles(0, math.pi / 2, 0)
	)
	wardrobe.Transparency = 1
end

local function haven(parent: Instance, zones: Instance)
	local site = Map.SITES.Haven
	local center = site.position
	local walls = compound(parent, center, 180, 10, Kit.CONCRETE)
	local posts = stations(parent, center, "Quartermaster", Vector3.new(-40, 0, 0))
	havenDress(parent, center, 180, walls, posts)
	Kit.hollow(
		parent,
		Vector3.new(50, 24, 34),
		center.X + 40,
		center.Z + 50,
		math.pi,
		Kit.CONCRETE,
		Enum.Material.Concrete
	)
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "HavenSpawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(10, 1, 10)
	spawn.Position = center + Vector3.new(20, 0.5, 0)
	spawn.Neutral = true
	spawn.Transparency = 0.7
	spawn.Duration = 8
	spawn.Parent = parent
	zone(zones, "Safehouse", center + Vector3.yAxis * 20, Vector3.new(190, 60, 190))
end

local function clinic(parent: Instance, zones: Instance)
	local center = Map.SITES.Clinic.position
	compound(parent, center, 130, 10, Kit.WHITE)
	stations(parent, center, "Researcher", Vector3.new(-40, 0, 0))
	Kit.hollow(
		parent,
		Vector3.new(44, 20, 30),
		center.X + 30,
		center.Z + 30,
		math.pi,
		Kit.WHITE,
		Enum.Material.SmoothPlastic
	)
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "ClinicSpawn" -- where a death in the South-east comes round (Config/Areas)
	spawn.Anchored = true
	spawn.Size = Vector3.new(10, 1, 10)
	spawn.Position = center + Vector3.new(-10, 0.5, -10)
	spawn.Neutral = true
	spawn.Transparency = 0.7
	spawn.Duration = 8
	spawn.Parent = parent
	zone(zones, "Clinic", center + Vector3.yAxis * 20, Vector3.new(140, 60, 140))
end

-- The North's shelter by Uptown station (Config/Areas): a walled yard with a hut where a death in
-- the North comes round, safe like the others.
local function shelter(parent: Instance, zones: Instance)
	local center = Map.SITES.Shelter.position
	compound(parent, center, 90, 8, Kit.CONCRETE)
	Kit.hollow(
		parent,
		Vector3.new(30, 14, 22),
		center.X + 18,
		center.Z + 18,
		math.pi,
		Kit.CONCRETE,
		Enum.Material.Concrete
	)
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "ShelterSpawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(10, 1, 10)
	spawn.Position = center + Vector3.new(-12, 0.5, -12)
	spawn.Neutral = true
	spawn.Transparency = 0.7
	spawn.Duration = 8
	spawn.Parent = parent
	zone(zones, "Shelter", center + Vector3.yAxis * 20, Vector3.new(100, 60, 100))
end

-- The Ridge's modelled set pieces (assets/blender/scripts/build_ridge.py, Assets.Ridge), placed
-- standing on their origin; nil when the kit isn't in the place (the greybox stays then).
local function ridge(parent: Instance, name: string, at: CFrame): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local kit = assets and assets:FindFirstChild("Ridge")
	local source = kit and kit:FindFirstChild(name)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	local model = source:Clone()
	model:PivotTo(at)
	model.Parent = parent
	return model
end

local MAST_HEIGHT = 176 -- RadioMast's lattice, to its top platform

-- An invisible collider in a placed model's frame (the kit's meshes don't collide).
local function solidAt(parent: Instance, frame: CFrame, offset: Vector3, size: Vector3, shape: Enum.PartType?)
	local part = Instance.new("Part")
	part.Name = "Collider"
	part.Anchored = true
	part.Transparency = 1
	part.CastShadow = false
	part.CanTouch = false
	if shape then
		part.Shape = shape
	end
	part.Size = size
	part.CFrame = frame * CFrame.new(offset)
	part.Parent = parent
end

local function radioTower(parent: Instance, zones: Instance)
	local site = Map.SITES.RadioTower.position
	local top = Regions.groundY(site.X, site.Z)
	Kit.box(
		parent,
		"TowerPad",
		Vector3.new(60, 2, 60),
		site.X,
		site.Z,
		Kit.CONCRETE,
		Enum.Material.Concrete,
		0,
		top - 1
	)
	local mast = ridge(parent, "RadioMast", CFrame.new(site.X, top + 0.5, site.Z))
	if mast then
		-- the ladder up its south face: an invisible truss to climb, leaning in with the lattice
		local foot = Vector3.new(site.X, top + 0.5, site.Z - 4.1)
		local head = Vector3.new(site.X, top + 0.5 + MAST_HEIGHT - 4, site.Z - 1.9)
		local truss = Instance.new("TrussPart")
		truss.Name = "MastLadder"
		truss.Anchored = true
		truss.Transparency = 1
		truss.Size = Vector3.new(2, math.floor((head - foot).Magnitude / 2) * 2, 2)
		truss.CFrame = CFrame.lookAt((foot + head) / 2, (foot + head) / 2 + Vector3.zAxis, (head - foot).Unit)
			* CFrame.new(0, 0, 0.6)
		truss.Parent = mast
		-- the two rest platforms
		for _, z in { MAST_HEIGHT * 0.45, MAST_HEIGHT - 6 } do
			local r = 7 + (2.6 - 7) * (z / MAST_HEIGHT) + 2.2
			solidAt(
				mast,
				CFrame.new(site.X, top + 0.5, site.Z) * CFrame.Angles(0, 0, math.pi / 2),
				Vector3.new(z - 0.2, 0, 0),
				Vector3.new(0.4, r * 2, r * 2),
				Enum.PartType.Cylinder
			)
		end
		-- guy wires out to three anchors
		for k = 0, 2 do
			local angle = k * 2 * math.pi / 3 + math.pi / 6
			local ax, az = site.X + math.cos(angle) * 72, site.Z + math.sin(angle) * 72
			local ay = Regions.groundY(ax, az)
			local anchor = ridge(parent, "MastAnchor", CFrame.new(ax, ay, az) * CFrame.Angles(0, -angle, 0))
			for _, height in { 0.5, 0.85 } do
				local from = Vector3.new(site.X, top + MAST_HEIGHT * height, site.Z)
				local to = Vector3.new(ax, ay + 2.4, az)
				local wire = Instance.new("Part")
				wire.Name = "GuyWire"
				wire.Anchored = true
				wire.CanCollide = false
				wire.CanQuery = false
				wire.CanTouch = false
				wire.Material = Enum.Material.Metal
				wire.Color = Color3.fromRGB(70, 72, 74)
				wire.Shape = Enum.PartType.Cylinder
				wire.Size = Vector3.new((to - from).Magnitude, 0.12, 0.12)
				wire.CFrame = CFrame.lookAt((from + to) / 2, to) * CFrame.Angles(0, math.pi / 2, 0)
				wire.Parent = anchor or parent
			end
		end
		-- a red lamp at the top that a crossing player picks out at night
		local lamp = Instance.new("PointLight")
		lamp.Color = Color3.fromRGB(255, 60, 40)
		lamp.Range = 30
		lamp.Brightness = 2
		local holder = Instance.new("Attachment")
		holder.Position = Vector3.new(0, MAST_HEIGHT + 14.4, 0)
		lamp.Parent = holder
		holder.Parent = mast.PrimaryPart or mast:FindFirstChildWhichIsA("BasePart", true)
	else
		Kit.box(
			parent,
			"RadioTower",
			Vector3.new(6, 160, 6),
			site.X,
			site.Z,
			Kit.STEEL,
			Enum.Material.DiamondPlate,
			0,
			top + 1
		)
	end
	local transmitter = Kit.box(
		parent,
		"Transmitter",
		Vector3.new(3, 3, 2),
		site.X + 10,
		site.Z,
		Kit.OLIVE,
		Enum.Material.Metal,
		0,
		top + 1
	)
	transmitter:SetAttribute("InteractId", "Transmitter")
	transmitter:SetAttribute("ActionText", "Repair")
	transmitter:SetAttribute("HoldSeconds", 3)
	Kit.tag(transmitter, "QuestInteract")
	local hutAt = CFrame.new(site.X - 30, top + 0.5, site.Z + 24) * CFrame.Angles(0, math.pi, 0)
	local hut = ridge(parent, "MastHut", hutAt)
	if hut then
		for _, wall in
			{
				{ Vector3.new(7.8, 5.3, 0), Vector3.new(0.4, 9, 12) },
				{ Vector3.new(-7.8, 5.3, 0), Vector3.new(0.4, 9, 12) },
				{ Vector3.new(0, 5.3, 5.8), Vector3.new(16, 9, 0.4) },
				{ Vector3.new(4.9, 5.3, -5.8), Vector3.new(6.2, 9, 0.4) },
				{ Vector3.new(-4.9, 5.3, -5.8), Vector3.new(6.2, 9, 0.4) },
				{ Vector3.new(0, 10.05, 0), Vector3.new(17, 0.5, 13) },
			}
		do
			solidAt(hut, hutAt, wall[1], wall[2])
		end
	else
		Kit.hollow(
			parent,
			Vector3.new(20, 12, 16),
			site.X - 18,
			site.Z + 14,
			0,
			Kit.WHITE,
			Enum.Material.Metal
		)
	end
	zone(zones, "RadioTower", Vector3.new(site.X, top + 20, site.Z), Vector3.new(120, 80, 120))
end

local function purifier(parent: Instance, zones: Instance)
	local center = Map.SITES.Purifier.position
	for _, offset in { Vector3.new(-30, 0, -24), Vector3.new(30, 0, -24), Vector3.new(0, 0, 32) } do
		-- open concrete settling tanks
		local tank = Kit.tank(parent, center.X + offset.X, center.Z + offset.Z, 12, 10)
		tank.Color = Color3.fromRGB(132, 128, 120)
		tank.Material = Enum.Material.Concrete
	end
	Kit.part(
		parent,
		"WaterPurifier",
		Vector3.new(7, 7, 7),
		CFrame.new(center.X, 3.5, center.Z) * CFrame.Angles(0, 0, math.rad(90)),
		Kit.STEEL,
		Enum.Material.Metal
	).Shape =
		Enum.PartType.Cylinder
	local controls = Kit.box(
		parent,
		"PurifierControls",
		Vector3.new(3, 3, 1.5),
		center.X,
		center.Z + 7,
		Kit.OLIVE,
		Enum.Material.Metal
	)
	controls:SetAttribute("ActivityId", "PurifierHold")
	Kit.tag(controls, "ActivityStart")
	for _, offset in
		{ Vector3.new(14, 0, 0), Vector3.new(-14, 0, 0), Vector3.new(0, 0, -14), Vector3.new(0, 0, 20) }
	do
		Kit.barrier(
			parent,
			center.X + offset.X,
			center.Z + offset.Z,
			if offset.X ~= 0 then math.pi / 2 else 0
		)
	end
	zone(zones, "Purifier", center + Vector3.yAxis * 8, Vector3.new(90, 30, 90))
end

local function fuelDepot(parent: Instance, zones: Instance, rng: Random)
	local center = Map.SITES.FuelDepot.position
	compound(parent, center, 320, 8, Kit.RUST)
	for i = 0, 5 do
		local tank =
			Kit.tank(parent, center.X - 100 + (i % 3) * 70, center.Z - 80 + math.floor(i / 3) * 90, 18, 26)
		-- the modelled tank: welded courses, a coned roof, a stair round it, pipes at its foot
		local at = CFrame.new(tank.Position.X, 0, tank.Position.Z) * CFrame.Angles(0, i * 1.9, 0)
		if Kit.landmark(parent, "FuelTank", at) then
			tank.Transparency = 1
		end
	end
	for _ = 1, 10 do
		Kit.sandbags(
			parent,
			center.X + rng:NextNumber(-120, 120),
			center.Z + rng:NextNumber(-120, 120),
			rng:NextNumber(0, math.pi)
		)
	end
	for _ = 1, 6 do
		Kit.container(
			parent,
			center.X + rng:NextNumber(-130, 130),
			center.Z + rng:NextNumber(40, 130),
			rng:NextNumber(0, math.pi),
			rng
		)
	end
	Kit.crate(parent, center.X + 60, center.Z + 20, 0)
	zone(zones, "ScavCamp", center + Vector3.yAxis * 15, Vector3.new(330, 50, 330))
end

local function rustYard(parent: Instance, zones: Instance, rng: Random)
	local center = Map.SITES.RustYard.position
	-- a ring of stacked containers around Rust's spot, open to the south
	for i = 0, 13 do
		local angle = i / 14 * math.pi * 2
		if math.abs(angle - math.pi / 2) > 0.4 then
			local x = center.X + math.cos(angle) * 90
			local z = center.Z + math.sin(angle) * 90
			Kit.container(parent, x, z, -angle, rng)
			if i % 2 == 0 then
				Kit.container(parent, x, z, -angle, rng, 8.5)
			end
		end
	end
	watchtower(parent, CFrame.new(center.X - 50, 0, center.Z + 45) * CFrame.Angles(0, math.rad(135), 0))
	local spot = pad(parent, "NamedSpawn_Rust", center, -Vector3.zAxis)
	spot:SetAttribute("NamedId", "Rust")
	Kit.tag(spot, "NamedSpawn")
	zone(zones, "RustYard", center + Vector3.yAxis * 15, Vector3.new(240, 50, 240))
end

local function hospital(parent: Instance, zones: Instance)
	local center = Map.SITES.HospitalMain.position
	-- the wings in the Hospital style's rendered walls and window panels, overgrown like the city
	local function wing(size: Vector3, x: number, z: number, yaw: number)
		local color, material, variant = Dressing.wallLook("Hospital", Kit.WHITE, Enum.Material.Plaster)
		Dressing.facadeShell(Kit.hollow(parent, size, x, z, yaw, color, material), "Hospital", variant)
		Dressing.building(parent, CFrame.new(x, size.Y / 2, z) * CFrame.Angles(0, yaw, 0), size, 0.8, true)
	end
	wing(Vector3.new(200, 36, 120), center.X, center.Z - 40, 0)
	wing(Vector3.new(90, 36, 70), center.X - 150, center.Z - 40, math.pi / 2)
	local annex = Vector3.new(center.X + 120, 0, center.Z + 110)
	wing(Vector3.new(70, 22, 50), annex.X, annex.Z, 0)
	local cache = Kit.box(
		parent,
		"MedicalCache",
		Vector3.new(3, 2, 2),
		annex.X + 10,
		annex.Z + 8,
		Kit.WHITE,
		Enum.Material.SmoothPlastic
	)
	cache:SetAttribute("ItemId", "MedicalSupplies")
	cache:SetAttribute("ActionText", "Recover")
	Kit.tag(cache, "QuestPickup")
	zone(zones, "HospitalAnnex", annex + Vector3.yAxis * 12, Vector3.new(90, 34, 70))
	-- ambulances and barriers in the forecourt
	for i = 0, 3 do
		Kit.tag(
			Kit.box(
				parent,
				"Ambulance",
				Vector3.new(8, 8, 18),
				center.X - 60 + i * 40,
				center.Z + 60,
				Kit.WHITE,
				Enum.Material.Metal,
				0.3
			),
			"CoverObject"
		)
	end
end

local function namedSpawn(parent: Instance, namedId: string, position: Vector3)
	local spot = pad(parent, `NamedSpawn_{namedId}`, position, -Vector3.zAxis)
	spot:SetAttribute("NamedId", namedId)
	Kit.tag(spot, "NamedSpawn")
end

-- Colonel Hask's outpost: a sandbagged compound with a watchtower and a bunker.
local function militiaPost(parent: Instance, zones: Instance, rng: Random)
	local center = Map.SITES.MilitiaPost.position
	compound(parent, center, 220, 6, Kit.OLIVE)
	for _ = 1, 14 do
		Kit.sandbags(
			parent,
			center.X + rng:NextNumber(-90, 90),
			center.Z + rng:NextNumber(-90, 90),
			rng:NextNumber(0, math.pi)
		)
	end
	Kit.hollow(
		parent,
		Vector3.new(44, 14, 30),
		center.X - 50,
		center.Z - 50,
		0,
		Kit.OLIVE,
		Enum.Material.Concrete
	)
	-- watchtower, its ladder toward the compound
	local towerX, towerZ = center.X + 70, center.Z - 70
	local modelled = watchtower(parent, CFrame.new(towerX, 0, towerZ))
	local legs: { Vector3 } = if modelled
		then {}
		else {
			Vector3.new(1, 0, 1),
			Vector3.new(-1, 0, 1),
			Vector3.new(1, 0, -1),
			Vector3.new(-1, 0, -1),
		}
	for _, corner in legs do
		Kit.box(
			parent,
			"TowerLeg",
			Vector3.new(1, 24, 1),
			towerX + corner.X * 5,
			towerZ + corner.Z * 5,
			Kit.STEEL
		)
	end
	if not modelled then
		Kit.box(
			parent,
			"TowerDeck",
			Vector3.new(14, 1, 14),
			towerX,
			towerZ,
			Kit.STEEL,
			Enum.Material.DiamondPlate,
			0,
			24
		)
	end
	for i = 1, 3 do
		Kit.container(parent, center.X + 60, center.Z + 20 + i * 24, math.pi / 2, rng)
	end
	Kit.crate(parent, center.X - 20, center.Z + 40, 0)
	Kit.crate(parent, center.X + 30, center.Z - 30, 0.4)
	namedSpawn(parent, "Hask", center + Vector3.new(0, 0, -10))
	zone(zones, "MilitiaPost", center + Vector3.yAxis * 15, Vector3.new(230, 50, 230))
end

-- The Lantern Mother's pyre: a ring of standing stones around a fire in the woods.
-- The overgrown mall in the Financial Ruins (Assets.District.MallAtrium, the user's atrium
-- reference): two levels of shops round a glass-roofed atrium. It stands on its own colliders
-- and search spots like any city building; shafts of light come down through the broken roof.
local function mallAtrium(parent: Instance)
	local site = Map.SITES.Mall
	if site == nil then
		return
	end
	local ground = Regions.groundY(site.position.X, site.position.Z)
	local frame = CFrame.new(site.position.X, ground, site.position.Z)
	local body = Buildings.place(parent, "MallAtrium", frame)
	if body == nil then
		return
	end
	local mall = body.Parent :: Instance
	local rng = Random.new(31)
	for _ = 1, 7 do
		local x, z = rng:NextNumber(-44, 44), rng:NextNumber(-14, 14)
		local top = Instance.new("Attachment")
		local foot = Instance.new("Attachment")
		top.WorldPosition = (frame * CFrame.new(x, 41, z)).Position
		foot.WorldPosition = (frame * CFrame.new(x + 6, 0.5, z + 3)).Position
		local anchor = Instance.new("Part")
		anchor.Name = "LightShaft"
		anchor.Anchored = true
		anchor.CanCollide = false
		anchor.CanQuery = false
		anchor.CanTouch = false
		anchor.Transparency = 1
		anchor.Size = Vector3.one
		anchor.CFrame = frame
		top.Parent = anchor
		foot.Parent = anchor
		local beam = Instance.new("Beam")
		beam.Attachment0 = top
		beam.Attachment1 = foot
		beam.Width0 = rng:NextNumber(4, 7)
		beam.Width1 = beam.Width0 * 1.6
		beam.Color = ColorSequence.new(Color3.fromRGB(255, 240, 210))
		beam.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.82),
			NumberSequenceKeypoint.new(0.7, 0.9),
			NumberSequenceKeypoint.new(1, 1),
		})
		beam.LightEmission = 0.6
		beam.LightInfluence = 0
		beam.FaceCamera = true
		beam.Segments = 1
		beam.Parent = anchor
		anchor.Parent = mall
	end
end

local function cultShrine(parent: Instance, zones: Instance)
	local center = Map.SITES.CultShrine.position
	local ground = Regions.groundY(center.X, center.Z)
	local modelled = ridge(parent, "ShrinePyre", CFrame.new(center.X, ground, center.Z)) ~= nil
	if modelled then
		local chapelAt = CFrame.new(
			center.X - 34,
			Regions.groundY(center.X - 34, center.Z + 30),
			center.Z + 30
		) * CFrame.Angles(0, math.rad(200), 0)
		local chapel = ridge(parent, "ShrineChapel", chapelAt)
		if chapel then
			for _, wall in
				{
					{ Vector3.new(8, 2.5, 0), Vector3.new(1.4, 5, 28) },
					{ Vector3.new(-8, 2.5, 0), Vector3.new(1.4, 5, 28) },
					{ Vector3.new(0, 2.5, 14), Vector3.new(16, 5, 1.4) },
					{ Vector3.new(5, 2.5, -14), Vector3.new(6, 5, 1.4) },
					{ Vector3.new(-5, 2.5, -14), Vector3.new(6, 5, 1.4) },
				}
			do
				solidAt(chapel, chapelAt, wall[1], wall[2])
			end
		end
		-- a ring of bone totems, lanterns between them
		for i = 0, 11 do
			local angle = i / 12 * math.pi * 2
			local x, z = center.X + math.cos(angle) * 40, center.Z + math.sin(angle) * 40
			local name = if i % 2 == 0 then "ShrineTotem" else "ShrineLantern"
			local placed = ridge(
				parent,
				name,
				CFrame.new(x, Regions.groundY(x, z), z) * CFrame.Angles(0, -angle - math.pi / 2, 0)
			)
			if placed and name == "ShrineLantern" then
				local glass = placed:FindFirstChild("LanternGlow", true)
				if glass and glass:IsA("BasePart") then
					local light = Instance.new("PointLight")
					light.Color = Color3.fromRGB(255, 170, 90)
					light.Range = 18
					light.Brightness = 1.4
					-- no shadows: a light inside a modelled kit piece (box collision hull) is otherwise snuffed out
					light.Shadows = false
					light.Parent = glass
				end
			end
		end
	end
	for i = 0, (if modelled then -1 else 11) do
		local angle = i / 12 * math.pi * 2
		local height = if i % 3 == 0 then 16 else 11
		Kit.box(
			parent,
			"StandingStone",
			Vector3.new(4, height, 3),
			center.X + math.cos(angle) * 46,
			center.Z + math.sin(angle) * 46,
			Color3.fromRGB(82, 80, 76),
			Enum.Material.Slate,
			-angle
		)
	end
	local pyre =
		Kit.box(parent, "Pyre", Vector3.new(8, 3, 8), center.X, center.Z, Kit.BARK, Enum.Material.Wood)
	if modelled then
		pyre.Transparency = 1 -- the modelled pyre shows; this keeps its collider, fire and glow
	end
	local fire = Instance.new("Fire")
	fire.Size = 12
	fire.Heat = 14
	fire.Parent = pyre
	local glow = Instance.new("PointLight")
	glow.Color = Color3.fromRGB(255, 150, 70)
	glow.Range = 40
	glow.Brightness = 2
	glow.Parent = pyre
	Kit.crate(parent, center.X + 24, center.Z + 10, 0.8)
	namedSpawn(parent, "LanternMother", center + Vector3.new(0, 0, 18))
	zone(zones, "CultShrine", center + Vector3.yAxis * 15, Vector3.new(170, 50, 170))
end

-- Nightjar's den: a stacked-container fort on the docks.
local function raiderDen(parent: Instance, zones: Instance, rng: Random)
	local center = Map.SITES.RaiderDen.position
	for i = 0, 9 do
		local angle = i / 10 * math.pi * 2
		if math.abs(angle - math.pi) > 0.4 then
			local x = center.X + math.cos(angle) * 70
			local z = center.Z + math.sin(angle) * 70
			Kit.container(parent, x, z, -angle, rng)
			Kit.container(parent, x, z, -angle, rng, 8.5)
		end
	end
	for _ = 1, 6 do
		Kit.barrier(
			parent,
			center.X + rng:NextNumber(-45, 45),
			center.Z + rng:NextNumber(-45, 45),
			rng:NextNumber(0, math.pi)
		)
	end
	Kit.crate(parent, center.X - 10, center.Z + 30, 0)
	Kit.crate(parent, center.X + 25, center.Z - 20, 1.2)
	-- a lookout over the container wall, its ladder facing in
	watchtower(parent, CFrame.new(center.X + 40, 0, center.Z - 40) * CFrame.Angles(0, math.rad(-45), 0))
	namedSpawn(parent, "Nightjar", center)
	zone(zones, "RaiderDen", center + Vector3.yAxis * 15, Vector3.new(180, 50, 180))
end

-- Helicopter landings in the Contested Zone (ExtractionService): a pad with an
-- H, the flare stand tagged ExtractionPoint, and low barriers for cover.
local function extractions(parent: Instance)
	local yellow = Color3.fromRGB(220, 180, 40)
	for _, landing in Map.EXTRACTIONS do
		local center = Map.SITES[landing.site].position
		local helipad = Kit.box(
			parent,
			"Helipad",
			Vector3.new(34, 0.4, 34),
			center.X,
			center.Z,
			Kit.CONCRETE,
			Enum.Material.Concrete
		)
		for _, dx in { -5, 5 } do
			Kit.box(
				parent,
				"HelipadMark",
				Vector3.new(2, 0.1, 14),
				center.X + dx,
				center.Z,
				yellow,
				Enum.Material.SmoothPlastic,
				0,
				0.4
			)
		end
		Kit.box(
			parent,
			"HelipadMark",
			Vector3.new(8, 0.1, 2),
			center.X,
			center.Z,
			yellow,
			Enum.Material.SmoothPlastic,
			0,
			0.4
		)
		-- the modelled pad (the greybox stays as its collider) and cover in rings round it: Hesco
		-- walls close in, sandbag nests and a wreck further out, a container stack, a floodlight
		if Kit.military(parent, "Helipad", CFrame.new(center.X, 0, center.Z)) then
			for _, child in parent:GetChildren() do
				if child.Name == "HelipadMark" and child:IsA("BasePart") then
					child:Destroy()
				end
			end
			helipad.Transparency = 1
			local turn = (#landing.id * 0.7) % (math.pi / 2)
			for k = 0, 4 do
				local angle = turn + k * math.pi * 2 / 5
				local at = Vector3.new(center.X + math.cos(angle) * 42, 0, center.Z + math.sin(angle) * 42)
				Kit.hesco(parent, CFrame.lookAt(at, Vector3.new(center.X, 0, center.Z)))
			end
			for k = 0, 2 do
				local angle = turn + math.pi / 5 + k * math.pi * 2 / 3
				Kit.sandbags(
					parent,
					center.X + math.cos(angle) * 62,
					center.Z + math.sin(angle) * 62,
					-angle + math.pi / 2
				)
			end
			local rng = Random.new(#landing.id * 97)
			local far = turn + math.pi * 0.9
			Kit.container(parent, center.X + math.cos(far) * 78, center.Z + math.sin(far) * 78, -far, rng)
			Kit.container(
				parent,
				center.X + math.cos(far) * 78,
				center.Z + math.sin(far) * 78,
				-far,
				rng,
				8.5
			)
			local wreck = turn + math.pi * 1.6
			Kit.car(parent, center.X + math.cos(wreck) * 84, center.Z + math.sin(wreck) * 84, wreck, rng)
			local lamp = turn + math.pi * 0.25
			Kit.lightTower(
				parent,
				CFrame.lookAt(
					Vector3.new(center.X + math.cos(lamp) * 26, 0, center.Z + math.sin(lamp) * 26),
					Vector3.new(center.X, 0, center.Z)
				),
				Vector3.new(center.X, 0, center.Z)
			)
		end
		local stand = Kit.box(
			parent,
			"ExtractionFlare",
			Vector3.new(1.4, 4, 1.4),
			center.X + 19,
			center.Z,
			Kit.STEEL,
			Enum.Material.Metal
		)
		stand:SetAttribute("ExtractionId", landing.id)
		Kit.tag(stand, "ExtractionPoint")
		for _, corner in
			{ Vector3.new(1, 0, 1), Vector3.new(-1, 0, 1), Vector3.new(1, 0, -1), Vector3.new(-1, 0, -1) }
		do
			local yaw = if corner.X == corner.Z then math.pi / 4 else -math.pi / 4
			Kit.tag(
				Kit.box(
					parent,
					"Barrier",
					Vector3.new(8, 3.5, 2),
					center.X + corner.X * 24,
					center.Z + corner.Z * 24,
					Kit.CONCRETE,
					Enum.Material.Concrete,
					yaw
				),
				"CoverObject"
			)
		end
	end
end

local function spawnMarkers(parent: Instance, halls: { [string]: Vector3 })
	for index, spawn in Map.SPAWNS do
		local position: Vector3? = spawn.position
		if spawn.station then
			position = halls[spawn.station]
		elseif position and position.Y == 0 then -- a given height (a metro tunnel) is kept
			position = Vector3.new(position.X, Regions.groundY(position.X, position.Z), position.Z)
		end
		if position then
			local marker = Kit.marker(
				parent,
				`{spawn.kind}Spawn{index}`,
				Vector3.new(4, 1, 4),
				CFrame.new(position + Vector3.yAxis * 0.5)
			)
			marker:SetAttribute("Respawn", spawn.respawn)
			marker:SetAttribute("Time", spawn.time)
			if spawn.kind == "Squad" then
				marker:SetAttribute("Faction", spawn.faction or "Scavengers")
				marker:SetAttribute("Roles", table.concat(spawn.roles or { "Rusher" }, ","))
				if spawn.patrol then
					marker:SetAttribute("Patrol", spawn.patrol)
				end
				Kit.tag(marker, "NpcSpawn")
			else
				marker:SetAttribute("Creature", spawn.creature or "PackHunter")
				Kit.tag(marker, "CreatureSpawn")
			end
		end
	end
end

-- Builds every site. `zones` is the persistent zone container; `metroVolumes`
-- and `halls` come from the metro builder.
function Sites.build(
	parent: Instance,
	zones: Instance,
	rng: Random,
	metroVolumes: { { center: Vector3, size: Vector3 } },
	halls: { [string]: Vector3 }
)
	for _, district in Map.DISTRICTS do
		local rect = district.rect
		zone(
			zones,
			district.id,
			Vector3.new((rect.x0 + rect.x1) / 2, 290, (rect.z0 + rect.z1) / 2),
			Vector3.new(rect.x1 - rect.x0, 640, rect.z1 - rect.z0)
		)
	end
	for _, volume in metroVolumes do
		zone(zones, "Metro", volume.center, volume.size)
	end
	haven(parent, zones)
	clinic(parent, zones)
	shelter(parent, zones)
	radioTower(parent, zones)
	purifier(parent, zones)
	fuelDepot(parent, zones, rng)
	rustYard(parent, zones, rng)
	hospital(parent, zones)
	militiaPost(parent, zones, rng)
	cultShrine(parent, zones)
	mallAtrium(parent)
	raiderDen(parent, zones, rng)
	extractions(parent)
	spawnMarkers(parent, halls)
end

return Sites
