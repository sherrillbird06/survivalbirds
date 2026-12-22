--!strict
-- Dresses the road network with the road kit (docs/superpowers/specs/2026-12-09-environment-
-- overhaul-design.md §6.3, assets/blender/Road_Kit.md).
--   carriageway  what each piece of road has shed (RoadBed's `Details` on a piece's first bed):
--                potholes, broken slabs, manholes and drains over the holes RoadBed cut, and the
--                patches, cracks, stains and gutter drifts on the bed, in that bed's frame
--   kerbs        the stone kerb round a block's sidewalk (Util/KerbLayout): corner stones, runs of
--                whole stones as one stone box each (MaterialService.AG_KerbStone, the kit's stone),
--                stones broken by the road's condition and dropped at house lots, slabs lifted by roots
--   junction     a city junction (Util/JunctionLayout): the box on its square, zebras, stop bars and
--                arrows, the signal that died or the signs that fell, a blade with both streets'
--                names, an arterial's speed sign
--   burn         a street lamp still burning, no more than Roads.LIT_LAMPS.max in an area

local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Benchmark = require(ReplicatedStorage.Shared.Config.Benchmark)
local JunctionLayout = require(ReplicatedStorage.Shared.Util.JunctionLayout)
local KerbLayout = require(ReplicatedStorage.Shared.Util.KerbLayout)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local NightLights = require(ReplicatedStorage.Shared.Config.NightLights)
local RoadCondition = require(ReplicatedStorage.Shared.Util.RoadCondition)
local RoadKitLayout = require(ReplicatedStorage.Shared.Config.RoadKitLayout)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)
local WorldLook = require(ReplicatedStorage.Shared.Config.WorldLook)
local Kit = require(script.Parent.Kit)
local RoadBed = require(script.Parent.RoadBed)

local RoadDressing = {}

-- What lies on the bed is lifted by kind, and a little more by turn, so two that overlap never
-- share a height and flicker (a patch is 0.03 proud, stains and crack tar lower).
local LIFT: { [string]: number } = { Patch = 0, Tyre = 0.002, Oil = 0.004, Crack = 0.006, Drift = 0 }
local STEP = 0.0015
local YIELD_EVERY = 250

local function kit(): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	return assets and assets:FindFirstChild("RoadKit")
end

-- Whether the road kit is in Assets (the sidewalks sit back behind a kerb only when it is).
function RoadDressing.ready(): boolean
	return kit() ~= nil
end

local function folderIn(parent: Instance, name: string): Instance
	local folder = parent:FindFirstChild(name)
	if folder then
		return folder
	end
	local made = Instance.new("Folder")
	made.Name = name
	made.Parent = parent
	return made
end

local function benchmarked(at: Vector3): boolean
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	if not Benchmark.ENABLED or not (assets and assets:FindFirstChild("Benchmark")) then
		return false
	end
	local c = Benchmark.CLEAR
	local dx, dz = at.X - Benchmark.CENTER.X, at.Z - Benchmark.CENTER.Z
	return dx > c.x0 and dx < c.x1 and dz > c.z0 and dz < c.z1
end

-- A road's details, kerbs and walk pieces lie flat on it: they cast no shadow (design §7, small
-- pieces don't), which also spares the shadow pass tens of thousands of casters an area.
local function shadowless(model: Instance)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CastShadow = false
		end
	end
end

-- Each piece streams whole (design §7). A default-mode model reaches every client as an empty shell
-- wherever its parts are; the SouthEast's 50,000 of them cost 3 ms of render CPU a frame.
local function whole(model: Model)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
end

-- Lays every detail on `beds` into a "RoadDetail" folder in `parent` and returns the pieces.
function RoadDressing.carriageway(parent: Instance, beds: { BasePart }): { Model }
	local source = kit()
	local laid: { Model } = {}
	if not source then
		return laid
	end
	local folder = folderIn(parent, "RoadDetail")
	local turn = 0
	for _, bed in beds do
		local details = bed:GetAttribute("Details")
		if type(details) ~= "string" then
			continue
		end
		local frame = RoadBed.frame(bed)
		for _, detail in HttpService:JSONDecode(details) do
			local name, scale = RoadBed.piece(detail)
			local template = name and source:FindFirstChild(name)
			if not (template and template:IsA("Model")) then
				continue
			end
			local at = frame:PointToWorldSpace(Vector3.new(detail.across, 0, detail.along))
			if Map.isReserved(at.X, at.Z, 0) or benchmarked(at) then
				continue
			end
			turn += 1
			local lift = if RoadBed.hole(detail) then 0 else (LIFT[detail.kind] or 0) + (turn % 3) * STEP
			local model = template:Clone()
			if scale ~= 1 then
				model:ScaleTo(scale)
			end
			model:PivotTo(
				frame * CFrame.new(detail.across, lift, detail.along) * CFrame.Angles(0, detail.yaw, 0)
			)
			-- the lip round a hole is the bed's own surface; it wets with the bed, and a pothole
			-- fills in the rain (WeatherController)
			for _, part in model:GetDescendants() do
				if part.Name == "Bed" and part:IsA("BasePart") then
					part.Material = bed.Material
					part.MaterialVariant = bed.MaterialVariant
					part.Color = bed.Color
				end
			end
			shadowless(model)
			whole(model)
			model:AddTag(Roads.RAIN.tag)
			if detail.kind == "Pothole" then
				model:AddTag(Roads.RAIN.puddles)
			end
			model.Parent = folder
			table.insert(laid, model)
			if turn % YIELD_EVERY == 0 then
				task.wait()
			end
		end
	end
	return laid
end

-- Lays the kerb round the block inside `inner` (roads at `top`, of a district of `age`) into a
-- "Kerbs" folder in `parent`: only where a slab of `laid` sidewalk is behind it, and off the sites.
-- `driveways` are the house lots fronting the road, each given a dropped kerb. The kit's pieces
-- don't collide: the runs do, and each corner stone gets a collider of its own.
function RoadDressing.kerbs(
	parent: Instance,
	inner: Map.Rect,
	top: number,
	age: number,
	rng: Random,
	laid: { Map.Rect },
	driveways: { Vector3 }?
): { Instance }
	local source = kit()
	local placed: { Instance } = {}
	if not source then
		return placed
	end
	local folder = folderIn(parent, "Kerbs")
	local function conditionAt(x: number, z: number): number
		return RoadCondition.at(x, z, age)
	end
	local function keep(placement: KerbLayout.Placement): boolean
		local at = placement.cframe.Position
		return KerbLayout.backed(placement, laid)
			and not Map.isReserved(at.X, at.Z, 0)
			and not benchmarked(at)
	end
	local plan = KerbLayout.plan(inner, top, WorldLook.STREET.sidewalkTop, conditionAt, driveways or {}, rng)
	local stone = Color3.fromRGB(255, 255, 255)
	for _, run in KerbLayout.runs(inner, plan, keep) do
		local part = Kit.part(folder, "Kerb", run.size, run.cframe, stone, Enum.Material.Concrete)
		part.MaterialVariant = "AG_KerbStone"
		part.CastShadow = false
		table.insert(placed, part)
	end
	local corner = KerbLayout.CORNER
	local rise, sunk = KerbLayout.RISE, KerbLayout.SUNK
	for i, placement in plan do
		local template = source:FindFirstChild(placement.piece)
		if placement.piece ~= "KerbStraight" and template and template:IsA("Model") and keep(placement) then
			local model = template:Clone()
			model:PivotTo(placement.cframe)
			shadowless(model)
			whole(model)
			if placement.piece == "KerbCorner" then
				local collider = Kit.part(
					model,
					"Collider",
					Vector3.new(corner, rise + sunk, corner),
					placement.cframe * CFrame.new(corner / 2, (rise - sunk) / 2, corner / 2),
					stone,
					Enum.Material.Concrete
				)
				collider.Transparency = 1
				collider.CastShadow = false
				collider.CanTouch = false
			end
			model.Parent = folder
			table.insert(placed, model)
		end
		if i % YIELD_EVERY == 0 then
			task.wait()
		end
	end
	return placed
end

local function inside(rects: { Map.Rect }, at: Vector3): boolean
	for _, r in rects do
		if at.X >= r.x0 and at.X <= r.x1 and at.Z >= r.z0 and at.Z <= r.z1 then
			return true
		end
	end
	return false
end

-- like City's: off the water and the sites, with room round them
local function blocked(at: Vector3, radius: number): boolean
	return Map.isWater(at.X, at.Z, radius + 20) or Map.isReserved(at.X, at.Z, radius + 10)
end

-- A collider for each of a kit piece's posts and masts (its meshes don't collide), in `model`.
local function colliders(model: Model, entry: string, frame: CFrame)
	local layout = RoadKitLayout.PIECES[entry]
	local boxes: { RoadKitLayout.Box } = (layout and layout.colliders) or {}
	for _, box in boxes do
		local part = Kit.part(
			model,
			"Collider",
			box.size,
			frame * box.cframe,
			Color3.new(1, 1, 1),
			Enum.Material.Metal
		)
		part.Transparency = 1
		part.CastShadow = false
		part.CanTouch = false
	end
end

local function letter(model: Model, names: { [string]: string })
	for plate, name in names do
		local part = model:FindFirstChild(plate, true)
		local guis: { Instance } = if part then part:GetChildren() else {}
		for _, gui in guis do
			local label = if gui:IsA("SurfaceGui") then gui:FindFirstChildWhichIsA("TextLabel") else nil
			if label then
				label.Text = name
			end
		end
	end
end

local function mark(folder: Instance, kind: string, wear: Roads.Wear, frame: CFrame, size: Vector3)
	local part = Instance.new("Part")
	part.Name = "RoadMark"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	part.Size = size
	part.CFrame = frame
	local texture = Instance.new("Texture")
	texture.Texture = (Roads.MARKS[wear] :: any)[kind]
	texture.Face = Enum.NormalId.Top
	texture.StudsPerTileU = size.X
	texture.StudsPerTileV = size.Z
	texture.Parent = part
	part:SetAttribute("Kind", kind)
	part.Parent = folder
end

-- Dresses the junction at `centre` where two `class` roads `half` wide cross (their top at `top`,
-- in a district of `age`) into a "Junctions" folder in `parent`: zebras, stop bars, arrows and the
-- box on `square` (the bed RoadBed laid on it), the mast or the signs, the blade naming the road
-- along Z (`xIndex`) and along X (`zIndex`), an arterial's speed sign. Posts stand only on `laid`
-- sidewalk, off the sites; nothing is laid in the benchmark street.
function RoadDressing.junction(
	parent: Instance,
	centre: Vector3,
	half: number,
	top: number,
	class: Roads.Class,
	age: number,
	xIndex: number,
	zIndex: number,
	rng: Random,
	laid: { Map.Rect },
	square: BasePart?
): { Instance }
	local source = kit()
	local placed: { Instance } = {}
	if not source or benchmarked(centre) then
		return placed
	end
	local folder = folderIn(parent, "Junctions")
	local condition = RoadCondition.at(centre.X, centre.Z, age)
	local wear: Roads.Wear = RoadCondition.wear(condition)
	local names = { alongX = Roads.streetName("X", zIndex), alongZ = Roads.streetName("Z", xIndex) }
	local plan = JunctionLayout.plan(centre, half, class, condition, top, names, rng)
	if plan.box and square then
		local box = Instance.new("Texture")
		box.Name = "Marks"
		box.Texture = Roads.MARKS[wear].box
		box.Face = Enum.NormalId.Top
		box.StudsPerTileU = square.Size.X
		box.StudsPerTileV = square.Size.Z
		box.Parent = square
	end
	for _, m in plan.marks do
		if not blocked(m.cframe.Position, m.size.X / 2) then
			mark(folder, m.kind, wear, m.cframe, m.size)
		end
	end
	local streetKit = (ReplicatedStorage :: any).Assets:FindFirstChild("StreetKit")
	for _, p in plan.pieces do
		local post = p.cframe:PointToWorldSpace(Vector3.new(1.5, 0, 0))
		if not inside(laid, post) or blocked(post, 1) or benchmarked(post) then
			continue
		end
		-- the live-looking mast is the benchmark's own, its pivot on the sidewalk at its pole
		local live = p.piece == "Signal"
		local template = if live
			then streetKit and streetKit:FindFirstChild("Signal")
			else source:FindFirstChild(p.piece)
		if not (template and template:IsA("Model")) then
			continue
		end
		local model = template:Clone()
		model:PivotTo(
			if live then p.cframe * CFrame.new(1.6, WorldLook.STREET.sidewalkTop - top, 0) else p.cframe
		)
		colliders(model, if live then "SignalDead" else p.piece, p.cframe)
		whole(model)
		if p.names then
			letter(model, p.names)
		end
		model.Parent = folder
		table.insert(placed, model)
	end
	return placed
end

-- Under a street lamp's head (assets/blender/scripts/build_props.py, street_lamp).
local LAMP_HEAD = CFrame.new(0, 16.355, -4)
local burning = 0

-- Starts an area's count of burning lamps over.
function RoadDressing.reset()
	burning = 0
end

-- Lights `lamp` (a standing Props.StreetLamp) with a warm head and a SpotLight, unless the area
-- already has Roads.LIT_LAMPS.max burning. Returns whether it's lit.
function RoadDressing.burn(lamp: Model): boolean
	if burning >= Roads.LIT_LAMPS.max then
		return false
	end
	burning += 1
	local glow = Instance.new("Part")
	glow.Name = "LampGlow"
	glow.Anchored = true
	glow.CanCollide = false
	glow.CanQuery = false
	glow.CanTouch = false
	glow.CastShadow = false
	glow.Material = Enum.Material.Neon
	glow.Color = Color3.fromRGB(255, 170, 96)
	glow.Size = Vector3.new(0.7, 0.05, 1.4)
	glow.CFrame = lamp:GetPivot() * LAMP_HEAD
	local light = Instance.new("SpotLight")
	light.Face = Enum.NormalId.Bottom
	light.Color = NightLights.LAMP
	light.Brightness = 5
	light.Range = 48
	light.Angle = 110
	light.Shadows = true
	light:AddTag(NightLights.TAG)
	light.Parent = glow
	glow.Parent = lamp
	return true
end

return RoadDressing
