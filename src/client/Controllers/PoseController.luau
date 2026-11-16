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
local Types = require(Shared.Types)
local CombatConfig = require(Shared.Config.Combat)
local Pose = require(Shared.Util.Pose)
local Weapons = require(Shared.Config.Weapons)
local CameraController = require(script.Parent.CameraController)
local MovementController = require(script.Parent.MovementController)
local WeaponController = require(script.Parent.WeaponController)
local GuardController = require(script.Parent.GuardController)

local POSE_DISTANCE = 300 -- rigs farther than this from the camera are left unposed
local SEND_INTERVAL = 0.1
local SEND_THRESHOLD = 0.03
local LOCAL_FLINCH = 0.55 -- your own body moves less: the camera and screen carry most of it

local SPRINT_SPEED = 15

local player = Players.LocalPlayer
local posers: { [Model]: Pose.Poser } = {}
local reloadStarted: { [Model]: number? } = setmetatable({}, { __mode = "k" }) :: any
local lastSent = { pitch = math.huge, lean = math.huge, aiming = false, at = 0 }

local PoseController = { priority = 80 }

local function numberAttribute(model: Model, name: string): number
	local value = model:GetAttribute(name)
	return if type(value) == "number" then value else 0
end

local function isSprinting(model: Model): boolean
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root == nil then
		return false
	end
	local velocity = root.AssemblyLinearVelocity
	return Vector3.new(velocity.X, 0, velocity.Z).Magnitude > SPRINT_SPEED
end

-- How far through its reload another rig is, from when its Reloading attribute came on.
local function reloadPhaseOf(model: Model): number?
	local started = reloadStarted[model]
	local tool = model:FindFirstChildOfClass("Tool")
	local def = if tool then Weapons.get(tool.Name) else nil
	if started == nil or def == nil then
		return nil
	end
	return math.min(1, (os.clock() - started) / def.reloadTime)
end

local function inputFor(model: Model): Pose.Input
	if model == player.Character then
		return {
			stance = MovementController.getStance(),
			pitch = CameraController.getPitch(),
			lean = CameraController.getLean(),
			armed = WeaponController.getEquipped() ~= nil,
			aiming = CameraController.isAiming(),
			sprinting = MovementController.getState() == "Sprint",
			reload = WeaponController.getReloadProgress(),
			guard = GuardController.isRaised(),
		}
	end
	local stance = model:GetAttribute("Stance")
	local tool = model:FindFirstChildOfClass("Tool")
	return {
		stance = if type(stance) == "string" then stance else "Stand",
		pitch = numberAttribute(model, "AimPitch"),
		lean = numberAttribute(model, "Lean"),
		armed = tool ~= nil and Weapons.get(tool.Name) ~= nil,
		aiming = model:GetAttribute("Aiming") == true,
		sprinting = isSprinting(model),
		reload = reloadPhaseOf(model),
		guard = model:GetAttribute("Blocking") == true,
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
			-- the flinch every client sees when a round lands (CombatService.damage)
			instance:GetAttributeChangedSignal("HitSeq"):Connect(function()
				local direction = instance:GetAttribute("HitDir")
				local power = instance:GetAttribute("HitPower")
				if typeof(direction) == "Vector3" and type(power) == "number" then
					poser:hit(direction, if instance == player.Character then power * LOCAL_FLINCH else power)
				end
			end)
			instance:GetAttributeChangedSignal("Reloading"):Connect(function()
				reloadStarted[instance] = if instance:GetAttribute("Reloading") then os.clock() else nil
			end)
		end
	end)
end

local function sendAim()
	local now = os.clock()
	local pitch, lean = CameraController.getPitch(), CameraController.getLean()
	local aiming = CameraController.isAiming()
	if now - lastSent.at < SEND_INTERVAL then
		return
	end
	if
		math.abs(pitch - lastSent.pitch) < SEND_THRESHOLD
		and math.abs(lean - lastSent.lean) < SEND_THRESHOLD
		and aiming == lastSent.aiming
	then
		return
	end
	lastSent.pitch, lastSent.lean, lastSent.aiming, lastSent.at = pitch, lean, aiming, now
	Net.AimState:fireServer({
		pitch = math.clamp(pitch, -1.4, 1.4),
		lean = math.clamp(lean, -1, 1),
		aiming = aiming,
	})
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

	-- The weapon in each rig's hands kicks when it fires.
	WeaponController.Fired:Connect(function()
		local poser = player.Character and posers[player.Character]
		if poser then
			poser:fired()
		end
	end)
	Net.ShotFired:onClient(function(shot: Types.ShotReplication)
		local poser = shot.shooter and posers[shot.shooter]
		if poser then
			poser:fired()
		end
	end)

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
