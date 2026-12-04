-- Studio step (Edit DataModel, via execute_luau): prints, as JSON, what the full-body clip author
-- (assets/blender/scripts/body_lib.py) needs from the game: every R15 joint of the default rig
-- (parent and child part, C0 and C1 as CFrame components, the child part's size), and the joint
-- transforms Util/Pose draws with each melee weapon out, standing still, look level (90 frames, no
-- Animator, so each Transform is the layer's own offset). Run after sync.luau:
--     loadstring(HttpService:GetAsync("http://127.0.0.1:8767/scripts/studio/capture_stance.luau", true))()

local Players = game:GetService("Players")
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Pose = require(ReplicatedStorage.Shared.Util.Pose)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local Clips = require(ReplicatedStorage.Shared.Config.Clips)

local JOINTS = {
	"Root",
	"Waist",
	"Neck",
	"LeftShoulder",
	"RightShoulder",
	"LeftElbow",
	"RightElbow",
	"LeftWrist",
	"RightWrist",
	"LeftHip",
	"RightHip",
	"LeftKnee",
	"RightKnee",
	"LeftAnkle",
	"RightAnkle",
}

local function round(c: CFrame): { number }
	local out = {}
	for i, v in { c:GetComponents() } do
		out[i] = math.round(v * 1e5) / 1e5
	end
	return out
end

local function rig(): Model
	local model = Players:CreateHumanoidModelFromDescription(
		Instance.new("HumanoidDescription"),
		Enum.HumanoidRigType.R15
	)
	model:PivotTo(CFrame.new(0, 700, 0))
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = part.Name == "HumanoidRootPart"
		end
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:Destroy() -- nothing simulates here: without one the layer takes the rig as on the ground
	end
	model.Parent = workspace
	return model
end

local function jointsOf(model: Model): { [string]: any }
	local found = {}
	for _, d in model:GetDescendants() do
		if (d:IsA("Motor6D") or d:IsA("AnimationConstraint")) and table.find(JOINTS, d.Name) then
			found[d.Name] = d
		end
	end
	return found
end

local out = { joints = {}, stances = {} }
local model = rig()
for name, joint in jointsOf(model) do
	local part0, part1, c0, c1
	if joint:IsA("Motor6D") then
		part0, part1, c0, c1 = joint.Part0, joint.Part1, joint.C0, joint.C1
	else
		local a0, a1 = joint.Attachment0 :: Attachment, joint.Attachment1 :: Attachment
		part0, part1, c0, c1 = a0.Parent, a1.Parent, a0.CFrame, a1.CFrame
	end
	out.joints[name] = {
		parent = part0.Name,
		child = part1.Name,
		c0 = round(c0),
		c1 = round(c1),
		size = { part1.Size.X, part1.Size.Y, part1.Size.Z },
	}
end
model:Destroy()

for _, id in { "Knife", "ScrapMachete", "PipeClub" } do
	local m = rig()
	local def = Weapons.get(id) :: Weapons.WeaponDef
	local tool = Instance.new("Tool")
	tool.Name = id
	tool.Grip = def.grip
	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = Vector3.new(0.2, 0.2, 1)
	handle.Parent = tool
	tool.Parent = m
	local poser = Pose.new(m) :: Pose.Poser
	for _ = 1, 90 do
		poser:remove()
		poser:apply(1 / 60, { stance = "Stand", pitch = 0, lean = 0, armed = true, clip = Clips.NONE })
	end
	local stance = {}
	for name, joint in jointsOf(m) do
		stance[name] = round(joint.Transform)
	end
	out.stances[id] = stance
	poser:remove()
	m:Destroy()
end

return HttpService:JSONEncode(out)
