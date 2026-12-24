--!strict
-- The Suburbs' places where something happened, or still does: the shop, the burned house and the buckets that
-- didn't save it, the squatters' yard, and the chop shop between the garages. Pure; part of Util/SuburbsPiece.

local Kit = require(script.Parent.Parent.Config.SuburbsKit)
local Zone = require(script.Parent.Parent.Config.SuburbsZone)
local Layout = require(script.Parent.ZoneLayout)
local Land = require(script.Parent.SuburbsLand)
local Rooms = require(script.Parent.SuburbsRooms)

export type Put = (piece: string, frame: CFrame, search: boolean?) -> ()

local SuburbsCamps = {}

local PIECES: { [string]: { string } } = {
	Shop = {
		"Shop_Front_01",
		"Shop_Right_01",
		"Shop_Left_01",
		"Shop_Back_01",
		"Shop_Base_01",
		"Shop_Roof_01",
		"Shop_Trim_01",
		"Shop_Trim_02",
		"Shop_Inside_01",
		"Shop_Counter_01",
		"Shop_Shelves_01",
		"Shop_Stop_01",
	},
	Burned = {
		"Burned_Front_01",
		"Burned_Back_01",
		"Burned_Back_02",
		"Burned_Left_01",
		"Burned_Left_02",
		"Burned_Stove_01",
		"Burned_Stack_01",
		"Burned_Base_01",
		"Burned_Inside_01",
		"Burned_Fallen_01",
		"Burned_Stop_01",
	},
}
SuburbsCamps.PIECES = table.freeze(PIECES)
SuburbsCamps.WAY_IN = Vector3.new(-11, 0, 0.75) -- the gap in the burned house's wall
local LANE_GAP = 10.5 -- studs from the middle of the lane to the first bucket

local function place(name: string): Vector2
	for _, poi in Zone.POIS do
		if poi.name == name then
			return poi.at
		end
	end
	for _, camp in Zone.CAMPS do
		if camp.name == name then
			return camp.at
		end
	end
	error(`the Suburbs have no {name}`)
end

-- The house the squatters live in, by its place in Land.HOUSES.
SuburbsCamps.SQUAT = (function(): number
	local at, best, near = place("Squat"), 0, math.huge
	for i, house in Land.HOUSES do
		local far = (Vector2.new(house.frame.X, house.frame.Z) - at).Magnitude
		if house.open and far < near then
			best, near = i, far
		end
	end
	return best
end)()

-- On the ground wherever that is, looking `way`.
local function stand(spot: Vector3, way: Vector3): CFrame
	return Land.flat(Vector2.new(spot.X, spot.Z), Land.height(spot.X, spot.Z), Vector2.new(way.X, way.Z))
end

-- A line of people passed these up from the lane, and dropped them where they stood.
local function buckets(put: Put, house: Land.House)
	local f = house.frame
	local off = Layout.toPath(Layout.path(house.lane).points, Vector2.new(f.X, f.Z))
	local from = Vector3.new(-3, 0, -(off - LANE_GAP))
	local corner = Vector3.new(-14.5, 0, -house.size.Y / 2 - 2)
	local to = SuburbsCamps.WAY_IN - Vector3.new(3.4, 0, 0)
	local random = Random.new(41)
	local middle = Kit.PIECES.Room_Bucket_01.middle
	for n = 0, 7 do
		local t = n / 7
		local at = f * (from * (1 - t) ^ 2 + corner * 2 * t * (1 - t) + to * t ^ 2)
		at += Vector3.new(random:NextNumber(-0.9, 0.9), 0, random:NextNumber(-0.9, 0.9))
		local ground = CFrame.new(at.X, Land.height(at.X, at.Z), at.Z)
			* CFrame.Angles(0, random:NextNumber(0, math.pi * 2), 0)
		if n == 2 or n == 6 then -- put down with care
			put("Room_Bucket_01", ground)
		else
			put(
				"Room_Bucket_01",
				ground * CFrame.new(0, 0.56, 0) * CFrame.Angles(math.rad(86), 0, 0) * CFrame.new(-middle)
			)
		end
	end
end

local function special(put: Put)
	for _, house in Land.SPECIAL do
		for _, piece in PIECES[house.kit] do
			put(piece, house.frame)
		end
		local things: { Rooms.Item } = if house.kit == "Shop" then Rooms.shop() else Rooms.burned()
		for _, item in things do
			put(item.piece, house.frame * item.frame, item.search)
		end
		if house.kit == "Burned" then
			buckets(put, house)
		end
	end
end

-- Washing on the porch side, wood being split behind the house, a white rag on the gate.
local function squat(put: Put, posts: { CFrame })
	local house = Land.HOUSES[SuburbsCamps.SQUAT]
	local f, s = house.frame, house.porch
	local w, d = house.size.X / 2, house.size.Y / 2
	put("Camp_Washing_01", stand(f * Vector3.new(s * (w + 14), 0, 4), f.RightVector))
	local block = stand(f * Vector3.new(s * (w + 4), 0, d + 7), f.LookVector)
	put("Camp_ChopBlock_01", block)
	put("Camp_Splits_01", block)
	put("Camp_Stack_01", stand(f * Vector3.new(s * (w - 3), 0, d + 6), f.LookVector))
	local best: CFrame?
	local near = math.huge
	for _, post in posts do
		local far = (post.Position - f * Vector3.new(s * (w + 9), 0, -d)).Magnitude
		if far < near then
			best, near = post, far
		end
	end
	if best then
		put("Camp_Rag_01", best * CFrame.new(0, 4.1, -0.36))
	end
end

-- The front of the shut garage nearest to `at`, along the row that looks `facing`; `skip` passes over the nearest.
local function shut(row: string, facing: number, at: Vector2, skip: number): CFrame
	local fronts: { { frame: CFrame, far: number } } = {}
	for _, cell in Layout.cells() do
		if cell.row == row and cell.facing == facing and not cell.open then
			local way = Vector2.new(0, facing)
			table.insert(fronts, {
				frame = Land.flat(cell.at + way * Zone.CELL.deep / 2, 0, way),
				far = math.abs(cell.at.X - at.X),
			})
		end
	end
	table.sort(fronts, function(a, b)
		return a.far < b.far
	end)
	return fronts[skip + 1].frame
end

-- A car being taken to bits in the alley: the engine out on the hoist, a lorry's canvas for a roof, a fire.
local function chop(put: Put)
	local at = place("Chop shop")
	local home = shut("Seventh", 1, at, 0)
	local function lay(piece: string, x: number, out: number, turn: number, up: number?, search: boolean?)
		put(piece, home * CFrame.new(x, up or 0, -out) * CFrame.Angles(0, math.rad(turn), 0), search)
	end
	lay("Camp_Tarp_01", 0, 0.3, 0)
	lay("Coop_Bench_01", -1.2, 0.9, 180)
	lay("Room_Lamp_01", -3.4, 1.8, 20, 4.1)
	lay("Room_Crate_01", 4.0, 1.4, 176, 0, true)
	lay("Camp_Bedroll_01", 2.6, 5.4, 84)
	lay("Camp_FireDrum_01", -1.4, 13.6, 30)
	lay("Camp_Coals_01", -1.4, 13.6, 30, 2.0)
	lay("Coop_Sofa_01", -1.0, 18.6, 186)
	lay("Room_Crate_01", 4.0, 13.2, 74)
	lay("Room_Crate_01", -6.4, 14.6, -62)
	lay("Coop_Bottles_01", 3.4, 17.2, 40)
	-- the car, its nose under the hoist
	lay("Wreck_Moskvich_01", 21.0, 17.0, 0, 0, true)
	lay("Camp_Hoist_01", 12.0, 17.0, -90)
	lay("Coop_Engine_01", 12.0, 17.0, 24, 2.7)
	lay("Coop_Drum_02", 14.6, 24.6, 70)
	lay("Yard_Tyre_01", 18.4, 11.4, 0)
	lay("Yard_Tyre_01", 18.5, 11.5, 50, 0.66)
	lay("Yard_Tyre_01", 23.8, 23.4, 110)
	put("Camp_CarParts_01", shut("Seventh", 1, at, 1) * CFrame.new(0, 0, -0.4))
	-- their sign, by the way in from each side
	for skip = 2, 3 do
		put("Camp_Hub_01", shut("Seventh", 1, at, skip) * CFrame.new(3.1, 8.5, -0.12))
	end
end

function SuburbsCamps.build(put: Put, posts: { CFrame })
	special(put)
	squat(put, posts)
	chop(put)
end

return table.freeze(SuburbsCamps)
