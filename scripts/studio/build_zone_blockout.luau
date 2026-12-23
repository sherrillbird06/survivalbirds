-- Studio step (Edit DataModel, an empty local place): lays the Suburbs zone out in grey boxes from
-- Config/SuburbsZone and Util/ZoneLayout, to walk and time before anything is sculpted. Never shipped:
-- every box here is replaced by a Blender model. PART picks what to build: "ground", "boxes" or both.
-- Run it again after changing the layout; it clears only what it made.

local PART = workspace:GetAttribute("BlockoutPart") or "both"
local Shared = game:GetService("ReplicatedStorage").Shared
local Zone, Layout
do -- fresh copies, so an edit shows without reopening Studio
	local config, util = Shared.Config:Clone(), Shared.Util:Clone()
	local box = Instance.new("Folder")
	config.Parent, util.Parent = box, box
	Zone, Layout = require(config.SuburbsZone), require(util.ZoneLayout)
end
assert(not workspace:FindFirstChild("Map"), "this place holds a baked map: open an empty local place")
local terrain = workspace.Terrain
local GRID, DEEP = 4, 80

local function ground()
	terrain:Clear()
	local low, high = Zone.LOW, Zone.HIGH
	local tall = (DEEP + 32) / GRID
	local wide, long = (high.X - low.X) / GRID, (high.Y - low.Y) / GRID
	local STEP = 40
	for bx = 0, wide - 1, STEP do
		for bz = 0, long - 1, STEP do
			local nx, nz = math.min(STEP, wide - bx), math.min(STEP, long - bz)
			local material, fill = table.create(nx), table.create(nx)
			for i = 1, nx do
				material[i], fill[i] = table.create(tall), table.create(tall)
				for j = 1, tall do
					material[i][j] = table.create(nz, Enum.Material.Ground)
					fill[i][j] = table.create(nz, 0)
				end
				local x = low.X + (bx + i - 0.5) * GRID
				local tunnel = math.abs(x - Zone.CULVERT.x) < Zone.CULVERT.half
				for k = 1, nz do
					local z = low.Y + (bz + k - 0.5) * GRID
					-- a voxel filled to o shows its surface at its floor + 2 + 4o
					local h = Layout.height(x, z)
					for j = 1, tall do
						local floor = -DEEP + (j - 1) * GRID
						local o = math.clamp((h - 2 - floor) / GRID, 0, 1)
						if o > 0 and tunnel and math.abs(z - Zone.RAIL_Z) < 44 and h > -6 then
							o = if floor >= -16 and floor < -4 then 0 else o
						end
						fill[i][j][k] = o
						if o == 0 then
							material[i][j][k] = Enum.Material.Air
							if
								(Vector2.new(x, z) - Zone.POND.at).Magnitude < Zone.POND.radius * 1.3
								and floor < Zone.POND.water
							then
								material[i][j][k], fill[i][j][k] = Enum.Material.Water, 1
							end
						end
					end
				end
			end
			local from = Vector3.new(low.X + bx * GRID, -DEEP, low.Y + bz * GRID)
			terrain:WriteVoxels(
				Region3.new(from, from + Vector3.new(nx, tall, nz) * GRID),
				GRID,
				material,
				fill
			)
		end
		task.wait()
	end
end

local root: Folder
local count = 0
local function box(group: string, size: Vector3, at: CFrame, shade: number, solid: boolean?): Part
	local part = Instance.new("Part")
	part.Name = group
	part.Anchored = true
	part.CanCollide = solid ~= false
	part.CanQuery = part.CanCollide
	part.Size, part.CFrame = size, at
	part.Color = Color3.fromRGB(shade, shade, shade + 3)
	part.Material = Enum.Material.SmoothPlastic
	part.Parent = (root:FindFirstChild(group) or error(group)) :: Instance
	count += 1
	if count % 1000 == 0 then
		task.wait()
	end
	return part
end
local function y(x: number, z: number): number
	return Layout.height(x, z)
end

local function boxes()
	local old = workspace:FindFirstChild("ZoneBlockout")
	if old then
		old:Destroy()
	end
	root = Instance.new("Folder")
	root.Name = "ZoneBlockout"
	for _, name in
		{ "Paths", "Houses", "Garages", "Walls", "Landmarks", "Halt", "Train", "Places", "Wrecks", "Cover" }
	do
		local folder = Instance.new("Folder")
		folder.Name = name
		folder.Parent = root
	end
	root.Parent = workspace
	-- lanes and rails, laid along the ground
	for _, path in Zone.PATHS do
		local long = Layout.length(path.points)
		local shade = if path.kind == "Rail"
			then 60
			elseif path.kind == "Asphalt" then 95
			elseif path.kind == "Path" then 165
			else 150
		for along = 0, long - 1, 12 do
			local a = Layout.pointAt(path.points, along)
			local b = Layout.pointAt(path.points, math.min(along + 12.6, long))
			local up = if path.kind == "Rail" then 0.9 else 0.12
			local spur = path.name == "Spur" -- it keeps its own level, over the ravine too
			local ya = if spur then Layout.railHeight(along) else y(a.X, a.Y)
			local yb = if spur then Layout.railHeight(math.min(along + 12.6, long)) else y(b.X, b.Y)
			local p, q = Vector3.new(a.X, ya + up, a.Y), Vector3.new(b.X, yb + up, b.Y)
			box(
				"Paths",
				Vector3.new(path.width, 0.3, (q - p).Magnitude),
				CFrame.lookAt((p + q) / 2, q),
				shade,
				false
			)
		end
	end
	-- houses: a body with a doorway you can stand in, a roof, a shed, a fence round the plot
	for _, lot in Layout.lots() do
		local front = Vector3.new(lot.facing.X, 0, lot.facing.Y)
		local floor = y(lot.at.X, lot.at.Y)
		local at = CFrame.lookAt(
			Vector3.new(lot.at.X, floor, lot.at.Y),
			Vector3.new(lot.at.X, floor, lot.at.Y) + front
		)
		local s, raise = lot.size, if lot.kind == "Log" then 3 else 1.5
		local shade = if lot.open then 205 else 140
		local wall = 1
		box("Houses", Vector3.new(s.X, raise + 1, s.Z), at * CFrame.new(0, (raise - 1) / 2, 0), shade - 40)
		box("Houses", Vector3.new(wall, s.Y, s.Z), at * CFrame.new(-s.X / 2 + 0.5, raise + s.Y / 2, 0), shade)
		box("Houses", Vector3.new(wall, s.Y, s.Z), at * CFrame.new(s.X / 2 - 0.5, raise + s.Y / 2, 0), shade)
		box(
			"Houses",
			Vector3.new(s.X - 2, s.Y, wall),
			at * CFrame.new(0, raise + s.Y / 2, -s.Z / 2 + 0.5),
			shade
		)
		if lot.open then
			local half = (s.X - 2 - 4.5) / 2
			for side = -1, 1, 2 do
				box(
					"Houses",
					Vector3.new(half, s.Y, wall),
					at * CFrame.new(side * (2.25 + half / 2), raise + s.Y / 2, s.Z / 2 - 0.5),
					shade
				)
			end
			box(
				"Houses",
				Vector3.new(4.5, s.Y - 7.5, wall),
				at * CFrame.new(0, raise + 7.5 + (s.Y - 7.5) / 2, s.Z / 2 - 0.5),
				shade
			)
			for step = 1, math.ceil(raise) do
				box(
					"Houses",
					Vector3.new(5, 1, 1.4),
					at * CFrame.new(0, raise - step + 0.5, s.Z / 2 + step * 1.4 - 0.7),
					shade - 40
				)
			end
		else
			box(
				"Houses",
				Vector3.new(s.X - 2, s.Y, wall),
				at * CFrame.new(0, raise + s.Y / 2, s.Z / 2 - 0.5),
				shade
			)
		end
		local rise = s.X / 2 * 0.84
		for side = -1, 1, 2 do
			local wedge = Instance.new("WedgePart")
			wedge.Anchored, wedge.Name, wedge.Material = true, "Roof", Enum.Material.SmoothPlastic
			wedge.Size = Vector3.new(s.Z + 3, rise, s.X / 2 + 1.2)
			wedge.Color = Color3.fromRGB(110, 110, 114)
			wedge.CFrame = at
				* CFrame.new(side * (s.X / 4 + 0.6), raise + s.Y + rise / 2, 0)
				* CFrame.Angles(0, -side * math.pi / 2, 0)
			wedge.Parent = root:FindFirstChild("Houses")
		end
		local sy = y(lot.shed.X, lot.shed.Y)
		box(
			"Houses",
			Vector3.new(11, 8, 9),
			CFrame.lookAlong(Vector3.new(lot.shed.X, sy + 3.5, lot.shed.Y), front),
			150
		)
		-- the fence, in 9-stud bays that follow the ground, open at the gate
		local lane = lot.at + lot.facing * (lot.size.Z / 2 + 6)
		local side = Vector2.new(-lot.facing.Y, lot.facing.X)
		local function fence(a: Vector2, b: Vector2, gate: boolean)
			local bays = math.max(1, math.floor((b - a).Magnitude / 9))
			for n = 0, bays - 1 do
				local p, q = a:Lerp(b, n / bays), a:Lerp(b, (n + 1) / bays)
				local line = math.min(math.abs(p.Y - Zone.RAIL_Z), math.abs(q.Y - Zone.RAIL_Z)) < 14 -- fences stop at the railway
				if not line and not (gate and n == math.floor(bays * 0.7)) then
					local u, w =
						Vector3.new(p.X, y(p.X, p.Y) + 2.5, p.Y), Vector3.new(q.X, y(q.X, q.Y) + 2.5, q.Y)
					box("Walls", Vector3.new(0.4, 5, (w - u).Magnitude), CFrame.lookAt((u + w) / 2, w), 175)
				end
			end
		end
		local l, r = lane + side * lot.plot.X / 2, lane - side * lot.plot.X / 2
		local deep = -lot.facing * (lot.plot.Y - 14)
		fence(l, r, true)
		fence(l, l + deep, false)
	end
	-- garages: roofs you can walk on, open cells with a pit
	for _, cell in Layout.cells() do
		local s = cell.size
		local at = CFrame.new(cell.at.X, 0, cell.at.Y)
			* CFrame.Angles(0, if cell.facing == 1 then 0 else math.pi, 0)
		local shade = if cell.burned then 70 elseif cell.kind == "Metal" then 165 else 130
		if cell.open then
			box("Garages", Vector3.new(0.6, s.Y, s.Z), at * CFrame.new(-s.X / 2 + 0.3, s.Y / 2, 0), shade)
			box("Garages", Vector3.new(0.6, s.Y, s.Z), at * CFrame.new(s.X / 2 - 0.3, s.Y / 2, 0), shade)
			box("Garages", Vector3.new(s.X, s.Y, 0.6), at * CFrame.new(0, s.Y / 2, -s.Z / 2 + 0.3), shade)
			box(
				"Garages",
				Vector3.new(s.X, s.Y - 7.5, 0.6),
				at * CFrame.new(0, (s.Y + 7.5) / 2, s.Z / 2 - 0.3),
				shade
			)
			if not (cell.burned and cell.at.X > 500 and cell.at.X < 512) then
				box("Garages", Vector3.new(s.X, 0.6, s.Z), at * CFrame.new(0, s.Y - 0.3, 0), shade - 30)
			end
			box("Garages", Vector3.new(3, 0.1, 10), at * CFrame.new(0, 0.1, 0), 20, false)
		else
			box("Garages", s, at * CFrame.new(0, s.Y / 2, 0), shade)
			box("Garages", Vector3.new(8.6, 7.5, 0.3), at * CFrame.new(0, 3.75, s.Z / 2), shade + 45)
		end
	end
	local low, high = Zone.GARAGES.low, Zone.GARAGES.high
	local function wall(a: Vector2, b: Vector2)
		local bays = math.floor((b - a).Magnitude / 10)
		for n = 0, bays - 1 do
			local p = a:Lerp(b, (n + 0.5) / bays)
			local open = false
			for _, gate in Zone.GARAGES.gates do
				open = open or (gate - p).Magnitude < 14
			end
			if not open then
				local way = Vector3.new(b.X - a.X, 0, b.Y - a.Y)
				box(
					"Walls",
					Vector3.new(0.7, 9, 10),
					CFrame.lookAlong(Vector3.new(p.X, y(p.X, p.Y) + 4.3, p.Y), way),
					190
				)
			end
		end
	end
	wall(low, Vector2.new(high.X, low.Y))
	wall(Vector2.new(low.X, high.Y), high)
	wall(low, Vector2.new(low.X, high.Y))
	wall(Vector2.new(high.X, low.Y), high)
	-- landmarks as plain masses at their real heights
	local function mass(x: number, z: number, size: Vector3, up: number, shade: number, group: string?)
		box(group or "Landmarks", size, CFrame.new(x, y(x, z) + up + size.Y / 2, z), shade)
	end
	for _, mark in Zone.LANDMARKS do
		local x, z = mark.at.X, mark.at.Y
		if mark.name == "WaterTower" then
			for dx = -1, 1, 2 do
				for dz = -1, 1, 2 do
					mass(x + dx * 8, z + dz * 8, Vector3.new(1.4, 56, 1.4), 0, 90)
				end
			end
			for up = 12, 48, 12 do
				mass(x, z, Vector3.new(17, 0.8, 17), up, 100)
			end
			mass(x, z, Vector3.new(22, 1, 22), 56, 90)
			mass(x, z, Vector3.new(19, 18, 19), 57, 175)
			mass(x, z, Vector3.new(12, 5, 12), 75, 150)
		elseif mark.name == "Chapel" then
			mass(x, z, Vector3.new(20, 16, 34), 0, 150)
			mass(x, z + 6, Vector3.new(16, 12, 16), 16, 140)
			mass(x, z + 6, Vector3.new(8, 10, 8), 28, 150)
			mass(x + 1.5, z + 6, Vector3.new(10, 9, 10), 38, 110)
			mass(x + 2.4, z + 6, Vector3.new(0.6, 5, 0.6), 47, 60)
		elseif mark.name == "GasPoint" then
			mass(x, z, Vector3.new(16, 9, 8), 4, 200)
			mass(x - 18, z + 4, Vector3.new(12, 10, 14), 0, 130)
		elseif mark.name == "DachaGate" then
			mass(x - 9, z, Vector3.new(1.4, 14, 1.4), 0, 120)
			mass(x + 12, z, Vector3.new(1.4, 14, 1.4), 0, 120)
			mass(x + 1.5, z, Vector3.new(22, 3, 0.6), 13, 215)
		end
	end
	-- the halt
	local halt, top = Zone.HALT, Zone.BANK.height
	box("Halt", Vector3.new(halt.length, 3.9, 12), CFrame.new(halt.at.X, top + 1.95 + 0.9, halt.at.Y), 200)
	box("Halt", Vector3.new(16, 9, 6), CFrame.new(halt.at.X + 20, top + 9.3, halt.at.Y + 3), 130)
	box("Halt", Vector3.new(0.6, 18, 0.6), CFrame.new(halt.at.X - 40, top + 13, halt.at.Y + 5), 90)
	for _, dx in { -52, -22, 8, 42 } do -- cover on the platform
		box("Halt", Vector3.new(6, 3.4, 1.6), CFrame.new(halt.at.X + dx, top + 6.5, halt.at.Y + 2), 160)
	end
	for n = 1, 4 do -- steps at its east end
		box(
			"Halt",
			Vector3.new(1.6, 4.8 - n, 8),
			CFrame.new(halt.at.X + halt.length / 2 + n * 1.6 - 0.8, top + (4.8 - n) / 2, halt.at.Y),
			180
		)
	end
	box("Halt", Vector3.new(16, 1, 16), CFrame.new(halt.planks, top + 0.6, 200), 175)
	-- the train in: two armoured metro cars and the shunter that pushes them, doors to the platform, which is
	-- the side away from the water tower
	local rail = top + 1.2
	for side = -1, 1, 2 do
		box(
			"Train",
			Vector3.new(68.6, 11, 9.5),
			CFrame.new(halt.at.X + side * 34.8, rail + 7.5, Zone.RAIL_Z),
			100
		)
	end
	box("Train", Vector3.new(38, 11, 10), CFrame.new(halt.at.X - 89.5, rail + 7, Zone.RAIL_Z), 75)
	-- the spur's bridge: a deck and two girders on a pier either side of the water
	local spur = Layout.path("Spur").points
	local over = Zone.RAIL_BRIDGE
	local from, to = Layout.pointAt(spur, over.from), Layout.pointAt(spur, over.to)
	local u = Vector3.new(from.X, Layout.railHeight(over.from), from.Y)
	local w = Vector3.new(to.X, Layout.railHeight(over.to), to.Y)
	local deck = CFrame.lookAt((u + w) / 2, w)
	box("Places", Vector3.new(12, 1, (w - u).Magnitude + 8), deck * CFrame.new(0, 0.2, 0), 120)
	for side = -1, 1, 2 do
		box("Places", Vector3.new(0.8, 6, (w - u).Magnitude + 4), deck * CFrame.new(side * 6, 2.6, 0), 110)
		local foot = deck * CFrame.new(0, 0, side * (w - u).Magnitude * 0.22)
		local bed = y(foot.X, foot.Z)
		local tall = foot.Y - bed + 2
		box("Places", Vector3.new(9, tall, 4), foot * CFrame.new(0, -tall / 2, 0), 140)
	end
	-- planks where the farm road goes over the spur
	box("Places", Vector3.new(16, 0.5, 26), CFrame.new(882, y(882, -846) + 1, -846), 175)
	-- the smaller places, as one or two masses each
	local farm = {
		{ 768, -930, 180, 14, 42 },
		{ 640, -940, 40, 12, 24 },
		{ 740, -840, 24, 10, 20 },
		{ 930, -790, 60, 16, 30 },
		{ 560, -900, 30, 8, 16 },
	}
	for _, b in farm do
		mass(b[1], b[2], Vector3.new(b[3], b[4], b[5]), 0, 150, "Places")
	end
	local small = {
		Shop = Vector3.new(24, 12, 18),
		Squat = Vector3.new(0, 0, 0),
		BurnedHouse = Vector3.new(6, 10, 5),
		Siding = Vector3.new(10, 12, 44),
		CrossingHut = Vector3.new(10, 9, 10),
		BathHouse = Vector3.new(16, 9, 14),
		Greenhouses = Vector3.new(16, 8, 50),
		Bus = Vector3.new(9, 9, 34),
		Dump = Vector3.new(40, 6, 26),
		Hunters = Vector3.new(6, 16, 6),
		Barrier = Vector3.new(40, 4, 6),
	}
	for _, poi in Zone.POIS do
		local size = small[poi.name]
		if size and size.X > 0 then
			-- the goods wagon stands beside the spur, not on it
			mass(poi.at.X + (if poi.name == "Siding" then 14 else 0), poi.at.Y, size, 0, 155, "Places")
		end
	end
	local bridge = Zone.FOOTBRIDGE
	local a, b =
		Vector3.new(bridge.from.X, y(bridge.from.X, bridge.from.Y) + 0.4, bridge.from.Y),
		Vector3.new(bridge.to.X, y(bridge.to.X, bridge.to.Y) + 0.4, bridge.to.Y)
	box("Places", Vector3.new(6, 0.8, (b - a).Magnitude + 6), CFrame.lookAt((a + b) / 2, b), 190)
	local culvert = Zone.CULVERT
	for _, side in { -1, 1 } do
		box("Places", Vector3.new(1, 9, 84), CFrame.new(culvert.x + side * 5.5, -9, Zone.RAIL_Z), 160)
	end
	box("Places", Vector3.new(12, 1, 84), CFrame.new(culvert.x, -4, Zone.RAIL_Z), 160)
	for _, tree in Layout.trees() do -- a trunk, and the crown's mass over head height
		local x, z, h = tree.at.X, tree.at.Y, tree.height
		box("Cover", Vector3.new(1.2, 8, 1.2), CFrame.new(x, y(x, z) + 3.5, z), 90)
		box(
			"Cover",
			Vector3.new(h * 0.42, h - 7, h * 0.42),
			CFrame.new(x, y(x, z) + 7 + (h - 7) / 2, z) * CFrame.Angles(0, x, 0),
			125,
			false
		)
	end
	-- wrecks, turned as they were left
	local sizes = {
		Lada = Vector3.new(5.75, 5, 14.5),
		Moskvich = Vector3.new(5.6, 5, 14.6),
		Uaz = Vector3.new(6.9, 7.6, 15.6),
		Truck = Vector3.new(8.8, 9.6, 23.8),
		Tractor = Vector3.new(7, 9, 13),
	}
	for _, wreck in Zone.WRECKS do
		local size = sizes[wreck.kind]
		box(
			"Wrecks",
			size,
			CFrame.new(wreck.at.X, y(wreck.at.X, wreck.at.Y) + size.Y / 2, wreck.at.Y)
				* CFrame.Angles(0, math.rad(wreck.turn), 0),
			if wreck.search then 235 else 110
		)
	end
end

if PART ~= "boxes" then
	ground()
end
if PART ~= "ground" then
	boxes()
end
return `{count} boxes, {#Layout.lots()} houses, {#Layout.cells()} garages, {#Layout.searches()} places to search, {#Layout.trees()} trees`
