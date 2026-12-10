--!strict
-- Dresses the generated greybox with the Blender prop kit (brief §8;
-- Config/Props, ReplicatedStorage.Assets.Props). Greybox pieces the game reads
-- as data (cover boxes, loot crates, tree trunks) stay as invisible colliders
-- under their props; the props are visual unless Config/Props keeps a mesh
-- solid. Dressing draws from its own seeded Random, so it never shifts the
-- greybox layout the rest of the game was tuned on. A place built without
-- Assets.Props keeps the plain greybox look.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Facades = require(ReplicatedStorage.Shared.Config.Facades)
local GlassConfig = require(ReplicatedStorage.Shared.Config.Glass)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Props = require(ReplicatedStorage.Shared.Config.Props)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)

local TUNING = Props.DRESSING
local MOSS = Color3.fromRGB(72, 92, 50)
local SIDES: { Enum.NormalId } =
	{ Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right }
local MACHINE = Color3.fromRGB(128, 132, 132)
local TANK = Color3.fromRGB(104, 78, 58)

local assets = ReplicatedStorage:FindFirstChild("Assets")
local kit = assets and assets:FindFirstChild("Props")
local cityKit = assets and assets:FindFirstChild("CityKit")
local panels = cityKit and cityKit:FindFirstChild("Panels")
local heights: { [string]: number } = {}

local Dressing = {}

Dressing.rng = Random.new(Map.SEED + 1)
local rng = Dressing.rng

-- Config/Props is the source of truth for looks: apply it to the templates once,
-- so a colour or material change needs no re-import.
if kit then
	for _, model in kit:GetChildren() do
		local looks = Props.LOOKS[model.Name]
		for _, part in model:GetChildren() do
			local look = looks and looks[part.Name]
			if look and part:IsA("BasePart") then
				part.Material = look.material
				if look.color then
					part.Color = look.color
				end
				part.Transparency = look.transparency or 0
				part.CastShadow = look.shadow ~= false
				part.MaterialVariant = look.variant or ""
				part.Reflectance = look.reflectance or 0
				if look.pane then -- breakable car windows
					part.CanQuery = true
					part.CollisionGroup = GlassConfig.GROUP
					CollectionService:AddTag(part, GlassConfig.TAG)
				end
			end
		end
	end
end

-- The old prop kit's flat grass cards and blob trees give way to the flora kit's real plants and
-- the forest kit's trees wherever those are in the place. Picked from their own Random, so the
-- rest of the dressing doesn't shift.
local flora = assets and assets:FindFirstChild("Flora")
local wild = assets and assets:FindFirstChild("Wild")
local swapRng = Random.new(Map.SEED + 23)
local SWAP: { [string]: { from: Instance?, names: { string } } } = {
	GrassTall = { from = flora, names = { "Tussock", "TussockDry", "Foxtail", "Tussock", "Nettle" } },
	GrassLow = { from = flora, names = { "Tuft", "Tuft", "Tussock" } },
	Grass = { from = flora, names = { "Tuft", "Tussock", "TussockDry" } },
	Fern = { from = flora, names = { "Dock", "Nettle", "Tussock" } },
	Bush = { from = flora, names = { "BushLow", "BushA" } },
	TreePine = { from = wild, names = { "SpruceA", "SpruceB", "SpruceC" } },
	TreeBroad = { from = wild, names = { "OakA", "OakB", "OakC" } },
	TreeSlim = { from = wild, names = { "BirchA", "BirchB" } },
	TreeDead = { from = wild, names = { "SnagA", "SnagB" } },
	TreeOak = { from = wild, names = { "OakA", "OakB" } },
}

local function template(prop: string): Model?
	local swap = SWAP[prop]
	if swap and swap.from then
		local found = swap.from:FindFirstChild(swap.names[swapRng:NextInteger(1, #swap.names)])
		if found and found:IsA("Model") then
			return found
		end
	end
	local found = (kit and kit:FindFirstChild(prop)) or (cityKit and cityKit:FindFirstChild(prop))
	return if found and found:IsA("Model") then found else nil
end

-- Long map builds yield now and then, or the script timeout kills the server's boot.
local lastBreath = os.clock()
function Dressing.breathe()
	if os.clock() - lastBreath > 0.25 then
		task.wait()
		lastBreath = os.clock()
	end
end

function Dressing.enabled(): boolean
	return kit ~= nil
end

function Dressing.chance(p: number): boolean
	return rng:NextNumber() < p
end

-- Height of a prop at scale 1.
function Dressing.height(prop: string): number
	local cached = heights[prop]
	if cached == nil then
		local model = template(prop)
		cached = if model then model:GetExtentsSize().Y else 1
		heights[prop] = cached
	end
	return cached :: number
end

-- Places a prop with its pivot (bottom centre, front along -Z) at `pivot`.
-- Tinted parts take `tint`, or a random paint from Config/Props.TINTS.
function Dressing.place(parent: Instance, prop: string, pivot: CFrame, scale: number?, tint: Color3?): Model?
	local source = template(prop)
	if source == nil then
		return nil
	end
	local model = source:Clone()
	model.Name = prop -- a swapped-in plant keeps the old name, which the forest clears by
	if scale and math.abs(scale - 1) > 0.01 then
		model:ScaleTo(scale)
	end
	model:PivotTo(pivot)
	local tints = Props.TINTS[prop]
	local paint = tint or (if tints then tints[rng:NextInteger(1, #tints)] else nil)
	if paint then
		for _, part in model:GetChildren() do
			if part:IsA("BasePart") and part:GetAttribute("Tint") then
				part.Color = paint
			end
		end
	end
	model.Parent = parent
	return model
end

-- Puts a prop over a greybox box of the same footprint and hides the box, which
-- stays the collider, cover and hit surface.
function Dressing.skin(box: BasePart, prop: string, tint: Color3?): Model?
	local parent = box.Parent
	local model = parent
		and Dressing.place(parent, prop, box.CFrame * CFrame.new(0, -box.Size.Y / 2, 0), nil, tint)
	if model then
		box.Transparency = 1
	end
	return model
end

-- A tree `height` studs tall standing at `position`: mostly pines in the forest,
-- leafy trees and some dead ones elsewhere. False when there's no kit.
function Dressing.tree(parent: Instance, position: Vector3, height: number, forest: boolean): boolean
	local prop = if forest and rng:NextNumber() < TUNING.pineChance
		then "TreePine"
		elseif rng:NextNumber() < TUNING.deadTreeChance * 0.4 then "TreeDead"
		elseif rng:NextNumber() < 0.6 then "TreeBroad"
		else "TreeSlim"
	local pivot = CFrame.new(position) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0)
	local source = template(prop)
	if source == nil then
		return false
	end
	local model = source:Clone()
	model.Name = prop -- the forest clears the old trees by these names (Config/Wild.DROP)
	local size = model:GetExtentsSize().Y
	if size > 0 then
		model:ScaleTo(height / size)
	end
	model:PivotTo(pivot)
	model.Parent = parent
	return true
end

-- A random point on one of the box's four walls, `out` studs off it, at its
-- foot: the point and the wall's outward normal.
local function wallPoint(cframe: CFrame, size: Vector3, out: number, margin: number): (Vector3, Vector3)
	local face = rng:NextInteger(1, 4)
	local normal = if face == 1
		then -Vector3.zAxis
		elseif face == 2 then Vector3.zAxis
		elseif face == 3 then -Vector3.xAxis
		else Vector3.xAxis
	local half = if face <= 2 then size.Z / 2 else size.X / 2
	local width = if face <= 2 then size.X else size.Z
	local along = Vector3.new(normal.Z, 0, -normal.X)
	local offset = rng:NextNumber(-0.5, 0.5) * math.max(width - margin, 0)
	local point = normal * (half + out) + along * offset - Vector3.yAxis * size.Y / 2
	return cframe:PointToWorldSpace(point), cframe:VectorToWorldSpace(normal)
end

-- Overgrowth on a building (`cframe` at its centre): ivy up its walls, moss on
-- a low roof, and bushes, grass or spore fungus at its foot. `amount` scales it
-- (Config/Props.OVERGROWTH).
function Dressing.building(parent: Instance, cframe: CFrame, size: Vector3, amount: number, roof: boolean)
	if kit == nil then
		return
	end
	if rng:NextNumber() < TUNING.vineChance * amount then
		for _ = 1, rng:NextInteger(1, 2) do
			local scale = math.clamp(size.Y * rng:NextNumber(0.4, 0.8) / Dressing.height("Vines"), 0.6, 4)
			local foot, normal = wallPoint(cframe, size, 0, 6 * scale)
			local top = foot + Vector3.yAxis * Dressing.height("Vines") * scale * rng:NextNumber(0.9, 1)
			Dressing.place(parent, "Vines", CFrame.lookAlong(top, normal), scale)
		end
	end
	if roof and size.Y <= 70 and rng:NextNumber() < TUNING.mossChance * amount then
		-- most of the roof, over the parapet cap (Dressing.roof)
		local moss = Instance.new("Part")
		moss.Name = "Moss"
		moss.Anchored = true
		moss.CanCollide = false
		moss.CanQuery = false
		moss.CanTouch = false
		moss.CastShadow = false
		moss.Material = Enum.Material.Grass
		moss.Color = MOSS
		moss.Size = Vector3.new(size.X * rng:NextNumber(0.7, 0.95), 0.4, size.Z * rng:NextNumber(0.7, 0.95))
		local slack = (size - moss.Size) / 2
		moss.CFrame = cframe
			* CFrame.new(
				rng:NextNumber(-slack.X, slack.X),
				size.Y / 2 + Facades.CAP_HEIGHT - 0.3 + 0.1,
				rng:NextNumber(-slack.Z, slack.Z)
			)
		moss.Parent = parent
	end
	for _ = 1, rng:NextInteger(0, math.floor(TUNING.greenery * amount + 0.5)) do
		Dressing.undergrowth(parent, (wallPoint(cframe, size, rng:NextNumber(0.5, 2), 4)))
	end
end

-- Tall grass, a fern, a bush or (now and then) a spore fungus cluster on the ground.
function Dressing.undergrowth(parent: Instance, position: Vector3)
	local roll = rng:NextNumber()
	local prop = if roll < TUNING.fungusChance
		then "Fungus"
		elseif roll < 0.5 then "GrassTall"
		elseif roll < 0.72 then "GrassLow"
		elseif roll < 0.9 then "Fern"
		else "Bush"
	local pivot = CFrame.new(position) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0)
	Dressing.place(parent, prop, pivot, rng:NextNumber(0.8, 1.5))
end

-- The size of a part's face (across, up) for a side NormalId.
local function faceSize(part: BasePart, face: Enum.NormalId): Vector2
	local size = part.Size
	if face == Enum.NormalId.Left or face == Enum.NormalId.Right then
		return Vector2.new(size.Z, size.Y)
	end
	return Vector2.new(size.X, size.Y)
end

-- A wall skin for one building: its colour, material and MaterialVariant (Config/Facades).
function Dressing.wallLook(
	styleName: string,
	color: Color3,
	material: Enum.Material
): (Color3, Enum.Material, string)
	local choice = Facades.STYLES[styleName]
	local walls = choice and choice.walls
	if walls == nil then
		return color, material, ""
	end
	local wall = walls[rng:NextInteger(1, #walls)]
	return wall.color, wall.material, wall.variant
end

-- Puts a kit panel flat on a wall: `center` is on the wall's surface, `normal` out of it.
local function putPanel(
	parent: Instance,
	name: string,
	center: Vector3,
	up: Vector3,
	normal: Vector3,
	w: number,
	h: number
)
	local source = panels and panels:FindFirstChild(name)
	if source == nil or not source:IsA("BasePart") then
		return
	end
	local panel = source:Clone()
	panel.Size = Vector3.new(w, h, source.Size.Z)
	local right = up:Cross(-normal)
	panel.CFrame = CFrame.fromMatrix(center + normal * source.Size.Z / 2, right, up, -normal)
	panel.Parent = parent
end

-- A wall's centre line on `face`: the point at its foot and the directions of the wall.
local function faceFrame(part: BasePart, face: Enum.NormalId): (Vector3, Vector3, Vector3)
	local normal = part.CFrame:VectorToWorldSpace(Vector3.FromNormalId(face))
	local up = part.CFrame.UpVector
	local half = if face == Enum.NormalId.Left or face == Enum.NormalId.Right
		then part.Size.X / 2
		else part.Size.Z / 2
	return part.Position + normal * half - up * part.Size.Y / 2, up, normal
end

-- Splits `count` into chunks of `sizes` (biggest first); any remainder stretches the last.
local function chunks(count: number, sizes: { number }): { number }
	local out = {}
	local left = count
	for _, size in sizes do
		while left >= size do
			table.insert(out, size)
			left -= size
		end
	end
	if #out == 0 then
		table.insert(out, sizes[#sizes])
		return out
	end
	out[#out] += left
	return out
end

local WIDE_ROWS, NARROW_ROWS, COLUMNS = { 8, 4, 2 }, { 4, 2 }, { 4, 2 }

-- Covers a wall with window panels, in a grid of the kit's sizes, each
-- stretched a little so the bays fill the wall. `letter` is the building's window style.
local function panelWall(part: BasePart, face: Enum.NormalId, letter: string)
	local foot, up, normal = faceFrame(part, face)
	local size = faceSize(part, face)
	local height = size.Y
	if height < Facades.BAY or size.X < Facades.BAY then
		return
	end
	local parent = part.Parent :: Instance
	local across = up:Cross(normal)
	local bays = math.max(1, math.round(size.X / Facades.BAY))
	local floors = math.max(1, math.round(height / Facades.BAY))
	local bayWidth, floorHeight = size.X / bays, height / floors
	local x = -size.X / 2
	for _, columnBays in chunks(bays, COLUMNS) do
		local moduleBays = if columnBays >= Facades.PANEL_WIDTH then 4 else 2
		local w = columnBays * bayWidth
		local z = 0
		for _, rowFloors in chunks(floors, if moduleBays == 4 then WIDE_ROWS else NARROW_ROWS) do
			local moduleFloors = if rowFloors >= 8 then 8 elseif rowFloors >= 4 then 4 else 2
			if moduleBays == 2 and moduleFloors == 8 then
				moduleFloors = 4
			end
			local h = rowFloors * floorHeight
			local center = foot + across * (x + w / 2) + up * (z + h / 2)
			putPanel(parent, `Panel{moduleBays}x{moduleFloors}{letter}`, center, up, normal, w, h)
			z += h
		end
		x += w
	end
end

-- One stretched front per ~48 studs of wall, `height` tall from the foot of it.
local function frontRow(part: BasePart, face: Enum.NormalId, names: { string }, span: number, height: number)
	local foot, up, normal = faceFrame(part, face)
	local width = faceSize(part, face).X
	local across = up:Cross(normal)
	local count = math.max(1, math.round(width / span))
	local each = width / count
	for k = 1, count do
		local center = foot + across * (-width / 2 + (k - 0.5) * each) + up * height / 2
		putPanel(part.Parent :: Instance, names[rng:NextInteger(1, #names)], center, up, normal, each, height)
	end
end

local function letterForBuilding(): string
	return if rng:NextNumber() < 0.6 then "A" else "B"
end

-- Skins a part as a building's walls: `faces` (default all four).
function Dressing.facade(part: BasePart, styleName: string, faces: { Enum.NormalId }?, letter: string?)
	local choice = Facades.STYLES[styleName]
	if choice == nil then
		return
	end
	local list: { Enum.NormalId } = faces or SIDES
	local kind = choice.kind
	if kind == "Panels" then
		local style = letter or letterForBuilding()
		for _, face in list do
			panelWall(part, face, style)
		end
	elseif kind == "Curtain" then
		local tile = Facades.CURTAIN.tile
		local shift = rng:NextInteger(0, 3) * tile.X / 4
		for _, face in list do
			local size = faceSize(part, face)
			local texture = Instance.new("Texture")
			texture.Name = "Facade"
			texture.Texture = Facades.CURTAIN.texture
			texture.Face = face
			texture.StudsPerTileU = tile.X
			texture.StudsPerTileV = tile.Y
			texture.OffsetStudsU = shift
			texture.OffsetStudsV = (tile.Y - size.Y % tile.Y) % tile.Y
			texture.Parent = part
		end
	elseif kind == "House" then
		for _, face in list do
			if face == Enum.NormalId.Front then
				frontRow(part, face, { "HouseFront" }, 30, part.Size.Y)
			elseif face == Enum.NormalId.Back then
				frontRow(part, face, { "HouseBack" }, 30, part.Size.Y)
			end
		end
	elseif kind == "Industrial" then
		for _, face in list do
			if face == Enum.NormalId.Front or face == Enum.NormalId.Back then
				frontRow(part, face, { "IndustrialFront" }, 48, math.min(part.Size.Y, 24))
			end
		end
	end
end

-- Water and soot stains down the sides of a building (Config/Facades.WEATHERING).
function Dressing.weathering(part: BasePart)
	local weather = Facades.WEATHERING
	for _, face in SIDES do
		if rng:NextNumber() < weather.sideChance then
			local size = faceSize(part, face)
			local tile = math.max(weather.tile, size.Y)
			local texture = Instance.new("Texture")
			texture.Name = "Weathering"
			texture.Texture = weather.texture
			texture.Face = face
			texture.StudsPerTileU = tile
			texture.StudsPerTileV = tile
			texture.OffsetStudsU = rng:NextNumber(0, tile)
			texture.OffsetStudsV = tile - size.Y
			texture.Parent = part
		end
	end
end

-- Worn markings along a road part (Kit.road).
function Dressing.roadMarks(road: BasePart, alongX: boolean, width: number)
	local marks = Facades.ROAD
	local texture = Instance.new("Texture")
	texture.Name = "Marks"
	texture.Face = Enum.NormalId.Top
	texture.Texture = if alongX then marks.alongU else marks.alongV
	texture.StudsPerTileU = if alongX then marks.length else width
	texture.StudsPerTileV = if alongX then width else marks.length
	texture.Parent = road
end

-- Zebra bars across a road, `width` wide, in the road's own direction when `alongX` is false,
-- as worn as `wear` (Roads.MARKS).
function Dressing.crosswalk(
	parent: Instance,
	position: Vector3,
	width: number,
	alongX: boolean,
	wear: Roads.Wear
)
	local texture = Roads.MARKS[wear].zebra
	local depth = Roads.ZEBRA.depth
	local part = Instance.new("Part")
	part.Name = "Crosswalk"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	part.Size = Vector3.new(width, 0.05, depth)
	part.CFrame = CFrame.new(position) * CFrame.Angles(0, if alongX then math.pi / 2 else 0, 0)
	local bars = Instance.new("Texture")
	bars.Texture = texture
	bars.Face = Enum.NormalId.Top
	bars.StudsPerTileU = width
	bars.StudsPerTileV = depth
	bars.Parent = part
	part.Parent = parent
end

-- The face of each wall of an enterable shell (Kit.hollow) that looks outward.
local SHELL_FACES: { [string]: Enum.NormalId } = {
	BackHead = Enum.NormalId.Back,
	LeftHead = Enum.NormalId.Left,
	RightHead = Enum.NormalId.Right,
	Back = Enum.NormalId.Back,
	Left = Enum.NormalId.Left,
	Right = Enum.NormalId.Right,
	FrontL = Enum.NormalId.Front,
	FrontR = Enum.NormalId.Front,
}

-- Skins an enterable shell: the wall variant on everything but the glass, and window
-- panels on the floors above its real ground-floor windows, in brick and stone districts.
function Dressing.facadeShell(shell: Model, styleName: string, variant: string?)
	local choice = Facades.STYLES[styleName]
	local letter = letterForBuilding()
	for _, wall in shell:GetChildren() do
		if wall:IsA("BasePart") and wall.Name ~= "GlassPane" then
			if variant then
				wall.MaterialVariant = variant
			end
			local face = SHELL_FACES[wall.Name]
			if face and choice and choice.kind == "Panels" then
				Dressing.facade(wall, styleName, { face }, letter)
			end
		end
	end
end

local function roofPart(
	parent: Instance,
	name: string,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	material: Enum.Material,
	shape: Enum.PartType?
)
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanTouch = false
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = material
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	if shape then
		part.Shape = shape
	end
	part.Parent = parent
	return part
end

-- A parapet cap over the roof edge and some machinery on the back half of the roof.
function Dressing.roof(parent: Instance, box: BasePart)
	local top = box.CFrame * CFrame.new(0, box.Size.Y / 2, 0)
	local h, s, v = box.Color:ToHSV()
	roofPart(
		parent,
		"RoofCap",
		Vector3.new(box.Size.X + 1, Facades.CAP_HEIGHT, box.Size.Z + 1),
		top * CFrame.new(0, Facades.CAP_HEIGHT / 2 - 0.3, 0),
		Color3.fromHSV(h, s, v * 0.7),
		box.Material
	)
	if rng:NextNumber() >= Facades.ROOF_CLUTTER_CHANCE then
		return
	end
	for _ = 1, rng:NextInteger(1, Facades.ROOF_CLUTTER) do
		local x = rng:NextNumber(-0.35, 0.35) * box.Size.X
		local z = rng:NextNumber(0.1, 0.4) * box.Size.Z -- back half: the front edge has the nests and ladders
		local spot = top
			* CFrame.new(x, Facades.CAP_HEIGHT - 0.3, z)
			* CFrame.Angles(0, rng:NextInteger(0, 3) * math.pi / 2, 0)
		local roll = rng:NextNumber()
		if roll < 0.55 then
			roofPart(
				parent,
				"AcUnit",
				Vector3.new(3.6, 2.4, 2.8),
				spot * CFrame.new(0, 1.2, 0),
				MACHINE,
				Enum.Material.DiamondPlate
			)
		elseif roll < 0.85 then
			roofPart(
				parent,
				"Vent",
				Vector3.new(2.6, 1.6, 1.6),
				spot * CFrame.new(0, 1.3, 0) * CFrame.Angles(0, 0, math.rad(90)),
				MACHINE,
				Enum.Material.Metal,
				Enum.PartType.Cylinder
			)
		elseif box.Size.X > 30 and box.Size.Z > 30 then
			roofPart(
				parent,
				"TankStand",
				Vector3.new(6, 3, 6),
				spot * CFrame.new(0, 1.5, 0),
				Color3.fromRGB(70, 70, 72),
				Enum.Material.Metal
			)
			roofPart(
				parent,
				"WaterTank",
				Vector3.new(7, 7, 7),
				spot * CFrame.new(0, 6.5, 0) * CFrame.Angles(0, 0, math.rad(90)),
				TANK,
				Enum.Material.WoodPlanks,
				Enum.PartType.Cylinder
			)
		end
	end
end

-- Bare columns around the edge of a tower's roof: the floors above it fell in.
function Dressing.brokenTop(parent: Instance, box: BasePart)
	local top = box.CFrame * CFrame.new(0, box.Size.Y / 2, 0)
	for _ = 1, rng:NextInteger(6, 10) do
		local width, height = rng:NextNumber(3, 7), rng:NextNumber(6, 26)
		local x = rng:NextNumber(-0.5, 0.5) * (box.Size.X - width)
		local z = rng:NextNumber(-0.5, 0.5) * (box.Size.Z - width)
		if rng:NextNumber() < 0.5 then
			x = (if x < 0 then -0.5 else 0.5) * (box.Size.X - width)
		else
			z = (if z < 0 then -0.5 else 0.5) * (box.Size.Z - width)
		end
		roofPart(
			parent,
			"BrokenColumn",
			Vector3.new(width, height, width),
			top * CFrame.new(x, height / 2, z),
			box.Color,
			box.Material
		)
	end
end

-- Rubble and rebar heaps around the foot of a collapsed building.
function Dressing.ruin(parent: Instance, position: Vector3, radius: number)
	for _ = 1, TUNING.ruinRubble do
		local angle = rng:NextNumber(0, 2 * math.pi)
		local at = position
			+ Vector3.new(math.cos(angle), 0, math.sin(angle)) * radius * rng:NextNumber(0.6, 1)
		local prop = if rng:NextNumber() < 0.3 then "Rebar" else "Rubble"
		Dressing.place(parent, prop, CFrame.new(at) * CFrame.Angles(0, angle, 0), rng:NextNumber(1, 2))
	end
end

-- A street lamp at `position` with its arm reaching along `facing` (over the road);
-- some have fallen across it.
function Dressing.lamp(parent: Instance, position: Vector3, facing: Vector3)
	local pivot = CFrame.lookAlong(position, facing)
	if rng:NextNumber() < TUNING.fallenLampChance then
		pivot *= CFrame.Angles(-math.rad(rng:NextNumber(70, 84)), 0, 0)
	end
	Dressing.place(parent, "StreetLamp", pivot)
end

-- Kerbside clutter facing `facing`: a dumpster, a few barrels, or grass in the cracks.
function Dressing.clutter(
	parent: Instance,
	prop: "Dumpster" | "Barrels" | "Grass",
	position: Vector3,
	facing: Vector3
)
	if prop == "Barrels" then
		for _ = 1, rng:NextInteger(2, 4) do
			local at = position + Vector3.new(rng:NextNumber(-2.5, 2.5), 0, rng:NextNumber(-2.5, 2.5))
			Dressing.place(parent, "Barrel", CFrame.new(at) * CFrame.Angles(0, rng:NextNumber(0, math.pi), 0))
		end
	elseif prop == "Grass" then
		local pivot = CFrame.new(position) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0)
		Dressing.place(parent, "GrassTall", pivot, rng:NextNumber(0.7, 1.4))
	else
		Dressing.place(parent, prop, CFrame.lookAlong(position, facing))
	end
end

return Dressing
