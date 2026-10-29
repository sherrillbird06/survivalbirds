--!strict
-- Poses every nearby combatant rig (players, NPCs, dummies) with Util/Pose:
-- stance, look pitch, lean and two-handed hold. The local character uses live
-- camera and movement state; everyone else uses their replicated attributes
-- (Stance, AimPitch, Lean). Also sends this player's pitch and lean upstream.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local CombatConfig = require(Shared.Config.Combat)
local Pose = require(Shared.Util.Pose)
local CameraController = require(script.Parent.CameraController)
local MovementController = require(script.Parent.MovementController)
local WeaponController = require(script.Parent.WeaponController)

local POSE_DISTANCE = 300 -- rigs farther than this from the camera are left unposed
local SEND_INTERVAL = 0.1
local SEND_THRESHOLD = 0.03

local player = Players.LocalPlayer
local posers: { [Model]: Pose.Poser } = {}
local lastSent = { pitch = math.huge, lean = math.huge, at = 0 }

local PoseController = { priority = 80 }

local function numberAttribute(model: Model, name: string): number
	local value = model:GetAttribute(name)
	return if type(value) == "number" then value else 0
end

local function inputFor(model: Model): Pose.Input
	if model == player.Character then
		return {
			stance = MovementController.getStance(),
			pitch = CameraController.getPitch(),
			lean = CameraController.getLean(),
			armed = WeaponController.getEquipped() ~= nil,
		}
	end
	local stance = model:GetAttribute("Stance")
	return {
		stance = if type(stance) == "string" then stance else "Stand",
		pitch = numberAttribute(model, "AimPitch"),
		lean = numberAttribute(model, "Lean"),
		armed = model:FindFirstChildOfClass("Tool") ~= nil,
	}
end

local pending: { [Model]: boolean } = {}

-- The tag can replicate before the rig's joints do, so wait for the key joints first.
local function track(instance: Instance)
	if not instance:IsA("Model") or posers[instance] or pending[instance] then
		return
	end
	pending[instance] = true
	task.spawn(function()
		local lower = instance:WaitForChild("LowerTorso", 10)
		local upper = instance:WaitForChild("UpperTorso", 10)
		local ready = lower ~= nil
			and upper ~= nil
			and lower:WaitForChild("Root", 10) ~= nil
			and upper:WaitForChild("Waist", 10) ~= nil
			and instance:WaitForChild("RightLowerLeg", 10) ~= nil
		task.wait() -- the rest of the rig arrives in the same replication batch
		pending[instance] = nil
		local poser = if ready and instance.Parent then Pose.new(instance) else nil
		if poser and CollectionService:HasTag(instance, CombatConfig.COMBATANT_TAG) then
			posers[instance] = poser
		end
	end)
end

local function sendAim()
	local now = os.clock()
	local pitch, lean = CameraController.getPitch(), CameraController.getLean()
	if now - lastSent.at < SEND_INTERVAL then
		return
	end
	if
		math.abs(pitch - lastSent.pitch) < SEND_THRESHOLD
		and math.abs(lean - lastSent.lean) < SEND_THRESHOLD
	then
		return
	end
	lastSent.pitch, lastSent.lean, lastSent.at = pitch, lean, now
	Net.AimState:fireServer({ pitch = math.clamp(pitch, -1.4, 1.4), lean = math.clamp(lean, -1, 1) })
end

function PoseController.start()
	local tag = CombatConfig.COMBATANT_TAG
	CollectionService:GetInstanceAddedSignal(tag):Connect(track)
	CollectionService:GetInstanceRemovedSignal(tag):Connect(function(instance: Instance)
		if instance:IsA("Model") then
			posers[instance] = nil
		end
	end)
	for _, instance in CollectionService:GetTagged(tag) do
		track(instance)
	end

	-- Take last frame's offsets out before the Animator writes this frame's pose...
	RunService.PreAnimation:Connect(function()
		for _, poser in posers do
			poser:remove()
		end
	end)

	-- ...and layer this frame's offsets on top of it afterwards.
	RunService.PreSimulation:Connect(function(dt: number)
		local camera = Workspace.CurrentCamera
		local origin = if camera then camera.CFrame.Position else Vector3.zero
		for model, poser in posers do
			if model.Parent == nil then
				posers[model] = nil
			else
				local pivot = model.PrimaryPart
				if pivot and (pivot.Position - origin).Magnitude <= POSE_DISTANCE then
					poser:apply(dt, inputFor(model))
				end
			end
		end
		sendAim()
	end)
end

return PoseController
