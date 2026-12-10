--!strict
-- Builds the Undercroft (Config/Hub) at server start: an old metro station hall dug out of the
-- ground under the Haven safehouse, turned into a market. Concrete vaults on columns, a sunken
-- track bed with a dead train car, platform stalls of planks and tin with traders behind their
-- counters, townsfolk with jobs, the stash and the wardrobe, barrel fires, fluorescent strips down
-- the hall and its two tunnels (Util/HubLayout gives every position).
-- It's the spawn, a safe zone with clean air (zone "Undercroft"), and it's reached by a hatch at
-- Haven and left by the stairwell at its east end.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Hub = require(Shared.Config.Hub)
local HubLayout = require(Shared.Util.HubLayout)
local Travel = require(Shared.Util.Travel)
local Map = require(Shared.Config.Map)
local Areas = require(Shared.Config.Areas)
local TravelService = require(script.Parent.TravelService)

local HubService = { priority = 30 }

local CONCRETE = Color3.fromRGB(104, 102, 96)
local CONCRETE_DARK = Color3.fromRGB(70, 68, 64)
local TILE = Color3.fromRGB(150, 140, 120)
local WOOD = Color3.fromRGB(104, 80, 58)
local WOOD_DARK = Color3.fromRGB(70, 52, 38)
local TIN = Color3.fromRGB(120, 112, 100)
local RUST = Color3.fromRGB(116, 70, 48)
local STEEL = Color3.fromRGB(78, 82, 86)
local CLOTH = Color3.fromRGB(120, 104, 78)
local WARM = Color3.fromRGB(255, 196, 130)
local FIRE = Color3.fromRGB(255, 150, 70)
local TUBE = Color3.fromRGB(236, 240, 232) -- a lit fluorescent diffuser
local TUBE_LIGHT = Color3.fromRGB(226, 236, 240)
local TUBE_DEAD = Color3.fromRGB(118, 120, 116)
local IRON = Color3.fromRGB(52, 62, 58)

-- the west tunnel's barricade, a few studs short of the tunnel's end
local BARRICADE_X = -(Hub.LENGTH / 2 + Hub.TUNNEL.length - 6)
-- the danger sign on the east end wall, north of the tunnel's mouth (its foot's height and z)
local DANGER_Y, DANGER_Z = 4.4, 15
-- how the layout's colliders look when the kit isn't there to cover them
local COLLIDER_LOOK: { [string]: { color: Color3, material: Enum.Material } } = {
	Wall = { color = CONCRETE, material = Enum.Material.Concrete },
	TunnelFloor = { color = CONCRETE_DARK, material = Enum.Material.Ground },
	TunnelWall = { color = TILE, material = Enum.Material.Slate },
	TunnelCrown = { color = CONCRETE, material = Enum.Material.Concrete },
	TunnelEnd = { color = CONCRETE_DARK, material = Enum.Material.Concrete },
	CanopyColumn = { color = IRON, material = Enum.Material.Metal },
	Bench = { color = WOOD, material = Enum.Material.WoodPlanks },
	ClockPost = { color = IRON, material = Enum.Material.Metal },
	Fence = { color = STEEL, material = Enum.Material.DiamondPlate },
}

local folder: Folder
local origin: CFrame

-- A piece of the hub kit (Assets.Hub, assets/blender/scripts/build_hub.py) at `at` in the hall's
-- frame; nil when the kit isn't in the place (the greybox shows then).
local function piece(name: string, at: CFrame): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local kit = assets and assets:FindFirstChild("Hub")
	local source = kit and kit:FindFirstChild(name)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	local model = source:Clone()
	model:PivotTo(origin * at)
	model.Parent = folder
	return model
end

-- Words painted or printed on a board: a thin invisible part in front of it carrying the text.
local function boardText(at: CFrame, size: Vector2, text: string, color: Color3, font: Enum.Font)
	local board = Instance.new("Part")
	board.Name = "BoardText"
	board.Anchored = true
	board.CanCollide = false
	board.CanQuery = false
	board.CanTouch = false
	board.Transparency = 1
	board.Size = Vector3.new(size.X, size.Y, 0.05)
	board.CFrame = at
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 30
	gui.LightInfluence = 1
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(0.92, 0.8)
	label.Position = UDim2.fromScale(0.04, 0.1)
	label.Text = text
	label.TextScaled = true
	label.Font = font
	label.TextColor3 = color
	label.Parent = gui
	gui.Parent = board
	board.Parent = folder
end

-- The greybox the hub kit stands over: kept as colliders and hidden, or (pure dressing the kit
-- replaces) taken out.
local HIDE = {
	Platform = true,
	PlatformEdge = true,
	Wall = true,
	TrackBed = true,
	Ceiling = true,
	Rib = true,
	Column = true,
	Stair = true,
	CarFloor = true,
	CarRoof = true,
	CarPanel = true,
	CarEnd = true,
	StallBack = true,
	StallSide = true,
	StallPost = true,
	Counter = true,
	CounterTop = true,
	StallRoof = true,
	Shelf = true,
	StashLocker = true,
	Wardrobe = true,
	Workbench = true,
	FireBarrel = true,
	Sandbags = true,
	SheetMetal = true,
	WestWall = true,
	EastWall = true,
	WestTunnelFloor = true,
	EastTunnelFloor = true,
	WestTunnelWall = true,
	EastTunnelWall = true,
	WestTunnelCrown = true,
	EastTunnelCrown = true,
	WestTunnelEnd = true,
	EastTunnelEnd = true,
	EastCollapse = true,
	CanopyColumn = true,
	Bench = true,
	ClockPost = true,
	Bin = true,
	Fence = true,
}
local REMOVE = {
	EdgeStripe = true,
	WallBand = true,
	Rail = true,
	Sleeper = true,
	CarWindow = true,
	Stock = true,
	BenchVice = true,
	BenchPress = true,
	Bedroll = true,
	Tent = true,
}

-- The modelled Undercroft over the greybox: the tiled station hall, the barricaded west tunnel,
-- the stairwell, the lived-in train, the four stalls with their own stock, the south platform's
-- stations, the fire drums, and the corners people have made theirs (the warden's desk, bedrolls
-- and the children's drawings, the medic's cots and still, the kitchen, washing on lines, a tent).
local function dress()
	if piece("Hall", CFrame.identity) == nil then
		return
	end
	local L, W, depth = Hub.LENGTH, Hub.WIDTH, Hub.BED_DEPTH
	for _, child in folder:GetChildren() do
		if child:IsA("BasePart") then
			if REMOVE[child.Name] then
				child:Destroy()
			elseif HIDE[child.Name] then
				child.Transparency = 1
				child.CastShadow = false
			end
		end
	end
	local turned = CFrame.Angles(0, math.pi, 0)
	-- the station: tunnels off both ends (the east one fallen in), the old brick front, the market's
	-- glazed canopy and its lamps, the south platform's benches, bin, clock and lock-up fence
	piece("Tunnel", CFrame.new(-L / 2, 0, 0))
	piece("Tunnel", CFrame.new(L / 2, 0, 0) * turned)
	piece("Collapse", CFrame.new(L / 2, 0, 0) * turned)
	piece("BrickFront", CFrame.identity)
	for _, at in HubLayout.canopyColumns() do
		piece("CanopyBay", CFrame.new(at))
	end
	for _, at in HubLayout.pendants() do
		piece("Pendant", CFrame.new(at))
	end
	for _, at in Hub.BENCHES do
		piece("Bench", CFrame.new(at) * turned)
	end
	piece("Bin", CFrame.new(Hub.BIN))
	piece("ClockPost", CFrame.new(Hub.CLOCK))
	for _, at in HubLayout.fencePanels() do
		piece("FencePanel", at)
	end
	-- the danger sign on the east end wall beside the tunnel, facing down the north platform
	local sign = CFrame.new(L / 2 - 0.01, DANGER_Y, DANGER_Z) * CFrame.Angles(0, math.pi / 2, 0)
	piece("DangerSign", sign)
	local face = origin * sign * CFrame.new(0, 0, -0.14)
	boardText(
		CFrame.lookAt((face * CFrame.new(0, 1.72, 0)).Position, (face * CFrame.new(0, 1.72, -1)).Position),
		Vector2.new(2.2, 0.75),
		"DANGER",
		Color3.fromRGB(246, 240, 228),
		Enum.Font.GothamBlack
	)
	boardText(
		CFrame.lookAt((face * CFrame.new(0, 0.75, 0)).Position, (face * CFrame.new(0, 0.75, -1)).Position),
		Vector2.new(2.9, 0.5),
		"KEEP OFF THE TRACK",
		Color3.fromRGB(24, 24, 26),
		Enum.Font.GothamBold
	)
	piece("Barricade", CFrame.new(BARRICADE_X, -depth, 0) * CFrame.Angles(0, -math.pi / 2, 0))
	piece("Stairwell", CFrame.new(L / 2 - 14, 0, -W / 2 + 9))
	piece("TrainCar", CFrame.new(-20, -depth, 0))
	local stalls = { Supplier = "StallSupplies", Gunsmith = "StallGuns", Fence = "StallFence" }
	for _, spot in Hub.TRADERS do
		piece(stalls[spot.id] or "StallSupplies", CFrame.new(spot.at.X, 0, W / 2 - 4))
	end
	piece("StallRepairs", CFrame.new(54, 0, W / 2 - 4))
	local south = -W / 2 + 3
	for k = 0, 3 do
		piece("StashLocker", CFrame.new(-6 + k * 2.6, 0, south) * turned)
	end
	piece("Wardrobe", CFrame.new(10, 0, south) * turned)
	piece("Workbench", CFrame.new(18, 0, south + 0.4) * turned)
	for _, at in { Vector3.new(-22, 0, -16), Vector3.new(34, 0, -14), Vector3.new(-70, 0, 16) } do
		piece("FireDrum", CFrame.new(at))
	end
	piece("WardenDesk", CFrame.new(-84, 0, -12) * CFrame.Angles(0, -math.pi / 2, 0))
	for _, x in { -72, -64, -56 } do
		piece("Bedroll", CFrame.new(x, 0, -24.5) * turned)
	end
	piece("DrawingBoard", CFrame.new(-64, 0, -27.85) * turned)
	piece("MedicCorner", CFrame.new(-42, 0, -24.5) * turned)
	piece("Kitchen", CFrame.new(-13, 0, -25) * turned)
	for _, at in { Vector3.new(-56, 0, -10.6), Vector3.new(-8, 0, -10.6), Vector3.new(72, 0, 10.6) } do
		piece("Laundry", CFrame.new(at))
	end
	piece("TarpTent", CFrame.new(-82, 0, 18))
	-- the station's name on its enamel boards, and the market's own on the barricade
	for _, side in { -1, 1 } do
		for _, x in { -60, -20, 20, 60 } do
			-- the north boards sit above the market's canopy
			local at = origin.Position + Vector3.new(x, if side > 0 then 18.2 else 12.2, side * (W / 2 - 0.3))
			boardText(
				CFrame.lookAt(at, at - Vector3.zAxis * side),
				Vector2.new(13.4, 2.2),
				"HAVEN CROSS",
				Color3.fromRGB(232, 228, 214),
				Enum.Font.GothamBold
			)
		end
	end
	local plank = origin.Position + Vector3.new(BARRICADE_X + 0.75, -depth + 7.5, 0)
	boardText(
		CFrame.lookAt(plank, plank + Vector3.xAxis),
		Vector2.new(5.6, 1.8),
		"NO WAY THROUGH",
		Color3.fromRGB(230, 214, 180),
		Enum.Font.SpecialElite
	)
end

local function box(
	name: string,
	size: Vector3,
	at: Vector3,
	color: Color3,
	material: Enum.Material,
	yaw: number?
): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Size = size
	part.CFrame = origin * CFrame.new(at) * CFrame.Angles(0, yaw or 0, 0)
	part.Color = color
	part.Material = material
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = folder
	return part
end

local function light(at: Vector3, color: Color3, range: number, brightness: number, bulb: boolean)
	local holder = box("Lamp", Vector3.new(0.6, 0.6, 0.6), at, color, Enum.Material.Neon)
	holder.CanCollide = false
	holder.CastShadow = false
	if not bulb then
		holder.Transparency = 1
	end
	local glow = Instance.new("PointLight")
	glow.Color = color
	glow.Range = range
	glow.Brightness = brightness
	-- no shadows: a light inside a modelled kit piece (box collision hull) is otherwise snuffed out
	glow.Shadows = false
	glow.Parent = holder
	return holder
end

-- A fluorescent strip (HubLayout.fixtures): a steel housing on two hangers from the ceiling, a
-- diffuser glowing cool white, lighting the ceiling above it and the floor below. A dead tube stays
-- dark; a flickering one is tagged for StationController. The hall's hang 23 studs up, so their
-- light reaches further.
local function fixture(spec: HubLayout.Fixture)
	local at = spec.at
	local ceiling = if spec.tunnel then Hub.TUNNEL.crown else Hub.HEIGHT
	local housing = box(
		"FixtureHousing",
		Vector3.new(7.4, 0.5, 1.5),
		at + Vector3.new(0, 0.15, 0),
		STEEL,
		Enum.Material.Metal
	)
	housing.CanCollide = false
	local drop = ceiling - (at.Y + 0.4)
	for _, dx in { -3, 3 } do
		local hanger = box(
			"Hanger",
			Vector3.new(0.1, drop, 0.1),
			Vector3.new(at.X + dx, at.Y + 0.4 + drop / 2, at.Z),
			STEEL,
			Enum.Material.Metal
		)
		hanger.CanCollide = false
	end
	local tube = box(
		"Fixture",
		Vector3.new(7, 0.4, 1.2),
		at,
		if spec.dead then TUBE_DEAD else TUBE,
		if spec.dead then Enum.Material.SmoothPlastic else Enum.Material.Neon
	)
	tube.CanCollide = false
	tube.CanQuery = false
	tube.CastShadow = false
	if spec.dead then
		return
	end
	-- a point light: the ceiling, its beams and the tunnel's lining catch it as well as the floor
	-- (a downward SurfaceLight left the ceiling black)
	local glow = Instance.new("PointLight")
	glow.Color = TUBE_LIGHT
	glow.Range = if spec.tunnel then 20 else 40
	glow.Brightness = if spec.tunnel then 0.7 else 0.62
	-- no shadows: a light inside a modelled kit piece (box collision hull) is otherwise snuffed out
	glow.Shadows = false
	glow.Parent = tube
	if spec.flicker then
		CollectionService:AddTag(tube, "StationFlicker")
	end
end

-- An oil drum with a fire in it.
local function barrelFire(at: Vector3)
	local drum = Instance.new("Part")
	drum.Name = "FireBarrel"
	drum.Shape = Enum.PartType.Cylinder
	drum.Anchored = true
	drum.Size = Vector3.new(3, 2.2, 2.2)
	drum.CFrame = origin * CFrame.new(at + Vector3.new(0, 1.5, 0)) * CFrame.Angles(0, 0, math.pi / 2)
	drum.Color = RUST
	drum.Material = Enum.Material.CorrodedMetal
	drum.Parent = folder
	local flame =
		box("Flame", Vector3.new(1.6, 0.4, 1.6), at + Vector3.new(0, 3.1, 0), FIRE, Enum.Material.Neon)
	flame.CanCollide = false
	flame.Transparency = 0.6
	local fire = Instance.new("Fire")
	fire.Size = 4
	fire.Heat = 7
	fire.Color = FIRE
	fire.SecondaryColor = Color3.fromRGB(120, 40, 20)
	fire.Parent = flame
	local glow = Instance.new("PointLight")
	glow.Color = FIRE
	glow.Range = 26
	glow.Brightness = 2
	-- no shadows: a light inside a modelled kit piece (box collision hull) is otherwise snuffed out
	glow.Shadows = false
	glow.Parent = flame
end

local function crate(at: Vector3, yaw: number, size: number?)
	local s = size or 3
	box(
		"Crate",
		Vector3.new(s, s * 0.8, s),
		at + Vector3.new(0, s * 0.4, 0),
		WOOD,
		Enum.Material.WoodPlanks,
		yaw
	)
end

local function sandbags(at: Vector3, length: number, yaw: number)
	for row = 0, 2 do
		box(
			"Sandbags",
			Vector3.new(length - row * 1.2, 1.1, 2.2),
			at + Vector3.new(0, 0.55 + row * 1.05, 0),
			CLOTH,
			Enum.Material.Fabric,
			yaw
		)
	end
end

-- A stall of planks and tin against the north wall: back wall, posts, a counter at the front,
-- a slanted roof, a lamp; `id` names the trader (or job giver) who stands inside.
local function stall(x: number, label: string)
	local z = Hub.WIDTH / 2 - 4
	box(
		"StallBack",
		Vector3.new(16, 11, 0.6),
		Vector3.new(x, 5.5, z + 3.2),
		WOOD_DARK,
		Enum.Material.WoodPlanks
	)
	for _, side in { -1, 1 } do
		box(
			"StallSide",
			Vector3.new(0.6, 10, 7),
			Vector3.new(x + side * 8, 5, z),
			WOOD,
			Enum.Material.WoodPlanks
		)
		box(
			"StallPost",
			Vector3.new(0.8, 10, 0.8),
			Vector3.new(x + side * 7.6, 5, z - 3.4),
			WOOD_DARK,
			Enum.Material.Wood
		)
	end
	box("Counter", Vector3.new(14, 3.4, 1.6), Vector3.new(x, 1.7, z - 2.6), WOOD, Enum.Material.WoodPlanks)
	box(
		"CounterTop",
		Vector3.new(14.4, 0.3, 2.2),
		Vector3.new(x, 3.55, z - 2.6),
		TIN,
		Enum.Material.CorrodedMetal
	)
	local roof = box(
		"StallRoof",
		Vector3.new(17.5, 0.3, 9),
		Vector3.new(x, 10.4, z - 0.4),
		TIN,
		Enum.Material.CorrodedMetal
	)
	roof.CFrame *= CFrame.Angles(math.rad(-10), 0, 0)
	-- a hand-painted sign over the counter
	local sign = box(
		"StallSign",
		Vector3.new(8, 1.6, 0.3),
		Vector3.new(x, 8.6, z - 3.6),
		WOOD_DARK,
		Enum.Material.Wood
	)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 40
	gui.LightInfluence = 1
	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.Size = UDim2.fromScale(1, 1)
	text.Text = label
	text.TextScaled = true
	text.Font = Enum.Font.SpecialElite
	text.TextColor3 = Color3.fromRGB(230, 214, 180)
	text.Parent = gui
	gui.Parent = sign
	-- the sign faces the platform (-Z): turn it round
	sign.CFrame *= CFrame.Angles(0, math.pi, 0)
	-- shelves of stock behind the counter
	for row = 0, 1 do
		box(
			"Shelf",
			Vector3.new(12, 0.3, 1.6),
			Vector3.new(x, 4.5 + row * 2.6, z + 2.2),
			WOOD,
			Enum.Material.WoodPlanks
		)
		for k = -2, 2 do
			box(
				"Stock",
				Vector3.new(1.2, 1.4, 1),
				Vector3.new(x + k * 2.3, 5.4 + row * 2.6, z + 2.2),
				if (k + row) % 2 == 0 then Color3.fromRGB(86, 96, 70) else Color3.fromRGB(140, 120, 80),
				Enum.Material.Plastic
			)
		end
	end
	light(Vector3.new(x, 8.8, z), WARM, 18, 1.6, true)
end

local function zone(zoneId: string, size: Vector3, at: Vector3)
	local part = box(`Zone_{zoneId}`, size, at, Color3.new(1, 1, 1), Enum.Material.SmoothPlastic)
	part.Transparency = 1
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part:SetAttribute("ZoneId", zoneId)
	CollectionService:AddTag(part, "Zone")
end

local function prompt(part: BasePart, action: string, object: string, triggered: (Player) -> ())
	local p = Instance.new("ProximityPrompt")
	p.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	p.ActionText = action
	p.ObjectText = object
	p.KeyboardKeyCode = Enum.KeyCode.F
	p.GamepadKeyCode = Enum.KeyCode.DPadUp
	p.HoldDuration = 0.6
	p.MaxActivationDistance = 9
	p.RequiresLineOfSight = false
	p.Parent = part
	p.Triggered:Connect(triggered)
end

-- The station's enamel: the name boards' navy and their cream lettering.
local ENAMEL = Color3.fromRGB(24, 32, 70)
local ENAMEL_TEXT = Color3.fromRGB(232, 228, 214)

local function enamelLine(
	parent: Instance,
	order: number,
	text: string,
	height: number,
	font: Enum.Font,
	size: number,
	width: number?
): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.LayoutOrder = order
	label.Size = UDim2.new(width or 1, 0, 0, height)
	label.Text = text
	label.Font = font
	label.TextSize = size
	label.TextWrapped = true
	label.TextXAlignment = Enum.TextXAlignment.Left
	label.TextColor3 = ENAMEL_TEXT
	label.Parent = parent
	return label
end

-- The departures board on the south wall by the spawn: an enamel board like the station's name
-- boards, listing every stop its menu offers (Util/Travel.departures).
local function departuresBoard(): Part
	local board = box("TrainBoard", Vector3.new(11, 6.5, 0.3), Hub.BOARD, ENAMEL, Enum.Material.SmoothPlastic)
	local at = origin.Position + Hub.BOARD
	board.CFrame = CFrame.lookAt(at, at + Hub.BOARD_FACING)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 40
	gui.LightInfluence = 1
	local frame = Instance.new("Frame")
	frame.BackgroundTransparency = 1
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Position = UDim2.fromScale(0.5, 0.5)
	frame.Size = UDim2.new(1, -16, 1, -16)
	local edge = Instance.new("UIStroke")
	edge.Color = ENAMEL_TEXT
	edge.Thickness = 3
	edge.Parent = frame
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, 18)
	pad.PaddingRight = UDim.new(0, 18)
	pad.PaddingTop = UDim.new(0, 12)
	pad.Parent = frame
	local list = Instance.new("UIListLayout")
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Padding = UDim.new(0, 6)
	list.Parent = frame
	enamelLine(frame, 1, "TRAINS · UP TOP", 46, Enum.Font.GothamBold, 40)
	local rule = Instance.new("Frame")
	rule.LayoutOrder = 2
	rule.Size = UDim2.new(1, 0, 0, 2)
	rule.BackgroundColor3 = ENAMEL_TEXT
	rule.BorderSizePixel = 0
	rule.Parent = frame
	for k, row in Travel.departures() do
		local line = Instance.new("Frame")
		line.LayoutOrder = 2 + k
		line.BackgroundTransparency = 1
		line.Size = UDim2.new(1, 0, 0, 46)
		local across = Instance.new("UIListLayout")
		across.FillDirection = Enum.FillDirection.Horizontal
		across.VerticalAlignment = Enum.VerticalAlignment.Center
		across.SortOrder = Enum.SortOrder.LayoutOrder
		across.Parent = line
		enamelLine(line, 1, row.title, 46, Enum.Font.GothamBold, 21, 0.38)
		local stops = enamelLine(line, 2, table.concat(row.stops, " · "), 46, Enum.Font.Gotham, 20, 0.62)
		local gap = Instance.new("UIPadding")
		gap.PaddingLeft = UDim.new(0, 10)
		gap.Parent = stops
		line.Parent = frame
	end
	frame.Parent = gui
	gui.Parent = board
	return board
end

local function surfacePoint(): CFrame
	local haven = Map.SITES.Haven.position + Hub.SURFACE_HATCH
	local hit = Workspace:Raycast(haven + Vector3.new(0, 300, 0), Vector3.new(0, -600, 0))
	local y = if hit then hit.Position.Y else haven.Y
	return CFrame.new(haven.X, y, haven.Z)
end

local function build()
	folder = Instance.new("Folder")
	folder.Name = "Undercroft"
	origin = CFrame.new(Hub.ORIGIN)
	local L, W, H = Hub.LENGTH, Hub.WIDTH, Hub.HEIGHT
	local bed, depth = Hub.BED_WIDTH, Hub.BED_DEPTH

	-- dig it out of the ground first
	Workspace.Terrain:FillBlock(
		origin * CFrame.new(0, H / 2, 0),
		Vector3.new(L + 2 * Hub.TUNNEL.length + 40, H + 20, W + 40),
		Enum.Material.Air
	)

	-- the shell: floor slabs (platforms), the track bed, walls, the vault
	local platformWidth = (W - bed) / 2
	for _, side in { -1, 1 } do
		local z = side * (bed / 2 + platformWidth / 2)
		box("Platform", Vector3.new(L, 2, platformWidth), Vector3.new(0, -1, z), TILE, Enum.Material.Slate)
		box(
			"PlatformEdge",
			Vector3.new(L, depth, 1),
			Vector3.new(0, -depth / 2, side * (bed / 2 + 0.5)),
			CONCRETE_DARK,
			Enum.Material.Concrete
		)
		box(
			"EdgeStripe",
			Vector3.new(L, 0.08, 1.2),
			Vector3.new(0, 0.04, side * (bed / 2 + 0.6)),
			Color3.fromRGB(170, 150, 70),
			Enum.Material.SmoothPlastic
		)
		box(
			"Wall",
			Vector3.new(L, H + depth, 2),
			Vector3.new(0, (H - depth) / 2, side * (W / 2 + 1)),
			CONCRETE,
			Enum.Material.Concrete
		)
		-- a tiled band along the wall, the station's old livery
		box(
			"WallBand",
			Vector3.new(L, 3, 0.3),
			Vector3.new(0, 5, side * (W / 2 - 0.1)),
			Color3.fromRGB(140, 128, 92),
			Enum.Material.Slate
		)
	end
	box(
		"TrackBed",
		Vector3.new(L, 2, bed),
		Vector3.new(0, -depth - 1, 0),
		CONCRETE_DARK,
		Enum.Material.Ground
	)
	box("Ceiling", Vector3.new(L, 2, W + 4), Vector3.new(0, H + 1, 0), CONCRETE_DARK, Enum.Material.Concrete)
	-- vault ribs across the ceiling, on the columns
	for x = -L / 2 + 10, L / 2 - 10, 16 do
		box("Rib", Vector3.new(2.4, 2.4, W), Vector3.new(x, H - 1.2, 0), CONCRETE, Enum.Material.Concrete)
		for _, side in { -1, 1 } do
			box(
				"Column",
				Vector3.new(2.6, H, 2.6),
				Vector3.new(x, H / 2, side * (bed / 2 + 2.6)),
				CONCRETE,
				Enum.Material.Concrete
			)
		end
	end
	-- the end walls round the tunnel mouths, the tunnels, and the station furniture's colliders
	for _, spec in HubLayout.colliders() do
		local kind = string.gsub(string.gsub(spec.name, "^West", ""), "^East", "")
		local look = COLLIDER_LOOK[kind] or { color = CONCRETE, material = Enum.Material.Concrete }
		local part = box(spec.name, spec.size, spec.at, look.color, look.material)
		if kind == "Fence" then
			part.Transparency = 0.55
		end
	end
	-- the west tunnel barricaded, NO WAY THROUGH
	local tunnelWidth = Hub.TUNNEL.width
	sandbags(Vector3.new(BARRICADE_X + 1, -depth, 0), tunnelWidth, math.pi / 2)
	box(
		"SheetMetal",
		Vector3.new(0.4, 8, tunnelWidth),
		Vector3.new(BARRICADE_X - 1, -depth + 7, 0),
		RUST,
		Enum.Material.CorrodedMetal
	)

	-- rails and sleepers down the bed and on into the tunnels
	local reach = L / 2 + Hub.TUNNEL.length
	for _, side in { -1, 1 } do
		box(
			"Rail",
			Vector3.new(2 * reach, 0.4, 0.3),
			Vector3.new(0, -depth + 0.2, side * 2.4),
			STEEL,
			Enum.Material.Metal
		)
	end
	for x = -reach + 2, reach - 2, 3 do
		box(
			"Sleeper",
			Vector3.new(0.9, 0.25, 6.4),
			Vector3.new(x, -depth + 0.02, 0),
			WOOD_DARK,
			Enum.Material.Wood
		)
	end
	-- a dead train car on the track, its doors open to the platforms
	local carX = -20
	box(
		"CarFloor",
		Vector3.new(44, 1, 9.6),
		Vector3.new(carX, -depth + 1.5, 0),
		STEEL,
		Enum.Material.DiamondPlate
	)
	box(
		"CarRoof",
		Vector3.new(44, 0.6, 10),
		Vector3.new(carX, -depth + 11.3, 0),
		RUST,
		Enum.Material.CorrodedMetal
	)
	for _, side in { -1, 1 } do
		for k = -2, 2 do
			box(
				"CarPanel",
				Vector3.new(6, 9.6, 0.4),
				Vector3.new(carX + k * 8.6, -depth + 6.6, side * 4.8),
				RUST,
				Enum.Material.CorrodedMetal
			)
			box(
				"CarWindow",
				Vector3.new(4.6, 2.4, 0.2),
				Vector3.new(carX + k * 8.6, -depth + 8.4, side * 5.02),
				Color3.fromRGB(30, 34, 36),
				Enum.Material.Glass
			)
		end
	end
	for _, side in { -1, 1 } do
		box(
			"CarEnd",
			Vector3.new(0.4, 9.6, 9.6),
			Vector3.new(carX + side * 22, -depth + 6.6, 0),
			RUST,
			Enum.Material.CorrodedMetal
		)
	end
	light(Vector3.new(carX, -depth + 9.5, 0), Color3.fromRGB(255, 170, 110), 16, 1, true)

	-- the market stalls along the north platform: the three traders, and a tinker's bench
	local signs = { Supplier = "SUPPLIES", Gunsmith = "GUNSMITH", Fence = "WE BUY" }
	for _, spot in Hub.TRADERS do
		stall(spot.at.X, signs[spot.id] or spot.id)
		local pad = box(
			`Trader_{spot.id}`,
			Vector3.new(3, 0.2, 3),
			spot.at + Vector3.new(0, 0.1, 2),
			CONCRETE,
			Enum.Material.Concrete
		)
		pad.Transparency = 1
		pad.CanCollide = false
		pad.CFrame = CFrame.lookAt(pad.Position, pad.Position + spot.facing)
		pad:SetAttribute("TraderId", spot.id)
		CollectionService:AddTag(pad, "TraderStation")
	end
	stall(54, "REPAIRS")

	-- townsfolk with jobs
	for _, spot in Hub.GIVERS do
		local pad = box(
			`Giver_{spot.id}`,
			Vector3.new(3, 0.2, 3),
			spot.at + Vector3.new(0, 0.1, 0),
			CONCRETE,
			Enum.Material.Concrete
		)
		pad.Transparency = 1
		pad.CanCollide = false
		pad.CFrame = CFrame.lookAt(pad.Position, pad.Position + spot.facing)
		pad:SetAttribute("GiverId", spot.id)
		CollectionService:AddTag(pad, "QuestGiver")
	end

	-- the south platform: lockers, the wardrobe, a fire with crates round it, bedrolls
	local south = -W / 2 + 3
	for k = 0, 3 do
		local locker = box(
			"StashLocker",
			Vector3.new(2.4, 7, 2.4),
			Vector3.new(-6 + k * 2.6, 3.5, south),
			STEEL,
			Enum.Material.DiamondPlate
		)
		CollectionService:AddTag(locker, "StashStation")
	end
	local wardrobe =
		box("Wardrobe", Vector3.new(5, 8, 2.4), Vector3.new(10, 4, south), WOOD, Enum.Material.WoodPlanks)
	CollectionService:AddTag(wardrobe, "WardrobeStation")
	-- the workbench: a press and a vice on a scarred table, by the lockers (CraftingService)
	local bench = box(
		"Workbench",
		Vector3.new(6, 3.2, 2.6),
		Vector3.new(18, 1.6, south + 0.4),
		WOOD,
		Enum.Material.WoodPlanks
	)
	box("BenchVice", Vector3.new(0.8, 0.9, 1), Vector3.new(16, 3.65, south + 0.4), STEEL, Enum.Material.Metal)
	box(
		"BenchPress",
		Vector3.new(1, 2.2, 1),
		Vector3.new(20, 4.3, south + 0.6),
		STEEL,
		Enum.Material.DiamondPlate
	)
	CollectionService:AddTag(bench, "Workbench")
	barrelFire(Vector3.new(-22, 0, -16))
	for _, a in { 0, 1.6, 3.3, 4.9 } do
		crate(Vector3.new(-22 + math.cos(a) * 5, 0, -16 + math.sin(a) * 5), a, 2)
	end
	barrelFire(Vector3.new(34, 0, -14))
	barrelFire(Vector3.new(-70, 0, 16))
	for k = 0, 4 do
		box(
			"Bedroll",
			Vector3.new(6, 0.5, 2.6),
			Vector3.new(-62 + k * 7, 0.25, south + 2),
			Color3.fromRGB(86, 90, 64),
			Enum.Material.Fabric
		)
	end
	for _, at in
		{ Vector3.new(26, 0, -24), Vector3.new(30, 0, -23), Vector3.new(80, 0, 22), Vector3.new(-84, 0, -22) }
	do
		crate(at, (at.X % 7) / 7, 3)
	end
	-- a tarp tent at the west end
	local tent = box(
		"Tent",
		Vector3.new(10, 0.3, 12),
		Vector3.new(-82, 6, 18),
		Color3.fromRGB(96, 104, 76),
		Enum.Material.Fabric
	)
	tent.CFrame *= CFrame.Angles(0, 0, math.rad(18))

	-- light: fluorescent strips over the bed, the south platform and down the tunnels, and warm
	-- lamps hanging under the market's canopy
	for _, spec in HubLayout.fixtures() do
		fixture(spec)
	end
	for _, at in HubLayout.pendants() do
		local bulb = light(at, WARM, 16, 1.2, true)
		bulb.Name = "PendantBulb"
		bulb.Shape = Enum.PartType.Ball
		bulb.Size = Vector3.one * 0.45
	end

	-- the stairwell up: a flight climbing into the dark at the east end
	for step = 0, 11 do
		box(
			"Stair",
			Vector3.new(2, 1, 14),
			Vector3.new(L / 2 - 14 + step * 1.0, 0.5 + step * 0.9, -W / 2 + 9),
			CONCRETE,
			Enum.Material.Concrete
		)
	end
	local exit = box(
		"StairwellExit",
		Vector3.new(4, 8, 14),
		Vector3.new(L / 2 - 1.5, 15, -W / 2 + 9),
		Color3.fromRGB(12, 12, 12),
		Enum.Material.SmoothPlastic
	)
	exit.CanCollide = false
	local upLight =
		light(Vector3.new(L / 2 - 4, 16, -W / 2 + 9), Color3.fromRGB(190, 210, 255), 14, 0.8, false)
	upLight.Name = "DaylightFromAbove"
	prompt(exit, "Climb to the surface", "Stairwell · Haven", function(player: Player)
		TravelService.climb(player)
	end)
	TravelService.setStairwell(exit.Position)

	-- the departures board a few steps from the spawn: pick an area and a station, and ride up
	local board = departuresBoard()
	prompt(board, "Board a train", "Departures · every stop", function(player: Player)
		TravelService.openBoard(player)
	end)
	TravelService.setPlatform(board.Position)
	-- and the stairwell's own plate on the wall by its foot, so it isn't taken for the only way out
	local plate = Vector3.new(L / 2 - 19.75, 7.5, -W / 2 + 0.15)
	box("StairsPlate", Vector3.new(6.5, 1.5, 0.2), plate, ENAMEL, Enum.Material.SmoothPlastic)
	local plateAt = origin.Position + plate + Vector3.new(0, 0, 0.12)
	boardText(
		CFrame.lookAt(plateAt, plateAt + Vector3.zAxis),
		Vector2.new(6.3, 1.4),
		"STAIRS UP TO HAVEN",
		ENAMEL_TEXT,
		Enum.Font.GothamBold
	)

	-- spawn, clean air, no fighting
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "UndercroftSpawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(8, 0.4, 8)
	spawn.CFrame = origin * CFrame.new(Hub.SPAWN + Vector3.new(0, 0.2, 0))
	spawn.Neutral = true
	spawn.Transparency = 1
	spawn.CanCollide = false
	spawn.Duration = 0
	spawn.Parent = folder
	zone("Undercroft", Vector3.new(2 * reach + 4, H + depth + 6, W + 4), Vector3.new(0, (H - depth) / 2, 0))
	dress()

	folder.Parent = Workspace

	-- the old surface spawn is retired: everyone comes up from below
	for _, instance in Workspace:GetDescendants() do
		if instance:IsA("SpawnLocation") and instance ~= spawn then
			instance.Enabled = false
		end
	end
end

-- The way down at Haven, in the Suburbs' place: the hatch and its shed (a gate, TravelService).
local function buildHatch()
	folder = Instance.new("Folder")
	folder.Name = "HavenHatch"
	origin = CFrame.new(Hub.ORIGIN)
	folder.Parent = Workspace
	local hatchAt = surfacePoint()
	local hatch = Instance.new("Part")
	hatch.Name = "UndercroftHatch"
	hatch.Anchored = true
	hatch.Size = Vector3.new(6, 0.6, 6)
	hatch.CFrame = hatchAt + Vector3.new(0, 0.3, 0)
	hatch.Color = STEEL
	hatch.Material = Enum.Material.DiamondPlate
	hatch.Parent = folder
	local frame = Instance.new("Part")
	frame.Name = "HatchFrame"
	frame.Anchored = true
	frame.Size = Vector3.new(7.4, 0.4, 7.4)
	frame.CFrame = hatchAt + Vector3.new(0, 0.1, 0)
	frame.Color = RUST
	frame.Material = Enum.Material.CorrodedMetal
	frame.Parent = folder
	prompt(hatch, "Go down", "The Undercroft", function(player: Player)
		TravelService.havenHatch(player)
	end)
	-- the shed over it, open toward the compound's middle, with its lamp and board
	local haven = Map.SITES.Haven.position
	local shedAt = CFrame.lookAt(hatchAt.Position, Vector3.new(haven.X, hatchAt.Y, haven.Z))
	local shed = piece("HatchHouse", origin:Inverse() * shedAt)
	if shed then
		for _, spec in
			{
				{ Vector3.new(10, 8, 0.4), Vector3.new(0, 4, 4.5) },
				{ Vector3.new(0.4, 8, 9), Vector3.new(-5, 4, 0) },
				{ Vector3.new(0.4, 8, 9), Vector3.new(5, 4, 0) },
				{ Vector3.new(11, 0.4, 11), Vector3.new(0, 8.8, 0) },
			} :: { { Vector3 } }
		do
			local wall = Instance.new("Part")
			wall.Name = "ShedCollider"
			wall.Anchored = true
			wall.Transparency = 1
			wall.CastShadow = false
			wall.Size = spec[1]
			wall.CFrame = shedAt * CFrame.new(spec[2])
			wall.Parent = folder
		end
		local bulb = shed:FindFirstChild("Lamp")
		if bulb and bulb:IsA("BasePart") then
			local glow = Instance.new("PointLight")
			glow.Color = WARM
			glow.Range = 20
			glow.Brightness = 1.6
			-- no shadows: a light inside a modelled kit piece (box collision hull) is otherwise snuffed out
			glow.Shadows = false
			glow.Parent = bulb
		end
		local sign = (shedAt * CFrame.new(0, 7.1, -4.62)).Position
		boardText(
			CFrame.lookAt(sign, sign + shedAt.LookVector),
			Vector2.new(5.8, 1.3),
			"UNDERCROFT · DOWN",
			Color3.fromRGB(230, 214, 180),
			Enum.Font.SpecialElite
		)
	end
end

function HubService.start()
	if Map.WORLD ~= "Greybox" then
		return -- the dev range has its own stand-in
	end
	-- the Undercroft is its own place; its hatch at Haven is in the Suburbs' (Config/Areas)
	local area = Areas.current()
	if area == "Hub" then
		build()
	elseif area == "Suburbs" then
		buildHatch()
	end
end

return HubService
