--!strict
-- Street-grid districts (downtown, financial, hospital, contested, suburbs,
-- industrial): roads every `block` studs with bridges where they cross water,
-- then buildings on lots inside each block, wrecked cars and barriers along
-- the roads (tagged cover), overgrowth, and a few supply crates. Everything
-- keeps clear of water and of reserved sites.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Facades = require(ReplicatedStorage.Shared.Config.Facades)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Props = require(ReplicatedStorage.Shared.Config.Props)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)
local WorldLook = require(ReplicatedStorage.Shared.Config.WorldLook)
local KerbLayout = require(ReplicatedStorage.Shared.Util.KerbLayout)
local NightLight = require(ReplicatedStorage.Shared.Util.NightLight)
local RoadCondition = require(ReplicatedStorage.Shared.Util.RoadCondition)
local Buildings = require(script.Parent.Buildings)
local CityDressing = require(script.Parent.CityDressing)
local Dressing = require(script.Parent.Dressing)
local Kit = require(script.Parent.Kit)
local RoadBed = require(script.Parent.RoadBed)
local RoadDressing = require(script.Parent.RoadDressing)
local TownSection = require(script.Parent.TownSection)
local WildSection = require(script.Parent.WildSection)

type Rect = Map.Rect
type District = Map.District
type CityStyle = Map.CityStyle

local MAX_BRIDGE = 400 -- longer wet stretches are a road along the water, not a crossing

local breathe = require(script.Parent.Breathe)

local City = {}

-- Splits [a, b] along a line into dry and wet stretches (water rects with `margin`).
local function stretches(
	fixed: number,
	a: number,
	b: number,
	alongX: boolean
): { { a: number, b: number, wet: boolean } }
	local cuts: { { a: number, b: number } } = {}
	local rects = table.clone(Map.RIVER)
	table.insert(rects, Map.SEA)
	for _, rect in rects do
		local lo = if alongX then rect.z0 else rect.x0
		local hi = if alongX then rect.z1 else rect.x1
		if fixed >= lo and fixed <= hi then
			local s0 = if alongX then rect.x0 else rect.z0
			local s1 = if alongX then rect.x1 else rect.z1
			if s1 > a and s0 < b then
				table.insert(cuts, { a = math.max(a, s0 - 20), b = math.min(b, s1 + 20) })
			end
		end
	end
	table.sort(cuts, function(p, q)
		return p.a < q.a
	end)
	local result = {}
	local cursor = a
	for _, cut in cuts do
		if cut.a > cursor then
			table.insert(result, { a = cursor, b = cut.a, wet = false })
		end
		table.insert(result, { a = cut.a, b = cut.b, wet = true })
		cursor = math.max(cursor, cut.b)
	end
	if cursor < b then
		table.insert(result, { a = cursor, b = b, wet = false })
	end
	return result
end

local function roadLine(parent: Instance, fixed: number, a: number, b: number, width: number, alongX: boolean)
	for _, piece in stretches(fixed, a, b, alongX) do
		local length = piece.b - piece.a
		local mid = (piece.a + piece.b) / 2
		local x = if alongX then mid else fixed
		local z = if alongX then fixed else mid
		if piece.wet and length > MAX_BRIDGE then
			continue -- the road runs along the river or into the sea: no road there
		elseif piece.wet then
			-- bridge deck level with the road, with low side walls
			local deck = if alongX
				then Vector3.new(length, 3, width + 4)
				else Vector3.new(width + 4, 3, length)
			Kit.part(
				parent,
				"Bridge",
				deck,
				CFrame.new(x, -0.9, z),
				Kit.CONCRETE,
				Enum.Material.Concrete,
				function(part)
					part:SetAttribute("AlongX", alongX)
				end
			)
			for _, side in { -1, 1 } do
				local offset = (width / 2 + 2.5) * side
				local railSize = if alongX then Vector3.new(length, 3.6, 1) else Vector3.new(1, 3.6, length)
				local rx = if alongX then x else x + offset
				local rz = if alongX then z + offset else z
				Kit.part(
					parent,
					"BridgeWall",
					railSize,
					CFrame.new(rx, 2.4, rz),
					Kit.CONCRETE,
					Enum.Material.Concrete
				)
			end
		elseif length > 4 then
			Kit.road(parent, x, z, length, width, alongX)
		end
	end
end

-- Lays beds on the grid's roads and bridges. A road along Z leaves the squares where a road
-- along X crosses it, so each junction is laid once, by the road along X.
-- Lays the beds of a district's roads and returns the junction squares' beds by `squareKey`. Each
-- road is cut round the squares where it crosses another, and each square gets one bed of its own.
local function squareKey(x: number, z: number): string
	return `{math.floor(x + 0.5)},{math.floor(z + 0.5)}`
end

local function layBeds(parent: Instance, class: Roads.Class, age: number): { [string]: BasePart }
	local alongX: { BasePart } = {}
	local alongZ: { BasePart } = {}
	for _, child in parent:GetChildren() do
		if (child.Name == "Road" or child.Name == "Bridge") and child:IsA("BasePart") then
			table.insert(if child:GetAttribute("AlongX") then alongX else alongZ, child)
		end
	end
	local skips: { [BasePart]: { RoadCondition.Rect2 } } = {}
	local squares: { [string]: BasePart } = {}
	for _, road in alongZ do
		skips[road] = skips[road] or {}
		local x0, x1 = road.Position.X - road.Size.X / 2, road.Position.X + road.Size.X / 2
		local z0, z1 = road.Position.Z - road.Size.Z / 2, road.Position.Z + road.Size.Z / 2
		for _, cross in alongX do
			skips[cross] = skips[cross] or {}
			local cx0, cx1 = cross.Position.X - cross.Size.X / 2, cross.Position.X + cross.Size.X / 2
			local cz0, cz1 = cross.Position.Z - cross.Size.Z / 2, cross.Position.Z + cross.Size.Z / 2
			local ix0, ix1, iz0, iz1 =
				math.max(x0, cx0), math.min(x1, cx1), math.max(z0, cz0), math.min(z1, cz1)
			if ix1 > ix0 and iz1 > iz0 then
				-- an unrotated road along Z: a is world Z from its centre, b world X; one along X
				-- is turned a quarter: a is world X, b minus world Z
				table.insert(skips[road], {
					a0 = iz0 - road.Position.Z,
					a1 = iz1 - road.Position.Z,
					b0 = ix0 - road.Position.X,
					b1 = ix1 - road.Position.X,
				})
				table.insert(skips[cross], {
					a0 = ix0 - cross.Position.X,
					a1 = ix1 - cross.Position.X,
					b0 = cross.Position.Z - iz1,
					b1 = cross.Position.Z - iz0,
				})
				local bed = RoadBed.square(
					parent,
					cross,
					{ x0 = ix0, z0 = iz0, x1 = ix1, z1 = iz1 },
					class,
					age,
					road.Name == "Bridge" or cross.Name == "Bridge"
				)
				if bed then
					squares[squareKey((ix0 + ix1) / 2, (iz0 + iz1) / 2)] = bed
				end
			end
		end
	end
	for _, road in alongZ do
		RoadDressing.carriageway(
			parent,
			RoadBed.lay(parent, road, class, age, skips[road] or {}, road.Name == "Bridge")
		)
	end
	for _, road in alongX do
		RoadDressing.carriageway(
			parent,
			RoadBed.lay(parent, road, class, age, skips[road] or {}, road.Name == "Bridge")
		)
	end
	return squares
end

local function blocked(x: number, z: number, radius: number): boolean
	return Map.isWater(x, z, radius + 20) or Map.isReserved(x, z, radius + 10)
end

local function pick<T>(rng: Random, list: { T }): T
	return list[rng:NextInteger(1, #list)]
end

local function building(
	parent: Instance,
	style: CityStyle,
	x: number,
	z: number,
	side: number,
	yaw: number,
	rng: Random,
	overgrowth: number,
	styleName: string
): BasePart?
	local color, material, variant = Dressing.wallLook(styleName, pick(rng, style.colors), style.material)
	local t = rng:NextNumber() ^ 1.7 -- most buildings are on the low side of the range
	local height = style.height.min + (style.height.max - style.height.min) * t
	local depth = side * rng:NextNumber(0.8, 1.2)
	if rng:NextNumber() < style.hollowChance then
		local size = Vector3.new(side, math.min(height, 36), depth)
		Dressing.facadeShell(Kit.hollow(parent, size, x, z, yaw, color, material), styleName, variant)
		local body = CFrame.new(x, size.Y / 2, z) * CFrame.Angles(0, yaw, 0)
		Dressing.building(parent, body, size, overgrowth, true)
		return nil
	end
	if rng:NextNumber() < style.collapsedChance then
		local tiltX, tiltZ = rng:NextNumber(-0.25, 0.25), rng:NextNumber(-0.25, 0.25)
		local panels = Facades.STYLES[styleName]
		local leaning = if panels
				and panels.kind == "Panels"
				and Buildings.ready()
			then Buildings.pick(side, depth, height, Random.new(math.floor(x * 29 + z * 13)))
			else nil
		if leaning then
			-- a modelled building gone over on its foundations, half sunk into its own rubble
			local sink = height * 0.12
			local body = Buildings.place(
				parent,
				leaning,
				CFrame.new(x, -sink, z) * CFrame.Angles(tiltX * 0.6, yaw + math.pi, tiltZ * 0.6),
				true -- tilted and half sunk: sealed
			)
			if body then
				Dressing.ruin(parent, Vector3.new(x, 0, z), math.max(side, depth) * 0.6)
				return nil -- tilted: no roof to use
			end
		end
		local ruin = Kit.part(
			parent,
			"Ruin",
			Vector3.new(side, height, depth),
			CFrame.new(x, height * 0.35, z) * CFrame.Angles(tiltX, yaw, tiltZ),
			color,
			material
		)
		ruin.MaterialVariant = variant
		Dressing.facade(ruin, styleName)
		Dressing.ruin(parent, Vector3.new(x, 0, z), math.max(side, depth) * 0.6)
		return nil -- tilted: no roof to use
	end
	-- the modelled buildings where the panel kit was (Downtown, Hospital, Contested): the same
	-- draws from `rng` as the box would make, so nothing placed after the districts moves
	local choice = Facades.STYLES[styleName]
	local kitName = if (choice and choice.kind == "Panels" or Buildings.hasStyle(styleName))
			and Buildings.ready()
		then Buildings.pick(side, depth, height, Random.new(math.floor(x * 31 + z * 17)), styleName)
		else nil
	local body = if kitName
		then Buildings.place(parent, kitName, CFrame.new(x, 0, z) * CFrame.Angles(0, yaw + math.pi, 0))
		else nil
	if body then
		Dressing.building(parent, body.CFrame, body.Size, overgrowth, true)
		CityDressing.building(parent, body, Buildings.entrances(body))
		if height > 120 then
			rng:NextNumber() -- the crown's draw
		end
		if height <= 70 and rng:NextNumber() < style.ladderChance then
			Kit.ladder(parent, body, Vector3.xAxis) -- up a side wall, clear of the doors
			if rng:NextNumber() < 0.6 then
				Kit.sandbags(parent, x, z - body.Size.Z / 2 + 3, yaw, body.Size.Y) -- rooftop nest
			end
		end
		return body
	end
	local box = Kit.box(parent, "Building", Vector3.new(side, height, depth), x, z, color, material, yaw)
	box.MaterialVariant = variant
	Dressing.building(parent, box.CFrame, box.Size, overgrowth, true)
	Dressing.facade(box, styleName)
	Dressing.weathering(box)
	Dressing.roof(parent, box)
	local tower = height > 120
	if tower and rng:NextNumber() < 0.5 then
		-- setback crown on towers
		local crown = Kit.box(
			parent,
			"Crown",
			Vector3.new(side * 0.6, height * 0.18, depth * 0.6),
			x,
			z,
			color,
			material,
			yaw,
			height
		)
		crown.MaterialVariant = variant
		Dressing.facade(crown, styleName)
	elseif tower and Dressing.chance(Facades.BROKEN_TOP_CHANCE) then
		Dressing.brokenTop(parent, box)
	end
	if height <= 70 and rng:NextNumber() < style.ladderChance then
		Kit.ladder(parent, box)
		if rng:NextNumber() < 0.6 then
			Kit.sandbags(parent, x, z - depth / 2 + 3, yaw, height) -- rooftop nest
		end
	end
	return box
end

type Footprint = { x: number, z: number, r: number }

-- One house per lot along both long sides of the block, front to the road. With the town kit
-- in Assets these are the modelled town houses with their fences (TownSection); without it, the
-- frame house or the greybox. The lot draws stay the same either way, so the sites placed after
-- the districts don't move; the town's own choices come from a Random of the block's own.
local function suburbBlock(
	parent: Instance,
	style: CityStyle,
	inner: Rect,
	rng: Random,
	footprints: { Footprint }
)
	local step = style.lot.max + style.gap
	local town = TownSection.ready()
	local townRng = Random.new(math.floor(inner.x0 * 7 + inner.z0 * 13))
	for _, row in
		{
			{ z = inner.z0 + 22, yaw = math.pi, front = inner.z0, sign = 1 },
			{ z = inner.z1 - 22, yaw = 0, front = inner.z1, sign = -1 },
		}
	do
		local lots: { { x: number, kind: string, frame: CFrame } } = {}
		for x = inner.x0 + step / 2, inner.x1 - step / 2, step do
			if not blocked(x, row.z, 24) then
				table.insert(footprints, { x = x, z = row.z, r = 22 })
				local hollow = rng:NextNumber() < style.hollowChance
				local color = pick(rng, style.colors)
				local frame = CFrame.new(x, 0, row.z) * CFrame.Angles(0, row.yaw + math.pi, 0)
				if town then
					rng:NextNumber()
					rng:NextNumber()
					rng:NextNumber()
					local kind = TownSection.pick(townRng)
					if TownSection.house(parent, kind, frame, townRng) then
						table.insert(lots, { x = x, kind = kind, frame = frame })
					end
				elseif WildSection.canHouse() then
					rng:NextNumber()
					rng:NextNumber()
					rng:NextNumber()
					WildSection.house(parent, frame, hollow)
				else
					Kit.house(parent, x, row.z, row.yaw, rng, color, hollow)
				end
				rng:NextNumber() -- the old lot fence's draw
			end
		end
		-- fences: pickets along the front with a gate at the path and down the front yards, close
		-- boards down the back gardens and across the back, each lot boundary once
		local s = row.sign
		local street = Vector3.new(0, 0, -s)
		local zFront = row.front + s * 1.5
		local zHouse = row.z - s * 12.5
		local zBack = row.z + s * 44
		local sides: { [number]: boolean } = {}
		for _, lot in lots do
			local x0, x1 = lot.x - step / 2 + 1, lot.x + step / 2 - 1
			local door = TownSection.frontDoor(lot.kind, lot.frame)
			local g0, g1 = math.clamp(door.X - 2.4, x0 + 3, x1 - 8), 0
			g1 = g0 + 4.8
			local front: "Picket" | "Wall" | "Chain", back: "Board" | "Chain" = TownSection.lotStyles(townRng)
			TownSection.fence(
				parent,
				Vector3.new(x0, 0, zFront),
				Vector3.new(g0, 0, zFront),
				front,
				street,
				townRng
			)
			TownSection.fence(
				parent,
				Vector3.new(g1, 0, zFront),
				Vector3.new(x1, 0, zFront),
				front,
				street,
				townRng
			)
			if front == "Picket" then
				TownSection.gate(parent, Vector3.new(g0, 0, zFront), Vector3.new(g1, 0, zFront), street)
			end
			TownSection.fence(
				parent,
				Vector3.new(x0, 0, zBack),
				Vector3.new(x1, 0, zBack),
				back,
				-street,
				townRng
			)
			for _, sx in { x0, x1 } do
				local key = math.floor(sx + 0.5)
				if not sides[key] and not sides[key - 2] and not sides[key + 2] then
					sides[key] = true
					local outward = Vector3.new(if sx < lot.x then -1 else 1, 0, 0)
					TownSection.fence(
						parent,
						Vector3.new(sx, 0, zFront),
						Vector3.new(sx, 0, zHouse),
						front,
						outward,
						townRng
					)
					TownSection.fence(
						parent,
						Vector3.new(sx, 0, zHouse),
						Vector3.new(sx, 0, zBack),
						back,
						outward,
						townRng
					)
				end
			end
		end
	end
end

local function cityBlock(
	parent: Instance,
	style: CityStyle,
	inner: Rect,
	rng: Random,
	overgrowth: number,
	styleName: string,
	footprints: { Footprint }
): { BasePart }
	local placed = {}
	local z = inner.z0
	while z < inner.z1 - style.lot.min do
		local rowDepth = rng:NextNumber(style.lot.min, style.lot.max)
		local x = inner.x0
		while x < inner.x1 - style.lot.min do
			local side = math.min(rng:NextNumber(style.lot.min, style.lot.max), inner.x1 - x)
			local cx, cz = x + side / 2, z + rowDepth / 2
			if cz + rowDepth / 2 <= inner.z1 and not blocked(cx, cz, side / 2) then
				local yaw = if cz < (inner.z0 + inner.z1) / 2 then math.pi else 0
				table.insert(footprints, { x = cx, z = cz, r = math.max(side, rowDepth) * 0.72 })
				local box = building(parent, style, cx, cz, side * 0.9, yaw, rng, overgrowth, styleName)
				if box then
					table.insert(placed, box)
				end
			end
			x += side + style.gap
		end
		z += rowDepth + style.gap
	end
	return placed
end

local STREET = WorldLook.STREET
local SIDEWALK_TOP = STREET.sidewalkTop
local KERB_ROAD_TOP = 0.6 -- Kit.road's top

-- A raised sidewalk all round a block, in short parts so it can stop at water and sites. With the
-- road kit it sits back behind a stone kerb (Util/KerbLayout); without, it runs to the road's edge.
-- Returns the parts laid, for the kerb to stand only where there's a walk behind it.
local function sidewalks(parent: Instance, inner: Rect): { Rect }
	local depth = KerbLayout.DEPTH
	local rects: { Rect } = if RoadDressing.ready()
		then KerbLayout.walkRects(inner)
		else {
			{ x0 = inner.x0 - depth, z0 = inner.z0 - depth, x1 = inner.x1 + depth, z1 = inner.z0 },
			{ x0 = inner.x0 - depth, z0 = inner.z1, x1 = inner.x1 + depth, z1 = inner.z1 + depth },
			{ x0 = inner.x0 - depth, z0 = inner.z0, x1 = inner.x0, z1 = inner.z1 },
			{ x0 = inner.x1, z0 = inner.z0, x1 = inner.x1 + depth, z1 = inner.z1 },
		}
	local laid: { Rect } = {}
	for _, rect in rects do
		local alongX = rect.x1 - rect.x0 >= rect.z1 - rect.z0
		local a, b = if alongX then rect.x0 else rect.z0, if alongX then rect.x1 else rect.z1
		local pieces = math.max(1, math.ceil((b - a) / STREET.sidewalkPiece))
		local each = (b - a) / pieces
		for k = 1, pieces do
			local part: Rect = if alongX
				then { x0 = a + (k - 1) * each, z0 = rect.z0, x1 = a + k * each, z1 = rect.z1 }
				else { x0 = rect.x0, z0 = a + (k - 1) * each, x1 = rect.x1, z1 = a + k * each }
			local x, z = (part.x0 + part.x1) / 2, (part.z0 + part.z1) / 2
			if not blocked(x, z, each / 2) then
				Kit.sidewalk(parent, x, z, part.x1 - part.x0, part.z1 - part.z0, SIDEWALK_TOP)
				table.insert(laid, part)
			end
		end
	end
	return laid
end

-- Trees, tall grass and ferns: street trees on the south and east kerbs, the rest in
-- the gaps between buildings. All from Dressing's Random, so the layout never shifts.
local function planting(parent: Instance, inner: Rect, footprints: { Footprint }, overgrowth: number)
	local rng = Dressing.rng
	local function clear(x: number, z: number, radius: number): boolean
		if blocked(x, z, radius) then
			return false
		end
		for _, foot in footprints do
			local dx, dz = foot.x - x, foot.z - z
			if dx * dx + dz * dz < (foot.r + radius) * (foot.r + radius) then
				return false
			end
		end
		return true
	end
	local south, east = inner.z1 + 3, inner.x1 + 3
	for x = inner.x0 + STREET.treeSpacing / 2, inner.x1, STREET.treeSpacing do
		if rng:NextNumber() < STREET.treeChance and not blocked(x, south, 3) then
			Kit.tree(parent, Vector3.new(x, SIDEWALK_TOP, south), rng)
		end
	end
	for z = inner.z0 + STREET.treeSpacing / 2, inner.z1, STREET.treeSpacing do
		if rng:NextNumber() < STREET.treeChance and not blocked(east, z, 3) then
			Kit.tree(parent, Vector3.new(east, SIDEWALK_TOP, z), rng)
		end
	end
	for _ = 1, math.floor(STREET.yardTrees * overgrowth + 0.5) do
		local x, z = rng:NextNumber(inner.x0, inner.x1), rng:NextNumber(inner.z0, inner.z1)
		if clear(x, z, 4) then
			Kit.tree(parent, Vector3.new(x, 0, z), rng)
		end
	end
	for _ = 1, math.floor(STREET.yardGrass * overgrowth + 0.5) do
		local x, z = rng:NextNumber(inner.x0, inner.x1), rng:NextNumber(inner.z0, inner.z1)
		if clear(x, z, 2) then
			Dressing.undergrowth(parent, Vector3.new(x, 0, z))
		end
	end
end

-- Hydrants, bins and utility poles on a block's sidewalk.
local function furniture(parent: Instance, inner: Rect)
	local rng = Dressing.rng
	local function sidewalkSpot(): Vector3
		return Vector3.new(
			rng:NextNumber(inner.x0 + 8, inner.x1 - 8),
			SIDEWALK_TOP,
			inner.z1 + rng:NextNumber(1.5, 4.5)
		)
	end
	local function put(prop: string, at: Vector3, yaw: number, tilt: number?)
		if not blocked(at.X, at.Z, 3) then
			Dressing.place(
				parent,
				prop,
				CFrame.new(at) * CFrame.Angles(0, yaw, 0) * CFrame.Angles(tilt or 0, 0, 0)
			)
		end
	end
	if rng:NextNumber() < STREET.hydrantChance then
		put("Hydrant", sidewalkSpot(), rng:NextNumber(0, 6))
	end
	if rng:NextNumber() < STREET.trashChance then
		put("TrashCan", sidewalkSpot(), 0)
	end
	if rng:NextNumber() < STREET.poleChance then
		local at = sidewalkSpot()
		put("UtilityPole", Vector3.new(at.X, SIDEWALK_TOP, inner.z1 + 5), 0, rng:NextNumber(-0.05, 0.05))
	end
end

-- Street furniture along a block's north and west kerbs (clear of the
-- crossings): lamps, a few still burning near a settlement on the roads of `class` and `age`, a dumpster, barrels,
-- and grass breaking through.
local function kerbs(parent: Instance, inner: Rect, overgrowth: number, class: Roads.Class, age: number)
	local tuning = Props.DRESSING
	local rng = Dressing.rng
	local north = inner.z0 - 4
	local west = inner.x0 - 4
	local function lamp(at: Vector3, facing: Vector3)
		local model, fallen = Dressing.lamp(parent, at, facing)
		if
			model
			and not fallen
			and NightLight.inSettlement(at.X, at.Z)
			and RoadCondition.lampBurns(at.X, at.Z, class, RoadCondition.at(at.X, at.Z, age))
		then
			RoadDressing.burn(model)
		end
	end
	for x = inner.x0 + tuning.lampSpacing / 2, inner.x1, tuning.lampSpacing do
		if not blocked(x, north, 2) then
			lamp(Vector3.new(x, SIDEWALK_TOP, north), -Vector3.zAxis)
		end
	end
	for z = inner.z0 + tuning.lampSpacing / 2, inner.z1, tuning.lampSpacing do
		if not blocked(west, z, 2) then
			lamp(Vector3.new(west, SIDEWALK_TOP, z), -Vector3.xAxis)
		end
	end
	local function spot(): Vector3
		return Vector3.new(rng:NextNumber(inner.x0 + 10, inner.x1 - 10), SIDEWALK_TOP, inner.z0 - 2.5)
	end
	if rng:NextNumber() < tuning.dumpsterChance then
		local at = spot()
		if not blocked(at.X, at.Z, 4) then
			Dressing.clutter(parent, "Dumpster", at, Vector3.zAxis)
		end
	end
	if rng:NextNumber() < tuning.barrelChance then
		local at = spot()
		if not blocked(at.X, at.Z, 4) then
			Dressing.clutter(parent, "Barrels", at, Vector3.zAxis)
		end
	end
	for _ = 1, math.floor(tuning.roadGrass * overgrowth + 0.5) do
		local at = spot() - Vector3.zAxis * rng:NextNumber(1, 3)
		if not blocked(at.X, at.Z, 2) then
			Dressing.clutter(parent, "Grass", at, Vector3.zAxis)
		end
	end
end

-- Fills one street-grid district. Returns buildings that have roofs worth putting loot on.
function City.build(parent: Instance, district: District, style: CityStyle, rng: Random): { BasePart }
	local rect = district.rect
	local roofs = {}
	local modelled: { BasePart } = {} -- bodies of the modelled buildings, for the skybridges
	local foggyStreets = Facades.STYLES[district.style] ~= nil
		and Facades.STYLES[district.style].kind == "Panels"
	local overgrowth = Props.OVERGROWTH[district.style] or 1
	local half = style.road / 2
	local xs, zs = {}, {}
	for x = rect.x0 + style.block / 2, rect.x1, style.block do
		table.insert(xs, x)
		roadLine(parent, x, rect.z0, rect.z1, style.road, false)
	end
	for z = rect.z0 + style.block / 2, rect.z1, style.block do
		table.insert(zs, z)
		roadLine(parent, z, rect.x0, rect.x1, style.road, true)
	end
	local class: Roads.Class = Roads.CLASS_BY_STYLE[district.style] or "City" :: Roads.Class
	local age = Roads.AGE[district.style] or 0.6
	local squares = layBeds(parent, class, age)
	local walks: { Rect } = {} -- every slab laid so far, for the junctions' posts
	for i = 1, #xs - 1 do
		for j = 1, #zs - 1 do
			breathe()
			local inner = {
				x0 = xs[i] + half + 6,
				z0 = zs[j] + half + 6,
				x1 = xs[i + 1] - half - 6,
				z1 = zs[j + 1] - half - 6,
			}
			Dressing.breathe()
			local footprints: { Footprint } = {}
			if district.style == "Suburbs" then
				suburbBlock(parent, style, inner, rng, footprints)
			else
				for _, box in cityBlock(parent, style, inner, rng, overgrowth, district.style, footprints) do
					if box.Size.Y <= 70 then
						table.insert(roofs, box)
					end
					if box.Parent and box.Parent.Name == "CityBuilding" then
						table.insert(modelled, box)
					end
				end
			end
			local laid = sidewalks(parent, inner)
			table.move(laid, 1, #laid, #walks + 1, walks)
			local driveways: { Vector3 } = {}
			if district.style == "Suburbs" then
				for _, foot in footprints do
					table.insert(driveways, Vector3.new(foot.x, 0, foot.z))
				end
			end
			-- the kerb draws from a Random of the block's own, so nothing placed after it moves
			RoadDressing.kerbs(
				parent,
				inner,
				KERB_ROAD_TOP,
				age,
				Random.new(math.floor(inner.x0 * 11 + inner.z0 * 17)),
				laid,
				driveways
			)
			kerbs(parent, inner, overgrowth, class, age)
			planting(parent, inner, footprints, overgrowth)
			furniture(parent, inner)
			-- its four corners' blocks are laid by now; it draws from a Random of its own too
			RoadDressing.junction(
				parent,
				Vector3.new(xs[i], 0, zs[j]),
				half,
				KERB_ROAD_TOP,
				class,
				age,
				math.floor(xs[i] / style.block + 0.5),
				math.floor(zs[j] / style.block + 0.5),
				Random.new(math.floor(xs[i] * 5 + zs[j] * 3)),
				walks,
				squares[squareKey(xs[i], zs[j])]
			)
			if foggyStreets then
				CityDressing.barriers(parent, Vector3.new(xs[i], 0, zs[j]), style.road)
			end
			-- wrecks along the block's north road edge, and some barriers at the corner
			for _ = 1, style.carsPerBlock do
				local cx = rng:NextNumber(inner.x0, inner.x1)
				local cz = zs[j] + rng:NextNumber(-half + 5, half - 5)
				if not blocked(cx, cz, 6) then
					Kit.car(parent, cx, cz, math.pi / 2 + rng:NextNumber(-0.5, 0.5), rng)
				end
			end
			if rng:NextNumber() < 0.35 and not blocked(xs[i], zs[j], 10) then
				Kit.barrier(
					parent,
					xs[i] + rng:NextNumber(-8, 8),
					zs[j] + rng:NextNumber(-8, 8),
					rng:NextNumber(0, math.pi)
				)
			end
			for _ = 1, style.treesPerBlock do
				local tx = rng:NextNumber(inner.x0, inner.x1)
				local tz = rng:NextNumber(inner.z0, inner.z1)
				if not blocked(tx, tz, 4) then
					Kit.tree(parent, Vector3.new(tx, 0, tz), rng)
				end
			end
		end
	end
	-- supply crates: beside random roadside spots and on some low roofs
	for _ = 1, 6 do
		local x = rng:NextNumber(rect.x0 + 100, rect.x1 - 100)
		local z = pick(rng, zs) + style.road / 2 + 4
		if not blocked(x, z, 4) then
			Kit.crate(parent, x, z, rng:NextNumber(0, math.pi), SIDEWALK_TOP)
		end
	end
	for _ = 1, 3 do
		if #roofs > 0 then
			local roof = pick(rng, roofs)
			Kit.crate(parent, roof.Position.X, roof.Position.Z, 0, roof.Position.Y + roof.Size.Y / 2)
		end
	end
	if #modelled > 0 then
		CityDressing.skybridges(parent, modelled)
	end
	return roofs
end

return City
