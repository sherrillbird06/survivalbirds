--!strict
-- Authored clips own body regions by name (Config/Clips), and the pose layer (Util/Pose) lets go of
-- exactly those regions while they play (docs/superpowers/plans/2026-12-03-animation-set.md Task 1).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Clips = require(ReplicatedStorage.Shared.Config.Clips)
local Pose = require(ReplicatedStorage.Shared.Util.Pose)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)

local REGIONS = { "leftArm", "rightArm", "waist", "stance", "gait" }
local WRITTEN = CFrame.Angles(0.5, 0, 0) -- what "the Animator" put on the hip this frame

local function owned(values: { [string]: number }): Clips.Owned
	local out = {}
	for _, region in REGIONS do
		out[region] = values[region] or 0
	end
	return out :: any
end

-- The default R15 rig, held up in the air, a weapon in hand. No Humanoid: nothing simulates in a
-- spec, so its floor reads as air; without one the pose layer takes the rig as standing on ground.
local function rig(weaponId: string?): Model
	local model = Players:CreateHumanoidModelFromDescription(
		Instance.new("HumanoidDescription"),
		Enum.HumanoidRigType.R15
	)
	model:PivotTo(CFrame.new(0, 600, 0))
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = part.Name == "HumanoidRootPart"
		end
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:Destroy()
	end
	if weaponId then
		local def = Weapons.get(weaponId) :: Weapons.WeaponDef
		local tool = Instance.new("Tool")
		tool.Name = weaponId
		tool.Grip = def.grip
		local handle = Instance.new("Part")
		handle.Name = "Handle"
		handle.Size = Vector3.new(0.2, 0.2, 1)
		handle.Parent = tool
		tool.Parent = model
	end
	model.Parent = workspace
	return model
end

local function joint(model: Model, name: string): any
	for _, d in model:GetDescendants() do
		if (d:IsA("Motor6D") or d:IsA("AnimationConstraint")) and d.Name == name then
			return d
		end
	end
	error(`no {name} joint`)
end

local function angleBetween(a: CFrame, b: CFrame): number
	local _, angle = (a:Inverse() * b):ToAxisAngle()
	return math.abs(angle)
end

-- Runs the pose layer `frames` times with the hip written first each frame, as the Animator would,
-- and returns the hip and right shoulder transforms it leaves.
local function run(model: Model, clip: Clips.Owned, frames: number, velocity: Vector3?): (CFrame, CFrame)
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	root.AssemblyLinearVelocity = velocity or Vector3.zero
	local hip = joint(model, "LeftHip")
	local poser = Pose.new(model) :: Pose.Poser
	for _ = 1, frames do
		poser:remove()
		hip.Transform = WRITTEN
		poser:apply(1 / 60, { stance = "Stand", pitch = 0, lean = 0, armed = true, clip = clip })
	end
	local result = hip.Transform
	local shoulder = joint(model, "RightShoulder").Transform
	poser:remove()
	return result, shoulder
end

-- Where a part is as its joints place it, up to the root part (nothing steps the joints in a spec).
-- Joints are Motor6Ds or, on upgraded avatars, AnimationConstraints.
local function jointFrame(part: BasePart): CFrame
	for _, j in part:GetChildren() do
		if j:IsA("Motor6D") and j.Part1 == part and j.Part0 then
			return jointFrame(j.Part0) * j.C0 * j.Transform * j.C1:Inverse()
		elseif j:IsA("AnimationConstraint") and j.Attachment1 and j.Attachment0 then
			local a0, a1 = j.Attachment0 :: Attachment, j.Attachment1 :: Attachment
			if a1.Parent == part and a0.Parent and a0.Parent:IsA("BasePart") then
				return jointFrame(a0.Parent) * a0.CFrame * j.Transform * a1.CFrame:Inverse()
			end
		end
	end
	return part.CFrame
end

-- The lowest corner of either foot, above the root part's centre, as the joints place them.
local function lowestFoot(model: Model): number
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	local low = math.huge
	for _, name in { "LeftFoot", "RightFoot" } do
		local foot = model:FindFirstChild(name) :: BasePart
		local at, half = jointFrame(foot), foot.Size / 2
		for _, x in { -1, 1 } do
			for _, y in { -1, 1 } do
				for _, z in { -1, 1 } do
					low = math.min(low, (at * Vector3.new(x * half.X, y * half.Y, z * half.Z)).Y)
				end
			end
		end
	end
	return low - root.Position.Y
end

-- Runs the pose layer with a gait clip's pelvis and legs written first each frame, as the Animator
-- would, and returns how far the lowest foot ends up above where it stands at rest.
local function gaitFeet(model: Model, stance: string, rootY: number, legs: { number }): number
	local rest = lowestFoot(model)
	local poser = Pose.new(model) :: Pose.Poser
	local clip = owned({ gait = 1, waist = 1, leftArm = 1, rightArm = 1 })
	for _ = 1, 90 do
		poser:remove()
		joint(model, "Root").Transform = CFrame.new(0, rootY, 0) * CFrame.Angles(math.rad(-16), 0, 0)
		for _, side in { "Left", "Right" } do
			joint(model, side .. "Hip").Transform = CFrame.Angles(math.rad(legs[1]), 0, 0)
			joint(model, side .. "Knee").Transform = CFrame.Angles(math.rad(legs[2]), 0, 0)
			joint(model, side .. "Ankle").Transform = CFrame.Angles(math.rad(legs[3]), 0, 0)
		end
		poser:apply(1 / 60, { stance = stance :: any, pitch = 0, lean = 0, armed = false, clip = clip })
	end
	local above = lowestFoot(model) - rest
	poser:remove()
	for _, name in { "Root", "LeftHip", "LeftKnee", "LeftAnkle", "RightHip", "RightKnee", "RightAnkle" } do
		joint(model, name).Transform = CFrame.identity
	end
	return above
end

type Drive = {
	clip: Clips.Owned,
	frames: number?,
	velocity: Vector3?,
	stance: string?,
	armed: boolean?,
	watch: boolean?,
	written: { [string]: CFrame }?,
}

-- Runs the pose layer with the given joints written first each frame, as the Animator would, and
-- returns the transforms it leaves on the pelvis, waist, head and hips.
local function drive(model: Model, d: Drive): { [string]: CFrame }
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	root.AssemblyLinearVelocity = d.velocity or Vector3.zero
	local written: { [string]: CFrame } = d.written or {}
	local poser = Pose.new(model) :: Pose.Poser
	for _ = 1, d.frames or 120 do
		poser:remove()
		for name, value in written do
			joint(model, name).Transform = value
		end
		poser:apply(1 / 60, {
			stance = (d.stance or "Stand") :: any,
			pitch = 0,
			lean = 0,
			armed = d.armed ~= false,
			watch = d.watch,
			clip = d.clip,
		})
	end
	local out = {}
	for _, name in { "Root", "Waist", "Neck", "LeftHip" } do
		out[name] = joint(model, name).Transform
	end
	poser:remove()
	for name in written do
		joint(model, name).Transform = CFrame.identity
	end
	return out
end

local function yawOf(frame: CFrame): number
	local _, yaw = frame:ToEulerAnglesYXZ()
	return yaw
end

local SWING = { stance = 1, waist = 1, leftArm = 1, rightArm = 1 }

local function withRig(weaponId: string?, fn: (Model) -> ())
	local model = rig(weaponId)
	local ok, err = pcall(function()
		fn(model)
	end)
	model:Destroy()
	if not ok then
		error(err, 0)
	end
end

return function(t: Spec.T)
	t.test("a clip owns the regions its name says", function()
		local o = Clips.ownership({ { name = "AG_Clip_Knife_Swing2", weight = 0.6 } })
		for _, region in { "leftArm", "rightArm", "waist", "stance" } do
			t.near(o[region], 0.6, 1e-6, region)
		end
		t.equal(o.gait, 0, "a swing doesn't own the gait")
	end)

	t.test("the watch takes only the left arm", function()
		local o = Clips.ownership({ { name = "AG_Clip_Body_WatchHold", weight = 1 } })
		t.equal(o.leftArm, 1)
		t.equal(o.rightArm, 0)
		t.equal(o.waist, 0)
	end)

	t.test("a vault takes the legs, the waist and the left hand, never the gun hand", function()
		for _, clip in { "Vault", "MantleOneHand" } do
			local o = Clips.ownership({ { name = `AG_Clip_Body_{clip}`, weight = 1 } })
			for _, region in { "leftArm", "waist", "gait" } do
				t.equal(o[region], 1, `{clip} {region}`)
			end
			-- the legs as a move at speed has them (not the stance: that gives them to the stride)
			t.equal(o.stance, 0, `{clip} stance`)
			t.equal(o.rightArm, 0, `{clip} leaves the right arm to the hold`)
		end
		local o = Clips.ownership({ { name = "AG_Clip_Body_Mantle", weight = 1 } })
		t.equal(o.rightArm, 1, "with nothing in hand both hands go on the top")
		t.equal(o.gait, 1)
	end)

	t.test("a vault or a mantle plays its clip, one-handed with a weapon in hand", function()
		t.equal(Clips.forMove("Vault", false), "Vault")
		t.equal(Clips.forMove("Vault", true), "Vault")
		t.equal(Clips.forMove("Mantle", false), "Mantle")
		t.equal(Clips.forMove("Mantle", true), "MantleOneHand")
		t.equal(Clips.forMove("Slide", false), "Slide", "the slide has its own clip (slice piece 2)")
		t.equal(Clips.forMove("Roll", true), "Roll", "the roll too, armed or not")
		t.equal(Clips.forMove("Crouch", false), nil, "a stance has no move clip")
		for _, clip in { "Vault", "Mantle", "MantleOneHand" } do
			t.truthy(Clips.BODY[clip] ~= nil, `Body {clip} has a slot for its id`)
			t.equal(
				Clips.PRIORITY_OF[clip],
				Enum.AnimationPriority.Action4,
				`{clip} plays over a swing or a reload`
			)
		end
	end)

	t.test("only the run and the crouch-walk are gait loops, though the vault owns the gait too", function()
		for _, clip in { "Run", "RunLegs", "CrouchWalk", "CrouchWalkLegs" } do
			t.equal(Clips.isGaitLoop(clip), true, clip)
		end
		for _, clip in { "Vault", "Mantle", "MantleOneHand", "WatchHold" } do
			t.equal(Clips.isGaitLoop(clip), false, clip)
		end
	end)

	t.test("a gun's holster clip owns the arms", function()
		local o = Clips.ownership({ { name = "AG_Clip_R4Carbine_Holster", weight = 1 } })
		t.equal(o.leftArm, 1)
		t.equal(o.rightArm, 1)
		t.equal(o.waist, 0)
	end)

	t.test("a stopped track owns nothing, and other animations are ignored", function()
		local o = Clips.ownership({
			{ name = "AG_Clip_PipeClub_Critical", weight = 0 },
			{ name = "WalkAnim", weight = 1 },
		})
		for _, region in REGIONS do
			t.equal(o[region], 0, region)
		end
	end)

	t.test("a clip playing on another player's rig owns its regions by its id", function()
		-- a replicated track's Animation arrives renamed "Animation": only its id carries over
		t.equal(Clips.nameOf("Animation", Clips.WEAPONS.Knife.Swing1 :: string), "AG_Clip_Knife_Swing1")
		local digits = string.match(Clips.BODY.Run, "%d+$") :: string
		t.equal(Clips.nameOf("Animation", `http://www.roblox.com/asset/?id={digits}`), "AG_Clip_Body_Run")
		t.equal(Clips.nameOf("AG_Clip_Body_WatchHold", ""), "AG_Clip_Body_WatchHold", "a named clip keeps it")
		t.equal(Clips.nameOf("Animation", "rbxassetid://507766388"), "Animation", "a default animation")
		local o = Clips.ownership({ { name = Clips.nameOf("Animation", Clips.BODY.RunLegs), weight = 1 } })
		t.equal(o.gait, 1)
		t.equal(o.waist, 1)
		t.equal(o.rightArm, 0)
	end)

	t.test("the strongest track wins a region", function()
		local o = Clips.ownership({
			{ name = "AG_Clip_Body_Run", weight = 0.3 },
			{ name = "AG_Clip_ScrapMachete_Swing1", weight = 0.8 },
		})
		t.near(o.waist, 0.8, 1e-6)
		t.near(o.gait, 0.3, 1e-6)
		t.near(o.stance, 0.8, 1e-6)
	end)

	t.test("a reload or a jam cleared plays at Action3, over the fire and the swings", function()
		for _, clip in { "Reload", "Clear" } do
			t.equal(Clips.PRIORITY_OF[clip], Enum.AnimationPriority.Action3, clip)
		end
		t.equal(Clips.PRIORITY_OF.Fire, nil, "the fire stays at the combat priority")
		t.equal(Clips.PRIORITY, Enum.AnimationPriority.Action2)
	end)

	t.test("a kneeling search or pack stands back up after its hold, not as it fades out", function()
		for _, clip in { "SearchLow", "OpenPack", "LootBody" } do
			local rise = Clips.MOVE_TAIL[clip]
			t.truthy(rise ~= nil and rise >= 0.25 and rise <= 0.5, `{clip} rises after its hold ({rise})`)
		end
		t.equal(Clips.MOVE_TAIL.SearchMid, nil, "a search on foot has nothing to rise from")
	end)

	t.test("every clip name has regions and a priority", function()
		local function check(set: { [string]: any }, label: string)
			for name in set do
				local regions = Clips.OWNS[name]
				t.truthy(regions ~= nil and #regions > 0, `{label} {name} owns something`)
				local priority = Clips.PRIORITY_OF[name] or Clips.PRIORITY
				t.truthy(typeof(priority) == "EnumItem", `{label} {name} has a priority`)
			end
		end
		for id, set in Clips.WEAPONS do
			check(set :: any, id)
		end
		check(Clips.BODY :: any, "Body")
	end)

	t.test("every blade draws with its own clip", function()
		for _, id in { "Knife", "ScrapMachete", "PipeClub" } do
			local set = Clips.get(id)
			local clip = if set then set.Draw else nil
			t.truthy(clip ~= nil and string.match(clip, "^rbxassetid://%d+$") ~= nil, `{id} Draw`)
		end
	end)

	t.test("the watch and the mask have their clips", function()
		for _, move in
			{
				"WatchRaise",
				"WatchHold",
				"WatchLower",
				"MaskOn",
				"MaskOff",
				"MaskOnOneHand",
				"MaskOffOneHand",
			}
		do
			local clip = Clips.BODY[move]
			t.truthy(clip ~= nil and string.match(clip, "^rbxassetid://%d+$") ~= nil, `Body {move}`)
		end
		t.truthy(Clips.LOOPED.WatchHold == true, "the watch is held until put down")
	end)

	t.test("a gait loop plays at the speed the body moves", function()
		t.near(Clips.gaitSpeed("Run", 21), 1, 1e-6, "a sprint plays at its own speed")
		t.near(Clips.gaitSpeed("Run", 10.5), 0.5, 1e-6, "half as fast, half the rate")
		t.near(Clips.gaitSpeed("CrouchWalk", 30), 1.6, 1e-6, "never faster than 1.6")
		t.near(Clips.gaitSpeed("CrouchWalk", 0), Clips.GAIT_MIN, 1e-6, "never stopped dead")
		t.truthy(Clips.GAIT_MIN > 0, "a floor above zero")
		-- the planted feet sweep as far as the legs are long: shorter legs step faster
		t.near(Clips.gaitSpeed("Run", 21, Clips.GAIT_LEG), 1, 1e-6, "the clip rig's own legs")
		t.near(Clips.gaitSpeed("Run", 21, Clips.GAIT_LEG * 0.9), 1 / 0.9, 1e-6, "legs a tenth shorter")
		t.near(Clips.gaitSpeed("RunLegs", 10.5, Clips.GAIT_LEG * 1.25), 0.4, 1e-6, "longer legs, slower")
		t.near(Clips.gaitSpeed("Run", 21, 0), 1, 1e-6, "no legs measured: the rig's")
		t.near(Clips.GAIT_LEG, 0.822 + 0.926, 1e-3, "the players' blocky body's thigh and shin")
		for _, move in { "Run", "RunLegs", "CrouchWalk", "CrouchWalkLegs" } do
			local clip = Clips.BODY[move]
			t.truthy(clip ~= nil and string.match(clip, "^rbxassetid://%d+$") ~= nil, `Body {move}`)
			t.truthy(Clips.LOOPED[move] == true, `{move} loops`)
		end
	end)

	t.test("a gait loop starts and stops cleanly", function()
		t.equal(Clips.chooseGait("Sprint", 21, 21, nil), "Run", "sprinting ahead runs")
		t.equal(Clips.chooseGait("Sprint", 6, 6, nil), nil, "too slow to start the run")
		t.equal(Clips.chooseGait("Sprint", 6, 6, "Run"), "Run", "but a run slowing to it keeps going")
		t.equal(Clips.chooseGait("Sprint", 3, 3, "Run"), nil, "and stops at a walk")
		t.equal(Clips.chooseGait("Sprint", 21, 0, nil), nil, "sprinting sideways stays procedural")
		t.equal(Clips.chooseGait("Crouch", 7, 7, nil), "CrouchWalk", "crouching ahead walks")
		t.equal(Clips.chooseGait("Crouch", 7, 0, nil), nil, "a crouch sideways stays procedural")
		t.equal(Clips.chooseGait("Crouch", 1, 1, nil), nil, "too slow to start the walk")
		t.equal(
			Clips.chooseGait("Crouch", 1, 1, "CrouchWalk"),
			"CrouchWalk",
			"but a walk slowing keeps going"
		)
		t.equal(Clips.chooseGait("Crouch", 0.3, 0.3, "CrouchWalk"), nil, "and stops when it stops")
		-- walking ahead plays the planted walk loop (the pose layer's until it is uploaded)
		t.equal(Clips.chooseGait("Walk", 12, 12, nil), "Walk", "walking ahead walks")
		t.equal(Clips.chooseGait("Walk", 12, 0, nil), nil, "walking sideways stays procedural")
		t.equal(Clips.chooseGait("Walk", 2, 2, nil), nil, "too slow to start the walk")
		t.equal(Clips.chooseGait("Walk", 3, 3, "Walk"), "Walk", "but a walk slowing keeps going")
		t.equal(Clips.chooseGait("Walk", 1, 1, "Walk"), nil, "and stops when it stops")
		t.near(Clips.gaitSpeed("Walk", 12), 1, 1e-6, "a walk plays at its own speed")
		t.near(Clips.gaitSpeed("WalkLegs", 6), 0.5, 1e-6, "and its Legs loop the same")
		t.truthy(Clips.LOOPED.Walk == true and Clips.LOOPED.WalkLegs == true, "the walk loops")
		t.truthy(Clips.PRIORITY_OF.Walk == Enum.AnimationPriority.Movement, "at Movement")
		t.truthy(
			Clips.OWNS.Walk == Clips.OWNS.Run and Clips.OWNS.WalkLegs == Clips.OWNS.RunLegs,
			"owning as the run"
		)
		t.equal(Clips.chooseGait("Slide", 30, 30, "Run"), nil, "and so is anything else")
	end)

	t.test("a gait clip's feet stand where the rig's own feet stand, whatever its legs' length", function()
		withRig(nil, function(model)
			local CROUCH = { 96, -130, 54 }
			local deep = gaitFeet(model, "Crouch", -1.6, CROUCH)
			t.near(deep, 0, 0.03, `a crouch keyed too deep for these legs stands up onto them ({deep})`)
			local shallow = gaitFeet(model, "Crouch", -0.6, CROUCH)
			t.near(shallow, 0, 0.03, `and one keyed too shallow comes down onto them ({shallow})`)
			local sunk = gaitFeet(model, "Stand", -0.4, { 16, 0, 0 })
			t.near(sunk, 0, 0.03, `a run's foot never goes into the ground ({sunk})`)
			local flying = gaitFeet(model, "Stand", 0.15, { 16, 0, 0 })
			t.truthy(flying > 0.1, `but its flight between steps is kept ({flying})`)
		end)
	end)

	t.test("an owned stance is left to the clip while standing", function()
		withRig("Knife", function(model)
			local hip = run(model, owned({ stance = 1, waist = 1, leftArm = 1, rightArm = 1 }), 90)
			t.truthy(
				angleBetween(hip, WRITTEN) < 1e-3,
				`the hip is the clip's ({angleBetween(hip, WRITTEN)})`
			)
		end)
	end)

	t.test("an unowned stance is the layer's", function()
		withRig("Knife", function(model)
			local hip = run(model, Clips.NONE, 90)
			t.truthy(angleBetween(hip, WRITTEN) > 0.05, `the knees go soft ({angleBetween(hip, WRITTEN)})`)
		end)
	end)

	t.test("on the move the gait keeps the legs even under a swing", function()
		withRig("Knife", function(model)
			local clip = owned({ stance = 1, waist = 1, leftArm = 1, rightArm = 1 })
			local hip = run(model, clip, 120, Vector3.new(0, 0, -20))
			t.truthy(angleBetween(hip, WRITTEN) > 0.05, `the gait has the hip ({angleBetween(hip, WRITTEN)})`)
		end)
	end)

	t.test("each gait loop steps at the cadence it was made at", function()
		-- gait_clips.py: 38, 28 and 42 frames at 60 fps, two steps a cycle (reference pack, Fluid
		-- animation A1: jog 3.2, sprint 4.2, crouch 2.8 steps/s)
		local made: { [string]: { frames: number, steps: number } } = {
			Walk = { frames = 38, steps = 3.2 },
			Run = { frames = 28, steps = 4.2 },
			CrouchWalk = { frames = 42, steps = 2.8 },
		}
		for clip, expected in made do
			local gait = (Clips.GAIT :: { [string]: { speed: number, cycle: number }? })[clip]
			t.truthy(gait ~= nil, `{clip} is a gait loop`)
			if gait then
				t.near(gait.cycle, expected.frames / 60, 1e-6, `{clip}'s cycle is its frames`)
				local steps = 2 / gait.cycle
				t.truthy(math.abs(steps - expected.steps) <= 0.1 * expected.steps, `{clip} steps {steps}/s`)
			end
		end
	end)

	t.test("a gait loop's own head motion is kept on the move", function()
		-- the loops key the Neck (the head's nod after each contact, steadied against the lean and the
		-- chest's turn); the layer's own head steadying is for its own gait, not a loop's
		withRig(nil, function(model)
			local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
			root.AssemblyLinearVelocity = Vector3.new(0, 0, -12)
			local neck = joint(model, "Neck")
			local keyed = CFrame.Angles(math.rad(-4), math.rad(2), 0)
			local poser = Pose.new(model) :: Pose.Poser
			local clip = owned({ gait = 1, waist = 1 })
			for _ = 1, 120 do
				poser:remove()
				neck.Transform = keyed
				poser:apply(1 / 60, { stance = "Stand", pitch = 0, lean = 0, armed = false, clip = clip })
			end
			local kept = angleBetween(neck.Transform, keyed)
			-- with nothing owning the gait, or a swing over the loop, the layer still levels the head
			local function leveled(by: Clips.Owned): number
				for _ = 1, 120 do
					poser:remove()
					neck.Transform = keyed
					poser:apply(1 / 60, { stance = "Stand", pitch = 0, lean = 0, armed = false, clip = by })
				end
				return angleBetween(neck.Transform, keyed)
			end
			local alone = leveled(Clips.NONE)
			local swung = leveled(owned({ gait = 1, waist = 1, stance = 1 }))
			poser:remove()
			t.truthy(kept < math.rad(0.5), `the head is the loop's ({math.deg(kept)} deg off)`)
			t.truthy(alone > math.rad(2), `the layer's own gait levels it ({math.deg(alone)} deg)`)
			t.truthy(swung > math.rad(2), `and so does a swing over the loop ({math.deg(swung)} deg)`)
		end)
	end)

	t.test("a gait loop picks up after a roll where the roll's feet are", function()
		local walk = Clips.gaitEntry("Roll", "Walk")
		t.truthy(walk ~= nil and walk >= 0 and walk < 1, `a walk after the roll starts part-way ({walk})`)
		t.equal(Clips.gaitEntry("Roll", "WalkLegs"), walk, "armed or not")
		local runEntry = Clips.gaitEntry("Roll", "Run")
		t.truthy(runEntry ~= nil and runEntry >= 0 and runEntry < 1, `and so does a run ({runEntry})`)
		local crouch = Clips.gaitEntry("Slide", "CrouchWalkLegs")
		t.truthy(
			crouch ~= nil and crouch >= 0 and crouch < 1,
			`a slide rises into the crouch-walk ({crouch})`
		)
		t.equal(Clips.gaitEntry(nil, "Walk"), nil, "from nothing in particular it starts where it is")
		t.equal(Clips.gaitEntry("Mantle", "Walk"), nil, "and after a move with no entry too")
		local vault = Clips.gaitEntry("Vault", "Walk")
		t.truthy(vault ~= nil and vault >= 0 and vault < 1, `a vault lands into the walk ({vault})`)
		t.truthy(Clips.MOVE_OUT_FADE > 0 and Clips.MOVE_OUT_FADE <= 0.12, "a move hands over quickly")
		for move in Clips.GAIT_ENTRY do
			local tail = Clips.MOVE_TAIL[move]
			t.truthy(
				tail ~= nil and tail >= Clips.MOVE_OUT_FADE,
				`{move} plays on under its fade-out ({tail})`
			)
		end
	end)

	t.test("a roll, a slide, a vault or a mantle keeps the legs it keyed at full speed", function()
		for _, move in { "Roll", "Slide", "Vault", "Mantle", "MantleOneHand" } do
			withRig("Knife", function(model)
				local regions = {}
				for _, region in Clips.OWNS[move] do
					regions[region] = 1
				end
				local hip = run(model, owned(regions), 120, Vector3.new(0, 0, -25))
				local off = angleBetween(hip, WRITTEN)
				t.truthy(off < 1e-3, `{move}: the hip is the clip's, not the layer's stride ({off})`)
			end)
		end
	end)

	t.test("the gait clip takes the legs on the move", function()
		withRig("Knife", function(model)
			local hip = run(model, owned({ gait = 1, waist = 1 }), 120, Vector3.new(0, 0, -20))
			t.truthy(
				angleBetween(hip, WRITTEN) < 1e-3,
				`the hip is the clip's ({angleBetween(hip, WRITTEN)})`
			)
		end)
	end)

	t.test("a swing outranks a gait loop: on the move the layer's gait keeps the legs", function()
		withRig("Knife", function(model)
			local both = owned({ gait = 1, stance = 1, waist = 1, leftArm = 1, rightArm = 1 })
			local pose = drive(model, {
				clip = both,
				stance = "Crouch",
				velocity = Vector3.new(0, 0, -7),
				written = { LeftHip = WRITTEN },
			})
			local off = angleBetween(pose.LeftHip, WRITTEN)
			t.truthy(off > 0.05, `the crouch-walk's gait has the hip, not the swing's stance ({off})`)
		end)
	end)

	t.test("a swing while crouched keeps the crouch", function()
		local crouched: { [string]: CFrame }, swinging: { [string]: CFrame }
		withRig("Knife", function(model)
			crouched = drive(model, { clip = Clips.NONE, stance = "Crouch" })
		end)
		withRig("Knife", function(model)
			swinging = drive(model, {
				clip = owned(SWING),
				stance = "Crouch",
				written = { LeftHip = WRITTEN, Root = CFrame.new(0, 0.3, 0) },
			})
		end)
		local hip = angleBetween(crouched.LeftHip, swinging.LeftHip)
		t.truthy(hip < 0.01, `the hip stays crouched ({hip})`) -- float rounding through the lerps
		local drop = crouched.Root.Position.Y - swinging.Root.Position.Y
		t.near(drop, 0, 1e-3, `and the body stays down ({drop})`)
	end)

	t.test("a swing's own head turn isn't turned again standing still", function()
		withRig("Knife", function(model)
			local keyed = CFrame.Angles(0, 0.22, 0)
			local pose = drive(model, { clip = owned(SWING), written = { Neck = keyed } })
			local off = angleBetween(pose.Neck, keyed)
			t.truthy(off < 1e-3, `the head is the clip's ({math.deg(off)} degrees off)`)
		end)
	end)

	t.test("with a gait loop on the shoulders the head looks ahead", function()
		withRig("Knife", function(model)
			local pose =
				drive(model, { clip = owned({ gait = 1, waist = 1 }), velocity = Vector3.new(0, 0, -20) })
			local yaw = yawOf(pose.Neck)
			t.truthy(math.abs(yaw) < 0.02, `the head isn't turned off to the side ({math.deg(yaw)})`)
		end)
	end)

	t.test("the head tips down to read the watch under the watch clip", function()
		withRig(nil, function(model)
			local pose = drive(model, { clip = owned({ leftArm = 1 }), armed = false, watch = true })
			local tip = angleBetween(pose.Neck, CFrame.identity)
			t.truthy(tip > 0.2, `the head dips to the wrist ({math.deg(tip)} degrees)`)
		end)
	end)

	t.test("a gait loop is never played faster than the body goes", function()
		for clip, gait in Clips.GAIT do
			local slowest = Clips.GAIT_HOLD[clip]
			t.near(
				Clips.gaitSpeed(clip, slowest) * gait.speed,
				slowest,
				1e-6,
				`{clip} held at {slowest} studs/s`
			)
		end
	end)

	t.test("a gait loop's legs turn toward a diagonal as the layer's do, the shoulders kept ahead", function()
		withRig("Knife", function(model)
			local pose =
				drive(model, { clip = owned({ gait = 1, waist = 1 }), velocity = Vector3.new(14, 0, -14) })
			local hips, waist = yawOf(pose.Root), yawOf(pose.Waist)
			t.truthy(math.abs(hips) > math.rad(30), `the hips turn toward the way they go ({math.deg(hips)})`)
			local shoulders = hips + waist
			t.truthy(
				math.abs(shoulders) < math.rad(3),
				`and the shoulders face ahead ({math.deg(shoulders)})`
			)
		end)
	end)

	t.test("the watch clip leaves the gun hold alone", function()
		local alone: CFrame, watching: CFrame
		withRig("Knife", function(model)
			local _, shoulder = run(model, Clips.NONE, 90)
			alone = shoulder
		end)
		withRig("Knife", function(model)
			local _, shoulder = run(model, owned({ leftArm = 1 }), 90)
			watching = shoulder
		end)
		t.truthy(
			angleBetween(alone, watching) < 1e-3,
			`the right arm holds ({angleBetween(alone, watching)})`
		)
	end)

	t.test("a round fired mid-draw takes the hand off the holster and onto the gun", function()
		-- the right shoulder a sixth of a second into the draw, or with none under way
		local function shoulder(drawing: boolean, fires: boolean): CFrame
			local at = CFrame.identity
			withRig("P9Sidearm", function(model)
				local poser = Pose.new(model) :: Pose.Poser
				for frame = 1, 70 do
					local into = (frame - 60) / 60
					poser:remove()
					if fires and frame == 62 then
						poser:fired()
					end
					poser:apply(1 / 60, {
						stance = "Stand",
						pitch = 0,
						lean = 0,
						armed = true,
						action = if drawing and into >= 0 then { id = "DrawHip", t = into } else nil,
					})
				end
				at = joint(model, "RightShoulder").Transform
				poser:remove()
			end)
			return at
		end
		local holding = shoulder(false, true)
		local cut, drawn =
			angleBetween(holding, shoulder(true, true)), angleBetween(holding, shoulder(true, false))
		t.truthy(cut < math.rad(8), `on the gun ({math.deg(cut)} degrees off)`)
		t.truthy(drawn > cut * 3, `unlike a draw left to play ({math.deg(drawn)})`)
	end)
end
