--!strict
-- Prints what lies where in the Suburbs piece and how high (Util/SuburbsLand), for Blender to sculpt its ground
-- from. Needed again only when a path, a house or the height of the land changes.
-- Run in Edit, then keep the "GRD|" lines of Studio's log file as assets/blender/ground_tables/suburbs_ground.txt.gz and
-- run assets/blender/scripts/sculpt_suburbs_ground.py.
-- Workspace attribute GroundRows ("from,to", default all) prints only those rows of the heights and grounds, because
-- the whole zone takes longer than one call may.
--   GRD|HEAD|x0,z0,x1,z1,step,height step
--   GRD|N|z|part|...|   runs of one ground: a letter (A is the first of NAMES, small when wet) and how many spots
--   GRD|H|z|part|...|   two characters a spot: (height + 20) * 100 in base 90, from "#"
--   GRD|BED|x,z,way x,way z,wide,long        old vegetable beds, and the furrows' pitch as BEDS|pitch
--   GRD|FIELD|x0,z0,x1,z1,way x,way z        ploughed fields

local ServerStorage = game:GetService("ServerStorage")

-- a copy, so that an edited module is read afresh
local left = ServerStorage:FindFirstChild("TmpShared") -- from a run that failed
if left then
	left:Destroy()
end
local shared = game:GetService("ReplicatedStorage").Shared:Clone()
shared.Name = "TmpShared"
shared.Parent = ServerStorage
local Piece = require(shared.Util.SuburbsLand) :: any
local Palette = require(shared.Config.TerrainPalette) :: any
local Zone = require(shared.Config.SuburbsZone) :: any

local LINE = 900 -- characters Studio's log keeps whole
local code: { [string]: number } = {}
for i, ground in Palette.GROUNDS do
	code[ground.name] = i
end

local lines = 0
local function put(kind: string, z: number, text: string)
	for i = 1, #text, LINE do
		print(`GRD|{kind}|{z}|{(i - 1) // LINE}|{string.sub(text, i, i + LINE - 1)}|`)
		lines += 1
	end
end

local STEP, RISE = 1, 2
local low, high = Zone.LOW, Zone.HIGH
local from, to = low.Y, high.Y
local rows = workspace:GetAttribute("GroundRows")
if rows then
	local a, b = string.match(rows, "^(.-),(.-)$")
	from, to = tonumber(a) :: number, tonumber(b) :: number
end
if from == low.Y then
	print(`GRD|HEAD|{low.X},{low.Y},{high.X},{high.Y},{STEP},{RISE}`)
	print(`GRD|BEDS|{Piece.BED_PITCH}`)
	for _, bed in Piece.BEDS do
		print(`GRD|BED|{bed.at.X},{bed.at.Y},{bed.way.X},{bed.way.Y},{bed.size.X},{bed.size.Y}`)
	end
	for _, field in Piece.FIELDS do
		print(
			`GRD|FIELD|{field.low.X},{field.low.Y},{field.high.X},{field.high.Y},{field.way.X},{field.way.Y}`
		)
	end
end
for z = from, to, STEP do
	local row, last, run = {}, nil, 0
	for x = low.X, high.X, STEP do
		local name, wet = Piece.ground(x, z)
		local letter = string.char((if wet then 96 else 64) + code[name])
		if letter ~= last then
			if last then
				table.insert(row, last .. run)
			end
			last, run = letter, 0
		end
		run += 1
	end
	table.insert(row, `{last}{run}`)
	put("N", z, table.concat(row))
	if (z - low.Y) % RISE == 0 then
		local tall = {}
		for x = low.X, high.X, RISE do
			local v = math.clamp(math.round((Piece.height(x, z) + 20) * 100), 0, 8099)
			table.insert(tall, string.char(35 + v // 90, 35 + v % 90))
		end
		put("H", z, table.concat(tall))
	end
	if z % 4 == 0 then
		task.wait()
	end
end
shared:Destroy()
return `rows {from} to {to}: {lines} lines`
