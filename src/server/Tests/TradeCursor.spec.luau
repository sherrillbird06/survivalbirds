--!strict
-- TradeCursor: moving around the trade window with a controller.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local TradeCursor = require(ReplicatedStorage.Shared.Util.TradeCursor)

return function(t: Spec.T)
	local function at(cursor: TradeCursor.Cursor, list: string, row: number, message: string)
		t.equal(`{cursor.list} {cursor.row}`, `{list} {row}`, message)
	end
	local counts: TradeCursor.Counts = { Pack = 4, Mine = 2, Theirs = 3 }

	t.test("up and down walk a list, and down from its end is READY", function()
		at(TradeCursor.move({ list = "Pack", row = 1 }, counts, "Down"), "Pack", 2, "down")
		at(TradeCursor.move({ list = "Pack", row = 1 }, counts, "Up"), "Pack", 1, "top stays")
		at(TradeCursor.move({ list = "Pack", row = 4 }, counts, "Down"), "Ready", 1, "end of pack")
		at(TradeCursor.move({ list = "Mine", row = 2 }, counts, "Down"), "Ready", 1, "end of mine")
		at(TradeCursor.move({ list = "Ready", row = 1 }, counts, "Up"), "Mine", 2, "back up")
	end)

	t.test("left and right change list and keep to a row that's there", function()
		at(TradeCursor.move({ list = "Pack", row = 4 }, counts, "Right"), "Mine", 2, "to mine")
		at(TradeCursor.move({ list = "Mine", row = 2 }, counts, "Right"), "Theirs", 2, "to theirs")
		at(TradeCursor.move({ list = "Theirs", row = 3 }, counts, "Left"), "Mine", 2, "back")
		at(TradeCursor.move({ list = "Pack", row = 1 }, counts, "Left"), "Pack", 1, "left edge")
		at(TradeCursor.move({ list = "Theirs", row = 1 }, counts, "Right"), "Theirs", 1, "right edge")
	end)

	t.test("an empty list is passed over", function()
		local bare: TradeCursor.Counts = { Pack = 0, Mine = 0, Theirs = 0 }
		at(TradeCursor.settle({ list = "Pack", row = 1 }, bare), "Ready", 1, "nothing at all")
		at(TradeCursor.move({ list = "Ready", row = 1 }, bare, "Up"), "Ready", 1, "nowhere up")
		at(TradeCursor.move({ list = "Ready", row = 1 }, bare, "Left"), "Ready", 1, "nowhere left")
		at(TradeCursor.move({ list = "Ready", row = 1 }, bare, "Right"), "Ready", 1, "nowhere right")
		local noMine: TradeCursor.Counts = { Pack = 2, Mine = 0, Theirs = 1 }
		at(TradeCursor.move({ list = "Pack", row = 2 }, noMine, "Right"), "Theirs", 1, "past an empty offer")
		at(TradeCursor.move({ list = "Theirs", row = 1 }, noMine, "Left"), "Pack", 1, "and back")
		local packOnly: TradeCursor.Counts = { Pack = 2, Mine = 0, Theirs = 0 }
		at(TradeCursor.move({ list = "Pack", row = 2 }, packOnly, "Right"), "Pack", 2, "never READY sideways")
	end)

	t.test("offering or taking back the last row never lands on READY while a row is left", function()
		at(
			TradeCursor.settle({ list = "Pack", row = 4 }, { Pack = 3, Mine = 1, Theirs = 0 }),
			"Pack",
			3,
			"pack"
		)
		at(
			TradeCursor.settle({ list = "Pack", row = 1 }, { Pack = 0, Mine = 4, Theirs = 0 }),
			"Mine",
			1,
			"all up"
		)
		at(
			TradeCursor.settle({ list = "Mine", row = 1 }, { Pack = 4, Mine = 0, Theirs = 0 }),
			"Pack",
			1,
			"none up"
		)
		at(TradeCursor.settle({ list = "Ready", row = 1 }, counts), "Ready", 1, "READY stays")
	end)
end
