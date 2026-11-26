--!strict
-- Builds the owner's models (src/shared/Models, made by tools/obj_to_luau.py) into real meshes at
-- runtime with EditableMesh, so they need no upload: one MeshPart per model, each material's
-- triangles vertex-coloured from the MTL. Each model is built once per client at a given scale and cloned after that.
-- build() returns a Model whose PrimaryPart "Origin" sits at the source's origin; parts keep the
-- source's axes (metres times `scale`).

local AssetService = game:GetService("AssetService")

export type Group = {
	material: string,
	color: Color3,
	transparency: number,
	shine: number,
	vertices: number,
	triangles: number,
	positions: string,
	indices: string,
}
export type MeshData = {
	name: string,
	min: Vector3,
	span: Vector3,
	anchor: Vector3?,
	groups: { Group },
}

local ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
local DECODE: { [number]: number } = {}
for i = 1, #ALPHABET do
	DECODE[string.byte(ALPHABET, i)] = i - 1
end

local function decode(text: string): buffer
	local clean = string.gsub(text, "=", "")
	local n = #clean
	local out = buffer.create(n * 3 // 4)
	local o = 0
	for i = 1, n - 3, 4 do
		local a, b, c, d = string.byte(clean, i, i + 3)
		local v = DECODE[a] * 262144 + DECODE[b] * 4096 + DECODE[c] * 64 + DECODE[d]
		buffer.writeu8(out, o, v // 65536)
		buffer.writeu8(out, o + 1, (v // 256) % 256)
		buffer.writeu8(out, o + 2, v % 256)
		o += 3
	end
	local rest = n % 4
	if rest >= 2 then
		local i = n - rest + 1
		local a, b = string.byte(clean, i, i + 1)
		local v = DECODE[a] * 262144 + DECODE[b] * 4096
		if rest == 3 then
			v += DECODE[string.byte(clean, i + 2)] * 64
		end
		buffer.writeu8(out, o, v // 65536)
		if rest == 3 then
			buffer.writeu8(out, o + 1, (v // 256) % 256)
		end
	end
	return out
end

local function materialFor(name: string): Enum.Material
	local n = string.lower(name)
	if string.find(n, "glass") or string.find(n, "lens") or string.find(n, "crystal") then
		return Enum.Material.Glass
	elseif string.find(n, "steel") or string.find(n, "metal") then
		return Enum.Material.Metal
	elseif
		string.find(n, "canvas")
		or string.find(n, "wool")
		or string.find(n, "cotton")
		or string.find(n, "tape")
	then
		return Enum.Material.Fabric
	elseif string.find(n, "leather") then
		return Enum.Material.Leather
	end
	return Enum.Material.SmoothPlastic
end

local templates: { [string]: Model } = {}

local MeshKit = {}

-- The whole model as one mesh: every material's triangles in one EditableMesh, each coloured
-- by vertex colour (a client only gets a handful of EditableMeshes, so one per model, built once).
local function buildMesh(data: MeshData, scale: number): MeshPart?
	local ok, mesh = pcall(function()
		return AssetService:CreateEditableMesh({})
	end)
	if not ok or mesh == nil then
		return nil
	end
	local editable = mesh :: EditableMesh
	local all: { Vector3 } = {}
	local lo = Vector3.one * math.huge
	local hi = -Vector3.one * math.huge
	local decoded = {}
	for _, group in data.groups do
		local positions = decode(group.positions)
		local first = #all
		for i = 0, group.vertices - 1 do
			local q = Vector3.new(
				buffer.readi16(positions, i * 6),
				buffer.readi16(positions, i * 6 + 2),
				buffer.readi16(positions, i * 6 + 4)
			)
			local p = (data.min + (q + Vector3.one * 32767) / 65534 * data.span) * scale
			table.insert(all, p)
			lo = lo:Min(p)
			hi = hi:Max(p)
		end
		table.insert(decoded, { group = group, first = first, indices = decode(group.indices) })
	end
	local centre = (lo + hi) / 2
	local normals: { Vector3 } = table.create(#all, Vector3.zero)
	for _, d in decoded do
		for t = 0, d.group.triangles - 1 do
			local a = d.first + buffer.readu16(d.indices, t * 6) + 1
			local b = d.first + buffer.readu16(d.indices, t * 6 + 2) + 1
			local c = d.first + buffer.readu16(d.indices, t * 6 + 4) + 1
			local n = (all[b] - all[a]):Cross(all[c] - all[a])
			normals[a] += n
			normals[b] += n
			normals[c] += n
		end
	end
	local ids: { number } = table.create(#all)
	local normalIds: { number } = table.create(#all)
	for i, p in all do
		ids[i] = editable:AddVertex(p - centre)
		local n = normals[i]
		normalIds[i] = editable:AddNormal(if n.Magnitude > 1e-9 then n.Unit else Vector3.yAxis)
	end
	for _, d in decoded do
		local group = d.group
		local glassy = materialFor(group.material) == Enum.Material.Glass
		local alpha = 1 - math.max(group.transparency, if glassy then 0.55 else 0)
		local colour = editable:AddColor(group.color, alpha)
		for t = 0, group.triangles - 1 do
			local a = d.first + buffer.readu16(d.indices, t * 6) + 1
			local b = d.first + buffer.readu16(d.indices, t * 6 + 2) + 1
			local c = d.first + buffer.readu16(d.indices, t * 6 + 4) + 1
			local face = editable:AddTriangle(ids[a], ids[b], ids[c])
			editable:SetFaceNormals(face, { normalIds[a], normalIds[b], normalIds[c] })
			editable:SetFaceColors(face, { colour, colour, colour })
		end
	end
	local made, part = pcall(function()
		return AssetService:CreateMeshPartAsync(Content.fromObject(editable), {
			CollisionFidelity = Enum.CollisionFidelity.Box,
		})
	end)
	if not made or part == nil then
		return nil
	end
	local meshPart = part :: MeshPart
	meshPart.Name = "Mesh"
	meshPart.Color = Color3.new(1, 1, 1)
	meshPart.Material = Enum.Material.SmoothPlastic
	meshPart.CanCollide = false
	meshPart.CanQuery = false
	meshPart.CanTouch = false
	meshPart.Massless = true
	meshPart.CastShadow = false
	meshPart.CFrame = CFrame.new(centre)
	return meshPart
end

-- The model built at `scale` studs per source unit (cached; returns a fresh clone each call).
function MeshKit.build(data: MeshData, scale: number): Model?
	local key = `{data.name}@{scale}`
	local template: Model? = templates[key]
	if template == nil then
		local model = Instance.new("Model")
		model.Name = data.name
		local origin = Instance.new("Part")
		origin.Name = "Origin"
		origin.Size = Vector3.one * 0.05
		origin.Transparency = 1
		origin.CanCollide = false
		origin.CanQuery = false
		origin.CanTouch = false
		origin.Massless = true
		origin.CFrame = CFrame.identity
		origin.Parent = model
		model.PrimaryPart = origin
		local part = buildMesh(data, scale)
		if part then
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = origin
			weld.Part1 = part
			weld.Parent = part
			part.Parent = model
			templates[key] = model
		end
		-- a build that failed (the client's mesh budget was full) isn't kept, so the next
		-- character to need it tries again
		template = model
	end
	return (template :: Model):Clone()
end

return MeshKit
