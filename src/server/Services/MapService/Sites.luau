--!strict
-- Hand-placed sites on the generated map, built from tagged parts the game's
-- systems already read (brief §8): the two safehouses (spawn, stash, ammo,
-- quest givers), the radio tower, the water purifier activity, the Fuel Depot
-- control point, Rust's yard, the hospital and its annex, the Contested Zone
-- helipads, every zone volume (districts, sites, metro), and the enemy spawn
-- markers from Config.Map.SPAWNS.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Kit = require(script.Parent.Kit)
local Regions = require(script.Parent.Regions)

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
local function compound(parent: Instance, center: Vector3, side: number, height: number, color: Color3)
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
			Kit.part(parent, "CompoundWall", size, CFrame.new(position), color, Enum.Material.Concrete)
		end
	end
end

local function stations(parent: Instance, center: Vector3, giverId: string?, giverOffset: Vector3)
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
end

local function haven(parent: Instance, zones: Instance)
	local site = Map.SITES.Haven
	local center = site.position
	compound(parent, center, 180, 10, Kit.CONCRETE)
	stations(parent, center, "Quartermaster", Vector3.new(-40, 0, 0))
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
	zone(zones, "Clinic", center + Vector3.yAxis * 20, Vector3.new(140, 60, 140))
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
	for i = 1, 6 do
		Kit.box(
			parent,
			"TowerBrace",
			Vector3.new(14, 1, 14),
			site.X,
			site.Z,
			Kit.STEEL,
			Enum.Material.Metal,
			0,
			top + i * 24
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
	Kit.hollow(parent, Vector3.new(20, 12, 16), site.X - 18, site.Z + 14, 0, Kit.WHITE, Enum.Material.Metal)
	zone(zones, "RadioTower", Vector3.new(site.X, top + 20, site.Z), Vector3.new(120, 80, 120))
end

local function purifier(parent: Instance, zones: Instance)
	local center = Map.SITES.Purifier.position
	for _, offset in { Vector3.new(-30, 0, -24), Vector3.new(30, 0, -24), Vector3.new(0, 0, 32) } do
		Kit.tank(parent, center.X + offset.X, center.Z + offset.Z, 12, 10)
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
		Kit.tank(parent, center.X - 100 + (i % 3) * 70, center.Z - 80 + math.floor(i / 3) * 90, 18, 26)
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
	local spot = pad(parent, "NamedSpawn_Rust", center, -Vector3.zAxis)
	spot:SetAttribute("NamedId", "Rust")
	Kit.tag(spot, "NamedSpawn")
	zone(zones, "RustYard", center + Vector3.yAxis * 15, Vector3.new(240, 50, 240))
end

local function hospital(parent: Instance, zones: Instance)
	local center = Map.SITES.HospitalMain.position
	Kit.hollow(
		parent,
		Vector3.new(200, 36, 120),
		center.X,
		center.Z - 40,
		0,
		Kit.WHITE,
		Enum.Material.SmoothPlastic
	)
	Kit.hollow(
		parent,
		Vector3.new(90, 36, 70),
		center.X - 150,
		center.Z - 40,
		math.pi / 2,
		Kit.WHITE,
		Enum.Material.SmoothPlastic
	)
	local annex = Vector3.new(center.X + 120, 0, center.Z + 110)
	Kit.hollow(parent, Vector3.new(70, 22, 50), annex.X, annex.Z, 0, Kit.WHITE, Enum.Material.SmoothPlastic)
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
	-- watchtower
	local towerX, towerZ = center.X + 70, center.Z - 70
	for _, corner in
		{ Vector3.new(1, 0, 1), Vector3.new(-1, 0, 1), Vector3.new(1, 0, -1), Vector3.new(-1, 0, -1) }
	do
		Kit.box(
			parent,
			"TowerLeg",
			Vector3.new(1, 24, 1),
			towerX + corner.X * 5,
			towerZ + corner.Z * 5,
			Kit.STEEL
		)
	end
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
	for i = 1, 3 do
		Kit.container(parent, center.X + 60, center.Z + 20 + i * 24, math.pi / 2, rng)
	end
	Kit.crate(parent, center.X - 20, center.Z + 40, 0)
	Kit.crate(parent, center.X + 30, center.Z - 30, 0.4)
	namedSpawn(parent, "Hask", center + Vector3.new(0, 0, -10))
	zone(zones, "MilitiaPost", center + Vector3.yAxis * 15, Vector3.new(230, 50, 230))
end

-- The Lantern Mother's pyre: a ring of standing stones around a fire in the woods.
local function cultShrine(parent: Instance, zones: Instance)
	local center = Map.SITES.CultShrine.position
	for i = 0, 11 do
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
	namedSpawn(parent, "Nightjar", center)
	zone(zones, "RaiderDen", center + Vector3.yAxis * 15, Vector3.new(180, 50, 180))
end

-- Helicopter landings in the Contested Zone (ExtractionService): a pad with an
-- H, the flare stand tagged ExtractionPoint, and low barriers for cover.
local function extractions(parent: Instance)
	local yellow = Color3.fromRGB(220, 180, 40)
	for _, landing in Map.EXTRACTIONS do
		local center = Map.SITES[landing.site].position
		Kit.box(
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
	radioTower(parent, zones)
	purifier(parent, zones)
	fuelDepot(parent, zones, rng)
	rustYard(parent, zones, rng)
	hospital(parent, zones)
	militiaPost(parent, zones, rng)
	cultShrine(parent, zones)
	raiderDen(parent, zones, rng)
	extractions(parent)
	spawnMarkers(parent, halls)
end

return Sites
