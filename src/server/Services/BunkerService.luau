--!strict
-- Vault 7 (Config/Bunker): built at server start. Outside, a squat concrete bunker half sunk in the
-- ground with a two-leaf blast door in hazard-striped jambs, a card reader beside it whose lamp
-- shows red (sealed) or green (open), a stencilled name and a vent stack. Swiping a keycard takes
-- it, rolls the door open with a klaxon, tells the whole server, and keeps it open for
-- OPEN_SECONDS; anyone at the door can go in while it's open. Inside, far below: a stair landing,
-- a corridor under red emergency lamps and the vault, its lockers (LootCrate, table "Bunker")
-- restocked when a card opens the door if RESTOCK_SECONDS have passed. The hatch inside always
-- lets you out. The inside is the "Bunker" zone: level-4 air.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Bunker = require(Shared.Config.Bunker)
local Map = require(Shared.Config.Map)
local InventoryService = require(script.Parent.InventoryService)
local LootService = require(script.Parent.LootService)

local BunkerService = { priority = 32 }

local CONCRETE = Color3.fromRGB(96, 98, 92)
local CONCRETE_DARK = Color3.fromRGB(64, 66, 62)
local STEEL = Color3.fromRGB(74, 80, 76)
local STEEL_DARK = Color3.fromRGB(48, 52, 50)
local OLIVE = Color3.fromRGB(78, 84, 56)
local HAZARD = Color3.fromRGB(214, 168, 34)
local BLACK = Color3.fromRGB(24, 24, 22)
local RED = Color3.fromRGB(255, 40, 30)
local GREEN = Color3.fromRGB(60, 255, 110)
local EMERGENCY = Color3.fromRGB(255, 60, 40)
local STENCIL = Color3.fromRGB(220, 210, 180)

local folder: Folder
local outside: CFrame -- at the door, facing out of the bunker
local inside: CFrame -- the vault's floor centre
local leaves: { { part: Part, closed: CFrame, open: CFrame } } = {}
local lamp: Part
local lampLight: PointLight
local enterPrompt: ProximityPrompt
local klaxon: Sound
local grind: Sound -- the leaves rolling on their tracks
local lockers: { BasePart } = {}
local openUntil = 0
local stockedAt = -math.huge

local function box(
	frame: CFrame,
	name: string,
	size: Vector3,
	at: Vector3,
	color: Color3,
	material: Enum.Material,
	rotation: CFrame?
): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Size = size
	part.CFrame = frame * CFrame.new(at) * (rotation or CFrame.identity)
	part.Color = color
	part.Material = material
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = folder
	return part
end

local function label(part: BasePart, face: Enum.NormalId, text: string, color: Color3, font: Enum.Font?)
	local gui = Instance.new("SurfaceGui")
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 40
	gui.LightInfluence = 1
	local textLabel = Instance.new("TextLabel")
	textLabel.BackgroundTransparency = 1
	textLabel.Size = UDim2.fromScale(1, 1)
	textLabel.Text = text
	textLabel.TextScaled = true
	textLabel.Font = font or Enum.Font.SpecialElite
	textLabel.TextColor3 = color
	textLabel.Parent = gui
	gui.Parent = part
end

local function pointLight(part: BasePart, color: Color3, range: number, brightness: number): PointLight
	local glow = Instance.new("PointLight")
	glow.Color = color
	glow.Range = range
	glow.Brightness = brightness
	glow.Shadows = true
	glow.Parent = part
	return glow
end

local function prompt(part: BasePart, action: string, object: string, hold: number, triggered: (Player) -> ())
	local p = Instance.new("ProximityPrompt")
	p.ActionText = action
	p.ObjectText = object
	p.KeyboardKeyCode = Enum.KeyCode.F
	p.GamepadKeyCode = Enum.KeyCode.DPadUp
	p.HoldDuration = hold
	p.MaxActivationDistance = 9
	p.RequiresLineOfSight = false
	p.Parent = part
	p.Triggered:Connect(triggered)
	return p
end

local function moveTo(player: Player, target: CFrame)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil or humanoid.Health <= 0 then
		return
	end
	pcall(function()
		player:RequestStreamAroundAsync(target.Position, 5)
	end)
	character:PivotTo(target + Vector3.new(0, 3, 0))
end

-- Alternating yellow and black down a jamb or across a lintel.
local function hazardStripes(frame: CFrame, from: Vector3, to: Vector3, width: number, depth: number)
	local length = (to - from).Magnitude
	local count = math.max(2, math.floor(length / 1.2))
	local step = (to - from) / count
	local along = (to - from).Unit
	for i = 0, count - 1 do
		local centre = from + step * (i + 0.5)
		local size = if math.abs(along.Y) > 0.5
			then Vector3.new(width, length / count, depth)
			else Vector3.new(length / count, width, depth)
		box(frame, "Hazard", size, centre, if i % 2 == 0 then HAZARD else BLACK, Enum.Material.SmoothPlastic)
	end
end

local function setLamp(open: boolean)
	local color = if open then GREEN else RED
	lamp.Color = color
	lampLight.Color = color
end

local function setDoor(open: boolean)
	local info = TweenInfo.new(if open then 2.4 else 1.8, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut)
	for _, leaf in leaves do
		TweenService:Create(leaf.part, info, { CFrame = if open then leaf.open else leaf.closed }):Play()
	end
	enterPrompt.Enabled = open
	setLamp(open)
	klaxon:Play()
	grind.PlaybackSpeed = if open then 0.85 else 1
	grind:Play()
end

local function buildOutside(at: CFrame)
	-- the bunker body, half sunk: a long low block with a sloped front and the door set into it
	-- (local -z is the front, where the door is)
	local f = at
	box(f, "Body", Vector3.new(30, 11, 22), Vector3.new(0, 4.5, 13.5), CONCRETE, Enum.Material.Concrete)
	box(
		f,
		"Roof",
		Vector3.new(32, 1.4, 24),
		Vector3.new(0, 10.7, 13.5),
		CONCRETE_DARK,
		Enum.Material.Concrete
	)
	-- earth banked up both sides, as if it was dug in
	for _, side in { -1, 1 } do
		local berm = Instance.new("WedgePart")
		berm.Name = "Berm"
		berm.Anchored = true
		berm.Size = Vector3.new(22, 9, 8)
		berm.CFrame = f * CFrame.new(side * 19, 3.5, 13.5) * CFrame.Angles(0, -side * math.pi / 2, 0)
		berm.Color = Color3.fromRGB(78, 70, 54)
		berm.Material = Enum.Material.Ground
		berm.Parent = folder
	end
	-- the doorway: a deep frame of steel with hazard jambs
	box(f, "Lintel", Vector3.new(12, 1.6, 2), Vector3.new(0, 9.2, 1.4), STEEL_DARK, Enum.Material.Metal)
	box(f, "Sill", Vector3.new(12, 0.4, 3), Vector3.new(0, 0.2, 1.2), STEEL_DARK, Enum.Material.DiamondPlate)
	for _, side in { -1, 1 } do
		box(
			f,
			"Jamb",
			Vector3.new(1.6, 9, 2),
			Vector3.new(side * 5.2, 4.5, 1.4),
			STEEL_DARK,
			Enum.Material.Metal
		)
		hazardStripes(f, Vector3.new(side * 5.2, 0.4, 0.35), Vector3.new(side * 5.2, 8.4, 0.35), 1.2, 0.1)
	end
	hazardStripes(f, Vector3.new(-4.4, 9.2, 0.35), Vector3.new(4.4, 9.2, 0.35), 1.2, 0.1)
	box(f, "Dark", Vector3.new(8.8, 8.4, 0.1), Vector3.new(0, 4.6, 2.45), BLACK, Enum.Material.SmoothPlastic)
	-- the two leaves: heavy steel with ribs, sliding apart into the walls
	for _, side in { -1, 1 } do
		local closed = f * CFrame.new(side * 2.2, 4.4, 1.8)
		local leaf = box(
			f,
			"BlastDoor",
			Vector3.new(4.4, 8.4, 1),
			Vector3.new(side * 2.2, 4.4, 1.8),
			STEEL,
			Enum.Material.DiamondPlate
		)
		for rib = 1, 3 do
			local r = Instance.new("Part")
			r.Name = "Rib"
			r.Anchored = false
			r.CanCollide = false
			r.Massless = true
			r.Size = Vector3.new(4, 0.5, 0.3)
			r.CFrame = leaf.CFrame * CFrame.new(0, -3.4 + rib * 1.9, -0.6)
			r.Color = STEEL_DARK
			r.Material = Enum.Material.Metal
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = leaf
			weld.Part1 = r
			weld.Parent = r
			r.Parent = leaf
		end
		local stripe = Instance.new("Part")
		stripe.Name = "LeafStripe"
		stripe.Anchored = false
		stripe.CanCollide = false
		stripe.Massless = true
		stripe.Size = Vector3.new(4.4, 0.6, 0.1)
		stripe.CFrame = leaf.CFrame * CFrame.new(0, -3.6, -0.55)
		stripe.Color = HAZARD
		stripe.Material = Enum.Material.SmoothPlastic
		local stripeWeld = Instance.new("WeldConstraint")
		stripeWeld.Part0 = leaf
		stripeWeld.Part1 = stripe
		stripeWeld.Parent = stripe
		stripe.Parent = leaf
		table.insert(leaves, { part = leaf, closed = closed, open = closed * CFrame.new(side * 4.6, 0, 0) })
	end
	-- the name, stencilled over the door, and a warning either side
	local plate = box(
		f,
		"NamePlate",
		Vector3.new(10, 1.6, 0.2),
		Vector3.new(0, 10.6, 0.3),
		CONCRETE_DARK,
		Enum.Material.Concrete
	)
	label(plate, Enum.NormalId.Front, string.upper(Bunker.NAME), STENCIL)
	for _, side in { -1, 1 } do
		local warn = box(
			f,
			"Warning",
			Vector3.new(4.6, 2.4, 0.2),
			Vector3.new(side * 12.2, 6.5, 2.4),
			HAZARD,
			Enum.Material.SmoothPlastic
		)
		label(warn, Enum.NormalId.Front, "DANGER · RADIATION", BLACK)
	end
	-- the card reader: a box on a post at the right of the door, its lamp on top
	local post = box(
		f,
		"ReaderPost",
		Vector3.new(0.6, 4, 0.6),
		Vector3.new(7.4, 2, -1.2),
		STEEL_DARK,
		Enum.Material.Metal
	)
	post.CanCollide = true
	local reader = box(
		f,
		"CardReader",
		Vector3.new(1.2, 1.6, 0.8),
		Vector3.new(7.4, 4.6, -1.2),
		OLIVE,
		Enum.Material.Metal
	)
	box(
		f,
		"Slot",
		Vector3.new(0.8, 0.12, 0.1),
		Vector3.new(7.4, 4.3, -1.65),
		BLACK,
		Enum.Material.SmoothPlastic
	)
	lamp =
		box(f, "ReaderLamp", Vector3.new(0.4, 0.4, 0.4), Vector3.new(7.4, 5.6, -1.2), RED, Enum.Material.Neon)
	lamp.Shape = Enum.PartType.Ball
	lampLight = pointLight(lamp, RED, 10, 1.6)
	-- a caged bulb over the door, and the vent stack on the roof
	local bulb = box(
		f,
		"DoorLamp",
		Vector3.new(0.7, 0.7, 0.7),
		Vector3.new(0, 11.8, -0.4),
		Color3.fromRGB(255, 214, 150),
		Enum.Material.Neon
	)
	pointLight(bulb, Color3.fromRGB(255, 200, 140), 22, 1.4)
	local vent = box(
		f,
		"Vent",
		Vector3.new(6, 2.2, 2.2),
		Vector3.new(-9, 14, 18),
		STEEL_DARK,
		Enum.Material.CorrodedMetal
	)
	vent.Shape = Enum.PartType.Cylinder
	vent.CFrame = f * CFrame.new(-9, 14, 18) * CFrame.Angles(0, 0, math.rad(90))
	box(
		f,
		"VentCap",
		Vector3.new(3.2, 0.4, 3.2),
		Vector3.new(-9, 17.2, 18),
		STEEL_DARK,
		Enum.Material.CorrodedMetal
	)

	klaxon = Instance.new("Sound")
	klaxon.Name = "Klaxon"
	klaxon.SoundId = "rbxasset://sounds/electronicpingshort.wav"
	klaxon.Volume = 1.4
	klaxon.PlaybackSpeed = 0.55
	klaxon.RollOffMaxDistance = 260
	klaxon.Parent = reader
	grind = Instance.new("Sound")
	grind.Name = "DoorGrind"
	grind.SoundId = "rbxassetid://122316613819334" -- a heavy gate on its rollers (Config/Audio STORE)
	grind.Volume = 1.2
	grind.RollOffMaxDistance = 220
	grind.RollOffMinDistance = 10
	grind.Parent = leaves[1].part

	prompt(reader, "Swipe keycard", Bunker.NAME, 1, function(player: Player)
		BunkerService.swipe(player)
	end)
	-- the way in, while the door stands open
	local doorway =
		box(f, "Doorway", Vector3.new(8, 8, 2), Vector3.new(0, 4.4, 0.2), BLACK, Enum.Material.SmoothPlastic)
	doorway.Transparency = 1
	doorway.CanCollide = false
	doorway.CanQuery = false
	enterPrompt = prompt(doorway, "Go in", Bunker.NAME, 0.4, function(player: Player)
		BunkerService.enter(player)
	end)
	enterPrompt.Enabled = false
end

local function buildInside(at: CFrame)
	local f = at
	local H = 10
	-- the vault: a concrete box with a ribbed ceiling
	box(f, "Floor", Vector3.new(34, 1, 30), Vector3.new(0, -0.5, 0), CONCRETE_DARK, Enum.Material.Concrete)
	box(
		f,
		"Ceiling",
		Vector3.new(34, 1, 30),
		Vector3.new(0, H + 0.5, 0),
		CONCRETE_DARK,
		Enum.Material.Concrete
	)
	box(f, "WallBack", Vector3.new(34, H, 1), Vector3.new(0, H / 2, 15.5), CONCRETE, Enum.Material.Concrete)
	box(f, "WallLeft", Vector3.new(1, H, 30), Vector3.new(-17.5, H / 2, 0), CONCRETE, Enum.Material.Concrete)
	box(f, "WallRight", Vector3.new(1, H, 30), Vector3.new(17.5, H / 2, 0), CONCRETE, Enum.Material.Concrete)
	for _, side in { -1, 1 } do
		box(
			f,
			"WallFront",
			Vector3.new(13, H, 1),
			Vector3.new(side * 11, H / 2, -15.5),
			CONCRETE,
			Enum.Material.Concrete
		)
	end
	for i = -2, 2 do
		box(
			f,
			"Rib",
			Vector3.new(34, 0.8, 1),
			Vector3.new(0, H - 0.4, i * 6),
			STEEL_DARK,
			Enum.Material.Metal
		)
	end
	-- a painted band round the walls, the way army buildings are
	for _, spec in
		{
			{ Vector3.new(33.8, 1, 0.1), Vector3.new(0, 1.8, 14.9) },
			{ Vector3.new(0.1, 1, 29.8), Vector3.new(-16.9, 1.8, 0) },
			{ Vector3.new(0.1, 1, 29.8), Vector3.new(16.9, 1.8, 0) },
		} :: { { Vector3 } }
	do
		box(f, "Band", spec[1], spec[2], OLIVE, Enum.Material.SmoothPlastic)
	end

	-- the corridor from the stairs
	local corridor = Vector3.new(0, 0, -26)
	box(
		f,
		"CorridorFloor",
		Vector3.new(8, 1, 22),
		corridor + Vector3.new(0, -0.5, 0),
		CONCRETE_DARK,
		Enum.Material.Concrete
	)
	box(
		f,
		"CorridorCeiling",
		Vector3.new(8, 1, 22),
		corridor + Vector3.new(0, 8.5, 0),
		CONCRETE_DARK,
		Enum.Material.Concrete
	)
	for _, side in { -1, 1 } do
		box(
			f,
			"CorridorWall",
			Vector3.new(1, 8, 22),
			corridor + Vector3.new(side * 4.5, 4, 0),
			CONCRETE,
			Enum.Material.Concrete
		)
		box(
			f,
			"Pipe",
			Vector3.new(0.5, 0.5, 22),
			corridor + Vector3.new(side * 3.6, 7.2, 0),
			STEEL,
			Enum.Material.Metal
		)
	end
	box(
		f,
		"CorridorEnd",
		Vector3.new(8, 8, 1),
		corridor + Vector3.new(0, 4, -11.5),
		CONCRETE,
		Enum.Material.Concrete
	)
	-- red emergency lamps down the corridor and round the vault
	for _, z in { -34, -26, -18 } do
		local lampPart = box(
			f,
			"Emergency",
			Vector3.new(0.8, 0.4, 0.8),
			Vector3.new(0, 7.8, z),
			EMERGENCY,
			Enum.Material.Neon
		)
		pointLight(lampPart, EMERGENCY, 20, 2.2)
	end
	for _, at2 in
		{
			Vector3.new(-10, H - 0.4, -8),
			Vector3.new(10, H - 0.4, -8),
			Vector3.new(-10, H - 0.4, 8),
			Vector3.new(10, H - 0.4, 8),
		}
	do
		local lampPart = box(f, "Emergency", Vector3.new(0.8, 0.4, 0.8), at2, EMERGENCY, Enum.Material.Neon)
		pointLight(lampPart, EMERGENCY, 26, 2.4)
	end

	-- the way out: a hatch at the corridor's end with a ladder
	local ladder = box(
		f,
		"Ladder",
		Vector3.new(2.4, 7.6, 0.3),
		corridor + Vector3.new(0, 3.8, -10.8),
		STEEL,
		Enum.Material.Metal
	)
	local exitSign = box(
		f,
		"ExitSign",
		Vector3.new(2.6, 0.8, 0.2),
		corridor + Vector3.new(0, 8, -10.9),
		Color3.fromRGB(30, 120, 50),
		Enum.Material.Neon
	)
	label(
		exitSign,
		Enum.NormalId.Back,
		"ВЫХОД · EXIT",
		Color3.fromRGB(230, 255, 230),
		Enum.Font.GothamBold
	)
	prompt(ladder, "Climb out", Bunker.NAME, 0.6, function(player: Player)
		moveTo(player, outside * CFrame.new(0, 0, -8))
	end)

	-- the lockers and crates the vault is for
	local spots = {
		{ Vector3.new(-15.2, 0, -6), math.rad(-90), "Weapons Locker" },
		{ Vector3.new(-15.2, 0, 0), math.rad(-90), "Weapons Locker" },
		{ Vector3.new(-15.2, 0, 6), math.rad(-90), "Weapons Locker" },
		{ Vector3.new(15.2, 0, -6), math.rad(90), "Supply Locker" },
		{ Vector3.new(15.2, 0, 0), math.rad(90), "Supply Locker" },
		{ Vector3.new(15.2, 0, 6), math.rad(90), "Supply Locker" },
		{ Vector3.new(-6, 0, 13.2), 0, "Ammunition Crate" },
		{ Vector3.new(6, 0, 13.2), 0, "Medical Cabinet" },
	} :: { { any } }
	for _, spot in spots do
		local at2: Vector3, yaw: number, name: string = spot[1], spot[2], spot[3]
		local tall = string.find(name, "Locker") ~= nil
		local size = if tall then Vector3.new(3.4, 6.4, 1.8) else Vector3.new(4, 2.2, 2.4)
		local locker = box(
			f,
			"Locker",
			size,
			at2 + Vector3.new(0, size.Y / 2, 0),
			if tall then OLIVE else STEEL,
			Enum.Material.Metal,
			CFrame.Angles(0, yaw, 0)
		)
		if tall then
			for _, dx in { -0.85, 0.85 } do
				local door = box(
					f,
					"LockerDoor",
					Vector3.new(1.55, 6, 0.1),
					Vector3.zero,
					Color3.fromRGB(70, 76, 50),
					Enum.Material.Metal
				)
				door.CFrame = locker.CFrame * CFrame.new(dx, 0, -size.Z / 2 - 0.05)
				door.CanCollide = false
			end
		end
		locker:SetAttribute("LootTable", Bunker.LOOT_TABLE)
		locker:SetAttribute("ObjectText", name)
		CollectionService:AddTag(locker, "LootCrate")
		table.insert(lockers, locker)
	end
	-- a desk, bunks and stacked crates so it reads as a place people lived in
	box(f, "Desk", Vector3.new(5, 0.3, 2.4), Vector3.new(0, 2.6, 4), STEEL, Enum.Material.Metal)
	for _, dx in { -2.2, 2.2 } do
		box(
			f,
			"DeskLeg",
			Vector3.new(0.3, 2.5, 2.2),
			Vector3.new(dx, 1.25, 4),
			STEEL_DARK,
			Enum.Material.Metal
		)
	end
	box(f, "Radio", Vector3.new(1.6, 1, 1), Vector3.new(-1.2, 3.25, 4.2), OLIVE, Enum.Material.Metal)
	for i, at2 in { Vector3.new(-8, 0, -12), Vector3.new(-5.5, 0, -12.6), Vector3.new(8, 0, -12.2) } do
		local crate = box(
			f,
			"Crate",
			Vector3.new(3, 2.4, 2.4),
			at2 + Vector3.new(0, 1.2, 0),
			Color3.fromRGB(92, 72, 50),
			Enum.Material.WoodPlanks
		)
		crate.CFrame *= CFrame.Angles(0, math.rad(i * 9), 0)
	end

	local zonePart = box(
		f,
		"Zone_Bunker",
		Vector3.new(36, 14, 62),
		Vector3.new(0, 5, -13),
		Color3.new(1, 1, 1),
		Enum.Material.SmoothPlastic
	)
	zonePart.Transparency = 1
	zonePart.CanCollide = false
	zonePart.CanQuery = false
	zonePart.CanTouch = false
	zonePart:SetAttribute("ZoneId", Bunker.ZONE)
	CollectionService:AddTag(zonePart, "Zone")
end

-- Through the open door and down to the vault (the doorway's prompt).
function BunkerService.enter(player: Player): boolean
	if os.clock() >= openUntil then
		return false
	end
	moveTo(player, inside * CFrame.new(0, 0, -33) * CFrame.Angles(0, math.pi, 0))
	return true
end

-- A player at the reader: takes one card and opens the door.
function BunkerService.swipe(player: Player)
	local now = os.clock()
	if now < openUntil then
		InventoryService.notify(player, "THE DOOR IS ALREADY OPEN", "Info")
		return
	end
	if InventoryService.countItem(player, Bunker.KEYCARD) < 1 then
		InventoryService.notify(player, "IT WANTS A VAULT KEYCARD", "Warning")
		return
	end
	if InventoryService.takeItem(player, Bunker.KEYCARD, 1) < 1 then
		return
	end
	openUntil = now + Bunker.OPEN_SECONDS
	if now - stockedAt >= Bunker.RESTOCK_SECONDS then
		stockedAt = now
		for _, locker in lockers do
			LootService.restock(locker)
		end
	end
	setDoor(true)
	for _, other in Players:GetPlayers() do
		InventoryService.notify(
			other,
			if other == player
				then `{string.upper(Bunker.NAME)} IS OPEN · {Bunker.OPEN_SECONDS}S`
				else `SOMEONE OPENED {string.upper(Bunker.NAME)}`,
			"Warning"
		)
	end
	task.delay(Bunker.OPEN_SECONDS, function()
		if os.clock() >= openUntil - 0.05 then
			setDoor(false)
		end
	end)
end

-- The ground under a point.
local function groundAt(position: Vector3): CFrame
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { folder }
	local hit = Workspace:Raycast(position + Vector3.new(0, 400, 0), Vector3.new(0, -800, 0), params)
	local y = if hit then hit.Position.Y else position.Y
	return CFrame.new(position.X, y, position.Z)
end

function BunkerService.start()
	folder = Instance.new("Folder")
	folder.Name = "Vault7"
	local dev = Map.WORLD ~= "Greybox"
	outside = groundAt(if dev then Bunker.DEV_ENTRANCE else Bunker.ENTRANCE)
	inside = CFrame.new(if dev then Bunker.DEV_INSIDE else Bunker.INSIDE)
	if not dev then
		-- clear any terrain where the inside goes
		Workspace.Terrain:FillBlock(
			inside * CFrame.new(0, 5, -13),
			Vector3.new(44, 22, 70),
			Enum.Material.Air
		)
	end
	buildOutside(outside) -- the door faces -z (north)
	buildInside(inside)
	folder.Parent = Workspace
end

return BunkerService
