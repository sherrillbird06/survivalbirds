--!strict
-- One area of the world per place (Config/Areas): the whole world is built as it always was, then
-- cut down to the area and its borders closed off, so every district looks exactly as before.
--   cropTo  removes what was built outside the area (Areas.keeps) and the terrain past a wider
--           margin, so the ground runs on into the fog instead of ending at the wall
--   close   along each border the area shares with another one: a broken rock ridge you can't
--           climb, with a wall on its crest from below the metro to the sky

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local breathe = require(script.Parent.Breathe)

local TERRAIN_MARGIN = 600 -- studs of ground kept past a border, for the view
local BIG_MODEL = 400 -- a model wider than this is judged piece by piece, not by its pivot
local CHUNK = 1024 -- terrain is cleared in blocks this wide
local LOW, HIGH = -260, 520 -- the height terrain and walls span (the metro floor is at -64)
local PIECE = 2000 -- a part is at most 2,048 studs long: a border's wall and ridge go in pieces
local RIDGE_REACH = 100 -- studs in from a border the ridge's rock can heap (core 60, boulders to 96)

local Edges = {}

-- Whether any of a part reaches into the kept ground: its middle, or (for a long part such as a road)
-- points along its length no further apart than a big model is wide.
local function reaches(part: BasePart, keep: (Vector3) -> boolean): boolean
	if keep(part.Position) then
		return true
	end
	local size = part.Size
	local axis = if size.X >= size.Z then part.CFrame.RightVector else part.CFrame.LookVector
	local half = math.max(size.X, size.Z) / 2
	if half <= BIG_MODEL / 2 then
		return false
	end
	local steps = math.ceil(half / (BIG_MODEL / 2))
	for i = 1, steps do
		local d = half * i / steps
		if keep(part.Position + axis * d) or keep(part.Position - axis * d) then
			return true
		end
	end
	return false
end

-- Removes what lies outside `keep` from `container`: folders by their contents, big models piece by
-- piece, the rest by where they stand; a long part stays if any of it reaches in.
local function crop(container: Instance, keep: (Vector3) -> boolean)
	for _, child in container:GetChildren() do
		breathe()
		if child:IsA("Folder") then
			crop(child, keep)
			if #child:GetChildren() == 0 then
				child:Destroy()
			end
		elseif child:IsA("Model") then
			local size = child:GetExtentsSize()
			if math.max(size.X, size.Z) > BIG_MODEL then
				crop(child, keep)
			elseif not keep(child:GetPivot().Position) then
				child:Destroy()
			end
		elseif child:IsA("BasePart") then
			if not reaches(child, keep) then
				child:Destroy()
			end
		end
	end
end

local function clearTerrain(x0: number, z0: number, x1: number, z1: number)
	local terrain = Workspace.Terrain
	local x = x0
	while x < x1 do
		local z = z0
		local w = math.min(CHUNK, x1 - x)
		while z < z1 do
			breathe()
			local d = math.min(CHUNK, z1 - z)
			terrain:FillBlock(
				CFrame.new(x + w / 2, (LOW + HIGH) / 2, z + d / 2),
				Vector3.new(w, HIGH - LOW, d),
				Enum.Material.Air
			)
			z += d
		end
		x += w
	end
end

Edges.crop = crop

-- Cuts the built world (Workspace.Map, Workspace.MapZones and the terrain) down to `area`.
function Edges.cropTo(area: Areas.AreaId, map: Instance, zones: Instance)
	local keep = Areas.keeps(area)
	crop(map, keep)
	crop(zones, keep)
	local rect = Areas.LIST[area].rect
	if rect == nil then
		return
	end
	local edge = Map.HALF + 512
	local m = TERRAIN_MARGIN
	local x0, x1, z0, z1 = rect.x0 - m, rect.x1 + m, rect.z0 - m, rect.z1 + m
	if x0 > -edge then
		clearTerrain(-edge, -edge, x0, edge)
	end
	if x1 < edge then
		clearTerrain(x1, -edge, edge, edge)
	end
	if z0 > -edge then
		clearTerrain(math.max(x0, -edge), -edge, math.min(x1, edge), z0)
	end
	if z1 < edge then
		clearTerrain(math.max(x0, -edge), z1, math.min(x1, edge), edge)
	end
end

-- The sides of `area` that meet another area (not the world's own edge), as segments along X or Z.
export type Border = { axis: "X" | "Z", at: number, from: number, to: number, inward: number }
function Edges.borders(area: Areas.AreaId): { Border }
	local rect = Areas.LIST[area].rect
	if rect == nil then
		return {}
	end
	local out: { Border } = {}
	local half = Map.HALF
	if rect.x0 > -half then
		table.insert(out, { axis = "X", at = rect.x0, from = rect.z0, to = rect.z1, inward = 1 })
	end
	if rect.x1 < half then
		table.insert(out, { axis = "X", at = rect.x1, from = rect.z0, to = rect.z1, inward = -1 })
	end
	if rect.z0 > -half then
		table.insert(out, { axis = "Z", at = rect.z0, from = rect.x0, to = rect.x1, inward = 1 })
	end
	if rect.z1 < half then
		table.insert(out, { axis = "Z", at = rect.z1, from = rect.x0, to = rect.x1, inward = -1 })
	end
	return out
end

-- Whether a point lies under `area`'s border ridge: within its reach inside a border it shares.
function Edges.underRidge(area: Areas.AreaId): (position: Vector3) -> boolean
	local borders = Edges.borders(area)
	return function(position: Vector3): boolean
		for _, border in borders do
			local across = if border.axis == "X" then position.X else position.Z
			local along = if border.axis == "X" then position.Z else position.X
			local depth = (across - border.at) * border.inward
			if depth >= 0 and depth <= RIDGE_REACH and along >= border.from and along <= border.to then
				return true
			end
		end
		return false
	end
end

-- A border's length cut into pieces no longer than a part can be, end to end.
function Edges.pieces(from: number, to: number): { { number } }
	local out = {}
	local at = from
	while at < to do
		local stop = math.min(at + PIECE, to)
		table.insert(out, { at, stop })
		at = stop
	end
	return out
end

-- Closes every border `area` shares with another area: a ridge of broken rock and, on its crest,
-- a wall nobody sees (Collider) that runs from under the metro to the sky.
function Edges.close(area: Areas.AreaId, parent: Instance, rng: Random)
	local terrain = Workspace.Terrain
	for _, border in Edges.borders(area) do
		local along = border.to - border.from
		local function point(t: number, depth: number): Vector3
			local s = border.from + t
			local d = border.at + border.inward * depth
			return if border.axis == "X" then Vector3.new(d, 0, s) else Vector3.new(s, 0, d)
		end
		-- the ridge: a solid rock core with boulders heaped along it, and on its crest a wall nobody
		-- sees, both in pieces a part (and a terrain block) can hold
		for _, piece in Edges.pieces(0, along) do
			local length = piece[2] - piece[1]
			local mid = point((piece[1] + piece[2]) / 2, 30)
			local size = if border.axis == "X"
				then Vector3.new(60, 90, length)
				else Vector3.new(length, 90, 60)
			terrain:FillBlock(CFrame.new(mid + Vector3.new(0, 15, 0)), size, Enum.Material.Rock)
			local wall = Instance.new("Part")
			wall.Name = "Collider"
			wall.Anchored = true
			wall.Transparency = 1
			wall.CanQuery = false
			wall.CanTouch = false
			wall.CastShadow = false
			wall.Size = if border.axis == "X"
				then Vector3.new(8, HIGH - LOW, length)
				else Vector3.new(length, HIGH - LOW, 8)
			wall.Position = Vector3.new(mid.X, (LOW + HIGH) / 2, mid.Z)
			wall.Parent = parent
		end
		local t = 0
		while t < along do
			local at = point(t, 30 + rng:NextNumber(-20, 20))
			terrain:FillBall(
				at + Vector3.new(0, rng:NextNumber(30, 70), 0),
				rng:NextNumber(28, 46),
				Enum.Material.Rock
			)
			t += rng:NextNumber(40, 70)
		end
	end
end

return Edges
