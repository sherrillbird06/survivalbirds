-- Studio step (Edit DataModel): makes the Suburbs kit from the data in ServerStorage.SuburbsStage, so it
-- can be judged before the owner imports anything. Build the place that carries the data first:
--   blender -b --factory-startup --python assets/blender/scripts/stage_suburbs.py -- build/o1
--   rojo build build/o1/stage.project.json -o build/o1/piece.rbxl
-- Makes ServerStorage.SuburbsKit in memory only: it is gone when the place closes, and nothing is
-- uploaded. Each piece is a Model of up to four parts, one a quarter of its map; an import is one MeshPart.

local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local HttpService = game:GetService("HttpService")
local ServerStorage = game:GetService("ServerStorage")
local Kit = require(game:GetService("ReplicatedStorage").Shared.Config.SuburbsKit)
local STAGE = ServerStorage.SuburbsStage
local ONLY = workspace:GetAttribute("StageOnly") -- one sheet's name, to do it again after a rebake

local function unpack(folder: Instance): buffer
	local chunks = folder:GetChildren()
	table.sort(chunks, function(a, b)
		return a.Name < b.Name
	end)
	local text = table.create(#chunks)
	for i, chunk in chunks do
		text[i] = (chunk :: StringValue).Value
	end
	local packed = EncodingService:Base64Decode(buffer.fromstring(table.concat(text)))
	return EncodingService:DecompressBuffer(packed, Enum.CompressionAlgorithm.Zstd)
end

local SIZE = Vector2.new(1024, 1024)
local images: { [string]: Content } = {}
local function image(name: string): Content
	if not images[name] then
		local made = AssetService:CreateEditableImage({ Size = SIZE })
		made:WritePixelsBuffer(Vector2.zero, SIZE, unpack(STAGE.Maps[name]))
		images[name] = Content.fromObject(made)
	end
	return images[name]
end

local kit = ServerStorage:FindFirstChild("SuburbsKit") or Instance.new("Folder")
kit.Name = "SuburbsKit"
kit.Parent = ServerStorage
local dropped, made = 0, 0
local clock = os.clock()
for name, piece in Kit.PIECES do
	if ONLY and piece.sheet ~= ONLY then
		continue
	elseif os.clock() - clock > 25 then
		return `{made} parts so far, {dropped} triangles dropped: run again for the rest`
	end
	local old = kit:FindFirstChild(name)
	if old and (not ONLY or old:GetAttribute("Redone")) then
		continue -- a call has a time limit, so a second run carries on
	elseif old then
		old:Destroy()
	end
	local model = Instance.new("Model")
	model.Name = name
	for quarter in string.gmatch("abcd", ".") do
		local source = STAGE.Meshes:FindFirstChild(`{name}.{quarter}`)
		if not source then
			continue
		end
		local data = HttpService:JSONDecode(buffer.tostring(unpack(source)))
		local mesh = AssetService:CreateEditableMesh()
		local points, low, high = {}, Vector3.one * math.huge, Vector3.one * -math.huge
		for i = 1, #data.v, 3 do
			local point = Vector3.new(data.v[i], data.v[i + 1], data.v[i + 2])
			low, high = low:Min(point), high:Max(point)
			table.insert(points, point)
		end
		local middle = (low + high) / 2
		local verts, uvs, normals = {}, {}, {}
		for i, point in points do
			verts[i] = mesh:AddVertex(point - middle)
		end
		for i = 1, #data.uv, 2 do
			table.insert(uvs, mesh:AddUV(Vector2.new(data.uv[i], 1 - data.uv[i + 1])))
		end
		for i = 1, #data.n, 3 do
			table.insert(normals, mesh:AddNormal(Vector3.new(data.n[i], data.n[i + 1], data.n[i + 2])))
		end
		for i = 1, #data.t, 3 do
			local ok, face = pcall(
				mesh.AddTriangle,
				mesh,
				verts[data.t[i] + 1],
				verts[data.t[i + 1] + 1],
				verts[data.t[i + 2] + 1]
			)
			if ok then
				mesh:SetFaceUVs(
					face,
					{ uvs[data.tu[i] + 1], uvs[data.tu[i + 1] + 1], uvs[data.tu[i + 2] + 1] }
				)
				mesh:SetFaceNormals(
					face,
					{ normals[data.tn[i] + 1], normals[data.tn[i + 1] + 1], normals[data.tn[i + 2] + 1] }
				)
			else
				dropped += 1
			end
		end
		local fixed = AssetService:CreateEditableMeshAsync(Content.fromObject(mesh), { FixedSize = true })
		mesh:Destroy()
		local part = AssetService:CreateMeshPartAsync(Content.fromObject(fixed), {
			CollisionFidelity = if Kit.LOOSE[name]
				then Enum.CollisionFidelity.Default
				elseif Kit.PRECISE[name] then Enum.CollisionFidelity.PreciseConvexDecomposition
				else Enum.CollisionFidelity.Box,
		})
		part.Name = quarter
		part.Material = Enum.Material.SmoothPlastic
		part.Color = Color3.new(1, 1, 1)
		part.Anchored, part.CanTouch = true, false
		part.CanCollide = Kit.PRECISE[name] == true or Kit.SOLID[name] == true
		part.CanQuery = part.CanCollide
		part.CastShadow = Kit.NO_SHADOW[name] ~= true
		part.CFrame = CFrame.new(middle)
		part.Parent = model
		made += 1
		if Kit.COLLIDER[name] then
			part.Transparency, part.CastShadow = 1, false
			continue
		end
		local skin = Instance.new("SurfaceAppearance")
		skin.ColorMapContent = image(data.sheet .. "_Color")
		skin.NormalMapContent = image(data.sheet .. "_Normal")
		skin.RoughnessMapContent = image(data.sheet .. "_Roughness")
		skin.Parent = part
		task.wait()
	end
	model.WorldPivot = CFrame.identity
	model:SetAttribute("Redone", ONLY)
	model.Parent = kit
end
for _, model in kit:GetChildren() do
	model:SetAttribute("Redone", nil) -- the next rebake starts from the first piece again
end
return `{made} parts, {#kit:GetChildren()} pieces in the kit, {dropped} triangles dropped`
