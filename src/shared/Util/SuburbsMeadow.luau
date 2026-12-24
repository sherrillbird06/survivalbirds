--!strict
-- The Suburbs' open ground, for Util/ZoneMeadow to grow weeds on round each player. Apart from Util/SuburbsPiece so
-- that a client loads only the land, not every house and garage on it.

local Zone = require(script.Parent.Parent.Config.SuburbsZone)
local Layout = require(script.Parent.ZoneLayout)
local Land = require(script.Parent.SuburbsLand)
local ZoneMeadow = require(script.Parent.ZoneMeadow)
local ZonePlants = require(script.Parent.ZonePlants)

local SuburbsMeadow = {}

-- Where the place holds every plant itself: round the houses, the first garages, the tower and the halt.
SuburbsMeadow.PLANTED = table.freeze({ -- in this order: each box's dice go by its place
	{ low = Vector2.new(-300, -330), high = Vector2.new(480, -20) },
	{ low = Vector2.new(300, -660), high = Vector2.new(540, -420) },
	{ low = Vector2.new(-240, -20), high = Vector2.new(40, 290) },
	{ low = Vector2.new(-740, -460), high = Vector2.new(-300, -20) }, -- the lanes' west end
	{ low = Vector2.new(-300, -460), high = Vector2.new(140, -330) }, -- Field Lane's south side
	{ low = Vector2.new(480, -330), high = Vector2.new(824, -20) }, -- the garages
	{ low = Vector2.new(156, -20), high = Vector2.new(824, 160) },
	{ low = Vector2.new(-80, 290), high = Vector2.new(80, 340) }, -- by the dacha gate
	{ low = Vector2.new(40, 160), high = Vector2.new(80, 290) }, -- and the last house's far side
	{ low = Vector2.new(-300, -476), high = Vector2.new(140, -460) }, -- behind Field Lane's sheds
} :: { ZoneMeadow.Box })

-- The ways people still walk or drive, where nothing grows, and the railway.
function SuburbsMeadow.trodden(): { ZonePlants.Path }
	local walks: { ZonePlants.Path } = {}
	for _, path in Zone.PATHS do
		if path.kind == "Lane" or path.kind == "Path" then
			for i = 1, #path.points - 1 do
				table.insert(walks, {
					from = path.points[i],
					to = path.points[i + 1],
					half = math.min(path.width / 2 - 1.5, Land.WORN),
					tread = 3.5,
				})
			end
		end
	end
	for _, row in { { Zone.LOW.X, Zone.HIGH.X, 0, 4.5 }, { -224, -56, 11, 7 } } do -- the line; under the platform
		local z = Zone.RAIL_Z + row[3]
		table.insert(
			walks,
			{ from = Vector2.new(row[1], z), to = Vector2.new(row[2], z), half = row[4], tread = 1.5 }
		)
	end
	return walks
end

-- The zone's open ground, for Util/ZoneMeadow to grow round each player.
function SuburbsMeadow.field(): ZoneMeadow.Field
	local clear = {}
	for _, tree in Layout.trees() do
		table.insert(clear, { at = tree.at, room = 2.5 })
	end
	for _, wreck in Zone.WRECKS do -- weeds stand round a car, not up through its seats
		local truck = wreck.kind == "Truck"
		local on = CFrame.new(wreck.at.X, 0, wreck.at.Y) * CFrame.Angles(0, math.rad(wreck.turn), 0)
		local half = if truck then 10 else 5
		for along = -half, half, 2.5 do
			local spot = on * Vector3.new(along, 0, 0)
			table.insert(clear, { at = Vector2.new(spot.X, spot.Z), room = if truck then 4 else 3 })
		end
	end
	return {
		clear = clear,
		seed = 23,
		low = Zone.LOW,
		high = Zone.HIGH,
		ground = function(x: number, z: number): (string?, boolean)
			local name, wet = Land.ground(x, z)
			return if wet and name == "SiltBank" then nil else name, wet -- that lies under the water
		end,
		height = Land.height,
		paths = SuburbsMeadow.trodden(),
		planted = SuburbsMeadow.PLANTED,
	}
end

return table.freeze(SuburbsMeadow)
