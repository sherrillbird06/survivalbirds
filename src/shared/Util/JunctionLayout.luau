--!strict
-- Where a city junction's marks and road-kit pieces go (docs/superpowers/specs/2026-12-09-
-- environment-overhaul-design.md §6.2; plans/2026-12-09-roads-m0-m1.md, Task 13). Pure:
-- RoadDressing.junction lays the plan.
--
-- A junction is the square where two roads `half` wide cross at `centre`; each of its four arms
-- runs out along an axis. Traffic keeps right. About half the junctions are signalled: every
-- approach gets a stop bar, an arterial's a pair of turning arrows too, the square a box, and one
-- mast stands on a far corner, live-looking, dead or hanging by the road's condition. The rest
-- stop one road, with a stop or yield sign and a bar on each of its approaches. Every junction
-- has a blade with both streets' names, an arterial one its block's speed limit, and zebras on
-- some arms. Signs and blades stand, bend or fall with the condition.
--
-- The kit's plates face -Z, at traffic heading +Z, with the sidewalk on +X (RoadKitLayout): so
-- the traffic a piece serves passes on its sidewalk's side, and a piece meant for traffic
-- heading h stands on that traffic's left kerb.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Roads = require(ReplicatedStorage.Shared.Config.Roads)
local WorldLook = require(ReplicatedStorage.Shared.Config.WorldLook)

export type Mark = { kind: string, cframe: CFrame, size: Vector3 }
export type Placement = { piece: string, cframe: CFrame, names: { [string]: string }? }
export type Plan = { signalled: boolean, box: boolean, marks: { Mark }, pieces: { Placement } }

local JunctionLayout = {}

-- studs past the square's edge (the road's half width) each thing stands along its arm
JunctionLayout.ZEBRA_AT = 6 -- a zebra's middle
JunctionLayout.STOP_AT = 13 -- a stop bar's middle, and the signs beside it
JunctionLayout.ARROW_AT = 34 -- an arrow pair's middle
JunctionLayout.MAST_AT = 6 -- a signal mast, past the corner stone
JunctionLayout.BLADE_AT = 2.5 -- a street blade, inside the corner stone
JunctionLayout.SPEED_AT = 30 -- an arterial's speed sign
JunctionLayout.MARK_LIFT = 0.03 -- a mark's middle over the road's top
JunctionLayout.MARK_THICK = 0.05
JunctionLayout.STOP_DEPTH = 3 -- studs along the road a stop bar's texture covers
JunctionLayout.ARROW_LENGTH = 30
JunctionLayout.LIVE = 0.4 -- below this condition a signal's mast still looks live
JunctionLayout.DEAD = 0.8 -- below this it's dark; above, a head hangs off it
JunctionLayout.STOP_SHARE = 0.75 -- unsignalled junctions with stop signs (the rest yield)

local UP = Vector3.yAxis
local ARMS = { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis }

-- The signal mast a junction in `condition` keeps.
function JunctionLayout.mast(condition: number): string
	if condition < JunctionLayout.LIVE then
		return "Signal"
	elseif condition < JunctionLayout.DEAD then
		return "SignalDead"
	end
	return "SignalHanging"
end

-- What's become of a sign by `condition`: "" standing, "Bent" or "Fallen".
function JunctionLayout.state(condition: number, rng: Random): string
	local roll = condition + rng:NextNumber(-0.2, 0.2)
	if roll < 0.35 then
		return ""
	elseif roll < 0.7 then
		return "Bent"
	end
	return "Fallen"
end

-- The frame a kit piece serving traffic heading `heading` stands in, on that traffic's left kerb
-- `along` studs from `base` (the junction's middle at the road's top) the way it heads.
local function kerbFrame(base: Vector3, half: number, heading: Vector3, along: number): CFrame
	local left = UP:Cross(heading)
	return CFrame.fromMatrix(base + heading * along + left * half, left, UP)
end

-- A junction of two `class` roads `half` wide crossing at `centre`, its road's top at `roadTop`,
-- in `condition`. `names` are the streets running along X and along Z.
function JunctionLayout.plan(
	centre: Vector3,
	half: number,
	class: Roads.Class,
	condition: number,
	roadTop: number,
	names: { alongX: string, alongZ: string },
	rng: Random
): Plan
	local street = WorldLook.STREET
	local base = Vector3.new(centre.X, roadTop, centre.Z)
	local lift = UP * JunctionLayout.MARK_LIFT
	local thick = JunctionLayout.MARK_THICK
	local marks: { Mark } = {}
	local pieces: { Placement } = {}

	for _, out in ARMS do
		if rng:NextNumber() < street.crosswalkChance then
			table.insert(marks, {
				kind = "zebra",
				cframe = CFrame.fromMatrix(
					base + out * (half + JunctionLayout.ZEBRA_AT) + lift,
					UP:Cross(out),
					UP
				),
				size = Vector3.new(2 * half, thick, Roads.ZEBRA.depth),
			})
		end
	end

	local signalled = rng:NextNumber() < street.signalChance
	local controlled: { Vector3 } = ARMS
	local sign = if rng:NextNumber() < JunctionLayout.STOP_SHARE then "SignStop" else "SignYield"
	if not signalled then
		local axis = if rng:NextNumber() < 0.5 then Vector3.xAxis else Vector3.zAxis
		controlled = { axis, -axis }
	end
	for _, out in controlled do
		local heading = -out -- the traffic on this arm coming in
		local right = heading:Cross(UP)
		local onRight = base + right * (half / 2) + lift
		table.insert(marks, {
			kind = "stop",
			cframe = CFrame.fromMatrix(onRight + out * (half + JunctionLayout.STOP_AT), right, UP),
			size = Vector3.new(half, thick, JunctionLayout.STOP_DEPTH),
		})
		if signalled and class == "Arterial" then
			table.insert(marks, {
				kind = "arrow",
				cframe = CFrame.fromMatrix(onRight + out * (half + JunctionLayout.ARROW_AT), -right, UP),
				size = Vector3.new(half, thick, JunctionLayout.ARROW_LENGTH),
			})
		end
		if not signalled then
			table.insert(pieces, {
				piece = sign .. JunctionLayout.state(condition, rng),
				cframe = kerbFrame(base, half, heading, -(half + JunctionLayout.STOP_AT)),
			})
		end
	end

	-- the mast stands on the far left corner of the traffic it serves; the blade diagonally across
	local served = ARMS[rng:NextInteger(1, #ARMS)]
	if signalled then
		table.insert(pieces, {
			piece = JunctionLayout.mast(condition),
			cframe = kerbFrame(base, half, served, half + JunctionLayout.MAST_AT),
		})
	end
	local bladeHeading = -served
	local alongZ = math.abs(bladeHeading.Z) > 0.5
	table.insert(pieces, {
		piece = "StreetBlade" .. JunctionLayout.state(condition, rng),
		cframe = kerbFrame(base, half, bladeHeading, half + JunctionLayout.BLADE_AT),
		names = {
			Name1 = if alongZ then names.alongZ else names.alongX,
			Name2 = if alongZ then names.alongX else names.alongZ,
		},
	})
	if class == "Arterial" then
		-- for the traffic leaving east along the block's north road
		table.insert(pieces, {
			piece = "SignSpeed" .. JunctionLayout.state(condition, rng),
			cframe = kerbFrame(base, half, Vector3.xAxis, half + JunctionLayout.SPEED_AT),
		})
	end

	return { signalled = signalled, box = signalled, marks = marks, pieces = pieces }
end

return table.freeze(JunctionLayout)
