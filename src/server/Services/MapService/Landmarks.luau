--!strict
-- Landmarks visible from far away (brief §8) and the underground layer: the
-- elevated highway with a collapsed span over the river, a skyscraper lying
-- across the river (a walkable crossing), the stadium, the Contested Zone wall
-- with three gates, and the metro: stations under five districts joined by
-- tunnels, each station with a stairway up to the street.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Theme = require(ReplicatedStorage.Shared.Config.Theme)
local Kit = require(script.Parent.Kit)

local Landmarks = {}

local DARK = Color3.fromRGB(22, 22, 24)

-- The colliders under a modelled stand (StandSection, StandRuin): a ramp along its seat
-- nosings, the foot under it and the back wall; a ruin's middle has fallen to a rubble heap.
local function standColliders(parent: Instance, frame: CFrame, ruin: boolean)
	local function ramp(width: number, x: number)
		local wedge = Instance.new("WedgePart")
		wedge.Name = "Stand"
		wedge.Anchored = true
		wedge.Transparency = 1
		wedge.CastShadow = false
		wedge.Size = Vector3.new(width, 40, 36)
		wedge.CFrame = frame * CFrame.new(x, 24, -2)
		wedge.Parent = parent
		Kit.collider(parent, "StandFoot", Vector3.new(width, 4, 36), frame * CFrame.new(x, 2, -2))
		Kit.collider(parent, "StandBack", Vector3.new(width, 46, 4), frame * CFrame.new(x, 23, 18))
	end
	if ruin then
		ramp(18, -19)
		ramp(18, 19)
		Kit.collider(parent, "StandRubble", Vector3.new(20, 6, 40), frame * CFrame.new(0, 3, 0))
	else
		ramp(56, 0)
	end
end

function Landmarks.overpass(parent: Instance)
	local o = Map.OVERPASS
	local deckY = o.height
	local function span(x0: number, x1: number)
		if x1 - x0 < 10 then
			return
		end
		Kit.part(
			parent,
			"Overpass",
			Vector3.new(x1 - x0, 3, o.width),
			CFrame.new((x0 + x1) / 2, deckY, o.z),
			Kit.CONCRETE
		)
		for _, side in { -1, 1 } do
			Kit.part(
				parent,
				"OverpassWall",
				Vector3.new(x1 - x0, 4, 1.5),
				CFrame.new((x0 + x1) / 2, deckY + 3.5, o.z + side * (o.width / 2 - 0.75)),
				Kit.CONCRETE
			)
		end
	end
	span(o.x0, o.gap.x0)
	span(o.gap.x1, o.x1)
	-- pillars, skipping water
	for x = o.x0 + 40, o.x1 - 40, 160 do
		if not Map.isWater(x, o.z, 4) and (x < o.gap.x0 - 20 or x > o.gap.x1 + 20) then
			Kit.part(
				parent,
				"Pillar",
				Vector3.new(8, deckY, 12),
				CFrame.new(x, deckY / 2 - 1, o.z),
				Kit.CONCRETE
			)
		end
	end
	-- the fallen span, lying in the river
	Kit.part(
		parent,
		"FallenSpan",
		Vector3.new(o.gap.x1 - o.gap.x0, 3, o.width),
		CFrame.new((o.gap.x0 + o.gap.x1) / 2, deckY / 2 - 6, o.z) * CFrame.Angles(0, 0, math.rad(14)),
		Kit.CONCRETE
	)
	-- ramps down to street level at both ends
	for _, ending in { { x = o.x0, dir = -1 }, { x = o.x1, dir = 1 } } do
		local run = deckY * 6
		Kit.part(
			parent,
			"OverpassRamp",
			Vector3.new(math.sqrt(run * run + deckY * deckY), 3, o.width),
			CFrame.new(ending.x + ending.dir * run / 2, deckY / 2, o.z)
				* CFrame.Angles(0, 0, -ending.dir * math.atan2(deckY, run)),
			Kit.CONCRETE
		)
	end
end

-- A tower that fell across the river: a walkable crossing and a cover-rich ruin.
function Landmarks.collapsedTower(parent: Instance, rng: Random)
	local site = Map.SITES.Collapsed.position
	local length = 420
	local lying = CFrame.new(site.X, 4, site.Z) * CFrame.Angles(0, math.rad(6), math.rad(-5)) -- east end rests on the bank
	local tower = Kit.part(
		parent,
		"FallenTower",
		Vector3.new(length, 30, 56),
		lying,
		Color3.fromRGB(96, 112, 126),
		Enum.Material.Glass
	)
	local stumpX = site.X - length / 2 - 40
	local stump = Kit.box(
		parent,
		"TowerStump",
		Vector3.new(70, 60, 70),
		stumpX,
		site.Z,
		Color3.fromRGB(96, 112, 126),
		Enum.Material.Glass
	)
	-- the modelled curtain walls (the break toward the stump), a dark core behind the glass and
	-- the underside; the greybox stays as the collider
	if Kit.landmark(parent, "FallenSkin", lying * CFrame.Angles(0, math.pi, 0)) then
		tower.Transparency = 1
		local core = Kit.part(
			parent,
			"FallenCore",
			Vector3.new(length - 2, 26.6, 52.6),
			lying,
			DARK,
			Enum.Material.SmoothPlastic
		)
		core.CanCollide = false
		core.CanQuery = false
		local under = Kit.part(
			parent,
			"FallenUnderside",
			Vector3.new(length, 1, 56),
			lying * CFrame.new(0, -15.5, 0),
			Kit.CONCRETE,
			Enum.Material.Concrete
		)
		under.CanCollide = false
	end
	if Kit.landmark(parent, "StumpSkin", CFrame.new(stumpX, 0, site.Z)) then
		-- its top is broken off ragged: stand on what is left of it, not on the old roof
		stump.Transparency = 1
		stump.Size = Vector3.new(70, 40, 70)
		stump.Position = Vector3.new(stumpX, 20, site.Z)
		local core = Kit.box(
			parent,
			"StumpCore",
			Vector3.new(66.6, 39.4, 66.6),
			stumpX,
			site.Z,
			DARK,
			Enum.Material.SmoothPlastic
		)
		core.CanCollide = false
		core.CanQuery = false
	end
	for _ = 1, 10 do
		local x = site.X + rng:NextNumber(-length / 2 - 60, -length / 2 + 40)
		local z = site.Z + rng:NextNumber(-80, 80)
		Kit.tag(
			Kit.box(
				parent,
				"Rubble",
				Vector3.new(rng:NextNumber(6, 14), rng:NextNumber(4, 7), rng:NextNumber(6, 14)),
				x,
				z,
				Kit.CONCRETE,
				Enum.Material.Concrete,
				rng:NextNumber(0, math.pi)
			),
			"CoverObject"
		)
	end
end

function Landmarks.stadium(parent: Instance)
	local site = Map.SITES.Stadium.position
	local rx, rz = 260, 190
	local segments = 32
	for i = 0, segments - 1 do
		local angle = i / segments * math.pi * 2
		local x = site.X + math.cos(angle) * rx
		local z = site.Z + math.sin(angle) * rz
		local facing = math.atan2(math.cos(angle), math.sin(angle)) -- slope faces the pitch
		local frame = CFrame.new(x, 0, z) * CFrame.Angles(0, facing, 0)
		local ruin = i % 7 == 3 -- a few sections have fallen in
		if Kit.landmark(parent, if ruin then "StandRuin" else "StandSection", frame) then
			standColliders(parent, frame, ruin)
		else
			local stand = Instance.new("WedgePart")
			stand.Name = "Stand"
			stand.Anchored = true
			stand.Size = Vector3.new(56, 46, 40)
			stand.Color = Kit.CONCRETE
			stand.Material = Enum.Material.Concrete
			stand.CFrame = CFrame.new(x, 23, z) * CFrame.Angles(0, facing, 0)
			stand.Parent = parent
		end
	end
	Kit.part(
		parent,
		"Pitch",
		Vector3.new(rx * 1.5, 0.4, rz * 1.4),
		CFrame.new(site.X, 0.2, site.Z),
		Color3.fromRGB(88, 110, 60),
		Enum.Material.Grass
	)
	for _, angle in { 0, math.pi / 2, math.pi, -math.pi / 2 } do
		local foot =
			Vector3.new(site.X + math.cos(angle) * (rx + 60), 0, site.Z + math.sin(angle) * (rz + 60))
		local mast = Kit.part(
			parent,
			"FloodlightMast",
			Vector3.new(4, 120, 4),
			CFrame.new(foot + Vector3.yAxis * 60),
			Kit.STEEL,
			Enum.Material.Metal
		)
		-- the lattice tower, its dead lamp bank turned to the pitch
		if Kit.landmark(parent, "FloodMast", CFrame.lookAt(foot, Vector3.new(site.X, 0, site.Z))) then
			mast.Transparency = 1
		end
	end
end

-- Walls around the Contested Zone (brief §6), with gates on three sides.
function Landmarks.contestedWall(parent: Instance)
	local district = Map.district("Contested")
	if district == nil then
		return
	end
	local rect = district.rect
	local height, thickness, gate = 40, 6, 60
	local function wall(x0: number, z0: number, x1: number, z1: number, gateAt: number?)
		local alongX = z0 == z1
		local a = if alongX then x0 else z0
		local b = if alongX then x1 else z1
		local pieces: { { number } } = { { a, b } }
		if gateAt then
			pieces = { { a, gateAt - gate / 2 }, { gateAt + gate / 2, b } }
		end
		for _, piece in pieces do
			local mid = (piece[1] + piece[2]) / 2
			local length = piece[2] - piece[1]
			if length > 1 and not Map.isWater(if alongX then mid else x0, if alongX then z0 else mid, 0) then
				local size = if alongX
					then Vector3.new(length, height, thickness)
					else Vector3.new(thickness, height, length)
				local cframe = CFrame.new(if alongX then mid else x0, height / 2, if alongX then z0 else mid)
				local greybox = Kit.part(
					parent,
					"ContestedWall",
					size,
					cframe,
					Color3.fromRGB(70, 66, 74),
					Enum.Material.Concrete
				)
				-- precast blast-wall bays over it, the last one flush with the end
				local bays = math.max(1, math.ceil(length / 40))
				for k = 0, bays - 1 do
					local along = math.min(piece[1] + 20 + k * 40, piece[2] - 20)
					if length < 40 then
						along = mid
					end
					local at = if alongX
						then CFrame.new(along, 0, z0)
						else CFrame.new(x0, 0, along) * CFrame.Angles(0, math.pi / 2, 0)
					if Kit.military(parent, "WallBay", at) then
						greybox.Transparency = 1
					end
				end
			end
		end
	end
	wall(rect.x0, rect.z0, rect.x1, rect.z0, (rect.x0 + rect.x1) / 2)
	wall(rect.x0, rect.z1, rect.x1, rect.z1, nil)
	wall(rect.x0, rect.z0, rect.x0, rect.z1, (rect.z0 + rect.z1) / 2)
	wall(rect.x1, rect.z0, rect.x1, rect.z1, (rect.z0 + rect.z1) / 2)
	-- the gates: sentry towers, a gantry, a booth and a barrier arm outside, a chicane of
	-- barriers and sandbag nests inside; local -Z is the way out of the zone
	for _, gateFrame in
		{
			CFrame.new((rect.x0 + rect.x1) / 2, 0, rect.z0),
			CFrame.new(rect.x0, 0, (rect.z0 + rect.z1) / 2) * CFrame.Angles(0, math.pi / 2, 0),
			CFrame.new(rect.x1, 0, (rect.z0 + rect.z1) / 2) * CFrame.Angles(0, -math.pi / 2, 0),
		}
	do
		if Map.isWater(gateFrame.X, gateFrame.Z, 0) then
			continue
		end
		local gatehouse = Kit.military(parent, "Gatehouse", gateFrame)
		if gatehouse == nil then
			continue
		end
		-- the gantry's board, stencilled toward the way in
		local board = gatehouse:FindFirstChild("Sign")
		if board and board:IsA("BasePart") then
			local gui = Instance.new("SurfaceGui")
			gui.Face = Enum.NormalId.Front
			gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
			gui.PixelsPerStud = 24
			gui.LightInfluence = 1
			local text = Instance.new("TextLabel")
			text.Size = UDim2.fromScale(0.94, 0.8)
			text.Position = UDim2.fromScale(0.03, 0.1)
			text.BackgroundTransparency = 1
			text.Text = "CONTESTED ZONE · NO SAFE PASSAGE BEYOND THIS POINT"
			text.TextColor3 = Color3.fromRGB(214, 206, 176)
			text.FontFace = Theme.FONT_BOLD
			text.TextScaled = true
			text.Parent = gui
			gui.Parent = board
		end
		for _, side in { -1, 1 } do
			Kit.collider(
				parent,
				"SentryTower",
				Vector3.new(12, 36, 12),
				gateFrame * CFrame.new(side * 36, 18, 0)
			)
			Kit.collider(
				parent,
				"SentryCab",
				Vector3.new(14, 10, 14),
				gateFrame * CFrame.new(side * 36, 41, 0)
			)
		end
		Kit.collider(parent, "GuardBooth", Vector3.new(5.2, 8, 5.2), gateFrame * CFrame.new(22, 4, -14))
		Kit.collider(parent, "GateLeaf", Vector3.new(30, 12, 0.5), gateFrame * CFrame.new(-37, 6, -4.6))
		for _, spot in { Vector3.new(-12, 0, -18), Vector3.new(12, 0, 10), Vector3.new(-6, 0, 24) } do
			local at = gateFrame * spot
			Kit.barrier(parent, at.X, at.Z, math.atan2(-gateFrame.LookVector.X, -gateFrame.LookVector.Z))
		end
		for _, spot in { Vector3.new(20, 0, 22), Vector3.new(-22, 0, 16) } do
			local at = gateFrame * spot
			Kit.sandbags(parent, at.X, at.Z, math.atan2(-gateFrame.LookVector.X, -gateFrame.LookVector.Z))
		end
	end
end

-- Hollow tunnel box from a to b (axis-aligned, at metro depth).
local function tunnel(parent: Instance, a: Vector3, b: Vector3): { Part }
	local m = Map.METRO
	local alongX = math.abs(b.X - a.X) > math.abs(b.Z - a.Z)
	local length = (b - a).Magnitude
	local mid = (a + b) / 2
	local floorY = m.floorY
	local parts = {}
	local function slab(name: string, size: Vector3, offset: Vector3)
		table.insert(
			parts,
			Kit.part(
				parent,
				name,
				size,
				CFrame.new(mid.X + offset.X, floorY + offset.Y, mid.Z + offset.Z),
				Kit.CONCRETE
			)
		)
	end
	local w, h = m.width, m.height
	if alongX then
		slab("TunnelFloor", Vector3.new(length, 2, w), Vector3.new(0, -1, 0))
		slab("TunnelRoof", Vector3.new(length, 2, w), Vector3.new(0, h + 1, 0))
		slab("TunnelWall", Vector3.new(length, h, 2), Vector3.new(0, h / 2, w / 2 + 1))
		slab("TunnelWall", Vector3.new(length, h, 2), Vector3.new(0, h / 2, -w / 2 - 1))
	else
		slab("TunnelFloor", Vector3.new(w, 2, length), Vector3.new(0, -1, 0))
		slab("TunnelRoof", Vector3.new(w, 2, length), Vector3.new(0, h + 1, 0))
		slab("TunnelWall", Vector3.new(2, h, length), Vector3.new(w / 2 + 1, h / 2, 0))
		slab("TunnelWall", Vector3.new(2, h, length), Vector3.new(-w / 2 - 1, h / 2, 0))
	end
	return parts
end

local HALL = 120 -- station hall side
local HALL_HEIGHT = 28

-- Words on a board: a thin invisible part in front of it carrying the text.
local function boardText(parent: Instance, at: CFrame, size: Vector2, text: string)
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
	label.Size = UDim2.fromScale(0.9, 0.78)
	label.Position = UDim2.fromScale(0.05, 0.11)
	label.Text = text
	label.TextScaled = true
	label.FontFace = Theme.FONT_BOLD
	label.TextColor3 = Color3.fromRGB(232, 228, 214)
	label.Parent = gui
	gui.Parent = board
	board.Parent = parent
end

-- A tunnel in the metro kit (assets/blender/scripts/build_metro.py) over its greybox (kept as the
-- colliders): the lining bay by bay, a collapse across most of it on the long lines (squeeze past
-- on the walkway side), an abandoned train or two to take cover behind, and service alcoves, only
-- every other one with its emergency lamp lit, so long stretches stay dark.
local function dressTunnel(parent: Instance, from: Vector3, to: Vector3, greybox: { Part }, rng: Random)
	local floorY = Map.METRO.floorY
	local length = (to - from).Magnitude
	local dir = (to - from).Unit
	local alongX = math.abs(dir.X) > math.abs(dir.Z)
	local turn = if alongX then CFrame.identity else CFrame.Angles(0, math.pi / 2, 0)
	local function at(distance: number, across: number): CFrame
		local p = from + dir * distance
		return CFrame.new(p.X, floorY, p.Z) * turn * CFrame.new(0, 0, across)
	end
	if Kit.asset(parent, "Metro", "TunnelBay", at(math.min(40, length / 2), 0)) == nil then
		return
	end
	for _, part in greybox do
		part.Transparency = 1
	end
	for k = 1, math.ceil(length / 80) - 1 do
		Kit.asset(parent, "Metro", "TunnelBay", at(math.min(40 + k * 80, length - 40), 0))
	end
	if length > 3000 then
		local frame = at(length * rng:NextNumber(0.35, 0.55), 0)
		Kit.asset(parent, "Metro", "Collapse", frame)
		Kit.collider(parent, "CollapseHeap", Vector3.new(24, 7, 12), frame * CFrame.new(0, 3.5, -7))
		Kit.collider(parent, "CollapseHeap", Vector3.new(14, 10, 8), frame * CFrame.new(0, 5, -8))
	end
	local trains = { length * rng:NextNumber(0.15, 0.3) }
	if length > 2500 then
		table.insert(trains, length * rng:NextNumber(0.65, 0.85))
	end
	for _, distance in trains do
		local frame = at(distance, -6)
		if Kit.asset(parent, "Hub", "TrainCar", frame) then
			Kit.tag(
				Kit.collider(parent, "TrainCar", Vector3.new(44, 12, 10), frame * CFrame.new(0, 6, 0)),
				"CoverObject"
			)
		end
	end
	local side = 1
	for distance = 120, length - 60, 240 do
		local door = Kit.asset(
			parent,
			"Metro",
			"ServiceDoor",
			at(distance, side * 13) * (if side > 0 then CFrame.identity else CFrame.Angles(0, math.pi, 0))
		)
		local lamp = door and door:FindFirstChild("Lamp")
		if lamp and lamp:IsA("BasePart") and side > 0 then
			local glow = Instance.new("PointLight")
			glow.Color = Color3.fromRGB(255, 170, 90)
			glow.Range = 22
			glow.Brightness = 0.9
			glow.Parent = lamp
		end
		side = -side
	end
end

-- A station hall in the metro kit over its greybox: the tiled walls with the tunnel mouths and
-- name boards, the floor and the coffered ceiling, columns, benches, a ticket booth and
-- turnstiles by the stairs, a creature's nest where something lives, and the street entrance.
local LAIRS = { Central = true, Uptown = true, Eastside = true, Medical = true }
local function dressStation(
	parent: Instance,
	name: string,
	center: Vector3,
	openSides: { Vector3 },
	greybox: { BasePart },
	shaft: Vector3
)
	if Kit.asset(parent, "Metro", "HallFloor", CFrame.new(center)) == nil then
		return
	end
	for _, part in greybox do
		part.Transparency = 1
	end
	Kit.asset(parent, "Metro", "HallCeiling", CFrame.new(center))
	for _, dir in { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis } do
		local open = false
		for _, side in openSides do
			if side:Dot(dir) > 0.9 then
				open = true
			end
		end
		local face = center + dir * (HALL / 2)
		local frame = CFrame.lookAt(face, face - dir)
		Kit.asset(parent, "Metro", if open then "HallWallOpen" else "HallWall", frame)
		for _, x in { -37, 37 } do
			boardText(parent, frame * CFrame.new(x, 12, -0.35), Vector2.new(13.4, 2.2), string.upper(name))
		end
	end
	for _, at in
		{ Vector3.new(30, 0, 30), Vector3.new(-30, 0, 30), Vector3.new(30, 0, -30), Vector3.new(-30, 0, -30) }
	do
		Kit.asset(parent, "Metro", "Column", CFrame.new(center + at))
		Kit.collider(
			parent,
			"Column",
			Vector3.new(2.8, HALL_HEIGHT, 2.8),
			CFrame.new(center + at + Vector3.yAxis * HALL_HEIGHT / 2)
		)
	end
	for _, spec in
		{
			{ Vector3.new(-45, 0, 56.5), 0 },
			{ Vector3.new(45, 0, 56.5), 0 },
			{ Vector3.new(56.5, 0, -30), math.pi / 2 },
			{ Vector3.new(56.5, 0, 30), math.pi / 2 },
		} :: { { any } }
	do
		local frame = CFrame.new(center + spec[1]) * CFrame.Angles(0, spec[2], 0)
		Kit.asset(parent, "Metro", "Bench", frame)
		Kit.collider(parent, "Bench", Vector3.new(6, 1.8, 1.8), frame * CFrame.new(0, 0.9, 0))
	end
	local booth = CFrame.new(center + Vector3.new(-8, 0, -50))
	Kit.asset(parent, "Metro", "TicketBooth", booth)
	Kit.collider(parent, "TicketBooth", Vector3.new(8.4, 7.6, 6.4), booth * CFrame.new(0, 3.8, 0))
	local gates = CFrame.new(center + Vector3.new(-38, 0, -28))
	Kit.asset(parent, "Metro", "Turnstiles", gates)
	for k = 0, 5 do
		Kit.collider(parent, "Turnstile", Vector3.new(0.8, 3.2, 2.4), gates * CFrame.new(10 - k * 4, 1.6, 0))
	end
	if LAIRS[name] then
		Kit.asset(parent, "Metro", "Lair", CFrame.new(center + Vector3.new(35, 0, 35)))
	end
	-- the street entrance over the shaft
	local street = CFrame.new(shaft.X, 0, shaft.Z)
	if Kit.asset(parent, "Metro", "MetroEntrance", street) then
		for _, corner in
			{
				Vector3.new(23, 6, 15),
				Vector3.new(-23, 6, 15),
				Vector3.new(23, 6, -15),
				Vector3.new(-23, 6, -15),
			}
		do
			Kit.collider(parent, "EntrancePost", Vector3.new(0.7, 12, 0.7), street * CFrame.new(corner))
		end
		for _, z in { -14, 14 } do
			Kit.collider(parent, "EntranceRail", Vector3.new(46, 3.6, 0.3), street * CFrame.new(0, 1.8, z))
		end
		Kit.collider(parent, "EntranceRail", Vector3.new(0.3, 3.6, 28), street * CFrame.new(23, 1.8, 0))
		boardText(
			parent,
			street * CFrame.new(0, 14.1, -15.6),
			Vector2.new(15.6, 2),
			`METRO · {string.upper(name)}`
		)
	end
end

-- Station hall: tunnel openings only on `openSides` (unit vectors), and a
-- switchback stairway along the north wall up through a hole in the roof to a
-- canopy on the street. Returns the hall's floor center.
local function station(
	parent: Instance,
	ground: Vector3,
	openSides: { Vector3 }
): (Vector3, { BasePart }, Vector3)
	local m = Map.METRO
	local floorY = m.floorY
	local center = Vector3.new(ground.X, floorY, ground.Z)
	local half = HALL / 2
	local hidden: { BasePart } = {}
	local function slab(name: string, size: Vector3, position: Vector3)
		local part = Kit.part(parent, name, size, CFrame.new(position), Kit.CONCRETE)
		if name ~= "ShaftWall" then
			table.insert(hidden, part)
		end
	end
	slab("StationFloor", Vector3.new(HALL, 2, HALL), center - Vector3.yAxis)

	-- stairway strip: x from -half to -16 (clear of a north tunnel opening), z from -half to -half + 26
	local shaftX0, shaftX1 = center.X - half, center.X - 16
	local shaftZ0, shaftZ1 = center.Z - half, center.Z - half + 26
	local roofY = floorY + HALL_HEIGHT + 1
	slab("StationRoof", Vector3.new(HALL, 2, HALL - 26), Vector3.new(center.X, roofY, center.Z + 13))
	slab(
		"StationRoof",
		Vector3.new(half + 16, 2, 26),
		Vector3.new(center.X + (half - 16) / 2, roofY, (shaftZ0 + shaftZ1) / 2)
	)

	-- walls, with an opening in the middle of each side that has a tunnel
	local opening = m.width + 2
	for _, dir in { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis } do
		local open = false
		for _, side in openSides do
			if side:Dot(dir) > 0.9 then
				open = true
			end
		end
		local across = Vector3.new(math.abs(dir.Z), 0, math.abs(dir.X))
		local wallCenter = center + dir * (half + 1) + Vector3.yAxis * (HALL_HEIGHT / 2)
		if open then
			local sideLength = (HALL - opening) / 2
			for _, s in { -1, 1 } do
				local position = wallCenter + across * s * (opening / 2 + sideLength / 2)
				slab(
					"StationWall",
					if dir.X ~= 0
						then Vector3.new(2, HALL_HEIGHT, sideLength)
						else Vector3.new(sideLength, HALL_HEIGHT, 2),
					position
				)
			end
			local lintelHeight = HALL_HEIGHT - m.height
			slab(
				"StationLintel",
				if dir.X ~= 0
					then Vector3.new(2, lintelHeight, opening)
					else Vector3.new(opening, lintelHeight, 2),
				center + dir * (half + 1) + Vector3.yAxis * (m.height + lintelHeight / 2)
			)
		else
			slab(
				"StationWall",
				if dir.X ~= 0 then Vector3.new(2, HALL_HEIGHT, HALL) else Vector3.new(HALL, HALL_HEIGHT, 2),
				wallCenter
			)
		end
	end

	-- four flights of 16 studs over 48, alternating lanes
	local rise = -floorY
	local flights = 4
	local step = rise / flights
	local run = shaftX1 - shaftX0
	for i = 0, flights - 1 do
		local towardEast = i % 2 == 0
		local laneZ = if towardEast then shaftZ0 + 7 else shaftZ1 - 7
		Kit.part(
			parent,
			"Stairs",
			Vector3.new(math.sqrt(run * run + step * step), 1, 12),
			CFrame.new((shaftX0 + shaftX1) / 2, floorY + i * step + step / 2, laneZ)
				* CFrame.Angles(0, 0, (if towardEast then 1 else -1) * math.atan2(step, run)),
			Kit.CONCRETE,
			Enum.Material.Concrete
		)
	end
	-- shaft walls from the hall roof up to the street, and the street opening
	local wallBottom = roofY + 1
	local wallHeight = -wallBottom
	local shaftMid =
		Vector3.new((shaftX0 + shaftX1) / 2, wallBottom + wallHeight / 2, (shaftZ0 + shaftZ1) / 2)
	slab("ShaftWall", Vector3.new(run, wallHeight, 2), shaftMid + Vector3.new(0, 0, -14))
	slab("ShaftWall", Vector3.new(run, wallHeight, 2), shaftMid + Vector3.new(0, 0, 14))
	slab("ShaftWall", Vector3.new(2, wallHeight, 26), shaftMid + Vector3.new(-run / 2 - 1, 0, 0))
	slab("ShaftWall", Vector3.new(2, wallHeight, 26), shaftMid + Vector3.new(run / 2 + 1, 0, 0))
	Workspace.Terrain:FillBlock(
		CFrame.new(shaftMid.X, -Map.GROUND_DEPTH / 2 - 2, shaftMid.Z),
		Vector3.new(run + 4, Map.GROUND_DEPTH + 8, 30),
		Enum.Material.Air
	)
	table.insert(
		hidden,
		Kit.box(
			parent,
			"MetroCanopy",
			Vector3.new(run + 4, 1, 30),
			shaftMid.X,
			shaftMid.Z,
			Kit.STEEL,
			Enum.Material.Metal,
			0,
			12
		)
	)
	for _, corner in
		{
			Vector3.new(-run / 2, 0, -15),
			Vector3.new(run / 2, 0, -15),
			Vector3.new(-run / 2, 0, 15),
			Vector3.new(run / 2, 0, 15),
		}
	do
		table.insert(
			hidden,
			Kit.box(
				parent,
				"MetroPost",
				Vector3.new(1.5, 12, 1.5),
				shaftMid.X + corner.X,
				shaftMid.Z + corner.Z,
				Kit.STEEL,
				Enum.Material.Metal
			)
		)
	end
	return center, hidden, shaftMid
end

-- Builds the metro. Returns its volumes (for the Metro zone) as { center, size } boxes,
-- and the stations' hall floor centers (for creature spawns).
function Landmarks.metro(parent: Instance): ({ { center: Vector3, size: Vector3 } }, { [string]: Vector3 })
	local m = Map.METRO
	local volumes = {}
	local halls: { [string]: Vector3 } = {}
	local open: { [string]: { Vector3 } } = {}
	for _, line in m.lines do
		local a, b = m.stations[line[1]], m.stations[line[2]]
		if a and b then
			local dir = Vector3.new(b.X - a.X, 0, b.Z - a.Z).Unit
			open[line[1]] = open[line[1]] or {}
			open[line[2]] = open[line[2]] or {}
			table.insert(open[line[1]], dir)
			table.insert(open[line[2]], -dir)
		end
	end
	for name, ground in m.stations do
		local hidden, shaft
		halls[name], hidden, shaft = station(parent, ground, open[name] or {})
		dressStation(parent, name, halls[name], open[name] or {}, hidden, shaft)
		table.insert(
			volumes,
			{ center = halls[name] + Vector3.yAxis * 14, size = Vector3.new(HALL + 4, 34, HALL + 4) }
		)
	end
	for _, line in m.lines do
		local a, b = halls[line[1]], halls[line[2]]
		if a and b then
			local dir = (b - a).Unit
			local from, to = a + dir * (HALL / 2 + 1), b - dir * (HALL / 2 + 1)
			dressTunnel(parent, from, to, tunnel(parent, from, to), Random.new(#line[1] * 31 + #line[2]))
			local alongX = math.abs(b.X - a.X) > math.abs(b.Z - a.Z)
			local length = (to - from).Magnitude
			table.insert(volumes, {
				center = (from + to) / 2 + Vector3.yAxis * (m.height / 2),
				size = if alongX
					then Vector3.new(length, m.height + 4, m.width)
					else Vector3.new(m.width, m.height + 4, length),
			})
		end
	end
	return volumes, halls
end

return Landmarks
