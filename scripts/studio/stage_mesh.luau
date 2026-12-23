-- Studio command bar (edit mode, a place that allows localhost HTTP): builds a kit straight from
-- the JSON meshes build_houses.py writes (assets/export/houses_json), served on localhost, so it
-- can be judged in the game's light before anything is uploaded. Serve the assets folder first:
--   python -m http.server 8769 --bind 127.0.0.1  (from the repo root)
-- Looks follow import_town.luau. The kit's own textures (weathering, leaves) come from the raw
-- .b64 files beside the meshes, built into EditableImages, so nothing has to be uploaded to judge.

local HttpService = game:GetService("HttpService")
local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local BASE = "http://127.0.0.1:8769/assets/export/houses_json/"
local AT = CFrame.new(0, 0, 0)

local images = {}
local function image(name: string, size: number): Content
	if not images[name] then
		local raw =
			EncodingService:Base64Decode(buffer.fromstring(HttpService:GetAsync(BASE .. name .. ".b64")))
		local img = AssetService:CreateEditableImage({ Size = Vector2.new(size, size) })
		img:WritePixelsBuffer(Vector2.zero, Vector2.new(size, size), raw)
		images[name] = Content.fromObject(img)
	end
	return images[name]
end

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local function id(n: string): string
	return "rbxassetid://" .. n
end
local VARIANT = {
	Render = { M.Plaster, rgb(214, 210, 200) },
	Clapboard = { M.WoodPlanks, rgb(176, 174, 166) },
	Trim = { M.Wood, rgb(196, 190, 176) },
	Door = { M.Wood, rgb(84, 64, 50) },
	Shingles = { M.RoofShingles, rgb(84, 82, 80) },
	Concrete = { M.Concrete, rgb(140, 136, 128) },
	WallA = { M.Plaster, rgb(126, 128, 112) },
	WallB = { M.Plaster, rgb(146, 132, 120) },
	Ceiling = { M.Plaster, rgb(182, 178, 168) },
	Floor = { M.WoodPlanks, rgb(112, 88, 66) },
	Stair = { M.WoodPlanks, rgb(92, 70, 52) },
	Furn = { M.Wood, rgb(88, 64, 46) },
	FurnLight = { M.Wood, rgb(146, 120, 90) },
	Fabric = { M.Leather, rgb(150, 128, 104) },
	FabricB = { M.Leather, rgb(118, 130, 134) },
	Mattress = { M.Fabric, rgb(166, 156, 136) },
	Blanket = { M.Fabric, rgb(112, 96, 110) },
	Carpet = { M.Carpet, rgb(112, 66, 56) },
	Box = { M.Cardboard, rgb(156, 124, 88) },
	Cabinet = { M.Wood, rgb(138, 148, 126) },
	Worktop = { M.Marble, rgb(176, 172, 162) },
	Steel = { M.Metal, rgb(150, 152, 150) },
	Appliance = { M.SmoothPlastic, rgb(196, 192, 180) },
	Ceramic = { M.SmoothPlastic, rgb(214, 210, 200) },
	BookA = { M.Fabric, rgb(112, 44, 38) },
	BookB = { M.Fabric, rgb(42, 60, 86) },
	Screen = { M.Glass, rgb(22, 26, 26) },
	Beam = { M.Wood, rgb(74, 60, 46) },
	Picket = { M.Wood, rgb(200, 196, 184) },
	Post = { M.Wood, rgb(120, 112, 100) },
	Board = { M.WoodPlanks, rgb(126, 116, 100) },
	IvyStem = { M.Wood, rgb(74, 60, 46) },
	Masonry = { M.Concrete, rgb(128, 124, 116) },
	Rubble = { M.Concrete, rgb(104, 99, 92) },
	Paper = { M.SmoothPlastic, rgb(206, 200, 184) },
}
local SURFACE = {
	Glass = { id("122533582860458"), nil, id("112250663497589"), true, false },
	Cloth = { id("75042980515911"), nil, nil, false, true },
	PaintWhite = { id("119485372753408"), nil, id("87173788226010"), false, false },
	Detail = { id("93673836366026"), nil, nil, false, false },
	Grime = { id("125254622899159"), nil, nil, true, false },
	Decay = { id("76801139277842"), nil, nil, true, false },
	Clutter = { id("106221556220002"), nil, nil, true, false },
	Picture = { id("108564350217553"), nil, nil, false, false },
	Blades = { id("127922532284457"), nil, nil, true, true },
}
local PLAIN = {
	Gutter = { M.Metal, rgb(52, 52, 50) },
	Room = { M.SmoothPlastic, rgb(24, 24, 26) },
	Dark = { M.Metal, rgb(24, 24, 26) },
}
local NO_SHADOW = {
	Glass = true,
	Grime = true,
	Decay = true,
	Clutter = true,
	Picture = true,
	Weather = true,
	RoofWeather = true,
	Inside = true,
}

local function build(name: string, data): (MeshPart?, Vector3)
	local mesh = AssetService:CreateEditableMesh({})
	local verts = data.v
	local ids = table.create(#verts // 3)
	local lo, hi = Vector3.one * 1e9, -Vector3.one * 1e9
	for i = 1, #verts, 3 do
		local p = Vector3.new(verts[i], verts[i + 1], verts[i + 2])
		lo, hi = lo:Min(p), hi:Max(p)
		ids[(i + 2) // 3] = mesh:AddVertex(p)
	end
	local t, uv = data.t, data.uv
	for i = 1, #t, 3 do
		local a, b, c = ids[t[i] + 1], ids[t[i + 1] + 1], ids[t[i + 2] + 1]
		local ok, face = pcall(mesh.AddTriangle, mesh, a, b, c)
		if ok then
			local k = (i - 1) * 2
			local u1 = mesh:AddUV(Vector2.new(uv[k + 1], 1 - uv[k + 2]))
			local u2 = mesh:AddUV(Vector2.new(uv[k + 3], 1 - uv[k + 4]))
			local u3 = mesh:AddUV(Vector2.new(uv[k + 5], 1 - uv[k + 6]))
			mesh:SetFaceUVs(face, { u1, u2, u3 })
			local pa, pb, pc = mesh:GetPosition(a), mesh:GetPosition(b), mesh:GetPosition(c)
			local n = (pb - pa):Cross(pc - pa)
			if n.Magnitude > 1e-9 then
				local nid = mesh:AddNormal(n.Unit)
				mesh:SetFaceNormals(face, { nid, nid, nid })
			end
		end
	end
	local part = AssetService:CreateMeshPartAsync(Content.fromObject(mesh))
	part.Name = name
	return part, (lo + hi) / 2 -- the part is centred on its bounds
end

local function look(part: MeshPart, asset: string, piece: string)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Color = Color3.new(1, 1, 1)
	part.Material = M.Plastic
	local variant, surface, plain = VARIANT[piece], SURFACE[piece], PLAIN[piece]
	local own = nil
	if piece == "Weather" then
		own = image(asset .. "_Weather", 1024)
	elseif piece == "RoofWeather" then
		own = image(asset .. "_Roof", 1024)
	elseif piece == "Inside" then
		own = image(asset .. "_Inside", 1024)
	elseif piece == "IvyLeaf" then
		own = image("IvyLeaf", 512)
	end
	if own then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMapContent = own
		if piece ~= "IvyLeaf" then
			s.AlphaMode = Enum.AlphaMode.Transparency
			-- a part at Transparency 0 cuts its SurfaceAppearance alpha at 0.5 instead of blending
			part.Transparency = 0.02
		end
		s.Parent = part
		part.CastShadow = piece == "IvyLeaf"
	elseif variant then
		part.Material = variant[1]
		part.Color = variant[2]
	elseif surface then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap = surface[1]
		if surface[2] then
			s.NormalMap = surface[2]
		end
		if surface[3] then
			s.RoughnessMap = surface[3]
		end
		if surface[4] then
			s.AlphaMode = Enum.AlphaMode.Transparency
			part.Transparency = 0.02 -- blend, don't cut at 0.5
		end
		s.Parent = part
		part.CastShadow = not NO_SHADOW[piece]
	elseif plain then
		part.Material = plain[1]
		part.Color = plain[2]
		part.CastShadow = piece ~= "Room"
	end
end

local stage = workspace:FindFirstChild("Stage") or Instance.new("Folder")
stage.Name = "Stage"
stage.Parent = workspace
local index = HttpService:JSONDecode(HttpService:GetAsync(BASE .. "index.json"))
local models = {}
local made, skipped = 0, {}
for _, name in index do
	local asset, piece = name:match("^(%a+)%d*_(%w+)$")
	if not asset or asset == "Origin" then
		continue
	end
	local data = HttpService:JSONDecode(HttpService:GetAsync(BASE .. name .. ".json"))
	local ok, part, centre = pcall(build, name, data)
	if not ok or not part then
		table.insert(skipped, name .. ": " .. tostring(part))
		continue
	end
	look(part, asset, piece)
	local model = models[asset]
	if not model then
		model = stage:FindFirstChild(asset)
		if model then
			model:Destroy()
		end
		model = Instance.new("Model")
		model.Name = asset
		model.Parent = stage
		models[asset] = model
	end
	part.CFrame = AT -- an EditableMesh part keeps its vertices where they are
	part.Parent = model
	made += 1
	task.wait()
end
return made .. " meshes; skipped: " .. table.concat(skipped, " | ")
