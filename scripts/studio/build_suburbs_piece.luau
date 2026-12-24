-- Studio step (Edit DataModel, an empty local place): builds the Suburbs' lanes and garages from Util/SuburbsPiece:
-- the ground, every Blender piece of the kit, and the plants. It needs ServerStorage.SuburbsKit
-- (stage_suburbs.luau), the ground variants (stage_zone_kit.luau) and ServerStorage.ZonePlantKit
-- (stage_plants.luau). Workspace attribute PiecePart picks one step: "ground", "sculpted", "pieces",
-- "shade", "plants", "far", "light" or "view". Run a step again after a change; it clears only what it made.

local AssetService = game:GetService("AssetService")
local CollectionService = game:GetService("CollectionService")
local EncodingService = game:GetService("EncodingService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local MaterialService = game:GetService("MaterialService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Shared = ReplicatedStorage.Shared
local Zone = require(Shared.Config.SuburbsZone)
local Layout = require(Shared.Util.ZoneLayout)
local Land = require(Shared.Util.SuburbsLand)
local Piece = require(Shared.Util.SuburbsPiece)
local Coop = require(Shared.Util.SuburbsCoop)
local Palette = require(Shared.Util.TerrainPalette)
local PlantConfig = require(Shared.Config.ZonePlants)
local ZoneMeadow = require(Shared.Util.ZoneMeadow)
local ZonePlants = require(Shared.Util.ZonePlants)
local SuburbsKit = require(Shared.Config.SuburbsKit)
local Ground = require(game:GetService("ServerScriptService").Server.Config.SuburbsGround)
local ZoneKitConfig = require(Shared.Config.ZoneKit)
local ZoneKit = require(Shared.Util.ZoneKit)

assert(game.PlaceId == 0, "a published place: open a local test place")
assert(not workspace:FindFirstChild("Map"), "this place holds a baked map: open an empty test place")
local STEP = workspace:GetAttribute("PiecePart")
local terrain = workspace.Terrain
local GRID, DEEP = 4, 40
local LOADED = 448 -- Build.STREAM_RADIUS.Suburbs
local UNDER = 1.4 -- the terrain lies this far below the sculpted ground, whose own shape is walked on
local LOW, HIGH = Zone.LOW, Zone.HIGH -- the ground is sculpted from one side of the zone to the other
local STREAM = -13.55 -- the water stands in the hollows of the stream's bed
local function folder(name: string): Folder
	local old = workspace:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local new = Instance.new("Folder")
	new.Name = name
	return new
end

local function ground(): string
	local staged = ServerStorage:FindFirstChild("ZoneKit")
	local missing = Palette.apply(terrain, MaterialService)
	assert(#missing == 0, "variants missing: " .. table.concat(missing, ", "))
	Palette.applyWater(terrain)
	if staged then -- terrain shows no map held in memory: give each slot its map's average colour
		for _, entry in Palette.plan() do
			local average = staged.Grounds[entry.variant]:GetAttribute("Average")
			-- and a flat base: cinder's and ballast's stand up in lumps
			local lumpy = entry.base == Enum.Material.Basalt or entry.base == Enum.Material.Slate
			terrain:SetMaterialSlot(
				entry.slot,
				if lumpy then Enum.Material.Ground else entry.base,
				if lumpy then "" else entry.variant,
				average
			)
		end
	end
	terrain:Clear()
	local tall = (DEEP + 32) / GRID
	local wide, long = (HIGH.X - LOW.X) / GRID, (HIGH.Y - LOW.Y) / GRID
	for bx = 0, wide - 1, 40 do
		for bz = 0, long - 1, 40 do
			local nx, nz = math.min(40, wide - bx), math.min(40, long - bz)
			local index, solid, water = table.create(nx), table.create(nx), table.create(nx)
			for i = 1, nx do
				index[i], solid[i], water[i] = table.create(tall), table.create(tall), table.create(tall)
				for j = 1, tall do
					index[i][j], solid[i][j], water[i][j] =
						table.create(nz, 0), table.create(nz, 0), table.create(nz, 0)
				end
				local x = LOW.X + (bx + i - 0.5) * GRID
				for k = 1, nz do
					local z = LOW.Y + (bz + k - 0.5) * GRID
					local h = Piece.height(x, z) - UNDER
					local name, wet = Piece.ground(x, z)
					local slot = Palette.slotOf(name, wet)
					local spot, level = Vector2.new(x, z), -math.huge
					if Layout.toPond(x, z) < Zone.POND.radius * 1.2 then
						level = Zone.POND.water
					elseif
						math.abs(z - Zone.RAIL_Z) > 50
						and Layout.toPath(Zone.RAVINE.points, spot) < Zone.RAVINE.floor + 4
					then
						level = STREAM
						h -= 3 -- the engine drops water that is only a film
					end
					for j = 1, tall do -- filled to o, soil shows its surface at the voxel's floor + 2 + 4o, water at + 4o
						local o = math.clamp((h - 2 + DEEP - (j - 1) * GRID) / GRID, 0, 1)
						index[i][j][k], solid[i][j][k] = if o > 0 then slot else 0, o
						water[i][j][k] = math.clamp((level + DEEP - (j - 1) * GRID) / GRID, 0, 1 - o)
					end
				end
			end
			local from = Vector3.new(LOW.X + bx * GRID, -DEEP, LOW.Y + bz * GRID)
			local region = Region3.new(from, from + Vector3.new(nx, tall, nz) * GRID)
			terrain:WriteVoxelChannels(
				region,
				GRID,
				{ SolidMaterialIndex = index, SolidOccupancy = solid, LiquidOccupancy = water }
			)
		end
		task.wait()
	end
	return `{wide * long} columns of ground`
end

local function inside(x: number, z: number): boolean
	for _, box in Piece.PLANTED do
		if x > box.low.X and x < box.high.X and z > box.low.Y and z < box.high.Y then
			return true
		end
	end
	return false
end

-- Studio lets go of data made in memory, so the sculpted tiles come from ServerStorage.SuburbsStage before the import.
local function unpack(source: Instance): any
	local chunks = source:GetChildren()
	table.sort(chunks, function(a, b)
		return a.Name < b.Name
	end)
	local text = table.create(#chunks)
	for i, chunk in chunks do
		text[i] = (chunk :: StringValue).Value
	end
	local packed = EncodingService:Base64Decode(buffer.fromstring(table.concat(text)))
	local plain = EncodingService:DecompressBuffer(packed, Enum.CompressionAlgorithm.Zstd)
	return HttpService:JSONDecode(buffer.tostring(plain))
end

-- One tile of sculpted ground, wearing its ground's maps and tint.
local function tile(source: Instance, look: string, middle: Vector3, walked: boolean): (MeshPart, number)
	local data = unpack(source)
	local made = AssetService:CreateEditableMesh()
	local points, uvs, normals = {}, {}, {}
	for i = 1, #data.v, 3 do
		table.insert(points, made:AddVertex(Vector3.new(data.v[i], data.v[i + 1], data.v[i + 2])))
		table.insert(normals, made:AddNormal(Vector3.new(data.n[i], data.n[i + 1], data.n[i + 2])))
	end
	for i = 1, #data.uv, 2 do
		table.insert(uvs, made:AddUV(Vector2.new(data.uv[i], data.uv[i + 1])))
	end
	for i = 1, #data.t, 3 do
		local a, b, c = data.t[i] + 1, data.t[i + 1] + 1, data.t[i + 2] + 1
		local face = made:AddTriangle(points[a], points[b], points[c])
		made:SetFaceUVs(face, { uvs[a], uvs[b], uvs[c] })
		made:SetFaceNormals(face, { normals[a], normals[b], normals[c] })
	end
	local fixed = AssetService:CreateEditableMeshAsync(Content.fromObject(made), { FixedSize = true })
	made:Destroy()
	local part = AssetService:CreateMeshPartAsync(Content.fromObject(fixed), {
		CollisionFidelity = if walked
			then Enum.CollisionFidelity.PreciseConvexDecomposition
			else Enum.CollisionFidelity.Box,
	})
	part.Name = look
	part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, walked, walked, false
	part.CastShadow = false
	part.Material = Enum.Material.SmoothPlastic
	part.Position = middle
	ServerStorage.ZoneKit.Grounds[look]:Clone().Parent = part
	return part, #data.t / 3
end

-- The sculpted ground. Carries on where it left off: a call has a time limit. Workspace attribute PieceReach
-- ("x,z,studs") builds only the tiles that near a spot, as a player there has them loaded, and clears the rest.
-- Only the ground round the houses and garages, and within attribute PieceWalk studs of that spot, can be walked on
-- in this preview; the imported tiles all can.
local function sculpted(): string
	local clock = os.clock()
	local out = workspace:FindFirstChild("PieceGround") or Instance.new("Folder")
	out.Name = "PieceGround"
	CollectionService:AddTag(out, PlantConfig.GROUND)
	out.Parent = workspace
	local walk = workspace:GetAttribute("PieceWalk") or -1
	local reach = workspace:GetAttribute("PieceReach")
	local at, studs = Vector3.zero, math.huge
	if reach then
		local x, z, far = string.match(reach, "^(.-),(.-),(.+)$")
		at, studs = Vector3.new(tonumber(x) :: number, 0, tonumber(z) :: number), tonumber(far) :: number
	end
	local parts, triangles = 0, 0
	for _, source in ServerStorage.SuburbsStage.Ground:GetChildren() do
		local info = Ground.TILES[source.Name] :: any
		local off = (info.middle - at) * Vector3.new(1, 0, 1)
		off = (off:Abs() - info.size / 2):Max(Vector3.zero) * Vector3.new(1, 0, 1)
		local there = out:FindFirstChild(source.Name)
		if off.Magnitude > studs then
			if there then
				there:Destroy()
			end
			continue
		elseif there then
			continue
		elseif os.clock() - clock > 100 then
			return `{parts} tiles so far: run again for the rest`
		end
		local walked = off.Magnitude <= walk -- exact collision takes too much of Studio's memory to give the whole zone here
		for _, box in Piece.PLANTED do
			local low, high = info.middle - info.size / 2, info.middle + info.size / 2
			walked = walked
				or (high.X > box.low.X and low.X < box.high.X and high.Z > box.low.Y and low.Z < box.high.Y)
		end
		local part, count = tile(source, Palette.variant(info.ground, info.wet), info.middle, walked)
		part.Name = source.Name
		part.Parent = out
		parts += 1
		triangles += count
		if parts % 10 == 0 then
			task.wait()
		end
	end
	return `{parts} more tiles, {triangles} triangles`
end

local TRIMS = { -- old paint on the window frames, no two neighbours alike
	Color3.fromRGB(196, 210, 214),
	Color3.fromRGB(222, 206, 176),
	Color3.fromRGB(190, 204, 184),
	Color3.fromRGB(226, 224, 216),
}
local LOGS = { -- how grey each house has weathered
	Color3.fromRGB(222, 236, 226),
	Color3.fromRGB(240, 240, 224),
	Color3.fromRGB(204, 216, 208),
	Color3.fromRGB(232, 230, 212),
}
-- Day coming in through a wall's windows and off its sills: the sky's own light stops at the walls. A thin
-- unseen plate under the ceiling, tipped down into the room, so that nothing at the sill burns out and the
-- outside of the wall keeps the sky's light alone; light() sets how bright.
local INWARD = { Front = Vector3.zAxis, Left = -Vector3.xAxis, Right = Vector3.xAxis } -- which way is in
local function daylight(item: any, wall: string): Part
	local info = SuburbsKit.PIECES[item.piece]
	local inward = INWARD[wall]
	local plate = Instance.new("Part")
	plate.Name = "Daylight"
	plate.Transparency = 1
	plate.Anchored, plate.CanCollide, plate.CanQuery, plate.CanTouch = true, false, false, false
	plate.CastShadow = false
	plate.Size = Vector3.new(info.size:Dot(Vector3.one - inward:Abs() - Vector3.yAxis) * 0.75, 0.6, 0.1)
	local at = Vector3.new(info.middle.X, 0, info.middle.Z) + Vector3.yAxis * 11.2 + inward * 1.6
	plate.CFrame = item.frame * CFrame.lookAt(at, at + inward - Vector3.yAxis * 0.8)
	local glow = Instance.new("SurfaceLight")
	glow.Face, glow.Angle, glow.Range, glow.Shadows = Enum.NormalId.Front, 150, 30, false
	glow.Brightness = 0
	glow.Parent = plate
	return plate
end

-- Roblox climbs a truss, so an unseen one stands in each ladder.
local LADDERS = { Coop_Ladder_01 = 10, Coop_LadderTall_01 = 12 } -- how high, in the two-stud steps a truss comes in
local function rungs(frame: CFrame, tall: number): TrussPart
	local truss = Instance.new("TrussPart")
	truss.Name = "Rungs"
	truss.Size = Vector3.new(2, tall, 2)
	truss.CFrame = frame * CFrame.new(0, tall / 2, -0.4)
	truss.Anchored, truss.CanTouch, truss.CanQuery = true, false, false
	truss.Transparency, truss.CastShadow = 1, false
	return truss
end

-- Workspace attribute PieceNear ("x,z,studs") puts up only what stands near a spot, so that a look at one street
-- needn't hold the whole zone in Studio's memory.
local function pieces(): string
	local close = workspace:GetAttribute("PieceNear")
	local spot, studs = Vector3.zero, math.huge
	if close then
		local x, z, far = string.match(close, "^(.-),(.-),(.+)$")
		spot, studs = Vector3.new(tonumber(x) :: number, 0, tonumber(z) :: number), tonumber(far) :: number
	end
	local out = folder("SuburbsPiece")
	local kit = ServerStorage.SuburbsKit
	-- The tower comes and goes whole, so LandmarkController never swaps its far copy for half of it.
	local tower = Instance.new("Model")
	tower.Name = "WaterTower"
	tower.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	tower:SetAttribute("Landmark", "WaterTower")
	CollectionService:AddTag(tower, "LandmarkNear")
	tower.Parent = out
	local list = Piece.build()
	local counts, houses = {}, 0
	local opened: { [Vector3]: boolean }, logs: { [Vector3]: Color3 } = {}, {}
	for n, house in Piece.HOUSES do
		opened[house.frame.Position] = house.open
		logs[house.frame.Position] = LOGS[n * 3 % #LOGS + 1]
	end
	for i, item in list do
		if ((item.frame.Position - spot) * Vector3.new(1, 0, 1)).Magnitude > studs then
			continue
		end
		if ZoneKitConfig.PIECES[item.piece] then
			ZoneKit.place(ServerStorage.ZoneKit, item.piece, item.frame).Parent = out
			counts.Halt = (counts.Halt or 0) + 1
			continue
		end
		local source = kit:FindFirstChild(item.piece)
		assert(source, `the kit has no {item.piece}`)
		local model = source:Clone()
		model:PivotTo(item.frame)
		if item.search then
			model:SetAttribute("Search", true)
		end
		if LADDERS[item.piece] then
			rungs(item.frame, LADDERS[item.piece]).Parent = model
		end
		if (SuburbsKit.PIECES[item.piece] :: any).sheet == "Izba_Logs" and logs[item.frame.Position] then
			for _, part in model:GetChildren() do
				part.SurfaceAppearance.Color = logs[item.frame.Position]
			end
		end
		local wall = string.match(item.piece, "^Izba_%a_Win(%a+)$")
		if wall then
			houses += if string.match(item.piece, "Front$") then 1 else 0
			for _, part in model:GetChildren() do
				part.SurfaceAppearance.Color = TRIMS[houses % #TRIMS + 1]
			end
			if opened[item.frame.Position] then
				daylight(item, wall).Parent = model
			end
		end
		model.Parent = if string.match(item.piece, "^Tower_") then tower else out
		local sort = string.match(item.piece, "^%a+") :: string
		counts[sort] = (counts[sort] or 0) + 1
		if i % 400 == 0 then
			task.wait()
		end
	end
	out.Parent = workspace
	local report = {}
	for sort, count in counts do
		table.insert(report, `{count} {sort}`)
	end
	table.sort(report)
	return `{#list} pieces: {table.concat(report, ", ")}`
end

-- Preview only: a mesh made in memory casts no shadow in Studio (an imported one does), so plain dark blocks
-- stand inside what should cast one. The solid parts of a wall are found by looking at its collider.
local function shade(): string
	local out = folder("PreviewShade")
	local built = workspace.SuburbsPiece
	local count = 0
	local function block(size: Vector3, at: CFrame, shape: Enum.PartType?)
		local part = Instance.new("Part")
		part.Shape = shape or Enum.PartType.Block
		part.Size, part.CFrame = size, at
		part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
		part.Material, part.Color = Enum.Material.SmoothPlastic, Color3.fromRGB(38, 34, 31)
		part.Parent = out
		count += 1
	end
	local only = RaycastParams.new()
	only.FilterType = Enum.RaycastFilterType.Include
	-- fills a wall's solid parts: `face` is on its outside, looking out; `deep` is how far in the blocks stand
	local function wall(model: Instance, face: CFrame, wide: number, tall: number, deep: number)
		only.FilterDescendantsInstances = { model }
		local GRAIN = 0.5
		local nx, ny = math.floor(wide / GRAIN), math.floor(tall / GRAIN)
		local solid: { { boolean } } = {}
		for j = 1, ny do
			solid[j] = {}
			for i = 1, nx do
				local from = face * Vector3.new((i - 0.5) * GRAIN - wide / 2, (j - 0.5) * GRAIN, -1)
				solid[j][i] = workspace:Raycast(from, -face.LookVector * 2.4, only) ~= nil
			end
		end
		for j = 1, ny do
			local i = 1
			while i <= nx do
				if not solid[j][i] then
					i += 1
					continue
				end
				local last, top = i, j
				while last < nx and solid[j][last + 1] do
					last += 1
				end
				local whole = true
				while whole and top < ny do
					for k = i, last do
						whole = whole and solid[top + 1][k]
					end
					top += if whole then 1 else 0
				end
				for y = j, top do
					for k = i, last do
						solid[y][k] = false
					end
				end
				local size = Vector3.new(last - i + 1, top - j + 1, 0) * GRAIN + Vector3.zAxis * 0.24
				local at = Vector3.new((i + last - 1) / 2 * GRAIN - wide / 2, (j + top - 1) / 2 * GRAIN, deep)
				block(size, face * CFrame.new(at))
				i = last + 1
			end
		end
	end
	-- The block that fits inside a piece, found by looking at its mesh from both sides along its thinnest way:
	-- its size and place in the piece's own space, or nil if nothing would stay hidden.
	local cores: { [string]: any } = {}
	local function core(piece: string, info: any, fill: Vector3): (Vector3?, Vector3?)
		if cores[piece] ~= nil then
			return cores[piece].size, cores[piece].at
		end
		cores[piece] = {}
		local model = ServerStorage.SuburbsKit:FindFirstChild(piece)
			or ServerStorage.ZoneKit:FindFirstChild(piece, true)
		local home = if model:IsA("Model") then model:GetPivot() else model.CFrame * CFrame.new(-info.middle)
		local size = info.size
		local thin = if size.X <= size.Y and size.X <= size.Z
			then Vector3.xAxis
			elseif size.Y <= size.Z then Vector3.yAxis
			else Vector3.zAxis
		local u = if thin == Vector3.xAxis then Vector3.yAxis else Vector3.xAxis
		local w = thin:Cross(u):Abs()
		local reach = size:Dot(thin)
		local sides: { { number } } = { {}, {} }
		local parts = if model:IsA("MeshPart") then { model } else model:GetDescendants()
		for i = -5, 5 do
			for j = -5, 5 do
				local spot = info.middle
					+ u * (size * fill):Dot(u) * i / 10.2
					+ w * (size * fill):Dot(w) * j / 10.2
				for n, way in { 1, -1 } do
					local nearest = math.huge
					for _, part in parts do
						if not part:IsA("MeshPart") then
							continue
						end
						local mesh = part.MeshContent.Object :: EditableMesh
						local scale = part.Size / mesh:GetSize()
						local from =
							part.CFrame:PointToObjectSpace(home * (spot - thin * way * (reach / 2 + 1)))
						local along = part.CFrame:VectorToObjectSpace(home:VectorToWorldSpace(thin * way))
						local _, hit =
							mesh:RaycastLocal(from / scale + mesh:GetCenter(), (along * (reach + 2)) / scale)
						if hit then
							nearest =
								math.min(nearest, (((hit - mesh:GetCenter()) * scale) - from):Dot(along))
						end
					end
					if nearest < math.huge then
						table.insert(sides[n], nearest - 1)
					end
				end
			end
		end
		if #sides[1] < 90 then -- mostly open
			return nil, nil
		end
		table.sort(sides[1])
		table.sort(sides[2])
		local low = sides[1][math.ceil(#sides[1] * 0.96)] + 0.03
		local high = reach - sides[2][math.ceil(#sides[2] * 0.96)] - 0.03
		if high - low < 0.05 then
			return nil, nil
		end
		cores[piece].size = size * fill * (Vector3.one - thin) + thin * (high - low)
		cores[piece].at = info.middle + thin * ((low + high) / 2 - reach / 2)
		return cores[piece].size, cores[piece].at
	end
	-- Short blocks down the middles of the logs in a burned wall, wherever there is log on both sides of them.
	local function charred(model: Instance)
		for _, part in if model:IsA("MeshPart") then { model } else model:GetDescendants() do
			if not part:IsA("MeshPart") or part.Transparency == 1 then
				continue
			end
			local mesh = part.MeshContent.Object :: EditableMesh
			local size, middle = mesh:GetSize(), mesh:GetCenter()
			local scale = part.Size / size
			local walls = {} -- a piece is one wall, or two that meet at a corner
			for _, side in { Vector3.zAxis, -Vector3.zAxis, Vector3.xAxis, -Vector3.xAxis } do
				local along = if side.X == 0 then Vector3.xAxis else Vector3.zAxis
				if size:Dot(along) > 3 then
					table.insert(walls, { side = side, along = along })
				end
			end
			for _, one in walls do
				local side, along = one.side, one.along
				local out2 = side * (size:Dot(side:Abs()) / 2 + 0.5)
				for y = 0.45, size.Y - 0.3, 0.45 do
					local from: Vector3?, last: Vector3?
					local function close()
						if from and last and (last - from).Magnitude > 0.9 then
							local reach = (last - from).Magnitude
							block(
								Vector3.new(reach, 0.3, 0.16),
								part.CFrame
									* CFrame.lookAt(
										((from + last) / 2 - middle) * scale,
										((from + last) / 2 - middle) * scale + side
									)
							)
						end
						from, last = nil, nil
					end
					for t = 0.6, size:Dot(along) - 0.6, 0.6 do
						local spot = middle
							+ along * (t - size:Dot(along) / 2)
							+ Vector3.yAxis * (y - size.Y / 2)
						local _: any, hit = mesh:RaycastLocal(spot + out2, side * -1.9)
						local back: Vector3?
						if hit then
							_, back = mesh:RaycastLocal(hit - side * 1.6, side * 1.5)
						end
						local thick = if hit and back then (hit - back):Dot(side) else 0
						if hit and thick > 0.45 then
							local at = hit - side * (thick / 2)
							if last and math.abs((at - last):Dot(side)) > 0.1 then
								close()
							end
							from, last = from or at, at
						else
							close()
						end
					end
					close()
				end
				task.wait()
			end
		end
	end
	local SLABS = { -- how much of its width and height a block may take; its depth is found
		Garage_Roof = Vector3.new(0.95, 1, 0.97),
		Garage_Door = Vector3.new(0.9, 0.95, 1),
		Work_Door = Vector3.new(0.9, 0.95, 1),
		Gate_Wall = Vector3.new(0.9, 0.9, 1),
		Halt_Slab = Vector3.new(0.97, 1, 0.97),
		Halt_Kassa = Vector3.new(0.9, 0.7, 0.9),
		Shelter_Roof = Vector3.new(0.95, 1, 0.94),
		Shelter_Wall = Vector3.new(0.94, 0.9, 1),
		Shelter_Side = Vector3.new(0.88, 0.88, 1),
		Shelter_Box = Vector3.new(0.88, 0.88, 1),
	}
	local BULKS = { -- lumps: a block well inside
		Yard_Shed = Vector3.new(0.7, 0.6, 0.7),
		Yard_Woodpile = Vector3.new(0.8, 0.6, 0.5),
		Tin_Shut = Vector3.new(0.9, 0.7, 0.9),
		Coop_Sofa = Vector3.new(0.8, 0.4, 0.7),
		Coop_Fridge = Vector3.new(0.8, 0.9, 0.8),
		Coop_Drum = Vector3.new(0.34, 0.6, 0.34),
		Camp_FireDrum = Vector3.new(0.4, 0.5, 0.4),
	}
	local FIXED: { [string]: { { Vector3 } } } =
		{ -- cars: under their floors and in their beds, out of sight of an open door
			Burned_Stove = { { Vector3.new(7.2, 7.4, 5.4), Vector3.new(-3.57, 4.2, 1.2) } },
			Wreck_Lada = { { Vector3.new(10.5, 1.4, 4.6), Vector3.new(0, 1.8, 0) } },
			Wreck_Moskvich = { { Vector3.new(9.5, 1.4, 4.8), Vector3.new(-1.6, 1.8, 0) } },
			Wreck_Uaz = { { Vector3.new(13.6, 0.6, 4.8), Vector3.new(0, 1.55, 0) } },
			Wreck_Truck = { { Vector3.new(20, 0.9, 2.2), Vector3.new(0, 2.6, 0) } },
			Wreck_TruckBed = { -- a board is out of it
				{ Vector3.new(12.6, 0.06, 5), Vector3.new(5, 4.3, -1.6) },
				{ Vector3.new(12.6, 0.06, 1.8), Vector3.new(5, 4.3, 3.1) },
			},
		}
	local up: { [Vector3]: boolean } = {} -- what pieces() put up
	for _, model in built:GetDescendants() do
		if model:IsA("Model") then
			up[model:GetPivot().Position // 1] = true
		end
	end
	for _, item in Piece.build() do
		if SuburbsKit.PIECES[item.piece] and not up[item.frame.Position // 1] then
			continue
		end
		local info: any = SuburbsKit.PIECES[item.piece] or ZoneKitConfig.PIECES[item.piece]
		local base = string.match(item.piece, "^%a+_%a+") :: string
		for _, one in FIXED[base] or ({} :: { { Vector3 } }) do
			block(one[1], item.frame * CFrame.new(one[2]))
		end
		if BULKS[base] then
			block(info.size * BULKS[base], item.frame * CFrame.new(info.middle))
		elseif SLABS[base] then
			local size, at = core(item.piece, info, SLABS[base])
			if size and at then
				block(size, item.frame * CFrame.new(at))
			end
		end
		if item.piece == "Tin_Open_01" then -- under the sheets of its two slopes
			for s = -1, 1, 2 do
				block(
					Vector3.new(5.1, 0.1, 20),
					item.frame
						* CFrame.new(s * 2.56, 7.9, 10.4)
						* CFrame.Angles(0, 0, -s * math.atan2(1.6, 5.12))
				)
			end
		end
		local side = string.match(item.piece, "^Izba_%a_Roof(%a+)$")
		if side then -- a plate from the eave to the ridge, between the sheets and the rafters
			local size = info.size
			local s = math.sign(info.middle.X)
			local slope = math.atan2(size.Y - 0.9, size.X - 0.4)
			local plate = CFrame.new(info.middle - Vector3.yAxis * 0.35) * CFrame.Angles(0, 0, -s * slope)
			block(Vector3.new(math.sqrt(size.X ^ 2 + size.Y ^ 2) - 1.2, 0.12, size.Z - 1), item.frame * plate)
		elseif item.piece == "Tower_Shaft_01" then
			local turn = CFrame.Angles(0, 0, math.pi / 2)
			local size = Vector3.new(info.size.Y * 0.98, info.size.X * 0.62, info.size.X * 0.62)
			block(size, item.frame * CFrame.new(info.middle) * turn, Enum.PartType.Cylinder)
		elseif item.piece == "Tower_House_01" then
			local turn = CFrame.Angles(0, 0, math.pi / 2)
			local size = Vector3.new(info.size.Y * 0.94, info.size.X * 0.86, info.size.X * 0.86)
			block(size, item.frame * CFrame.new(info.middle) * turn, Enum.PartType.Cylinder)
		end
	end
	for _, house in Piece.HOUSES do
		local w, d, h = house.size.X / 2, house.size.Y / 2, 12.2
		for _, model in built:GetChildren() do
			if
				model.Name == `House_{house.kit}_Walls`
				and (model:GetPivot().Position - house.frame.Position).Magnitude < 0.1
			then
				local up = 2.6 -- over the stones
				for turn = 0, 3 do
					local long = turn % 2 == 0
					local face = house.frame
						* CFrame.Angles(0, turn * math.pi / 2, 0)
						* CFrame.new(0, up, -(if long then d else w))
					wall(model, face, 2 * (if long then w else d), h, 0) -- in the middle of the logs
				end
			end
		end
		task.wait()
	end
	for _, house in Land.SPECIAL do -- the shop's walls and roof, and the logs the fire left
		for _, model in built:GetChildren() do
			local kit = SuburbsKit.PIECES[model.Name]
			if not kit or (model:GetPivot().Position - house.frame.Position).Magnitude > 0.1 then
				continue
			elseif model.Name == "Shop_Stop_01" then
				for turn = 0, 3 do
					local long = turn % 2 == 0
					local face = house.frame
						* CFrame.Angles(0, turn * math.pi / 2, 0)
						* CFrame.new(0, 0, -(if long then 15 else 12))
					wall(model, face, if long then 22 else 28, 11, 0.7)
				end
				local slope = math.atan2(6.4, 12)
				for s = -1, 1, 2 do
					block(
						Vector3.new(14.4, 0.12, 31.6),
						house.frame
							* CFrame.new(s * 6.5, 17.38 - 6.5 * math.tan(slope), 0)
							* CFrame.Angles(0, 0, -s * slope)
					)
				end
			elseif
				string.match(model.Name, "^Burned_[FBL]%a+_0")
				and model.Name ~= "Burned_Base_01"
				and model.Name ~= "Burned_Fallen_01"
			then
				charred(model)
			end
		end
		task.wait()
	end
	-- Where a tree's trunk stands low down and at a fifth of its height, and its width there, all as shares of
	-- the mesh, found by looking through it from two sides; nil if no straight block would stay hidden.
	local trunks: { [string]: any } = {}
	local function trunk(piece: string): any
		if trunks[piece] == nil then
			local mesh = ServerStorage.ZonePlantKit[piece].MeshContent.Object :: EditableMesh
			local size, middle = mesh:GetSize(), mesh:GetCenter()
			local function across(axis: Vector3, over: Vector3, y: number): (number?, number?)
				local from = middle + over + Vector3.yAxis * size.Y * (y - 0.5)
				local far = axis * size.Magnitude
				local _, near = mesh:RaycastLocal(from - far, far * 2)
				local _, back = mesh:RaycastLocal(from + far, far * -2)
				if near and back then
					return (near + back):Dot(axis) / 2 - middle:Dot(axis), (back - near):Dot(axis)
				end
				return nil, nil
			end
			local spots, width = {}, math.huge
			for _, y in { 0.03, 0.08, 0.14, 0.2 } do
				local best, x, z = 0, 0, 0
				for i = -40, 40 do -- the widest slice is through the middle of the trunk
					local over = Vector3.zAxis * size.Z * i / 160
					local at, wide = across(Vector3.xAxis, over, y)
					if at and wide and wide > best and wide < size.Y * 0.08 then
						best, x, z = wide, at, over.Z
					end
				end
				width = math.min(width, best)
				table.insert(spots, Vector3.new(x, size.Y * (y - 0.5), z))
			end
			local line, bend = spots[4] - spots[1], 0
			for _, spot in spots do
				local on = spots[1] + line * ((spot.Y - spots[1].Y) / line.Y)
				bend = math.max(bend, (spot - on).Magnitude)
			end
			local thick = (width - bend * 2) * 0.7
			trunks[piece] = if thick > size.Y * 0.004
				then { from = spots[1] / size, to = spots[4] / size, thick = thick / size.Y }
				else false
		end
		return trunks[piece]
	end
	for _, part in workspace.ZonePlants:GetChildren() do -- trunks; a crown's leaves cast nothing here
		local piece = part:GetAttribute("Piece") or ""
		local found = if string.match(piece, "^Tree_") then trunk(piece) else nil
		if found then
			local size, frame = ZonePlants.fit({
				piece = piece,
				frame = part:GetAttribute("Foot"),
				scale = part:GetAttribute("Scale"),
			})
			local from, to = frame * (found.from * size), frame * (found.to * size)
			local thick = found.thick * size.Y
			block(
				Vector3.new((to - from).Magnitude, thick, thick),
				CFrame.lookAt((from + to) / 2, to) * CFrame.Angles(0, math.pi / 2, 0),
				Enum.PartType.Cylinder
			)
		end
	end
	out.Parent = workspace
	local none = {}
	for piece, found in cores do
		if not found.size then
			table.insert(none, piece)
		end
	end
	return `{count} blocks; none fits in {table.concat(none, ", ")}`
end

local PUSH = 20 -- studs saplings have spread from the old trees
local function plants(): string
	local kit = ServerStorage.ZonePlantKit
	local built = workspace:FindFirstChild("SuburbsPiece")
	assert(built, "build the pieces first")
	local _, lines, pipes = Piece.build()
	local paths = Piece.trodden()
	for _, pipe in pipes do -- gas that seeps keeps the ground bare
		table.insert(paths, { from = pipe.from, to = pipe.to, half = Piece.STRIP, tread = 0.6 })
	end
	for _, house in Piece.HOUSES do -- the way in, from the gate to the porch
		local x = house.porch * (house.size.X / 2 + 9)
		local a = house.frame * Vector3.new(x, 0, 6)
		local b = house.frame * Vector3.new(x, 0, -house.size.Y / 2 - 8)
		table.insert(
			paths,
			{ from = Vector2.new(a.X, a.Z), to = Vector2.new(b.X, b.Z), half = 1.6, tread = 4 }
		)
	end
	for _, house in Land.SPECIAL do
		if house.kit == "Shop" then -- its front door from the lane, and the back one
			for _, door in { { 5, -14, -30 }, { -4, 14, 24 } } do
				local a = house.frame * Vector3.new(door[1], 0, door[2])
				local b = house.frame * Vector3.new(door[1], 0, door[3])
				table.insert(
					paths,
					{ from = Vector2.new(a.X, a.Z), to = Vector2.new(b.X, b.Z), half = 5.5, tread = 5 }
				)
			end
		end
	end
	table.move(Coop.ALLEYS, 1, #Coop.ALLEYS, #paths + 1, paths)
	local only = RaycastParams.new()
	only.FilterType = Enum.RaycastFilterType.Include
	only.FilterDescendantsInstances = { built }
	local sculpt = RaycastParams.new()
	sculpt.FilterType = Enum.RaycastFilterType.Include
	sculpt.FilterDescendantsInstances = { workspace.PieceGround }
	local missed = 0 -- spots with no sculpted ground loaded: a place to keep must have none
	local function stand(x: number, z: number): number -- on the sculpted ground, not on the lie of the land
		local y = Piece.height(x, z)
		local hit = workspace:Raycast(Vector3.new(x, y + 3, z), Vector3.yAxis * -6, sculpt)
		missed += if hit then 0 else 1
		return if hit then hit.Position.Y else y
	end
	local old = ServerStorage:FindFirstChild("ZonePlantsHidden") -- left by view()
	if old then
		old:Destroy()
	end
	local out = folder("ZonePlants")
	local counts, total = {}, 0
	for n, area in Piece.PLANTED do
		local plan = ZonePlants.plan({
			seed = 11 + n,
			low = area.low + Vector2.one * 2,
			high = area.high - Vector2.one * 2,
			lines = lines :: any,
			paths = paths,
			ground = function(x: number, z: number)
				local y = Piece.height(x, z)
				if workspace:Raycast(Vector3.new(x, y + 60, z), Vector3.yAxis * -61, only) then
					return nil -- built on, or under a roof
				end
				local name, wet = Piece.ground(x, z)
				return { name = name, wet = wet, y = stand(x, z) }
			end,
		})
		for i, item in plan do
			ZonePlants.put(kit, item).Parent = out
			local sort = string.match(item.piece, "^%a+") :: string
			counts[sort] = (counts[sort] or 0) + 1
			total += 1
			if i % 500 == 0 then
				task.wait()
			end
		end
	end
	-- the belts of old trees the layout calls for; ZoneMeadow grows the weeds between them on each client
	local random = Random.new(5)
	local sorts = { "Birch", "Birch", "Poplar", "Lime" }
	local belts: { [Vector3]: { Vector2 } } = {} -- the old trees, by 32-stud square
	for _, tree in Layout.trees() do
		local x, z = tree.at.X, tree.at.Y
		if x > LOW.X + 8 and x < HIGH.X - 8 and z > LOW.Y + 8 and z < HIGH.Y - 8 and not inside(x, z) then
			local piece = `Tree_{sorts[random:NextInteger(1, #sorts)]}_0{random:NextInteger(1, 4)}`
			local frame = CFrame.new(x, stand(x, z), z) * CFrame.Angles(0, random:NextNumber(0, 6.28), 0)
			ZonePlants.put(kit, { piece = piece, frame = frame, scale = random:NextNumber(0.8, 1.08) }).Parent =
				out
			total += 1
			local square = Vector3.new(x // 32, 0, z // 32)
			belts[square] = belts[square] or {}
			table.insert(belts[square], tree.at)
		end
	end
	-- five years of saplings pushing out from the belts, and willow by the stream and the pond
	local clock = os.clock()
	local young = ZonePlants.plan({
		seed = 31,
		low = LOW + Vector2.one * 8,
		high = HIGH - Vector2.one * 8,
		lines = {},
		paths = paths,
		grows = { Sapling = true, Thicket = true },
		ground = function(x: number, z: number)
			if inside(x, z) then
				return nil
			end
			local near = math.huge
			for ix = -1, 1 do
				for iz = -1, 1 do
					for _, tree in belts[Vector3.new(x // 32 + ix, 0, z // 32 + iz)] or {} do
						near = math.min(near, (tree - Vector2.new(x, z)).Magnitude)
					end
				end
			end
			local wetland = Layout.toPond(x, z) < Zone.POND.radius + 30
				or Layout.toPath(Zone.RAVINE.points, Vector2.new(x, z))
					< Zone.RAVINE.floor + Zone.RAVINE.side
			if near < 2.5 or near > PUSH and not wetland then
				return nil
			end
			local name, wet = Piece.ground(x, z)
			return { name = name, wet = wet, y = stand(x, z) }
		end,
		rest = function()
			if os.clock() - clock > 0.5 then
				task.wait()
				clock = os.clock()
			end
		end,
	})
	for i, item in young do
		ZonePlants.put(kit, item).Parent = out
		counts.Young = (counts.Young or 0) + 1
		total += 1
		if i % 500 == 0 then
			task.wait()
		end
	end
	out.Parent = workspace
	local templates = ReplicatedStorage:FindFirstChild(PlantConfig.TEMPLATES) or Instance.new("Folder")
	templates.Name = PlantConfig.TEMPLATES
	templates:ClearAllChildren()
	for _, part in kit:GetChildren() do
		if ZonePlants.far(part.Name) or string.match(part.Name, "^Weed_.+_Far$") then
			part:Clone().Parent = templates
		end
	end
	templates:SetAttribute(PlantConfig.MEADOW, "Suburbs")
	templates.Parent = ReplicatedStorage
	local report = {}
	for sort, count in counts do
		table.insert(report, `{count} {sort}`)
	end
	table.sort(report)
	return `{total} plants: {table.concat(report, ", ")}; {missed} spots looked at had no sculpted ground`
end

-- The game's own sky at Workspace attribute PieceHour, clear, through SkyController's writer.
local DAYLIGHT = 1
local function light(): string
	local Sky = require(Shared.Util.Sky)
	local WorldLook = require(Shared.Config.WorldLook)
	local Writer = require(game.StarterPlayer.StarterPlayerScripts.Client.Controllers.SkyController.Writer)
	local hour = workspace:GetAttribute("PieceHour") or 10.5
	local writer = Writer.new(true)
	writer.write(Sky.compose(hour, 0, "Clear", "Clear", 0), hour, 0)
	writer.stars(true)
	local sky = Lighting.OutdoorAmbient
	for _, part in workspace.SuburbsPiece:GetDescendants() do
		if part.Name == "Daylight" then
			part.SurfaceLight.Color = sky:Lerp(Color3.new(1, 1, 1), 0.7)
			part.SurfaceLight.Brightness = DAYLIGHT * (sky.R + sky.G + sky.B) / 3
		end
	end
	workspace.GlobalWind = WorldLook.WIND
	return `clear at {hour}`
end

-- The water tower's far copy, always loaded; LandmarkController hides it while the real one is there.
local function far(): string
	local copy = Instance.new("Model")
	local old = workspace:FindFirstChild("WaterTower_Far")
	if old then
		old:Destroy()
	end
	copy.Name = "WaterTower_Far"
	copy.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	copy:SetAttribute("Landmark", "WaterTower")
	CollectionService:AddTag(copy, "LandmarkFar")
	local count = 0
	for _, name in Piece.TOWER_FAR do
		local piece = ServerStorage.SuburbsKit[name]:Clone()
		piece:PivotTo(Piece.TOWER)
		for _, part in piece:GetDescendants() do
			if part:IsA("BasePart") then
				part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow = false, false, false, false
				count += 1
			end
		end
		piece.Parent = copy
	end
	copy.Parent = workspace
	return `{count} parts`
end

-- Stands the camera at Workspace attribute PieceEye looking at PieceAt, with the plants shown there as
-- ZonePlantsController shows them in play: full close by, far versions further off, then none.
local function view(): string
	local eye, at = workspace:GetAttribute("PieceEye"), workspace:GetAttribute("PieceAt")
	local held = workspace.ZonePlants
	local hidden = ServerStorage:FindFirstChild("ZonePlantsHidden") or Instance.new("Folder")
	hidden.Name = "ZonePlantsHidden"
	hidden.Parent = ServerStorage
	if not workspace:FindFirstChild("ZonePlantsKept") then
		-- Studio lets go of a mesh built in memory once nothing in the world uses it, and never draws it again:
		-- one of each plant stays, under the ground
		local kept = Instance.new("Folder")
		kept.Name = "ZonePlantsKept"
		for _, kind in ServerStorage.ZonePlantKit:GetChildren() do
			local copy = kind:Clone()
			copy.Size *= 0.05
			copy.CFrame = CFrame.new(0, -60, -150)
			copy.Parent = kept
		end
		kept.Parent = workspace
	end
	local near = folder("ZonePlantsNear")
	local all = held:GetChildren()
	table.move(hidden:GetChildren(), 1, #hidden:GetChildren(), #all + 1, all)
	local full, shown = 0, 0
	for i, part in all do
		local piece, foot = part:GetAttribute("Piece"), part:GetAttribute("Foot")
		local scale = part:GetAttribute("Scale")
		local away = ((foot.Position - eye) * Vector3.new(1, 0, 1)).Magnitude
		local _, reach = ZonePlants.far(piece, scale)
		local level = ZonePlants.level(away, reach, ZonePlants.limit(piece, foot.Position, scale), "held")
		if level == "full" then
			local copy = ServerStorage.ZonePlantKit[piece]:Clone()
			copy.Size, copy.CFrame = ZonePlants.fit({ piece = piece, frame = foot, scale = scale })
			copy.Parent = near
			full += 1
		end
		local home = if level == "held" then held else hidden
		if part.Parent ~= home then
			part.Parent = home
		end
		shown += if level == "held" then 1 else 0
		if i % 4000 == 0 then
			task.wait()
		end
	end
	-- the open ground, as each client grows it
	local field = Piece.meadow()
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace.PieceGround }
	for _, square in ZoneMeadow.round(field, Vector2.new(eye.X, eye.Z)) do
		for _, item in ZoneMeadow.plan(field, square.i, square.j) do
			local foot = item.frame.Position
			local away = ((foot - eye) * Vector3.new(1, 0, 1)).Magnitude
			local plain, reach = ZonePlants.far(item.piece, item.scale)
			local level =
				ZonePlants.level(away, reach, ZonePlants.limit(item.piece, foot, item.scale), "none")
			if level ~= "none" then
				local y = (ZoneMeadow.stand(field, params, foot))
				local name = if level == "full" then item.piece else plain :: string
				local copy = ServerStorage.ZonePlantKit[name]:Clone()
				copy.Size, copy.CFrame = ZonePlants.fit({
					piece = name,
					frame = item.frame + Vector3.yAxis * y,
					scale = item.scale,
				})
				copy.Parent = near
				full += if level == "full" then 1 else 0
				shown += if level == "held" then 1 else 0
			end
		end
		task.wait()
	end
	near.Parent = workspace
	-- the tower as a player there gets it: the real one within the load distance, else its far copy
	local copy = workspace:FindFirstChild("WaterTower_Far")
	if copy then
		local loaded = (Piece.TOWER.Position - eye).Magnitude < LOADED
		for _, tower in CollectionService:GetTagged("LandmarkNear") do
			for _, part in tower:GetDescendants() do
				if part:IsA("BasePart") then
					part.LocalTransparencyModifier = if loaded then 0 else 1
				end
			end
		end
		for _, part in copy:GetDescendants() do
			if part:IsA("BasePart") then
				part.LocalTransparencyModifier = if loaded then 1 else 0
			end
		end
	end
	local camera = workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = CFrame.lookAt(eye, at)
	task.wait(1.5)
	local stats, cpu, gpu, frames, start = game:GetService("Stats"), 0, 0, 0, os.clock()
	while os.clock() - start < 2 do
		task.wait()
		cpu += stats.RenderCPUFrameTime
		gpu += stats.RenderGPUFrameTime
		frames += 1
	end
	return string.format(
		"%d full, %d far; cpu %.1f ms, gpu %.1f ms, %d triangles, %d draws",
		full,
		shown,
		cpu / frames * 1000,
		gpu / frames * 1000,
		stats.SceneTriangleCount,
		stats.SceneDrawcallCount
	)
end

local STEPS: { [string]: () -> string } = {
	ground = ground,
	sculpted = sculpted,
	pieces = pieces,
	shade = shade,
	plants = plants,
	light = light,
	far = far,
	view = view,
}
assert(
	STEPS[STEP],
	"set the Workspace attribute PiecePart to ground, sculpted, pieces, shade, plants, far, light or view"
)
return STEPS[STEP]()
