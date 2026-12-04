--!strict
-- Where everything in the Undercroft stands (Config/Hub;
-- docs/superpowers/specs/2026-12-04-undercroft-station-design.md), worked out in one place so
-- HubService builds the colliders and lights from it and the specs can check them. Every position
-- is relative to Hub.ORIGIN: x along the hall, z across it (north +), y up from the platforms.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Hub = require(ReplicatedStorage.Shared.Config.Hub)

export type Fixture = { at: Vector3, tunnel: boolean, dead: boolean, flicker: boolean }
export type Bay = { x: number, width: number, trader: string? }
export type Box = { name: string, size: Vector3, at: Vector3 }

local HubLayout = {}

local FIXTURE_DROP = 3.2 -- a hall fixture hangs this far under the ceiling
local TUNNEL_SPACING = 9
local TUNNEL_FIRST = 5 -- the first tunnel fixture, this far past the mouth
local DEAD = { bed = 3, south = 8 } -- which tubes are dead, counted from the west
local FLICKER = { bed = 6, tunnel = 3 } -- and which flicker (the tunnel's counted from the mouth, west)
local PENDANTS = { xs = { -63, -45, -27, -9, 9, 27, 45, 63 }, z = 19, y = 11 }
local OTHER_LIGHTS = 4 + 3 + 1 + 1 -- the stalls' lamps, the fires, the train's, the stairwell's

-- The cross-beams' x, one on each column line.
function HubLayout.beams(): { number }
	local list = {}
	for k = 0, Hub.COLUMN_COUNT - 1 do
		table.insert(list, Hub.COLUMN_X0 + k * Hub.COLUMN_STEP)
	end
	return list
end

-- The hall's columns, both sides of the track bed.
function HubLayout.columns(): { Vector3 }
	local list = {}
	for _, x in HubLayout.beams() do
		for _, side in { -1, 1 } do
			table.insert(list, Vector3.new(x, 0, side * Hub.COLUMN_Z))
		end
	end
	return list
end

-- The fluorescent fixtures: rows over the bed and the south platform between the beams, and down
-- the middle of each tunnel.
function HubLayout.fixtures(): { Fixture }
	local list: { Fixture } = {}
	local y = Hub.HEIGHT - FIXTURE_DROP
	for k = 1, Hub.COLUMN_COUNT - 1 do
		local x = Hub.COLUMN_X0 + (k - 0.5) * Hub.COLUMN_STEP
		table.insert(
			list,
			{ at = Vector3.new(x, y, 0), tunnel = false, dead = k == DEAD.bed, flicker = k == FLICKER.bed }
		)
		table.insert(
			list,
			{ at = Vector3.new(x, y, -15), tunnel = false, dead = k == DEAD.south, flicker = false }
		)
	end
	local mouth = Hub.LENGTH / 2
	for _, side in { -1, 1 } do
		local k = 0
		local x = mouth + TUNNEL_FIRST
		while x < mouth + Hub.TUNNEL.length do
			k += 1
			table.insert(list, {
				at = Vector3.new(side * x, Hub.TUNNEL.crown - 1.2, 0),
				tunnel = true,
				dead = false,
				flicker = side < 0 and k == FLICKER.tunnel,
			})
			x += TUNNEL_SPACING
		end
	end
	return list
end

-- The brick front's arched bays: one on each trader's stall, and the repairs stall's.
function HubLayout.bays(): { Bay }
	local list: { Bay } = {}
	for _, spot in Hub.TRADERS do
		table.insert(list, { x = spot.at.X, width = Hub.BAY_WIDTH, trader = spot.id })
	end
	table.insert(list, { x = Hub.REPAIRS_X, width = Hub.BAY_WIDTH, trader = nil })
	return list
end

function HubLayout.canopyColumns(): { Vector3 }
	local list = {}
	for _, x in Hub.CANOPY.xs do
		table.insert(list, Vector3.new(x, 0, Hub.CANOPY.z))
	end
	return list
end

-- The warm lamps hanging under the canopy.
function HubLayout.pendants(): { Vector3 }
	local list = {}
	for _, x in PENDANTS.xs do
		table.insert(list, Vector3.new(x, PENDANTS.y, PENDANTS.z))
	end
	return list
end

local function box(list: { Box }, name: string, size: Vector3, at: Vector3)
	table.insert(list, { name = name, size = size, at = at })
end

local PANEL = 4 -- a chain-link panel's width (the kit's FencePanel)

-- The lock-up's chain-link panels, each a CFrame at its foot's centre with its RightVector along its
-- fence: the front runs either side of the doorway from their outer ends, the sides from the front
-- corners back toward the wall (the last panel on a side runs on into the wall).
function HubLayout.fencePanels(): { CFrame }
	local lock = Hub.LOCKUP
	local list = {}
	local function run(from: Vector3, toward: Vector3, length: number)
		local turn = CFrame.lookAt(Vector3.zero, toward:Cross(Vector3.yAxis))
		for k = 0, math.ceil(length / PANEL - 1e-6) - 1 do
			table.insert(list, CFrame.new(from + toward * (PANEL / 2 + k * PANEL)) * turn.Rotation)
		end
	end
	run(Vector3.new(lock.x0, 0, lock.z1), Vector3.xAxis, lock.gap.x0 - lock.x0)
	run(Vector3.new(lock.gap.x1, 0, lock.z1), Vector3.xAxis, lock.x1 - lock.gap.x1)
	for _, x in { lock.x0, lock.x1 } do
		run(Vector3.new(x, 0, lock.z1), -Vector3.zAxis, lock.z1 - lock.z0)
	end
	return list
end

-- The colliders the station's layout adds to the greybox: the hall's end walls round the tunnel
-- mouths, the tunnels (floor, walls, crown, a cap at the far end), the canopy's columns, the
-- benches, the clock post, the bin and the lock-up's fence.
function HubLayout.colliders(): { Box }
	local list: { Box } = {}
	local L, W, H, depth = Hub.LENGTH, Hub.WIDTH, Hub.HEIGHT, Hub.BED_DEPTH
	local tunnel = Hub.TUNNEL
	local half = tunnel.width / 2
	local span = W + 4
	for _, side in { -1, 1 } do
		local wallX = side * (L / 2 + 1)
		local sideName = if side < 0 then "West" else "East"
		-- the end wall: above the mouth, and either side of it
		box(
			list,
			`{sideName}Wall`,
			Vector3.new(2, H - tunnel.crown, span),
			Vector3.new(wallX, (H + tunnel.crown) / 2, 0)
		)
		local beside = (span / 2 - half)
		for _, z in { -1, 1 } do
			box(
				list,
				`{sideName}Wall`,
				Vector3.new(2, tunnel.crown + depth, beside),
				Vector3.new(wallX, (tunnel.crown - depth) / 2, z * (half + beside / 2))
			)
		end
		-- the tunnel
		local middle = side * (L / 2 + tunnel.length / 2)
		local tall = tunnel.crown + depth + 2
		box(
			list,
			`{sideName}TunnelFloor`,
			Vector3.new(tunnel.length + 2, 2, tunnel.width + 4),
			Vector3.new(middle, -depth - 1, 0)
		)
		for _, z in { -1, 1 } do
			box(
				list,
				`{sideName}TunnelWall`,
				Vector3.new(tunnel.length, tall, 2),
				Vector3.new(middle, (tunnel.crown - depth) / 2, z * (half + 1))
			)
		end
		box(
			list,
			`{sideName}TunnelCrown`,
			Vector3.new(tunnel.length, 2, tunnel.width + 4),
			Vector3.new(middle, tunnel.crown + 1, 0)
		)
		if side > 0 then
			-- the east tunnel's collapse: shut at the foot of the heap, so nobody walks into the earth
			box(
				list,
				"EastCollapse",
				Vector3.new(2, tall, tunnel.width + 4),
				Vector3.new(L / 2 + tunnel.collapse + 1, (tunnel.crown - depth) / 2, 0)
			)
		end
		box(
			list,
			`{sideName}TunnelEnd`,
			Vector3.new(2, tall, tunnel.width + 4),
			Vector3.new(side * (L / 2 + tunnel.length + 1), (tunnel.crown - depth) / 2, 0)
		)
	end
	for _, at in HubLayout.canopyColumns() do
		box(
			list,
			"CanopyColumn",
			Vector3.new(1.6, Hub.CANOPY.high, 1.6),
			at + Vector3.new(0, Hub.CANOPY.high / 2, 0)
		)
	end
	for _, at in Hub.BENCHES do
		box(list, "Bench", Vector3.new(6, 2, 2), at + Vector3.new(0, 1, 0))
	end
	box(list, "ClockPost", Vector3.new(1, 10, 1), Hub.CLOCK + Vector3.new(0, 5, 0))
	box(list, "Bin", Vector3.new(1.2, 2.3, 1.2), Hub.BIN + Vector3.new(0, 1.15, 0))
	local lock = Hub.LOCKUP
	local fenceY, fenceH = 4, 8
	for _, run in { { lock.x0, lock.gap.x0 }, { lock.gap.x1, lock.x1 } } do
		box(
			list,
			"Fence",
			Vector3.new(run[2] - run[1], fenceH, 0.4),
			Vector3.new((run[1] + run[2]) / 2, fenceY, lock.z1)
		)
	end
	for _, x in { lock.x0, lock.x1 } do
		box(
			list,
			"Fence",
			Vector3.new(0.4, fenceH, lock.z1 - lock.z0),
			Vector3.new(x, fenceY, (lock.z0 + lock.z1) / 2)
		)
	end
	return list
end

-- Every light the hub carries: the lit fixtures, the pendants, and the stalls', fires', train's and
-- stairwell's.
function HubLayout.lightCount(): number
	local lit = 0
	for _, fixture in HubLayout.fixtures() do
		lit += if fixture.dead then 0 else 1
	end
	return lit + #HubLayout.pendants() + OTHER_LIGHTS
end

-- The station clock's hands at `hour` (0-24), in degrees clockwise from twelve.
function HubLayout.clockAngles(hour: number): (number, number)
	return (hour % 12) / 12 * 360, (hour % 1) * 360
end

return table.freeze(HubLayout)
