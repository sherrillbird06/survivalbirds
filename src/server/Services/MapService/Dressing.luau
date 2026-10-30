--!strict
-- Dresses the generated greybox with the Blender prop kit (brief §8;
-- Config/Props, ReplicatedStorage.Assets.Props). Greybox pieces the game reads
-- as data (cover boxes, loot crates, tree trunks) stay as invisible colliders
-- under their props; the props are visual unless Config/Props keeps a mesh
-- solid. Dressing draws from its own seeded Random, so it never shifts the
-- greybox layout the rest of the game was tuned on. A place built without
-- Assets.Props keeps the plain greybox look.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Props = require(ReplicatedStorage.Shared.Config.Props)

local TUNING = Props.DRESSING
local MOSS = Color3.fromRGB(72, 92, 50)

local assets = ReplicatedStorage:FindFirstChild("Assets")
local kit = assets and assets:FindFirstChild("Props")
local heights: { [string]: number } = {}

local Dressing = {}

Dressing.rng = Random.new(Map.SEED + 1)
local rng = Dressing.rng

-- Config/Props is the source of truth for looks: apply it to the templates once,
-- so a colour or material change needs no re-import.
if kit then
	for _, model in kit:GetChildren() do
		local looks = Props.LOOKS[model.Name]
		for _, part in model:GetChildren() do
			local look = looks and looks[part.Name]
			if look and part:IsA("BasePart") then
				part.Material = look.material
				if look.color then
					part.Color = look.color
				end
				part.Transparency = look.transparency or 0
				part.CastShadow = look.shadow ~= false
			end
		end
	end
end

local function template(prop: string): Model?
	local found = kit and kit:FindFirstChild(prop)
	return if found and found:IsA("Model") then found else nil
end

function Dressing.enabled(): boolean
	return kit ~= nil
end

function Dressing.chance(p: number): boolean
	return rng:NextNumber() < p
end

-- Height of a prop at scale 1.
function Dressing.height(prop: string): number
	local cached = heights[prop]
	if cached == nil then
		local model = template(prop)
		cached = if model then model:GetExtentsSize().Y else 1
		heights[prop] = cached
	end
	return cached :: number
end

-- Places a prop with its pivot (bottom centre, front along -Z) at `pivot`.
-- Tinted parts take `tint`, or a random paint from Config/Props.TINTS.
function Dressing.place(parent: Instance, prop: string, pivot: CFrame, scale: number?, tint: Color3?): Model?
	local source = template(prop)
	if source == nil then
		return nil
	end
	local model = source:Clone()
	if scale and math.abs(scale - 1) > 0.01 then
		model:ScaleTo(scale)
	end
	model:PivotTo(pivot)
	local tints = Props.TINTS[prop]
	local paint = tint or (if tints then tints[rng:NextInteger(1, #tints)] else nil)
	if paint then
		for _, part in model:GetChildren() do
			if part:IsA("BasePart") and part:GetAttribute("Tint") then
				part.Color = paint
			end
		end
	end
	model.Parent = parent
	return model
end

-- Puts a prop over a greybox box of the same footprint and hides the box, which
-- stays the collider, cover and hit surface.
function Dressing.skin(box: BasePart, prop: string, tint: Color3?): Model?
	local parent = box.Parent
	local model = parent
		and Dressing.place(parent, prop, box.CFrame * CFrame.new(0, -box.Size.Y / 2, 0), nil, tint)
	if model then
		box.Transparency = 1
	end
	return model
end

-- A tree `height` studs tall standing at `position`: mostly pines in the forest,
-- oaks and dead trees elsewhere. False when there's no kit.
function Dressing.tree(parent: Instance, position: Vector3, height: number, forest: boolean): boolean
	local prop = if forest and rng:NextNumber() < TUNING.pineChance
		then "TreePine"
		elseif rng:NextNumber() < TUNING.deadTreeChance then "TreeDead"
		else "TreeOak"
	local pivot = CFrame.new(position) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0)
	return Dressing.place(parent, prop, pivot, height / Dressing.height(prop)) ~= nil
end

-- A random point on one of the box's four walls, `out` studs off it, at its
-- foot: the point and the wall's outward normal.
local function wallPoint(cframe: CFrame, size: Vector3, out: number, margin: number): (Vector3, Vector3)
	local face = rng:NextInteger(1, 4)
	local normal = if face == 1
		then -Vector3.zAxis
		elseif face == 2 then Vector3.zAxis
		elseif face == 3 then -Vector3.xAxis
		else Vector3.xAxis
	local half = if face <= 2 then size.Z / 2 else size.X / 2
	local width = if face <= 2 then size.X else size.Z
	local along = Vector3.new(normal.Z, 0, -normal.X)
	local offset = rng:NextNumber(-0.5, 0.5) * math.max(width - margin, 0)
	local point = normal * (half + out) + along * offset - Vector3.yAxis * size.Y / 2
	return cframe:PointToWorldSpace(point), cframe:VectorToWorldSpace(normal)
end

-- Overgrowth on a building (`cframe` at its centre): ivy up its walls, moss on
-- a low roof, and bushes, grass or spore fungus at its foot. `amount` scales it
-- (Config/Props.OVERGROWTH).
function Dressing.building(parent: Instance, cframe: CFrame, size: Vector3, amount: number, roof: boolean)
	if kit == nil then
		return
	end
	if rng:NextNumber() < TUNING.vineChance * amount then
		for _ = 1, rng:NextInteger(1, 2) do
			local scale = math.clamp(size.Y * rng:NextNumber(0.4, 0.8) / Dressing.height("Vines"), 0.6, 4)
			local foot, normal = wallPoint(cframe, size, 0, 6 * scale)
			local top = foot + Vector3.yAxis * Dressing.height("Vines") * scale * rng:NextNumber(0.9, 1)
			Dressing.place(parent, "Vines", CFrame.lookAlong(top, normal), scale)
		end
	end
	if roof and size.Y <= 70 and rng:NextNumber() < TUNING.mossChance * amount then
		local moss = Instance.new("Part")
		moss.Name = "Moss"
		moss.Anchored = true
		moss.CanCollide = false
		moss.CanQuery = false
		moss.CanTouch = false
		moss.CastShadow = false
		moss.Material = Enum.Material.Grass
		moss.Color = MOSS
		moss.Size = Vector3.new(size.X * rng:NextNumber(0.4, 0.8), 0.4, size.Z * rng:NextNumber(0.4, 0.8))
		local slack = (size - moss.Size) / 2
		moss.CFrame = cframe
			* CFrame.new(
				rng:NextNumber(-slack.X, slack.X),
				size.Y / 2 + 0.1,
				rng:NextNumber(-slack.Z, slack.Z)
			)
		moss.Parent = parent
	end
	for _ = 1, rng:NextInteger(0, math.floor(TUNING.greenery * amount + 0.5)) do
		Dressing.undergrowth(parent, (wallPoint(cframe, size, rng:NextNumber(0.5, 2), 4)))
	end
end

-- A bush, a grass clump or (now and then) a spore fungus cluster on the ground.
function Dressing.undergrowth(parent: Instance, position: Vector3)
	local prop = if rng:NextNumber() < TUNING.fungusChance
		then "Fungus"
		elseif rng:NextNumber() < 0.5 then "Bush"
		else "Grass"
	local pivot = CFrame.new(position) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0)
	Dressing.place(parent, prop, pivot, rng:NextNumber(0.8, 1.5))
end

-- Rubble and rebar heaps around the foot of a collapsed building.
function Dressing.ruin(parent: Instance, position: Vector3, radius: number)
	for _ = 1, TUNING.ruinRubble do
		local angle = rng:NextNumber(0, 2 * math.pi)
		local at = position
			+ Vector3.new(math.cos(angle), 0, math.sin(angle)) * radius * rng:NextNumber(0.6, 1)
		local prop = if rng:NextNumber() < 0.3 then "Rebar" else "Rubble"
		Dressing.place(parent, prop, CFrame.new(at) * CFrame.Angles(0, angle, 0), rng:NextNumber(1, 2))
	end
end

-- A street lamp at `position` with its arm reaching along `facing` (over the road);
-- some have fallen across it.
function Dressing.lamp(parent: Instance, position: Vector3, facing: Vector3)
	local pivot = CFrame.lookAlong(position, facing)
	if rng:NextNumber() < TUNING.fallenLampChance then
		pivot *= CFrame.Angles(-math.rad(rng:NextNumber(70, 84)), 0, 0)
	end
	Dressing.place(parent, "StreetLamp", pivot)
end

-- Kerbside clutter facing `facing`: a dumpster, a few barrels, or grass in the cracks.
function Dressing.clutter(
	parent: Instance,
	prop: "Dumpster" | "Barrels" | "Grass",
	position: Vector3,
	facing: Vector3
)
	if prop == "Barrels" then
		for _ = 1, rng:NextInteger(2, 4) do
			local at = position + Vector3.new(rng:NextNumber(-2.5, 2.5), 0, rng:NextNumber(-2.5, 2.5))
			Dressing.place(parent, "Barrel", CFrame.new(at) * CFrame.Angles(0, rng:NextNumber(0, math.pi), 0))
		end
	elseif prop == "Grass" then
		local pivot = CFrame.new(position) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0)
		Dressing.place(parent, "Grass", pivot, rng:NextNumber(0.8, 1.6))
	else
		Dressing.place(parent, prop, CFrame.lookAlong(position, facing))
	end
end

return Dressing
