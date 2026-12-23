--!strict
-- Where a controller is in the trade window (pure): a row of one of the three lists, or READY.
-- READY sits under the middle list. The cursor never lands on READY by itself while there's a row
-- to be on, so pressing A again and again can't ready you up by accident.

export type List = "Pack" | "Mine" | "Theirs" | "Ready"
export type Cursor = { list: List, row: number }
export type Counts = { Pack: number, Mine: number, Theirs: number }
export type Direction = "Up" | "Down" | "Left" | "Right"

local READY: Cursor = table.freeze({ list = "Ready" :: List, row = 1 })

local TradeCursor = {}

local function at(list: List, row: number): Cursor
	return { list = list, row = row }
end

local function count(counts: Counts, list: List): number
	if list == "Pack" then
		return counts.Pack
	elseif list == "Mine" then
		return counts.Mine
	elseif list == "Theirs" then
		return counts.Theirs
	end
	return 0
end

-- The nearest row of the first of `lists` that has any, else READY.
local function firstOf(counts: Counts, lists: { List }, row: number): Cursor
	for _, list: List in lists do
		local rows = count(counts, list)
		if rows > 0 then
			return at(list, math.clamp(row, 1, rows))
		end
	end
	return READY
end

-- The cursor after the lists were redrawn: the same place, or the nearest row left.
function TradeCursor.settle(cursor: Cursor, counts: Counts): Cursor
	if cursor.list == "Ready" then
		return cursor
	end
	return firstOf(counts, { cursor.list, "Pack", "Mine" }, cursor.row)
end

function TradeCursor.move(cursor: Cursor, counts: Counts, direction: Direction): Cursor
	local list: List, row = cursor.list, cursor.row
	if direction == "Up" then
		if list == "Ready" then
			return firstOf(counts, { "Mine", "Pack" }, math.huge)
		end
		return at(cursor.list, math.max(row - 1, 1))
	elseif direction == "Down" then
		if list == "Ready" or row >= count(counts, cursor.list) then
			return READY
		end
		return at(cursor.list, row + 1)
	elseif direction == "Left" then
		if list == "Theirs" then
			return firstOf(counts, { "Mine", "Pack" }, row)
		elseif list ~= "Pack" and counts.Pack > 0 then
			return firstOf(counts, { "Pack" }, row)
		end
	elseif list == "Pack" then
		return if counts.Mine + counts.Theirs > 0 then firstOf(counts, { "Mine", "Theirs" }, row) else cursor
	elseif list ~= "Theirs" and counts.Theirs > 0 then
		return firstOf(counts, { "Theirs" }, row)
	end
	return cursor
end

return table.freeze(TradeCursor)
