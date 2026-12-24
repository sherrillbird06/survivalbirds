-- Studio command bar (edit mode, a throwaway place built by assets/clothing/pack_stage.py): dresses box
-- bodies in a garment that has not been imported yet, in the game's poses, to judge it in the game's
-- light. Light the place with stage_look.luau first. Pieces built this way are lost in a playtest.

local HttpService = game:GetService("HttpService")
local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local DATA = game:GetService("ServerStorage").GarmentData
local TINT = Color3.fromRGB(140, 128, 102) -- dusty khaki tan
local PIECES = { "UpperTorso", "LowerTorso", "RightUpperArm", "RightLowerArm" }
local STANDS = { rest = 0, Aim = 6, ["Run@0.25"] = 12, ["CrouchWalk@0.25"] = 18 }
local PIXELS = 1024 * 1024

local function read(name: string): buffer
	local parts = DATA[name]:GetChildren()
	table.sort(parts, function(a, b)
		return a.Name < b.Name
	end)
	local text = table.create(#parts)
	for i, value in parts do
		text[i] = value.Value
	end
	local packed = EncodingService:Base64Decode(buffer.fromstring(table.concat(text)))
	return EncodingService:DecompressBuffer(packed, Enum.CompressionAlgorithm.Zstd)
end

local function image(name: string): Content
	local planes = read(name)
	local count = buffer.len(planes) // PIXELS
	local out = buffer.create(PIXELS * 4)
	for c = 0, 3 do
		local from = if count == 1 then 0 else c * PIXELS -- grey maps repeat their one plane
		local opaque = c >= count and c == 3
		for i = 0, PIXELS - 1 do
			buffer.writeu8(out, i * 4 + c, if opaque then 255 else buffer.readu8(planes, from + i))
		end
	end
	local made = AssetService:CreateEditableImage({ Size = Vector2.new(1024, 1024) })
	made:WritePixelsBuffer(Vector2.zero, Vector2.new(1024, 1024), out)
	return Content.fromObject(made)
end

local function build(name: string): MeshPart
	local data = HttpService:JSONDecode(buffer.tostring(read(name)))
	local mesh = AssetService:CreateEditableMesh({})
	local ids, normals = {}, {}
	for i = 1, #data.v, 3 do
		local p = Vector3.new(data.v[i], data.v[i + 1], data.v[i + 2])
		table.insert(ids, mesh:AddVertex(p))
		table.insert(normals, mesh:AddNormal(Vector3.new(data.n[i], data.n[i + 1], data.n[i + 2]).Unit))
	end
	local known: { [string]: number } = {} -- corners that agree share one UV: a mesh may hold only so many
	for i = 1, #data.t, 3 do
		local a, b, c = data.t[i] + 1, data.t[i + 1] + 1, data.t[i + 2] + 1
		local face = mesh:AddTriangle(ids[a], ids[b], ids[c])
		local uvs = {}
		for k = 0, 2 do
			local at = (i - 1 + k) * 2
			local key = data.uv[at + 1] .. "," .. data.uv[at + 2]
			known[key] = known[key] or mesh:AddUV(Vector2.new(data.uv[at + 1], 1 - data.uv[at + 2]))
			table.insert(uvs, known[key])
		end
		mesh:SetFaceUVs(face, uvs)
		mesh:SetFaceNormals(face, { normals[a], normals[b], normals[c] })
	end
	local part = AssetService:CreateMeshPartAsync(Content.fromObject(mesh))
	part.Name = name
	part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
	part.Color = Color3.new(1, 1, 1)
	part.DoubleSided = true -- the cloth is seen from inside at the cuffs and under the collar
	local surface = Instance.new("SurfaceAppearance")
	surface.ColorMapContent = image(name .. "_Color")
	surface.NormalMapContent = image(name .. "_Normal")
	surface.RoughnessMapContent = image(name .. "_Roughness")
	surface.MetalnessMapContent = image(name .. "_Metalness")
	surface.AlphaMode = Enum.AlphaMode.TintMask
	surface.Color = TINT
	surface.Parent = part
	return part
end

local frames = HttpService:JSONDecode(buffer.tostring(read("frames")))
local old = workspace:FindFirstChild("GarmentStage")
if old then
	old:Destroy()
end
local stage = Instance.new("Folder")
stage.Name = "GarmentStage"
stage.Parent = workspace
workspace.Terrain:FillBlock(CFrame.new(9, -2, 0), Vector3.new(80, 4, 60), Enum.Material.Pavement)
workspace.Terrain:FillBlock(CFrame.new(9, 6, 0), Vector3.new(80, 12, 60), Enum.Material.Air)
local worn = {}
for _, name in PIECES do
	worn[name] = build(name)
end
for pose, x in STANDS do
	local figure = Instance.new("Model")
	figure.Name = pose
	local low = 1e9
	for name in frames.sizes do
		local at = CFrame.new(table.unpack(frames.poses[pose][name]))
		low = math.min(low, at.Y - frames.sizes[name][2] / 2)
	end
	for name, size in frames.sizes do
		local at = CFrame.new(x, -low, 0) * CFrame.new(table.unpack(frames.poses[pose][name]))
		local body = Instance.new("Part")
		body.Name = "Body_" .. name
		body.Size = Vector3.new(table.unpack(size)) - Vector3.one * 0.004
		body.CFrame = at
		body.Anchored = true
		body.TopSurface, body.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		body.Material = Enum.Material.SmoothPlastic
		local dark = name:find("Leg") or name:find("Foot") or name == "LowerTorso"
		body.Color = if dark then Color3.fromRGB(52, 52, 54) else Color3.fromRGB(178, 140, 116)
		body.Parent = figure
		if worn[name] then
			local piece = worn[name]:Clone()
			piece.CFrame = at -- a mesh made this way keeps its own origin, the body part's centre
			piece.Parent = figure
		end
	end
	figure.Parent = stage
end
return "staged"
