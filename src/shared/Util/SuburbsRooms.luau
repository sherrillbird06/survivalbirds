--!strict
-- What stands in each room of the Suburbs' log houses and open garages, and how it was left. Pure: frames
-- are from the middle of the house's foot (or a garage's doorway), looking out of the front. Each house
-- has one of three stories, told only by what is there and what isn't: a family that packed and left, one
-- that shut itself in, and a house picked over since.

local Kit = require(script.Parent.Parent.Config.SuburbsKit)

export type Item = { piece: string, frame: CFrame, room: string, search: boolean? }

local SuburbsRooms = {}

SuburbsRooms.FLOOR = 3.7
SuburbsRooms.LIVING = 21.5 -- studs from the front wall to the cross wall
SuburbsRooms.STORIES = table.freeze({ "Packed", "ShutIn", "PickedOver" })
local WALL = 0.5 -- from a wall's middle to its face

-- A list, and a way to stand a piece in it by the middle of its back edge and its lowest point.
local function room(floor: number)
	local items: { Item } = {}
	local name = ""
	local list = {}
	function list.enter(which: string)
		name = which
	end
	function list.put(
		piece: string,
		x: number,
		z: number,
		turn: number,
		up: number?,
		search: boolean?,
		lean: CFrame?
	)
		local size, middle = Kit.PIECES[piece].size, Kit.PIECES[piece].middle
		local back = CFrame.new(-middle.X, size.Y / 2 - middle.Y, -middle.Z - size.Z / 2)
		table.insert(items, {
			piece = piece,
			frame = CFrame.new(x, floor + (up or 0), z)
				* CFrame.Angles(0, math.rad(turn), 0)
				* (lean or CFrame.identity)
				* back,
			room = name,
			search = search,
		})
	end
	return list, items
end

-- A house `size` across and deep with its porch on side `s` (1 is the right as it looks out).
function SuburbsRooms.plan(size: Vector2, s: number, seed: number, open: boolean, squat: boolean?): { Item }
	if not open then
		return {} -- nobody gets in, and the windows are too dirty to see through
	end
	local story = if squat then "Squat" else SuburbsRooms.STORIES[seed % 3 + 1]
	local list, items = room(SuburbsRooms.FLOOR)
	local put, random = list.put, Random.new(seed * 97)
	local hx, front = size.X / 2 - WALL, -size.Y / 2 + WALL
	local cross = -size.Y / 2 + SuburbsRooms.LIVING
	local rear = size.Y / 2 - WALL
	local function side(u: number): number -- studs from the front corner, along a side wall
		return -size.Y / 2 + u
	end

	list.enter("living")
	local wall = cross - WALL
	put("Room_Stove_01", s * 4.1, wall, 0)
	put("Room_Pots_01", s * 4.1 - 2.2, wall - 1.6, 20, 4.9)
	put("Room_Boots_01", s * 4.1 + 2.6, wall - 7.4, -14)
	put("Room_Kindling_01", s * 9.3, wall - 1.2, 90 * s)
	put("Room_Bucket_01", s * 0.2, wall - 7.6, 40)
	put("Room_Shelf_01", -s * 2.3, wall, 0, 4.7)
	put("Room_Icon_01", -s * (hx - 1.45), front, 180, 4.9)
	put("Room_Clock_01", s * hx, side(10.4), 90 * s, 3.4)
	put("Room_Wardrobe_01", -s * hx, side(10.4), -90 * s, 0, true)
	put("Room_Commode_01", s * 3.2, front, 180, 0, true)
	put("Room_Radio_01", s * 3.4, front + 0.3, 174, 3.22)
	put("Room_Runner_01", -s * (size.X / 2 - 4.6), wall - 0.6, 3, 0.02)
	put("Room_Kilim_01", s * (hx - 6.4), side(9.4), -4, 0.02)
	put("Room_Glass_01", s * size.X * 0.29, front + 2.6, 35, 0.02)
	if story == "Packed" then
		put("Room_Table_01", -s * (hx - 4.6), front + 1.7, 180)
		put("Room_Bench_01", -s * (hx - 4.6), front, 180)
		put("Room_Chair_01", -s * (hx - 6.6), front + 8.0, 12)
		put("Room_Chair_01", -s * (hx - 3.0), front + 7.6, -20)
		put("Room_Samovar_01", -s * (hx - 3.4), front + 2.6, 150, 2.8)
		put("Room_Plates_01", -s * (hx - 6.0), front + 2.8, 190, 2.8)
		put("Room_Bed_01", s * (hx - 1.8), front, 180)
		put("Room_Suitcase_01", s * (hx - 1.7), front + 3.0, 176, 2.1, true) -- open on the bed, half full
		put("Room_Suitcase_01", -s * (hx - 7.4), wall - 3.4, 64) -- the one that wouldn't fit
		put("Room_Chest_01", s * hx, side(10.6), 90 * s)
		put("Room_Books_01", s * 2.2, front + 0.5, 200, 3.22)
		put("Room_Lamp_01", -s * (hx - 5.0), front + 4.0, 0, 2.8)
	elseif story == "ShutIn" then
		-- the table is up against the front windows with a crate on it, the bed dragged to the stove
		put("Room_Table_02", -s * (hx - 4.4), front + 0.2, 178)
		put("Room_Crate_01", -s * (hx - 5.6), front + 0.5, 171, 2.8, true)
		put("Room_Bench_01", -s * hx, side(16.9), -90 * s)
		put("Room_Photos_01", s * 3.2, front, 180, 5.0)
		put("Room_Bed_01", s * 5.6, wall - 9.2, 90 * s + 3)
		for n = 0, 3 do -- what they ate, lined up as it ran out
			put("Room_Jars_01", s * (hx - 0.4), side(1.6 + n * 2.6), 90 * s + random:NextNumber(-8, 8))
		end
		put("Room_Plates_01", s * 1.0, wall - 12.4, 40)
		put("Room_Lamp_01", s * 2.4, front + 0.4, 0, 3.22)
		put("Room_Chair_01", -s * 1.2, front + 3.4, 170) -- turned to the window
		put("Room_Bucket_01", -s * (hx - 1.0), front + 6.4, 10)
		put("Room_Books_01", -s * 2.6, front + 3.4, 60)
	elseif story == "Squat" then
		-- three sleep here, close to a stove that is still warm; what they eat is on the table
		put("Camp_Bedroll_01", s * (hx - 1.6), front + 0.9, 178)
		put("Camp_Bedroll_01", s * (hx - 5.0), front + 3.2, 171)
		put("Camp_Bedroll_01", s * 7.0, wall - 9.0, 90 * s + 4)
		put("Room_Table_02", -s * (hx - 4.4), front + 0.2, 178)
		put("Room_Plates_01", -s * (hx - 6.0), front + 1.0, 190, 2.8)
		put("Room_Jars_01", -s * (hx - 3.2), front + 0.6, 176, 2.8)
		put("Room_Lamp_01", -s * (hx - 4.6), front + 1.6, 0, 2.8)
		put("Room_Chair_01", -s * (hx - 4.4), front + 5.4, 8)
		put("Room_Crate_01", -s * hx, side(17.6), -90 * s, 0, true)
		put("Room_Kindling_01", s * 9.2, wall - 3.2, 84 * s)
	else
		put("Room_Table_02", -s * (hx - 4.6), front + 1.9, 172)
		put("Room_Bench_01", -s * (hx - 5.0), front + 7.4, 164)
		-- a chair on its back, another on its side
		put("Room_Chair_01", -s * 0.6, front + 8.6, 38, 0.2, false, CFrame.Angles(math.rad(88), 0, 0))
		put("Room_Chair_01", s * (hx - 5.6), side(13.2), 100, 0.7, false, CFrame.Angles(0, 0, math.rad(86)))
		put("Room_Bed_01", s * (hx - 2.2), front + 0.6, 171)
		put("Room_Chest_01", s * (hx - 2.6), side(11.4), 118, 0, true)
		put("Room_Plates_01", -s * (hx - 6.8), front + 7.2, 80)
		put("Room_Photos_01", s * 3.2, front, 180, 5.0)
		put("Room_Books_01", -s * 3.8, front + 11.0, 130)
		put("Room_Jars_01", -s * (hx - 3.6), front + 2.6, 180, 2.8)
		put("Room_Suitcase_01", -s * 2.2, side(14.8), 208)
		put("Room_Board_01", s * 1.2, front + 6.4, 63, 0.03)
	end

	list.enter("entry")
	local face = cross + WALL
	put("Room_Coats_01", s * 1.6, face, 180, 3.2)
	put("Room_Boots_01", s * 0.6, face + 0.2, 176)
	put("Room_Boots_01", s * 2.9, face + 0.3, 160)
	put("Room_Bench_01", s * 0.2, rear, 0)
	put("Room_Bucket_01", s * 2.8, rear - 0.2, 15, 1.62)
	put("Room_Bucket_01", s * 5.4, rear - 0.6, 50)
	put("Room_Chest_01", s * (hx - 2.4), rear, 0, 0, true)
	put("Room_Carpet_01", s * 0.4, rear, 0, 3.4)
	put("Room_Crate_01", -s * (hx - 1.6), rear, 3)
	put("Room_Crate_01", -s * (hx - 1.5), rear - 0.1, -7, 1.66)
	put("Room_Jars_01", -s * (hx - 1.6), rear - 0.5, 0, 3.32)
	put("Room_Jars_01", s * (hx - 2.6), rear - 0.4, 6, 2.04)
	put("Room_Shelf_01", -s * hx, rear - 5.4, -90 * s, 4.6)
	put("Room_Kindling_01", -s * (hx - 0.4), rear - 4.6, -90 * s)
	put("Room_Kindling_01", -s * (hx - 0.6), rear - 6.7, -80 * s)
	put("Room_Pots_01", -s * 2.4, rear - 0.3, 12, 1.62)
	put("Room_Lamp_01", -s * 0.8, rear - 0.5, 0, 1.62)
	if story == "PickedOver" then
		put("Room_Board_01", s * 2.0, rear - 5.0, 24, 0.03)
		put("Room_Suitcase_01", -s * 1.8, rear - 3.2, 150, 0, true)
	end
	return items
end

-- The village shop: behind the counter and in the store, what nobody got to.
function SuburbsRooms.shop(): { Item }
	local list, items = room(1.4)
	local put = list.put
	list.enter("hall")
	put("Room_Crate_01", -3.0, 3.9, 3, 0, true)
	put("Coop_Fridge_01", 10.4, -8.6, 90)
	put("Room_Board_01", 2.0, -8.0, 38, 0.03)
	list.enter("store")
	put("Room_Crate_01", 3.6, 4.7, 176, 0, true)
	put("Room_Crate_01", 8.6, 4.7, 184)
	put("Room_Crate_01", 8.5, 4.8, 170, 1.66)
	put("Room_Bucket_01", -1.0, 5.2, 40)
	return items
end

-- The burned house: a trunk they had got down under the floor.
function SuburbsRooms.burned(): { Item }
	local list, items = room(0.05)
	list.enter("cellar")
	list.put("Room_Chest_01", 5.2, 11.4, 8, 0, true)
	return items
end

-- An open garage: the pit is down the middle, everything else is along the walls.
function SuburbsRooms.garage(seed: number): { Item }
	local list, items = room(0.1)
	local put = list.put
	list.enter("garage")
	local hx, rear = 5.0, 20.4
	put("Room_Table_02", 0, rear, 0)
	put("Room_Radio_01", -1.8, rear - 0.6, 8, 2.8)
	put("Room_Jars_01", 1.6, rear - 0.6, -4, 2.8)
	put("Room_Lamp_01", 0.2, rear - 1.6, 0, 2.8)
	put("Room_Shelf_01", hx, 15.4, 90, 4.8)
	put("Room_Shelf_01", -hx, 16.4, -90, 4.4)
	put("Room_Crate_01", hx, 11.4, 90, 0, true)
	put("Room_Crate_01", hx, 14.4, 86)
	put("Room_Crate_01", hx - 0.1, 14.2, 98, 1.66)
	put("Yard_Tyre_01", -hx + 0.1, 12.0, -90)
	put("Yard_Tyre_01", -hx + 0.2, 12.1, -70, 0.66)
	put("Yard_Tyre_01", -hx + 0.1, 11.9, -98, 1.32)
	put("Room_Coats_01", -hx, 6.6, -90, 3.4)
	put("Room_Boots_01", -hx + 0.2, 7.6, -80)
	put("Room_Bucket_01", -hx + 0.3, 14.6, 0)
	put("Room_Bucket_01", hx - 0.4, 8.6, 30)
	put("Room_Kindling_01", -hx + 0.1, 17.6, -90)
	if seed % 3 == 0 then -- somebody's last stand: a bed at the back, tins, the crates by the door
		put("Room_Bed_01", -hx + 2.0, 10.2, 0)
		put("Room_Jars_01", hx - 0.3, 6.2, 92)
		put("Room_Jars_01", hx - 0.4, 3.8, 84)
		put("Room_Plates_01", 2.6, 4.8, 140)
		put("Room_Books_01", -hx + 3.9, 9.8, 20)
	else
		put("Room_Chest_01", hx, 4.6, 90, 0, true)
		put("Room_Chair_01", 1.4, 17.0, 184)
		put("Room_Board_01", -2.4, 4.4, 84, 0.03)
	end
	return items
end

-- A workshop that stands open: a fitter's bench and racking, an engine on the floor, and somebody's search since.
function SuburbsRooms.workshop(seed: number): { Item }
	local list, items = room(0.1)
	local put = list.put
	list.enter("garage")
	local hx, rear = 5.0, 20.4
	put("Coop_Bench_01", hx, 13.4, 90)
	put("Room_Lamp_01", hx - 0.5, 15.8, 90, 3.0)
	put("Room_Jars_01", hx - 0.4, 14.8, 86, 3.0)
	put("Room_Radio_01", hx - 0.5, 12.2, 80, 3.0)
	put("Room_Shelf_01", hx, 13.6, 90, 6.2)
	put("Coop_Rack_01", -hx, 15.6, -90)
	put("Coop_Rack_01", -hx, 9.8, -90)
	put("Room_Chest_01", 0, rear, 0, 0, true)
	put("Room_Crate_01", 3.0, rear, 4, 0, true)
	put("Room_Crate_01", 3.1, rear - 0.1, -8, 1.66)
	put("Room_Bucket_01", -2.6, rear - 0.3, 20)
	put("Coop_Drum_01", hx, 7.4, 90)
	put("Yard_Tyre_01", hx - 0.1, 4.6, 70)
	put("Yard_Tyre_01", hx, 4.7, 20, 0.66)
	put("Room_Coats_01", -hx, 5.4, -90, 3.8)
	put("Room_Boots_01", -hx + 0.2, 4.6, -80)
	put("Room_Books_01", hx - 0.6, 11.2, 70, 3.0)
	if seed % 2 == 0 then
		put("Coop_Bottles_01", 2.6, 4.2, 40)
	else
		put("Coop_Engine_01", -3.2, 4.4, 12)
	end
	return items
end

return table.freeze(SuburbsRooms)
