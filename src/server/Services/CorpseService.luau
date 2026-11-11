--!strict
-- Human deaths: the joints turn into limited ball sockets so the body falls from
-- the shot that killed it, on the server so every player sees the same fall. Once
-- it settles it's anchored, which stops the physics cost and leaves a stiff corpse.
-- Corpses never block people or shots. Creatures play death clips instead.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local CombatConfig = require(ReplicatedStorage.Shared.Config.Combat)
local CollisionGroups = require(script.Parent.Parent.Util.CollisionGroups)
local CombatService = require(script.Parent.CombatService)

type Joint = Motor6D | AnimationConstraint

local CORPSE = CombatConfig.CORPSE
local BODY_PARTS = {
	"Head",
	"UpperTorso",
	"LowerTorso",
	"LeftUpperArm",
	"LeftLowerArm",
	"LeftHand",
	"RightUpperArm",
	"RightLowerArm",
	"RightHand",
	"LeftUpperLeg",
	"LeftLowerLeg",
	"LeftFoot",
	"RightUpperLeg",
	"RightLowerLeg",
	"RightFoot",
}
-- How far each joint may bend, in degrees: cone, twist.
local LIMITS: { [string]: { cone: number, twist: number } } = {
	Neck = { cone = 28, twist = 30 },
	Waist = { cone = 26, twist = 18 },
	LeftShoulder = { cone = 95, twist = 40 },
	RightShoulder = { cone = 95, twist = 40 },
	LeftElbow = { cone = 62, twist = 8 },
	RightElbow = { cone = 62, twist = 8 },
	LeftWrist = { cone = 30, twist = 10 },
	RightWrist = { cone = 30, twist = 10 },
	LeftHip = { cone = 58, twist = 18 },
	RightHip = { cone = 58, twist = 18 },
	LeftKnee = { cone = 62, twist = 6 },
	RightKnee = { cone = 62, twist = 6 },
	LeftAnkle = { cone = 24, twist = 8 },
	RightAnkle = { cone = 24, twist = 8 },
}

local folder: Folder? = nil
local corpses: { Model } = {}

local CorpseService = { priority = 25 }

local function corpseFolder(): Folder
	if folder == nil then
		local made = Instance.new("Folder")
		made.Name = "Corpses"
		made.Parent = Workspace
		folder = made
	end
	return folder :: Folder
end

local function attachmentsOf(joint: Joint): (Attachment?, Attachment?)
	if joint:IsA("AnimationConstraint") then
		return joint.Attachment0, joint.Attachment1
	end
	local motor = joint :: Motor6D
	local part0, part1 = motor.Part0, motor.Part1
	if part0 == nil or part1 == nil then
		return nil, nil
	end
	local a0 = Instance.new("Attachment")
	a0.Name = "RagdollSocket"
	a0.CFrame = motor.C0
	a0.Parent = part0
	local a1 = Instance.new("Attachment")
	a1.Name = "RagdollSocket"
	a1.CFrame = motor.C1
	a1.Parent = part1
	return a0, a1
end

local function freeze(model: Model)
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("BasePart") then
			descendant.Anchored = true
		elseif descendant:IsA("BallSocketConstraint") then
			descendant:Destroy()
		end
	end
end

local function remove(model: Model)
	local index = table.find(corpses, model)
	if index then
		table.remove(corpses, index)
	end
	model:Destroy()
end

local function speedOf(model: Model): number
	local fastest = 0
	for _, name in BODY_PARTS do
		local part = model:FindFirstChild(name)
		if part and part:IsA("BasePart") then
			fastest = math.max(fastest, part.AssemblyLinearVelocity.Magnitude)
		end
	end
	return fastest
end

-- The push of the killing shot: mostly through the torso, more on the part it hit.
local function push(model: Model, root: BasePart)
	local hit = CombatService.lastHit(model)
	local direction = if hit then hit.direction else -root.CFrame.LookVector
	local power = if hit then hit.power else 0.5
	local speed = CORPSE.pushMin + (CORPSE.pushMax - CORPSE.pushMin) * power
	local velocity = direction * speed + Vector3.yAxis * CORPSE.pushUp
	for _, name in BODY_PARTS do
		local part = model:FindFirstChild(name)
		if part and part:IsA("BasePart") then
			local share = if name == "UpperTorso" or name == "Head" then 1 else CORPSE.limbShare
			if hit and hit.part == part then
				share = 1.4
			end
			part:ApplyImpulse(velocity * part.AssemblyMass * share)
		end
	end
end

local function ragdoll(model: Model, humanoid: Humanoid)
	local root = model:FindFirstChild("HumanoidRootPart")
	if root == nil or not root:IsA("BasePart") then
		return
	end
	humanoid.AutoRotate = false
	local animator = humanoid:FindFirstChildOfClass("Animator")
	if animator then
		for _, track in animator:GetPlayingAnimationTracks() do
			track:Stop(0)
		end
	end
	for _, descendant in root:GetDescendants() do
		if descendant:IsA("Constraint") or descendant:IsA("BodyMover") then
			descendant:Destroy() -- what steered it while alive (facing, dives)
		end
	end
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("Motor6D") or descendant:IsA("AnimationConstraint") then
			local joint = descendant :: Joint
			if joint.Name == "Root" then
				-- the root stays rigid on the hips, so the camera and loot can follow the body
				local lower = model:FindFirstChild("LowerTorso") :: BasePart?
				if lower then
					local weld = Instance.new("WeldConstraint")
					weld.Part0 = root
					weld.Part1 = lower
					weld.Parent = root
				end
			else
				local limit = LIMITS[joint.Name]
				if limit then
					local a0, a1 = attachmentsOf(joint)
					if a0 and a1 then
						local socket = Instance.new("BallSocketConstraint")
						socket.Attachment0 = a0
						socket.Attachment1 = a1
						socket.LimitsEnabled = true
						socket.UpperAngle = limit.cone
						socket.TwistLimitsEnabled = true
						socket.TwistLowerAngle = -limit.twist
						socket.TwistUpperAngle = limit.twist
						socket.MaxFrictionTorque = CORPSE.jointFriction
						socket.Parent = a0.Parent
					end
				end
			end
			(joint :: Instance & { Enabled: boolean }).Enabled = false
		end
	end
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("BasePart") then
			descendant.CanQuery = false
			descendant.CanTouch = false
			descendant.CollisionGroup = CollisionGroups.CORPSES
			descendant.CanCollide = table.find(BODY_PARTS, descendant.Name) ~= nil
		end
	end
	root.CanCollide = false
	root.Massless = true
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("BasePart") and not descendant.Anchored then
			pcall(function()
				descendant:SetNetworkOwner(nil)
			end)
		end
	end

	CollectionService:RemoveTag(model, CombatConfig.COMBATANT_TAG)
	model.Parent = corpseFolder()
	task.defer(push, model, root)

	table.insert(corpses, model)
	while #corpses > CORPSE.maxBodies do
		remove(corpses[1])
	end
	task.spawn(function()
		local started = os.clock()
		task.wait(CORPSE.settleMin)
		while
			model.Parent
			and os.clock() - started < CORPSE.settleMax
			and speedOf(model) > CORPSE.settleSpeed
		do
			task.wait(0.25)
		end
		if model.Parent then
			freeze(model)
		end
	end)
	task.delay(CORPSE.lifetime, function()
		if model.Parent then
			remove(model)
		end
	end)
end

local function setup(instance: Instance)
	if not instance:IsA("Model") or CollectionService:HasTag(instance, CombatConfig.CREATURE_RIG_TAG) then
		return
	end
	local model = instance
	task.spawn(function()
		local humanoid = model:FindFirstChildOfClass("Humanoid") or model:WaitForChild("Humanoid", 5)
		if humanoid == nil or not humanoid:IsA("Humanoid") or humanoid:GetAttribute("CorpseReady") then
			return
		end
		if model:FindFirstChild("UpperTorso") == nil and model:WaitForChild("UpperTorso", 5) == nil then
			return -- not an R15 body (test dummies)
		end
		humanoid:SetAttribute("CorpseReady", true)
		humanoid.BreakJointsOnDeath = false
		humanoid.Died:Once(function()
			ragdoll(model, humanoid)
		end)
	end)
end

-- Leaves a copy of a body in the world, for a character about to be removed.
function CorpseService.keep(model: Model)
	freeze(model)
	model.Archivable = true
	local copy: Model? = model:Clone()
	model.Archivable = false
	if copy == nil then
		return
	end
	for _, descendant in copy:GetDescendants() do
		if descendant:IsA("BaseScript") then
			descendant:Destroy()
		end
	end
	copy.Parent = corpseFolder()
	table.insert(corpses, copy)
	while #corpses > CORPSE.maxBodies do
		remove(corpses[1])
	end
	task.delay(CORPSE.lifetime, function()
		if copy.Parent then
			remove(copy)
		end
	end)
end

function CorpseService.start()
	local tag = CombatConfig.COMBATANT_TAG
	CollectionService:GetInstanceAddedSignal(tag):Connect(setup)
	for _, instance in CollectionService:GetTagged(tag) do
		setup(instance)
	end
end

return CorpseService
