--!strict
-- A country halt from the zone kit (Config/ZoneKit), as { piece, frame } rows: a 140-stud platform on the
-- south side of a line that runs east to west, the old low platform across it, shelters, lamps, signs, the
-- ticket office and a plank crossing at the platform's east end. Pure: scripts/studio put it in a place.
-- The frame is on the middle of the line at the platform's middle, on top of the bank, looking north.

export type Row = { piece: string, frame: CFrame }

local HaltLayout = {}

HaltLayout.LONG = 140
HaltLayout.PLATFORM = 11.05 -- studs from the line to the middle of the platform
HaltLayout.OFFICE = Vector3.new(62, 0, 31) -- behind the platform's east end, its window to the lane
HaltLayout.CROSSING = 90

local SLABS = { 4, 5, 6, 3, 2, 1, 6, 2, 1, 5, 3, 6, 1, 3, 5, 2, 1, 6, 3, 5, 1, 2, 6, 5, 3, 1, 6, 4 }
local TRESTLES = { 1, 1, 2, 1, 2, 2, 1, 1, 1, 1, 2, 1, 2, 1 }
local FENCES = { 1, 2, 4, 1, 4, 3, 1 }
local TRACKS = { { 1, 0 }, { 2, 0 }, { 3, 180 }, { 4, 0 }, { 1, 180 }, { 3, 0 }, { 2, 180 }, { 4, 180 } }

-- 20-stud lengths of track down the middle of `origin`'s x, from one place on it to another.
function HaltLayout.track(origin: CFrame, from: number, to: number): { Row }
	local rows: { Row } = {}
	local n = 0
	for x = from + 10, to - 10, 20 do
		n += 1
		local kind = TRACKS[(n * 5) % #TRACKS + 1]
		table.insert(rows, {
			piece = `Halt_Track_0{kind[1]}`,
			frame = origin * CFrame.new(x, 0, 0) * CFrame.Angles(0, math.rad(kind[2]), 0),
		})
	end
	return rows
end

function HaltLayout.build(origin: CFrame): { Row }
	local rows: { Row } = {}
	local function put(piece: string, x: number, y: number, z: number, turn: number?)
		table.insert(rows, {
			piece = piece,
			frame = origin * CFrame.new(x, y, z) * CFrame.Angles(0, math.rad(turn or 0), 0),
		})
	end
	local half, mid = HaltLayout.LONG / 2, HaltLayout.PLATFORM
	for i, kind in SLABS do -- none quite level with the next
		put(`Halt_Slab_0{kind}`, -half + i * 5 - 2.5, 4.1 + ((i * 17) % 10) / 200, mid)
	end
	for i, kind in TRESTLES do
		put(`Halt_Trestle_0{kind}`, -half + i * 10 - 5, 0, mid, if i % 2 == 0 then 180 else 0)
	end
	for i, kind in FENCES do
		put(`Halt_Fence_0{kind}`, -half - 10 + i * 20, 4.8, 16.65)
	end
	for side = -1, 1, 2 do
		local x, turn = side * 77.36, if side == 1 then 270 else 90
		put("Halt_Steps_01", x, 0, 8.35, turn)
		put("Halt_Steps_01", x, 0, 13.45, turn)
		put("Halt_StairRail_01", x, 0, 5.7, turn)
		put("Halt_StairRail_01", x, 0, 16.1, turn)
	end
	-- the timber shelter, the tin one, and what stands between them
	put("Shelter_Wall_01", 25.5, 4.8, 15.8)
	put("Shelter_Wall_02", 18.5, 4.8, 15.8)
	put("Shelter_Side_01", 28.75, 4.8, 12.55, 90)
	put("Shelter_Side_01", 15.25, 4.8, 12.55, 270)
	put("Shelter_Roof_01", 26, 12.8, 12.45)
	put("Shelter_Roof_02", 18, 12.8, 12.45)
	put("Shelter_Bench_01", 22, 4.8, 14.75)
	put("Shelter_Box_Side_01", -40.425, 4.8, 13.28)
	put("Shelter_Box_Side_02", -51.575, 4.8, 13.28)
	put("Shelter_Box_Back_01", -46, 4.8, 15.604)
	put("Shelter_Box_Roof_01", -46, 12.304, 12.9)
	put("Shelter_Bench_02", -46, 4.8, 14.3)
	put("Mark_Train_Ahead_01", -52.055, 9.4, 13.28, 90)
	put("Halt_Board_01", -4, 4.8, 15.65)
	for _, x in { -20, 48 } do
		put("Halt_Lamp_01", x, 0, 18.45)
		put("Halt_Lamp_Bulb", x, 16.8, 15.25)
	end
	put("Halt_KmPost_01", -34, 0, -9.5)
	-- the low platform nobody stops at now, a tiled bus shelter on its back
	for i = 1, 3 do
		put(`Halt_Low_0{i}`, i * 20, 0, -9.05, 180)
	end
	put("Halt_LowBack_01", 30, 0, -17.05, 180)
	put("Halt_LowRamp_01", 70, 0, -9.05, 180)
	put("Halt_DoorSteps_01", 25, 1.6, -5.1, 180)
	put("Halt_DoorSteps_01", 55, 1.6, -5.1, 180)
	put("Shelter_Tile_Back_01", 31.3, 1.6, -20, 180)
	put("Shelter_Tile_Side_01", 24.64, 1.6, -14.6, 180)
	put("Shelter_Tile_Side_02", 36.88, 1.6, -14.6, 180)
	put("Shelter_Tile_Roof_01", 31.3, 1.6, -14.6, 180)
	put("Shelter_Bench_01", 31.3, 1.6, -18.9, 180)
	-- the ticket office, signed on the two sides you come from
	local o = HaltLayout.OFFICE
	put("Halt_Kassa_01", o.X, o.Y, o.Z)
	put("Halt_KassaRoof_01", o.X, o.Y, o.Z)
	put("Mark_Train_Ahead_02", o.X, o.Y + 5.6, o.Z + 4.196, 180)
	put("Mark_Train_Right_02", o.X + 5.125, o.Y + 5.4, o.Z, 270)
	-- planks between the rails where the lane goes over, three widths of them
	for i = -1, 1 do
		put(if i == 0 then "Halt_Crossing_02" else "Halt_Crossing_01", HaltLayout.CROSSING + i * 5.2, 0, 0)
	end
	return rows
end

return table.freeze(HaltLayout)
