--!strict
-- RoadDressing.carriageway: what a road's beds have shed, laid as road-kit pieces
-- (docs/superpowers/plans/2026-12-09-roads-m0-m1.md, Task 11).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local HttpService = game:GetService("HttpService")
local Spec = require(script.Parent.Spec)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local KerbLayout = require(ReplicatedStorage.Shared.Util.KerbLayout)

local MapService = ServerScriptService.Server.Services.MapService
local RoadBed = require(MapService.RoadBed) :: any
local RoadDressing = require(MapService.RoadDressing) :: any

local LENGTH, WIDTH = 600, 36

-- A failing city road along Z at (x, z), its beds and its dressing, in a folder off the workspace.
local function dress(x: number, z: number): (Folder, { BasePart }, { Model })
	local folder = Instance.new("Folder")
	local road = Instance.new("Part")
	road.Name = "Road"
	road.Anchored = true
	road.Size = Vector3.new(WIDTH, 0.6, LENGTH)
	road.CFrame = CFrame.new(x, 0.3, z)
	road.Parent = folder
	local beds = RoadBed.lay(folder, road, "City", 1, {})
	return folder, beds, RoadDressing.carriageway(folder, beds)
end

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

return function(t: Spec.T)
	t.test("each detail is laid as its piece where its bed says, holes over the holes", function()
		t.truthy(not Map.isReserved(5200, 5200, 40), "the test road is off every site")
		local folder, beds, models = dress(5200, 5200)
		local expected, byPlace = 0, {}
		for _, model in models do
			byPlace[model.Name .. math.floor(model:GetPivot().X * 100 + 0.5) .. "," .. math.floor(
				model:GetPivot().Z * 100 + 0.5
			)] =
				model
		end
		local cracks = {}
		for _, bed in beds do
			local details = bed:GetAttribute("Details")
			if type(details) ~= "string" then
				continue
			end
			local frame = RoadBed.frame(bed)
			for _, d in HttpService:JSONDecode(details) do
				expected += 1
				local name = RoadBed.piece(d)
				local at = frame:PointToWorldSpace(Vector3.new(d.across, 0, d.along))
				local key = name .. math.floor(at.X * 100 + 0.5) .. "," .. math.floor(at.Z * 100 + 0.5)
				local model = byPlace[key]
				t.truthy(model, `{name} at {at}`)
				if model and RoadBed.hole(d) then
					t.near(model:GetPivot().Y, frame.Position.Y, 1e-3, `{name} on the bed's top`)
					local look = model:FindFirstChild("Bed") :: BasePart?
					if look then
						t.equal(look.MaterialVariant, bed.MaterialVariant, `{name}'s lip wears the bed`)
					end
				end
				if d.kind == "Crack" then
					cracks[name] = true
				end
			end
		end
		t.equal(#models, expected, "one piece per detail")
		t.truthy(cracks.RoadCrackA and cracks.RoadCrackB and cracks.RoadCrackC, "cracks of all three kinds")
		folder:Destroy()
	end)

	t.test("nothing is laid on a reserved site", function()
		local site = Map.SITES.Haven
		local folder, _, models = dress(site.position.X, site.position.Z)
		for _, model in models do
			local d = (flat(model:GetPivot().Position) - flat(site.position)).Magnitude
			t.truthy(d >= site.radius, `{model.Name} {math.floor(d)} studs from Haven`)
		end
		folder:Destroy()
	end)

	-- design §7: small pieces don't cast shadows; a road's pieces all lie flat on it
	t.test("the road's flat pieces cast no shadow", function()
		local folder, beds, models = dress(5200, 5200)
		local inner = { x0 = 5300, z0 = 5300, x1 = 5420, z1 = 5420 }
		local kerbs =
			RoadDressing.kerbs(folder, inner, 0.6, 1, Random.new(3), KerbLayout.walkRects(inner), {})
		t.truthy(#beds > 0 and #models > 0 and #kerbs > 0, "a road, its details and its kerb are laid")
		local pieces: { Instance } = {}
		for _, bed in beds do
			table.insert(pieces, bed)
		end
		for _, model in models do
			table.insert(pieces, model)
		end
		for _, kerb in kerbs do
			table.insert(pieces, kerb)
		end
		local casting = {}
		for _, piece in pieces do
			local parts: { Instance } = if piece:IsA("BasePart") then { piece } else piece:GetDescendants()
			for _, part in parts do
				if part:IsA("BasePart") and part.CastShadow then
					casting[piece.Name] = (casting[piece.Name] or 0) + 1
				end
			end
		end
		t.equal(next(casting), nil, `pieces casting: {HttpService:JSONEncode(casting)}`)
		folder:Destroy()
	end)

	-- design §7: road pieces stream whole. A default-mode model reaches every client as an empty shell
	-- wherever its parts are, and 50,000 of those cost the SouthEast 3 ms of render CPU a frame.
	t.test("the road's pieces stream whole", function()
		local folder, _, models = dress(5200, 5200)
		local inner = { x0 = 5300, z0 = 5300, x1 = 5420, z1 = 5420 }
		local kerbs =
			RoadDressing.kerbs(folder, inner, 0.6, 1, Random.new(3), KerbLayout.walkRects(inner), {})
		local signs = RoadDressing.junction(
			folder,
			Vector3.new(5600, 0, 5600),
			18,
			0.6,
			"City",
			1,
			0,
			0,
			Random.new(5),
			{ { x0 = 5500, z0 = 5500, x1 = 5700, z1 = 5700 } },
			nil
		)
		local pieces: { Instance } = {}
		for _, model in models do
			table.insert(pieces, model)
		end
		for _, list in { kerbs, signs } do
			for _, piece in list do
				table.insert(pieces, piece)
			end
		end
		local counted, loose = 0, {}
		for _, piece in pieces do
			if piece:IsA("Model") then
				counted += 1
				if piece.ModelStreamingMode ~= Enum.ModelStreamingMode.Atomic then
					loose[piece.Name] = (loose[piece.Name] or 0) + 1
				end
			end
		end
		t.truthy(
			#models > 0 and counted > #models and #signs > 0,
			`details, kerb pieces and signs are laid ({#signs} signs)`
		)
		t.equal(next(loose), nil, `not atomic: {HttpService:JSONEncode(loose)}`)
		folder:Destroy()
	end)
end
