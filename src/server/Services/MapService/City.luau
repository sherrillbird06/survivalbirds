--!strict
-- Street-grid districts (downtown, financial, hospital, contested, suburbs,
-- industrial): roads every `block` studs with bridges where they cross water,
-- then buildings on lots inside each block, wrecked cars and barriers along
-- the roads (tagged cover), overgrowth, and a few supply crates. Everything
-- keeps clear of water and of reserved sites.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Props = require(ReplicatedStorage.Shared.Config.Props)
local Dressing = require(script.Parent.Dressing)
local Kit = require(script.Parent.Kit)

type Rect = Map.Rect
type District = Map.District
type CityStyle = Map.CityStyle

local MAX_BRIDGE = 400 -- longer wet stretches are a road along the water, not a crossing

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
			Kit.part(parent, "Bridge", deck, CFrame.new(x, -0.9, z), Kit.CONCRETE, Enum.Material.Concrete)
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
	overgrowth: number
): BasePart?
	local color = pick(rng, style.colors)
	local t = rng:NextNumber() ^ 1.7 -- most buildings are on the low side of the range
	local height = style.height.min + (style.height.max - style.height.min) * t
	local depth = side * rng:NextNumber(0.8, 1.2)
	if rng:NextNumber() < style.hollowChance then
		local size = Vector3.new(side, math.min(height, 36), depth)
		Kit.hollow(parent, size, x, z, yaw, color, style.material)
		local body = CFrame.new(x, size.Y / 2, z) * CFrame.Angles(0, yaw, 0)
		Dressing.building(parent, body, size, overgrowth, true)
		return nil
	end
	if rng:NextNumber() < style.collapsedChance then
		Kit.part(
			parent,
			"Ruin",
			Vector3.new(side, height, depth),
			CFrame.new(x, height * 0.35, z)
				* CFrame.Angles(rng:NextNumber(-0.25, 0.25), yaw, rng:NextNumber(-0.25, 0.25)),
			color,
			style.material
		)
		Dressing.ruin(parent, Vector3.new(x, 0, z), math.max(side, depth) * 0.6)
		return nil -- tilted: no roof to use
	end
	local box =
		Kit.box(parent, "Building", Vector3.new(side, height, depth), x, z, color, style.material, yaw)
	Dressing.building(parent, box.CFrame, box.Size, overgrowth, true)
	if height > 120 and rng:NextNumber() < 0.5 then
		-- setback crown on towers
		Kit.box(
			parent,
			"Crown",
			Vector3.new(side * 0.6, height * 0.18, depth * 0.6),
			x,
			z,
			color,
			style.material,
			yaw,
			height
		)
	end
	if height <= 70 and rng:NextNumber() < style.ladderChance then
		Kit.ladder(parent, box)
		if rng:NextNumber() < 0.6 then
			Kit.sandbags(parent, x, z - depth / 2 + 3, yaw, height) -- rooftop nest
		end
	end
	return box
end

local function suburbBlock(parent: Instance, style: CityStyle, inner: Rect, rng: Random)
	local step = style.lot.max + style.gap
	for _, row in { { z = inner.z0 + 22, yaw = math.pi }, { z = inner.z1 - 22, yaw = 0 } } do
		for x = inner.x0 + step / 2, inner.x1 - step / 2, step do
			if not blocked(x, row.z, 24) then
				Kit.house(
					parent,
					x,
					row.z,
					row.yaw,
					rng,
					pick(rng, style.colors),
					rng:NextNumber() < style.hollowChance
				)
				if rng:NextNumber() < 0.5 then
					Kit.box(
						parent,
						"Fence",
						Vector3.new(step - 8, 3.6, 0.8),
						x,
						(inner.z0 + inner.z1) / 2,
						Kit.BARK,
						Enum.Material.WoodPlanks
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
	overgrowth: number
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
				local box = building(parent, style, cx, cz, side * 0.9, yaw, rng, overgrowth)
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

-- Street furniture along a block's north and west kerbs (clear of the
-- crossings): lamps, a dumpster, barrels, and grass breaking through.
local function kerbs(parent: Instance, inner: Rect, overgrowth: number)
	local tuning = Props.DRESSING
	local rng = Dressing.rng
	local north = inner.z0 - 4
	local west = inner.x0 - 4
	for x = inner.x0 + tuning.lampSpacing / 2, inner.x1, tuning.lampSpacing do
		if not blocked(x, north, 2) then
			Dressing.lamp(parent, Vector3.new(x, 0, north), -Vector3.zAxis)
		end
	end
	for z = inner.z0 + tuning.lampSpacing / 2, inner.z1, tuning.lampSpacing do
		if not blocked(west, z, 2) then
			Dressing.lamp(parent, Vector3.new(west, 0, z), -Vector3.xAxis)
		end
	end
	local function spot(): Vector3
		return Vector3.new(rng:NextNumber(inner.x0 + 10, inner.x1 - 10), 0, inner.z0 - 2.5)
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
	for i = 1, #xs - 1 do
		for j = 1, #zs - 1 do
			local inner = {
				x0 = xs[i] + half + 6,
				z0 = zs[j] + half + 6,
				x1 = xs[i + 1] - half - 6,
				z1 = zs[j + 1] - half - 6,
			}
			if district.style == "Suburbs" then
				suburbBlock(parent, style, inner, rng)
			else
				for _, box in cityBlock(parent, style, inner, rng, overgrowth) do
					if box.Size.Y <= 70 then
						table.insert(roofs, box)
					end
				end
			end
			kerbs(parent, inner, overgrowth)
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
			Kit.crate(parent, x, z, rng:NextNumber(0, math.pi))
		end
	end
	for _ = 1, 3 do
		if #roofs > 0 then
			local roof = pick(rng, roofs)
			Kit.crate(parent, roof.Position.X, roof.Position.Z, 0, roof.Position.Y + roof.Size.Y / 2)
		end
	end
	return roofs
end

return City
