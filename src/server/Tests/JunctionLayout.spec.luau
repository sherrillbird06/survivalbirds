--!strict
-- JunctionLayout: what a city junction keeps — zebras, stop bars, arrows, a box, the signal that
-- died or the signs that fell, a blade with both streets' names, an arterial's speed limit
-- (docs/superpowers/plans/2026-12-09-roads-m0-m1.md, Task 13).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)
local JunctionLayout = require(ReplicatedStorage.Shared.Util.JunctionLayout)

local CENTRE = Vector3.new(500, 0, -300)
local HALF = 21
local TOP = 0.6
local NAMES = { alongX = "Ash Street", alongZ = "Birch Avenue" }
local UP = Vector3.yAxis

local function plan(class: Roads.Class, condition: number, seed: number): JunctionLayout.Plan
	return JunctionLayout.plan(CENTRE, HALF, class, condition, TOP, NAMES, Random.new(seed))
end

-- the first plan from seeds 1.. that is (or isn't) signalled
local function find(class: Roads.Class, condition: number, signalled: boolean): JunctionLayout.Plan
	for seed = 1, 200 do
		local p = plan(class, condition, seed)
		if p.signalled == signalled then
			return p
		end
	end
	error("no seed gives that junction")
end

local function offset(p: Vector3): Vector3
	return Vector3.new(p.X - CENTRE.X, 0, p.Z - CENTRE.Z)
end

-- off both roads: on a corner's sidewalk
local function onSidewalk(p: Vector3): boolean
	local d = offset(p)
	return math.abs(d.X) > HALF + 0.5 and math.abs(d.Z) > HALF + 0.5
end

local function onRoad(p: Vector3): boolean
	local d = offset(p)
	return math.abs(d.X) < HALF or math.abs(d.Z) < HALF
end

local function starts(name: string, prefix: string): boolean
	return string.sub(name, 1, #prefix) == prefix
end

local function pieces(p: JunctionLayout.Plan, prefixes: { string }): { JunctionLayout.Placement }
	local out = {}
	for _, piece in p.pieces do
		for _, prefix in prefixes do
			if starts(piece.piece, prefix) then
				table.insert(out, piece)
				break
			end
		end
	end
	return out
end

local function marks(p: JunctionLayout.Plan, kind: string): { JunctionLayout.Mark }
	local out = {}
	for _, m in p.marks do
		if m.kind == kind then
			table.insert(out, m)
		end
	end
	return out
end

-- the arm a mark lies on (outward from the centre) and how far along and across it
local function onArm(at: Vector3): (Vector3, number, number)
	local d = offset(at)
	local out = if math.abs(d.X) > math.abs(d.Z)
		then Vector3.xAxis * math.sign(d.X)
		else Vector3.zAxis * math.sign(d.Z)
	local heading = -out -- traffic on the arm coming in
	local right = heading:Cross(UP)
	return out, d:Dot(out), d:Dot(right)
end

local POSTS = { Signal = 1.6, SignalDead = 1.6, SignalHanging = 1.6 }
local function post(piece: JunctionLayout.Placement): Vector3
	return piece.cframe:PointToWorldSpace(Vector3.new(POSTS[piece.piece] or 1.4, 0, 0))
end

return function(t: Spec.T)
	t.test("a signal's mast follows the road's condition", function()
		t.equal(JunctionLayout.mast(0), "Signal")
		t.equal(JunctionLayout.mast(0.39), "Signal")
		t.equal(JunctionLayout.mast(0.4), "SignalDead")
		t.equal(JunctionLayout.mast(0.79), "SignalDead")
		t.equal(JunctionLayout.mast(0.8), "SignalHanging")
		t.equal(JunctionLayout.mast(1), "SignalHanging")
	end)

	t.test("about half the junctions are signalled", function()
		local n = 0
		for seed = 1, 200 do
			if plan("City", 0.5, seed).signalled then
				n += 1
			end
		end
		t.truthy(n > 80 and n < 140, `{n} of 200 signalled`)
	end)

	t.test("a signalled junction has one mast on a corner, its heads at the traffic coming in", function()
		local cases: { { at: number, mast: string } } = {
			{ at = 0.2, mast = "Signal" },
			{ at = 0.6, mast = "SignalDead" },
			{ at = 0.9, mast = "SignalHanging" },
		}
		for _, case in cases do
			local p = find("City", case.at, true)
			local masts = pieces(p, { "Signal" })
			t.equal(#masts, 1, `masts at {case.at}`)
			local mast = masts[1]
			t.equal(mast.piece, case.mast)
			t.truthy(onSidewalk(post(mast)), `mast at {post(mast)}`)
			t.near(mast.cframe.Position.Y, TOP, 1e-6)
			-- on the far side, facing back across the junction; the arm reaches over the road
			t.truthy(mast.cframe.LookVector:Dot(-offset(mast.cframe.Position).Unit) > 0.3, "heads face in")
			t.truthy(onRoad(mast.cframe:PointToWorldSpace(Vector3.new(-10, 0, 0))), "arm over the road")
			t.equal(#pieces(p, { "SignStop", "SignYield" }), 0, "no stop signs under a signal")
		end
	end)

	t.test("an unsignalled junction stops one road with a sign on each approach", function()
		for seed = 1, 40 do
			local p = plan("City", 0.3, seed)
			if p.signalled then
				continue
			end
			local signs = pieces(p, { "SignStop", "SignYield" })
			t.equal(#signs, 2, `signs on seed {seed}`)
			local a, b = offset(signs[1].cframe.Position), offset(signs[2].cframe.Position)
			t.truthy(a:Dot(b) < 0, "on opposite arms")
			t.equal(starts(signs[1].piece, "SignStop"), starts(signs[2].piece, "SignStop"), "the same sign")
			for _, sign in signs do
				t.truthy(onSidewalk(post(sign)), `sign post at {post(sign)}`)
				-- the plate faces out along its arm, at the traffic coming in
				t.truthy(sign.cframe.LookVector:Dot(offset(sign.cframe.Position).Unit) > 0.5, "faces out")
			end
		end
	end)

	t.test("signs stand on sound roads, and bend and fall on failing ones", function()
		local standing, fallen, bent = 0, 0, 0
		for seed = 1, 60 do
			for _, s in pieces(plan("Arterial", 0, seed), { "Sign", "StreetBlade" }) do
				t.truthy(not string.find(s.piece, "Bent") and not string.find(s.piece, "Fallen"), s.piece)
			end
			for _, s in pieces(plan("Arterial", 1, seed), { "SignS", "SignY", "StreetBlade" }) do
				if string.find(s.piece, "Fallen") then
					fallen += 1
				elseif string.find(s.piece, "Bent") then
					bent += 1
				else
					standing += 1
				end
			end
		end
		t.equal(standing, 0, "standing at condition 1")
		t.truthy(fallen > 0, "some fallen")
		t.equal(JunctionLayout.state(0.5, Random.new(1)) ~= nil, true)
	end)

	t.test("stop bars lie on the right half of each approach the junction controls", function()
		for _, signalled in { true, false } do
			local p = find("City", 0.3, signalled)
			local bars = marks(p, "stop")
			t.equal(#bars, if signalled then 4 else 2, `bars when signalled is {signalled}`)
			for _, bar in bars do
				local _, along, across = onArm(bar.cframe.Position)
				t.near(along, HALF + JunctionLayout.STOP_AT, 1e-4, "along")
				t.near(across, HALF / 2, 1e-4, "on the right half")
				t.near(bar.size.X, HALF, 1e-6)
			end
			if not signalled then
				-- the bars are on the arms the signs face
				local signs = pieces(p, { "SignStop", "SignYield" })
				for _, bar in bars do
					local out = onArm(bar.cframe.Position)
					local matched = false
					for _, sign in signs do
						matched = matched or offset(sign.cframe.Position):Dot(out) > 0
					end
					t.truthy(matched, "a sign on the bar's arm")
				end
			end
		end
	end)

	t.test("zebras cross the arms just outside the square, on about half the arms", function()
		local n = 0
		for seed = 1, 50 do
			for _, z in marks(plan("City", 0.5, seed), "zebra") do
				n += 1
				local _, along, across = onArm(z.cframe.Position)
				t.near(along, HALF + JunctionLayout.ZEBRA_AT, 1e-4)
				t.near(across, 0, 1e-4)
				t.near(z.size.X, 2 * HALF, 1e-6)
				t.near(z.size.Z, Roads.ZEBRA.depth, 1e-6)
			end
		end
		t.truthy(n > 80 and n < 140, `{n} zebras on 200 arms`)
	end)

	t.test("arrows mark only a signalled arterial junction's approaches, pointing in", function()
		t.equal(#marks(find("City", 0.3, true), "arrow"), 0, "a city junction")
		t.equal(#marks(find("Arterial", 0.3, false), "arrow"), 0, "an unsignalled arterial")
		local arrows = marks(find("Arterial", 0.3, true), "arrow")
		t.equal(#arrows, 4)
		for _, arrow in arrows do
			local out, along, across = onArm(arrow.cframe.Position)
			t.truthy(along - arrow.size.Z / 2 > HALF + JunctionLayout.STOP_AT + 1, "past the stop bar")
			t.near(across, HALF / 2, 1e-4, "on the right half")
			-- an arrow texture points to its part's +Z end (Roads.MARKS)
			t.truthy(arrow.cframe.ZVector:Dot(-out) > 0.99, "points at the junction")
		end
	end)

	t.test("only a signalled junction is boxed", function()
		for seed = 1, 30 do
			local p = plan("City", 0.5, seed)
			t.equal(p.box, p.signalled)
		end
	end)

	t.test("every junction names both its streets on a blade at a corner", function()
		local seen = {}
		for seed = 1, 40 do
			local blades = pieces(plan("City", 0.2, seed), { "StreetBlade" })
			t.equal(#blades, 1)
			local blade = blades[1]
			t.truthy(onSidewalk(post(blade)), `blade at {post(blade)}`)
			local names = blade.names :: { [string]: string }
			t.truthy(names ~= nil, "names")
			-- Name1 runs along the blade's Z, the road its kerb is on
			local alongZ = math.abs(blade.cframe.ZVector.Z) > 0.9
			seen[alongZ] = true
			t.equal(names.Name1, if alongZ then NAMES.alongZ else NAMES.alongX)
			t.equal(names.Name2, if alongZ then NAMES.alongX else NAMES.alongZ)
		end
		t.truthy(seen[true] and seen[false], "blades on both roads")
	end)

	t.test("an arterial junction posts its block's speed limit", function()
		t.equal(#pieces(plan("City", 0.2, 3), { "SignSpeed" }), 0, "none on a city street")
		local speed = pieces(plan("Arterial", 0.2, 3), { "SignSpeed" })
		t.equal(#speed, 1)
		t.truthy(onSidewalk(post(speed[1])), "on the sidewalk")
	end)

	t.test("nothing stands in another's way, and the marks lie just over the road", function()
		local classes: { Roads.Class } = { "City", "Arterial" }
		for seed = 1, 40 do
			for _, class in classes do
				local p = plan(class :: Roads.Class, 0.5, seed)
				for i, a in p.pieces do
					t.near(a.cframe.Position.Y, TOP, 1e-6, a.piece)
					for j = i + 1, #p.pieces do
						local gap = (post(a) - post(p.pieces[j])).Magnitude
						t.truthy(gap > 3, `{a.piece} and {p.pieces[j].piece} {gap} apart`)
					end
				end
				for _, m in p.marks do
					t.near(m.cframe.Position.Y, TOP + JunctionLayout.MARK_LIFT, 1e-6, m.kind)
				end
			end
		end
	end)
end
