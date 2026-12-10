--!strict
-- Where everything in the Undercroft stands (docs/superpowers/specs/2026-12-04-undercroft-station-design.md):
-- nothing players use is moved or walled in, the lights fit between the beams and the budget, and
-- the tunnels are closed at their far ends.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Hub = require(ReplicatedStorage.Shared.Config.Hub)
local HubLayout = require(ReplicatedStorage.Shared.Util.HubLayout)

local function flat(a: Vector3, b: Vector3): number
	return Vector2.new(a.X - b.X, a.Z - b.Z).Magnitude
end

local function inside(box: HubLayout.Box, point: Vector3, margin: number): boolean
	local d = point - box.at
	local half = box.size / 2 + Vector3.one * margin
	return math.abs(d.X) <= half.X and math.abs(d.Y) <= half.Y and math.abs(d.Z) <= half.Z
end

-- Everything players use, with a point a little above the floor where they stand.
local function used(): { [string]: Vector3 }
	local list: { [string]: Vector3 } = {
		spawn = Hub.SPAWN + Vector3.new(0, 2.5, 0),
		board = Vector3.new(Hub.BOARD.X, 2.5, Hub.BOARD.Z) + Hub.BOARD_FACING * 2,
	}
	for _, spot in Hub.TRADERS do
		list[`trader {spot.id}`] = spot.at + Vector3.new(0, 2.5, 0)
	end
	for _, spot in Hub.GIVERS do
		list[`giver {spot.id}`] = spot.at + Vector3.new(0, 2.5, 0)
	end
	return list
end

return function(t: Spec.T)
	t.test("every trader stands in its arched bay, in front of the brick", function()
		for _, spot in Hub.TRADERS do
			local found = nil
			for _, bay in HubLayout.bays() do
				if bay.trader == spot.id then
					found = bay
				end
			end
			t.truthy(found ~= nil, `a bay for {spot.id}`)
			local bay = found :: HubLayout.Bay
			t.truthy(math.abs(spot.at.X - bay.x) <= bay.width / 2 - 1, `{spot.id} inside its bay`)
			t.truthy(spot.at.Z < Hub.FRONT_Z - 2, `{spot.id} in front of the brick`)
		end
	end)

	t.test(
		"canopy columns stand clear of the stalls, people, the board, the spawn and the hall's columns",
		function()
			local columns = HubLayout.columns()
			for _, at in HubLayout.canopyColumns() do
				for _, bay in HubLayout.bays() do
					t.truthy(math.abs(at.X - bay.x) >= 9, `column at {at.X} clear of the stall at {bay.x}`)
				end
				for _, spot in Hub.GIVERS do
					t.truthy(flat(at, spot.at) >= 4, `column at {at.X} clear of {spot.id}`)
				end
				t.truthy(flat(at, Hub.BOARD) >= 4, `column at {at.X} clear of the board`)
				t.truthy(flat(at, Hub.SPAWN) >= 6, `column at {at.X} clear of the spawn`)
				for _, column in columns do
					t.truthy(flat(at, column) >= 4, `column at {at.X} clear of the hall column at {column.X}`)
				end
			end
		end
	)

	t.test(
		"the train board hangs on the spawn's platform wall, facing the platform, in sight of the spawn",
		function()
			t.truthy(math.sign(Hub.BOARD.Z) == math.sign(Hub.SPAWN.Z), "on the spawn's platform")
			t.truthy(math.abs(Hub.BOARD.Z) >= Hub.WIDTH / 2 - 0.5, "on the wall")
			t.truthy(Hub.BOARD_FACING:Dot(-Vector3.new(0, 0, Hub.BOARD.Z)) > 0, "facing out from the wall")
			t.truthy(flat(Hub.BOARD, Hub.SPAWN) <= 20, "a few steps from the spawn")
		end
	)

	t.test("nothing players use is inside a collider", function()
		for name, point in used() do
			for _, box in HubLayout.colliders() do
				t.truthy(not inside(box, point, 1), `{name} inside {box.name}`)
			end
		end
	end)

	t.test("fixtures hang between the beams, inside the hall or a tunnel", function()
		local beams = HubLayout.beams()
		local dead, flicker = 0, 0
		for _, fixture in HubLayout.fixtures() do
			local x = fixture.at.X
			if fixture.tunnel then
				t.truthy(
					math.abs(x) > Hub.LENGTH / 2 and math.abs(x) < Hub.LENGTH / 2 + Hub.TUNNEL.length,
					`tunnel fixture at {x}`
				)
			else
				t.truthy(math.abs(x) <= Hub.LENGTH / 2 - 2, `hall fixture at {x} inside the hall`)
				for _, beam in beams do
					t.truthy(math.abs(x - beam) >= 2, `hall fixture at {x} clear of the beam at {beam}`)
				end
			end
			t.truthy(not (fixture.dead and fixture.flicker), `fixture at {x} dead and flickering`)
			dead += if fixture.dead then 1 else 0
			flicker += if fixture.flicker then 1 else 0
		end
		t.equal(dead, 2, "dead tubes")
		t.equal(flicker, 2, "flickering tubes")
	end)

	t.test("both tunnels are floored to the end and closed beyond it", function()
		local tunnel = Hub.TUNNEL
		local mouth = Hub.LENGTH / 2
		for _, side in { -1, 1 } do
			local capped = false
			for _, box in HubLayout.colliders() do
				local near = side * box.at.X - box.size.X / 2
				local spansZ = box.at.Z - box.size.Z / 2 <= -tunnel.width / 2
					and box.at.Z + box.size.Z / 2 >= tunnel.width / 2
				local spansY = box.at.Y - box.size.Y / 2 <= -Hub.BED_DEPTH
					and box.at.Y + box.size.Y / 2 >= tunnel.crown
				if
					near >= mouth + tunnel.length - 0.5
					and near <= mouth + tunnel.length + 2
					and spansZ
					and spansY
				then
					capped = true
				end
			end
			t.truthy(capped, `the {if side < 0 then "west" else "east"} tunnel is closed at its end`)
			for step = mouth + 1, mouth + tunnel.length - 1, 2 do
				local foot = Vector3.new(side * step, -Hub.BED_DEPTH - 0.5, 0)
				local floored = false
				for _, box in HubLayout.colliders() do
					if inside(box, foot, 0) then
						floored = true
					end
				end
				t.truthy(floored, `floor under x = {side * step}`)
			end
		end
	end)

	t.test("chain-link panels run along the lock-up's fence, cover it and leave the doorway open", function()
		local fences = {}
		for _, box in HubLayout.colliders() do
			if box.name == "Fence" then
				table.insert(fences, box)
			end
		end
		local function onRun(point: Vector3, slack: number): HubLayout.Box?
			for _, box in fences do
				local d = point - box.at
				if math.abs(d.X) <= box.size.X / 2 + slack and math.abs(d.Z) <= box.size.Z / 2 + slack then
					return box
				end
			end
			return nil
		end
		local panels = HubLayout.fencePanels()
		t.truthy(#panels > 0, "some panels")
		for _, panel in panels do
			local box = onRun(panel.Position, 0.01)
			t.truthy(box ~= nil, `panel at {panel.Position} stands on a fence run`)
			if box then
				local along = if box.size.X > box.size.Z then Vector3.xAxis else Vector3.zAxis
				t.truthy(
					math.abs(panel.RightVector:Dot(along)) > 0.99,
					`panel at {panel.Position} runs along it`
				)
			end
			-- each end on its run, or buried in the south wall
			for _, sign in { -1, 1 } do
				local tip = panel.Position + panel.RightVector * 2 * sign
				t.truthy(
					onRun(tip, 0.01) ~= nil or tip.Z <= -Hub.WIDTH / 2 + 0.01,
					`panel at {panel.Position} ends on its run`
				)
			end
		end
		local function covered(point: Vector3): boolean
			for _, panel in panels do
				local d = point - Vector3.new(panel.Position.X, point.Y, panel.Position.Z)
				if math.abs(d:Dot(panel.RightVector)) <= 2 and math.abs(d:Dot(panel.LookVector)) <= 0.3 then
					return true
				end
			end
			return false
		end
		for _, box in fences do
			local alongX = box.size.X > box.size.Z
			local length = if alongX then box.size.X else box.size.Z
			for s = -length / 2 + 0.5, length / 2 - 0.5 do
				local point = box.at + (if alongX then Vector3.new(s, 0, 0) else Vector3.new(0, 0, s))
				t.truthy(covered(point), `fence at {point} covered`)
			end
		end
		local lock = Hub.LOCKUP
		local door = Vector3.new((lock.gap.x0 + lock.gap.x1) / 2, 0, lock.z1)
		t.truthy(not covered(door), "the doorway is open")
	end)

	t.test("the east tunnel is shut at the foot of its collapse", function()
		local tunnel = Hub.TUNNEL
		local foot = Hub.LENGTH / 2 + tunnel.collapse
		local shut = false
		for _, box in HubLayout.colliders() do
			local near = box.at.X - box.size.X / 2
			if
				near >= foot - 0.5
				and near <= foot + 0.5
				and box.at.Z - box.size.Z / 2 <= -tunnel.width / 2
				and box.at.Z + box.size.Z / 2 >= tunnel.width / 2
				and box.at.Y - box.size.Y / 2 <= -Hub.BED_DEPTH
				and box.at.Y + box.size.Y / 2 >= tunnel.crown
			then
				shut = true
			end
		end
		t.truthy(shut, "a wall across the east tunnel where the heap begins")
	end)

	t.test("the lights fit the budget", function()
		local lit = 0
		for _, fixture in HubLayout.fixtures() do
			lit += if fixture.dead then 0 else 1
		end
		local expected = lit + #HubLayout.pendants() + 4 + 3 + 1 + 1 -- stalls, fires, the train, the stairwell
		t.equal(HubLayout.lightCount(), expected, "lights counted")
		t.truthy(HubLayout.lightCount() <= Hub.LIGHT_BUDGET, `{HubLayout.lightCount()} lights`)
	end)

	t.test("the clock reads the hour", function()
		for _, case in { { 3, 90, 0 }, { 13.5, 45, 180 }, { 0, 0, 0 }, { 23.75, 352.5, 270 } } do
			local hourHand, minuteHand = HubLayout.clockAngles(case[1])
			t.near(hourHand, case[2], 1e-6, `hour hand at {case[1]}`)
			t.near(minuteHand, case[3], 1e-6, `minute hand at {case[1]}`)
		end
	end)
end
