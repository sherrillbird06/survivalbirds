--!strict
-- Authored clips own body regions by name (Config/Clips), and the pose layer (Util/Pose) lets go of
-- exactly those regions while they play (docs/superpowers/plans/2026-12-03-animation-set.md Task 1).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Clips = require(ReplicatedStorage.Shared.Config.Clips)
local Pose = require(ReplicatedStorage.Shared.Util.Pose)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local Guard = require(ReplicatedStorage.Shared.Config.Guard)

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

	t.test("every melee weapon has its guard clips", function()
		for _, id in { "Knife", "ScrapMachete", "PipeClub" } do
			local set = Clips.get(id)
			t.truthy(set ~= nil, `{id} has clips`)
			for _, move in { "Block", "Parry", "Deflect", "Blocked", "Recoil" } do
				local clip = (set :: any)[move]
				t.truthy(clip ~= nil and string.match(clip, "^rbxassetid://%d+$") ~= nil, `{id} {move}`)
			end
		end
		t.truthy(Clips.LOOPED.Block == true, "the block loops")
		t.truthy(not Clips.LOOPED.Parry, "the parry plays once")
		t.equal(Clips.TIMES.Recoil, Guard.PARRY_STUN, "the recoil is authored for the parry stun")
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
		t.near(Clips.gaitSpeed("CrouchWalk", 0), 0.4, 1e-6, "never slower than 0.4")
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
		t.equal(Clips.chooseGait("Walk", 12, 12, nil), nil, "walking is the pose layer's")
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

	t.test("the gait clip takes the legs on the move", function()
		withRig("Knife", function(model)
			local hip = run(model, owned({ gait = 1, waist = 1 }), 120, Vector3.new(0, 0, -20))
			t.truthy(
				angleBetween(hip, WRITTEN) < 1e-3,
				`the hip is the clip's ({angleBetween(hip, WRITTEN)})`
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
end
