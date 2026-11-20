--!strict
-- The modelled city buildings (assets/blender/scripts/build_city_buildings.py,
-- ReplicatedStorage.Assets.CityBuildings): brick walk-ups and concrete office blocks built by the
-- benchmark street's own code, put on the street-grid lots instead of a box with panels. City
-- picks the one that fits a lot and comes nearest the height it rolled.
--
-- Their ground floors can be walked into: the building stands on its own colliders
-- (Config/CityBuildingsLayout COLLIDERS: walls open at the doors, the storeys over the ground
-- floor, partitions, stairs, furniture), with search spots on its furniture. The invisible body it
-- returns is only "the box" the roof dressing, ladders, ivy and skybridges measure from. A building
-- placed sealed (tilted into its rubble) collides as that one box instead.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CityLayout = require(ReplicatedStorage.Shared.Config.CityBuildingsLayout)
local DistrictLayout = require(ReplicatedStorage.Shared.Config.DistrictLayout)
local MilitaryLayout = require(ReplicatedStorage.Shared.Config.MilitaryLayout)

-- The two kits' layouts as one (assets/blender/scripts/build_city_buildings.py and
-- build_district.py): which kit a building comes from is remembered by name.
local KIT_OF: { [string]: string } = {}
local Layout = {
	BUILDINGS = {} :: { [string]: { size: Vector3 } },
	COLLIDERS = {} :: { any },
	LOOT = {} :: { any },
	ENTRANCES = {} :: { any },
}
for kitName, source_ in
	{ CityBuildings = CityLayout, District = DistrictLayout, Military = MilitaryLayout } :: { [string]: any }
do
	for name, info in source_.BUILDINGS do
		Layout.BUILDINGS[name] = info
		KIT_OF[name] = kitName
	end
	for _, list in { "COLLIDERS", "LOOT", "ENTRANCES" } do
		for _, entry in source_[list] do
			table.insert(Layout[list], entry)
		end
	end
end

-- The district kit's buildings, by the city style that gets them (towers in the Financial
-- Ruins, the warehouse in the Industrial estate, the port and the rail yard). Everywhere else,
-- and where none fits, the city kit's walk-ups and offices.
local STYLE_KIT: { [string]: { string } } = {
	Financial = { "TowerGlassA", "TowerGlassB", "TowerGlassA" },
	Industrial = { "Warehouse" },
	Port = { "Warehouse" },
	RailYard = { "Warehouse" },
	-- the Contested Zone: barracks and command posts (build_military.py) on half its lots; "" falls
	-- through to the city kit
	Contested = { "Barracks", "CommandPost", "Barracks", "", "", "" },
}

local Buildings = {}

local FIT = 1.06 -- how far a building may overhang its lot (studs per stud of lot)

-- Search spot kinds (Layout LOOT): the loot table and the prompt's name.
local SEARCH: { [string]: { table: string, label: string } } = {
	fridge = { table = "House", label = "Fridge" },
	cupboards = { table = "House", label = "Cupboards" },
	cabinet = { table = "House", label = "Cabinet" },
	shelves = { table = "House", label = "Shelves" },
	boxes = { table = "House", label = "Boxes" },
	camp = { table = "House", label = "Belongings" },
	drawers = { table = "HouseWardrobe", label = "Drawers" },
	wardrobe = { table = "HouseWardrobe", label = "Wardrobe" },
	cabinet_bath = { table = "HouseMedicine", label = "Bathroom Cabinet" },
	counter = { table = "Shop", label = "Counter" },
	shop_shelves = { table = "Shop", label = "Shelves" },
	vending = { table = "Shop", label = "Vending Machine" },
	desk = { table = "Office", label = "Desk" },
	filing = { table = "Office", label = "Filing Cabinet" },
	crate = { table = "Crate", label = "Crate" },
	footlocker = { table = "Crate", label = "Footlocker" },
	armslocker = { table = "Crate", label = "Arms Locker" },
}

-- Inside colours, one pick per building, so the same model doesn't repeat itself street to street.
local PALETTE: { [string]: { Color3 } } = {
	WallA = {
		Color3.fromRGB(126, 128, 112),
		Color3.fromRGB(146, 132, 120),
		Color3.fromRGB(112, 124, 128),
		Color3.fromRGB(150, 140, 112),
		Color3.fromRGB(120, 108, 100),
	},
	Floor = { Color3.fromRGB(112, 88, 66), Color3.fromRGB(92, 72, 56), Color3.fromRGB(128, 104, 78) },
}

type Collider = { position: Vector3, size: Vector3, pitch: number?, yaw: number? }
type Spot = { kind: string, position: Vector3, facing: Vector3, size: Vector2 }

-- The layout's lists by building, built once.
local colliders: { [string]: { Collider } } = {}
local spots: { [string]: { Spot } } = {}
local entrances: { [string]: { { position: Vector3, radius: number } } } = {}
for _, entry in Layout.COLLIDERS do
	local list = colliders[entry.asset] or {}
	colliders[entry.asset] = list
	table.insert(list, { position = entry.position, size = entry.size, pitch = entry.pitch, yaw = entry.yaw })
end
for _, entry in Layout.LOOT do
	local list = spots[entry.asset] or {}
	spots[entry.asset] = list
	table.insert(
		list,
		{ kind = entry.kind, position = entry.position, facing = entry.facing, size = entry.size }
	)
end
for _, entry in Layout.ENTRANCES do
	local list = entrances[entry.asset] or {}
	entrances[entry.asset] = list
	table.insert(list, { position = entry.position, radius = entry.radius })
end

local function source(kitName: string?): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	return assets and assets:FindFirstChild(kitName or "CityBuildings")
end

-- Does this city style get buildings from the district kit (and is it in the place)?
function Buildings.hasStyle(styleName: string): boolean
	local list = STYLE_KIT[styleName]
	if list == nil then
		return false
	end
	for _, name in list do
		if KIT_OF[name] and source(KIT_OF[name]) then
			return true
		end
	end
	return false
end

function Buildings.ready(): boolean
	local kit = source()
	return kit ~= nil and #kit:GetChildren() > 0
end

-- The building that fits a `side` x `depth` lot and comes nearest `height`, or nil if none fits.
function Buildings.pick(side: number, depth: number, height: number, rng: Random, styleName: string?): string?
	local styled = if styleName then STYLE_KIT[styleName] else nil
	if styled then
		-- the district's own type when one fits the lot (and its kit is in the place)
		local name = styled[rng:NextInteger(1, #styled)]
		local info = Layout.BUILDINGS[name]
		if info and source(KIT_OF[name]) and info.size.X <= side * FIT and info.size.Z <= depth * FIT then
			return name
		end
	end
	local best: string? = nil
	local bestScore = math.huge
	for name, info in Layout.BUILDINGS do
		if KIT_OF[name] ~= "CityBuildings" then
			continue
		end
		local size = info.size
		if size.X <= side * FIT and size.Z <= depth * FIT then
			-- nearest height first; a bigger footprint wins a near tie, a little noise breaks the rest
			local score = math.abs(size.Y - height) - (size.X + size.Z) * 0.05 + rng:NextNumber(0, 6)
			if score < bestScore then
				best = name
				bestScore = score
			end
		end
	end
	return best
end

local function part(parent: Instance, name: string, size: Vector3, at: CFrame): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Transparency = 1
	p.CastShadow = false
	p.CanTouch = false
	p.Size = size
	p.CFrame = at
	p.Parent = parent
	return p
end

-- An invisible spot in front of a piece of furniture, tagged so LootService gives it a Search
-- prompt; its front faces into the room, where the loot drops.
local function searchSpot(parent: Instance, spot: Spot, frame: CFrame)
	local search = SEARCH[spot.kind]
	if search == nil then
		return
	end
	local position = frame * spot.position
	local p = part(parent, "SearchSpot", Vector3.new(spot.size.X, spot.size.Y, 0.2), CFrame.identity)
	p.CanCollide = false
	p.CanQuery = false
	p.CFrame = CFrame.lookAt(position, position + frame:VectorToWorldSpace(spot.facing))
	p:SetAttribute("LootTable", search.table)
	p:SetAttribute("ObjectText", search.label)
	p:SetAttribute("NeedsSight", true)
	p:AddTag("LootCrate")
end

local function paint(model: Model, frame: CFrame)
	local rng = Random.new(math.floor(frame.Position.X * 7 + frame.Position.Z * 3))
	local picks: { [string]: Color3 } = {}
	for key, list in PALETTE do
		picks[key] = list[rng:NextInteger(1, #list)]
	end
	for _, piece in model:GetChildren() do
		if piece:IsA("MeshPart") then
			local color = picks[piece.Name]
			if color then
				piece.Color = color
			end
		end
	end
end

-- The terrain under a walk-in building stops being grass, so the client's ground cover
-- (FoliageController, which grows on grass) never comes up through its floors. The frame is turned
-- by a multiple of 90 degrees, so the footprint stays square to the terrain grid.
local GROWS = { Enum.Material.Grass, Enum.Material.LeafyGrass, Enum.Material.Mud }
local function clearGround(frame: CFrame, size: Vector3)
	local hx, hz = math.max(size.X / 2 - 4, 1), math.max(size.Z / 2 - 4, 1)
	local a = frame * Vector3.new(-hx, -8, -hz)
	local b = frame * Vector3.new(hx, 4, hz)
	local region = Region3.new(a:Min(b), a:Max(b)):ExpandToGrid(4)
	for _, material in GROWS do
		workspace.Terrain:ReplaceMaterial(region, 4, material, Enum.Material.Ground)
	end
end

-- Places building `name` on its lot, front to the frame's -Z, and returns its body (the box it
-- fills). `sealed`: no way in, the body collides (a building gone over into its rubble).
function Buildings.place(parent: Instance, name: string, frame: CFrame, sealed: boolean?): BasePart?
	local kit = source(KIT_OF[name])
	local template = kit and kit:FindFirstChild(name)
	local info = Layout.BUILDINGS[name]
	if template == nil or not template:IsA("Model") or info == nil then
		return nil
	end
	local model = template:Clone()
	model.Name = "CityBuilding"
	model:SetAttribute("Kind", name)
	model:PivotTo(frame)
	paint(model, frame)
	local body = part(model, "Building", info.size, frame * CFrame.new(0, info.size.Y / 2, 0))
	if not sealed and colliders[name] then
		body.CanCollide = false
		body.CanQuery = false
		for _, entry in colliders[name] do
			part(
				model,
				"Collider",
				entry.size,
				frame
					* CFrame.new(entry.position)
					* CFrame.Angles(0, entry.yaw or 0, 0)
					* CFrame.Angles(entry.pitch or 0, 0, 0)
			)
		end
		local list: { Spot } = spots[name] or {}
		for _, spot in list do
			searchSpot(model, spot, frame)
		end
		clearGround(frame, info.size)
	end
	model.Parent = parent
	return body
end

-- Where the ways into a placed building are, in the world (for keeping dressing off them).
function Buildings.entrances(body: BasePart): { { position: Vector3, radius: number } }
	local model = body.Parent
	local name = model and model:GetAttribute("Kind")
	local list = if type(name) == "string" then entrances[name] else nil
	if list == nil then
		return {}
	end
	local frame = body.CFrame * CFrame.new(0, -body.Size.Y / 2, 0)
	local out = {}
	for _, entry in list do
		table.insert(out, { position = frame * entry.position, radius = entry.radius })
	end
	return out
end

return Buildings
