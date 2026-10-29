--!strict
-- Builds quest giver NPCs on their "QuestGiver" spots: an R15 body in the
-- giver's colors, anchored and facing the spot's front, with a Talk prompt.
-- They are not combatants. The client adds the name tag and quest marker.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local QuestGivers = require(ReplicatedStorage.Shared.Config.QuestGivers)

export type Spawned = { model: Model, root: BasePart }

local NPC_TAG = "QuestGiverNpc" -- on the model; GiverId attribute

local folder: Folder? = nil

local Givers = {}

Givers.NPC_TAG = NPC_TAG

function Givers.build(spot: BasePart, giver: QuestGivers.Giver, onTalk: (Player) -> ()): Spawned
	if folder == nil then
		local created = Instance.new("Folder")
		created.Name = "QuestGivers"
		created.Parent = Workspace
		folder = created
	end

	local description = Instance.new("HumanoidDescription")
	description.HeadColor = giver.skin
	description.LeftArmColor = giver.skin
	description.RightArmColor = giver.skin
	description.TorsoColor = giver.torso
	description.LeftLegColor = giver.legs
	description.RightLegColor = giver.legs
	local model = Players:CreateHumanoidModelFromDescription(description, Enum.HumanoidRigType.R15)
	model.Name = giver.displayName
	for _, name in { "Animate", "Health" } do
		local script = model:FindFirstChild(name)
		if script then
			script:Destroy()
		end
	end

	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	humanoid.DisplayName = giver.displayName
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None -- the client draws its own tag
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	root.Anchored = true
	model:PivotTo(spot.CFrame * CFrame.new(0, spot.Size.Y / 2 + humanoid.HipHeight + root.Size.Y / 2, 0))
	model:SetAttribute("GiverId", giver.id)
	model:AddTag(NPC_TAG)

	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = "Talk"
	prompt.ObjectText = `{giver.displayName} · {giver.title}`
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 8
	prompt.RequiresLineOfSight = false
	prompt.Parent = root
	prompt.Triggered:Connect(onTalk)

	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent -- markers and waypoints need far givers
	model.Parent = folder
	return { model = model, root = root }
end

return Givers
