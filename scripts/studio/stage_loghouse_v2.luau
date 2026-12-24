--!strict
-- Studio command bar (edit mode, a scratch place that allows localhost HTTP): stages the v2 log
-- house test piece from the JSON meshes the Blender export writes, so it can be judged in the game's
-- light before anything is uploaded. Run stage_look.luau first for the game's light.
-- Serve the packed folder first:
--   python tools/stage_loghouse_textures.py <dir>
--   python -m http.server 8770 --bind 127.0.0.1 --directory <dir>  (fetched as http://localhost:8770)
-- Normals are the export's per-corner normals (smooth logs, sharp bevel edges), not face normals.
-- Maps are capped at 1024 by EditableImage (the shipped upload uses the full 4096/2048 maps).

local HttpService = game:GetService("HttpService")
local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")

local BASE = "http://localhost:8770/" -- Studio refuses 127.0.0.1 (private IP) but allows localhost
local AT = CFrame.new(40, 0, 40) -- an empty spot on the scratch place's pad, clear of the spawn
-- staging map sizes (tools/stage_loghouse_textures.py caps each at 1024)
local MAP_PX: { [string]: number } = { LH_Metal = 512 }

type MeshData = { v: { number }, t: { number }, uv: { number }, n: { number } }
type Entry = { name: string, set: string }

local images: { [string]: Content } = {}
local function image(name: string, px: number): Content
	local cached = images[name]
	if cached then
		return cached
	end
	local raw = EncodingService:Base64Decode(buffer.fromstring(HttpService:GetAsync(BASE .. name .. ".b64")))
	local size = Vector2.new(px, px)
	local img = AssetService:CreateEditableImage({ Size = size })
	img:WritePixelsBuffer(Vector2.zero, size, raw)
	local content = Content.fromObject(img)
	images[name] = content
	return content
end

local function build(name: string, data: MeshData): (MeshPart, Vector3)
	local mesh = AssetService:CreateEditableMesh({})
	local verts = data.v
	local ids = table.create(#verts // 3)
	local lo, hi = Vector3.one * 1e9, -Vector3.one * 1e9
	for i = 1, #verts, 3 do
		local p = Vector3.new(verts[i], verts[i + 1], verts[i + 2])
		lo, hi = lo:Min(p), hi:Max(p)
		ids[(i + 2) // 3] = mesh:AddVertex(p)
	end
	local t, uv, n = data.t, data.uv, data.n
	for i = 1, #t, 3 do
		local ok, face = pcall(mesh.AddTriangle, mesh, ids[t[i] + 1], ids[t[i + 1] + 1], ids[t[i + 2] + 1])
		if ok then
			local uvIds = table.create(3)
			local nIds = table.create(3)
			for c = 0, 2 do
				local k = (i - 1 + c) * 2
				uvIds[c + 1] = mesh:AddUV(Vector2.new(uv[k + 1], 1 - uv[k + 2]))
				local m = (i - 1 + c) * 3
				nIds[c + 1] = mesh:AddNormal(Vector3.new(n[m + 1], n[m + 2], n[m + 3]))
			end
			mesh:SetFaceUVs(face, uvIds)
			mesh:SetFaceNormals(face, nIds)
		end
	end
	local part = AssetService:CreateMeshPartAsync(Content.fromObject(mesh))
	part.Name = name
	return part, (lo + hi) / 2 -- the part is centred on its bounds
end

local function look(part: MeshPart, set: string)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Color = Color3.new(1, 1, 1)
	part.Material = Enum.Material.Plastic
	local px = MAP_PX[set] or 1024
	local s = Instance.new("SurfaceAppearance")
	s.ColorMapContent = image(set .. "_color", px)
	s.NormalMapContent = image(set .. "_normal", px)
	s.RoughnessMapContent = image(set .. "_rough", px)
	if set == "LH_Glass" then
		s.AlphaMode = Enum.AlphaMode.Transparency
		part.Transparency = 0.02 -- blend, don't cut at 0.5
	end
	s.Parent = part
	-- small or inside pieces cast no shadow (CLAUDE.md performance budget)
	part.CastShadow = not (set == "LH_Glass" or part.Name == "Tow" or part.Name == "WindowInside")
end

local old = workspace:FindFirstChild("LogHouseV2_Test")
if old then
	old:Destroy()
end
local model = Instance.new("Model")
model.Name = "LogHouseV2_Test"
model.LevelOfDetail = Enum.ModelLevelOfDetail.SLIM
local index = HttpService:JSONDecode(HttpService:GetAsync(BASE .. "index.json")) :: { Entry }
local made, skipped, tris = 0, {}, 0
for _, entry in index do
	local data = HttpService:JSONDecode(HttpService:GetAsync(BASE .. entry.name .. ".json")) :: MeshData
	local ok, part, centre = pcall(build, entry.name, data)
	if not ok then
		table.insert(skipped, entry.name .. ": " .. tostring(part))
		continue
	end
	look(part, entry.set)
	part.CFrame = AT * CFrame.new(centre)
	part.Parent = model
	made += 1
	tris += #data.t // 3
	task.wait()
end
model.Parent = workspace
return string.format("staged %d parts, %d triangles; skipped: %s", made, tris, table.concat(skipped, "; "))
