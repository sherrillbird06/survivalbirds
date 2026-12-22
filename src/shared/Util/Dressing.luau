--!strict
-- Pure helpers for client-drawn map dressing (Config/Dressing): which cell a point is in, how far
-- a piece is drawn, and the record codec the bake writes and clients read. A record is one piece:
-- its template, where it stands, its size, its colour, its SurfaceAppearance tint and, for each
-- Texture on it, the tiling that differs piece to piece. Records pack into a buffer, sent as base64
-- text so a StringValue carries them unchanged.
--
-- Layout, little-endian: template u16, flags u8 (bit 0: has tint; bits 1-2: draw radius, 0 NEAR,
-- 1 MID, 2 FAR, 3 INTERIOR), texture count u8, position 3 x f32, rotation as a quaternion 4 x i16, size
-- 3 x f32, colour 3 x u8, tint 3 x u8, then per texture StudsPerTileU, StudsPerTileV,
-- OffsetStudsU, OffsetStudsV as f32. Each record says how many textures follow, so reading never
-- depends on the client's templates.

local Config = require(script.Parent.Parent.Config.Dressing)

export type Record = {
	template: number,
	cframe: CFrame,
	size: Vector3,
	color: Color3,
	tint: Color3?,
	radius: number, -- studs from the camera it is drawn within (one of RADII)
	tiles: { number }, -- 4 numbers per texture on the template, in the template's texture order
}

local Dressing = {}

local BASE = 42 -- bytes before the textures
local TILE = 16 -- bytes per texture
local Q = 32767

function Dressing.cellOf(x: number, z: number): (number, number)
	return math.floor(x / Config.CELL), math.floor(z / Config.CELL)
end

function Dressing.cellName(cx: number, cz: number): string
	return `{cx},{cz}`
end

local RADII = table.freeze({ Config.NEAR, Config.MID, Config.FAR, Config.INTERIOR })
assert(#RADII <= 4, "[Dressing] the flags byte holds four radius classes")
Dressing.RADII = RADII
local EMPTY: { number } = table.freeze({})

-- How far from the camera a piece of this size is drawn. The bake judges a kit piece by its whole
-- model's size, so a tree's leaves go with its trunk.
function Dressing.radiusFor(size: Vector3): number
	local largest = math.max(size.X, size.Y, size.Z)
	if largest <= Config.SMALL then
		return Config.NEAR
	elseif largest >= Config.LARGE then
		return Config.FAR
	end
	return Config.MID
end

-- Whether a piece `distance` from the camera should be drawn, given whether it is now: drawn inside
-- its radius, kept until HYSTERESIS past it.
function Dressing.wanted(distance: number, radius: number, drawn: boolean): boolean
	if drawn then
		return distance <= radius + Config.HYSTERESIS
	end
	return distance <= radius
end

-- The textures on a piece in a fixed order (by face, image and name), so a record's tiling lines up
-- with its template's textures on every client.
function Dressing.texturesOf(part: Instance): { Texture }
	local list: { Texture } = {}
	for _, child in part:GetChildren() do
		if child:IsA("Texture") then
			table.insert(list, child)
		end
	end
	table.sort(list, function(a: Texture, b: Texture): boolean
		if a.Face ~= b.Face then
			return a.Face.Value < b.Face.Value
		elseif a.Texture ~= b.Texture then
			return a.Texture < b.Texture
		elseif a.ZIndex ~= b.ZIndex then
			return a.ZIndex < b.ZIndex
		elseif a.Transparency ~= b.Transparency then
			return a.Transparency < b.Transparency
		end
		return a.Name < b.Name
	end)
	return list
end

-- base64 -------------------------------------------------------------------------------------------

local ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
local ENCODE: { number } = {}
local DECODE: { [number]: number } = {}
for i = 1, 64 do
	local byte = string.byte(ALPHABET, i)
	ENCODE[i - 1] = byte
	DECODE[byte] = i - 1
end
local PAD = string.byte("=")

function Dressing.toBase64(data: buffer): string
	local n = buffer.len(data)
	local out = buffer.create(math.ceil(n / 3) * 4)
	local o = 0
	for i = 0, n - 1, 3 do
		local a = buffer.readu8(data, i)
		local b = if i + 1 < n then buffer.readu8(data, i + 1) else 0
		local c = if i + 2 < n then buffer.readu8(data, i + 2) else 0
		local v = bit32.bor(bit32.lshift(a, 16), bit32.lshift(b, 8), c)
		buffer.writeu8(out, o, ENCODE[bit32.extract(v, 18, 6)])
		buffer.writeu8(out, o + 1, ENCODE[bit32.extract(v, 12, 6)])
		buffer.writeu8(out, o + 2, if i + 1 < n then ENCODE[bit32.extract(v, 6, 6)] else PAD)
		buffer.writeu8(out, o + 3, if i + 2 < n then ENCODE[bit32.extract(v, 0, 6)] else PAD)
		o += 4
	end
	return buffer.tostring(out)
end

function Dressing.fromBase64(text: string): buffer
	local n = #text
	assert(n % 4 == 0, "[Dressing] base64 length must be a multiple of 4")
	local pad = 0
	if n > 0 and string.byte(text, n) == PAD then
		pad += 1
		if string.byte(text, n - 1) == PAD then
			pad += 1
		end
	end
	local out = buffer.create(n // 4 * 3 - pad)
	local size = buffer.len(out)
	local o = 0
	for i = 1, n, 4 do
		local a = DECODE[string.byte(text, i)] or 0
		local b = DECODE[string.byte(text, i + 1)] or 0
		local c = DECODE[string.byte(text, i + 2)] or 0
		local d = DECODE[string.byte(text, i + 3)] or 0
		local v = bit32.bor(bit32.lshift(a, 18), bit32.lshift(b, 12), bit32.lshift(c, 6), d)
		buffer.writeu8(out, o, bit32.extract(v, 16, 8))
		if o + 1 < size then
			buffer.writeu8(out, o + 1, bit32.extract(v, 8, 8))
		end
		if o + 2 < size then
			buffer.writeu8(out, o + 2, bit32.extract(v, 0, 8))
		end
		o += 3
	end
	return out
end

-- rotation -----------------------------------------------------------------------------------------

-- The unit quaternion (x, y, z, w) of a CFrame's rotation, w kept non-negative.
function Dressing.quaternion(cframe: CFrame): (number, number, number, number)
	local _, _, _, r00, r01, r02, r10, r11, r12, r20, r21, r22 = cframe:GetComponents()
	local trace = r00 + r11 + r22
	local x, y, z, w
	if trace > 0 then
		local s = math.sqrt(trace + 1) * 2
		w = 0.25 * s
		x = (r21 - r12) / s
		y = (r02 - r20) / s
		z = (r10 - r01) / s
	elseif r00 > r11 and r00 > r22 then
		local s = math.sqrt(1 + r00 - r11 - r22) * 2
		w = (r21 - r12) / s
		x = 0.25 * s
		y = (r01 + r10) / s
		z = (r02 + r20) / s
	elseif r11 > r22 then
		local s = math.sqrt(1 + r11 - r00 - r22) * 2
		w = (r02 - r20) / s
		x = (r01 + r10) / s
		y = 0.25 * s
		z = (r12 + r21) / s
	else
		local s = math.sqrt(1 + r22 - r00 - r11) * 2
		w = (r10 - r01) / s
		x = (r02 + r20) / s
		y = (r12 + r21) / s
		z = 0.25 * s
	end
	local length = math.sqrt(x * x + y * y + z * z + w * w)
	x, y, z, w = x / length, y / length, z / length, w / length
	if w < 0 then
		x, y, z, w = -x, -y, -z, -w
	end
	return x, y, z, w
end

-- records ------------------------------------------------------------------------------------------

local function byte(v: number): number
	return math.clamp(math.round(v * 255), 0, 255)
end

local function short(v: number): number
	return math.clamp(math.round(v * Q), -Q, Q)
end

local function radiusClass(radius: number): number
	local class = table.find(RADII, radius)
	assert(class, `[Dressing] radius {radius} is not one of RADII`)
	return class - 1
end

function Dressing.encode(records: { Record }): string
	local total = 0
	for _, record in records do
		local count = #record.tiles // 4
		assert(
			#record.tiles == count * 4 and count <= 255,
			`[Dressing] bad tiles on template {record.template}`
		)
		total += BASE + TILE * count
	end
	local data = buffer.create(total)
	local o = 0
	for _, record in records do
		local cf, size, color, tint = record.cframe, record.size, record.color, record.tint
		local p = cf.Position
		local qx, qy, qz, qw = Dressing.quaternion(cf)
		buffer.writeu16(data, o, record.template)
		buffer.writeu8(data, o + 2, (if tint then 1 else 0) + radiusClass(record.radius) * 2)
		buffer.writeu8(data, o + 3, #record.tiles // 4)
		buffer.writef32(data, o + 4, p.X)
		buffer.writef32(data, o + 8, p.Y)
		buffer.writef32(data, o + 12, p.Z)
		buffer.writei16(data, o + 16, short(qx))
		buffer.writei16(data, o + 18, short(qy))
		buffer.writei16(data, o + 20, short(qz))
		buffer.writei16(data, o + 22, short(qw))
		buffer.writef32(data, o + 24, size.X)
		buffer.writef32(data, o + 28, size.Y)
		buffer.writef32(data, o + 32, size.Z)
		buffer.writeu8(data, o + 36, byte(color.R))
		buffer.writeu8(data, o + 37, byte(color.G))
		buffer.writeu8(data, o + 38, byte(color.B))
		local t = tint or color
		buffer.writeu8(data, o + 39, byte(t.R))
		buffer.writeu8(data, o + 40, byte(t.G))
		buffer.writeu8(data, o + 41, byte(t.B))
		o += BASE
		for _, v in record.tiles do
			buffer.writef32(data, o, v)
			o += 4
		end
	end
	return Dressing.toBase64(data)
end

-- Errors on text that isn't whole records (a missing chunk, say).
function Dressing.decode(text: string): { Record }
	local data = Dressing.fromBase64(text)
	local n = buffer.len(data)
	local records: { Record } = {}
	local o = 0
	while o < n do
		assert(o + BASE <= n, "[Dressing] truncated record")
		local template = buffer.readu16(data, o)
		local flags = buffer.readu8(data, o + 2)
		local count = buffer.readu8(data, o + 3)
		local radius = RADII[bit32.extract(flags, 1, 2) + 1]
		assert(radius and o + BASE + TILE * count <= n, "[Dressing] bad record")
		local px, py, pz =
			buffer.readf32(data, o + 4), buffer.readf32(data, o + 8), buffer.readf32(data, o + 12)
		local qx, qy = buffer.readi16(data, o + 16) / Q, buffer.readi16(data, o + 18) / Q
		local qz, qw = buffer.readi16(data, o + 20) / Q, buffer.readi16(data, o + 22) / Q
		local size = Vector3.new(
			buffer.readf32(data, o + 24),
			buffer.readf32(data, o + 28),
			buffer.readf32(data, o + 32)
		)
		local color = Color3.fromRGB(
			buffer.readu8(data, o + 36),
			buffer.readu8(data, o + 37),
			buffer.readu8(data, o + 38)
		)
		local tint = if bit32.btest(flags, 1)
			then Color3.fromRGB(
				buffer.readu8(data, o + 39),
				buffer.readu8(data, o + 40),
				buffer.readu8(data, o + 41)
			)
			else nil
		o += BASE
		local tiles = EMPTY
		if count > 0 then
			tiles = table.create(count * 4)
			for i = 1, count * 4 do
				tiles[i] = buffer.readf32(data, o)
				o += 4
			end
		end
		local length = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw)
		if length < 1e-6 then
			qx, qy, qz, qw, length = 0, 0, 0, 1, 1
		end
		table.insert(records, {
			template = template,
			cframe = CFrame.new(px, py, pz, qx / length, qy / length, qz / length, qw / length),
			size = size,
			color = color,
			tint = tint,
			radius = radius,
			tiles = tiles,
		})
	end
	return records
end

return table.freeze(Dressing)
