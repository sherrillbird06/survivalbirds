--!strict
-- The dressing room for the customizer (brief §3.2 "Preview"): a small lit
-- set far above the map, under the game's real lighting, with a preview rig
-- dressed by Util/Look, an orbit camera (rotate, zoom, focus on face or body)
-- and a few poses from the shared pose layer.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Pose = require(ReplicatedStorage.Shared.Util.Pose)
local Look = require(ReplicatedStorage.Shared.Util.Look)

export type Room = {
	rig: Model,
	dress: (look: { [string]: string | number }) -> (),
	setPose: (id: string) -> (),
	setFocus: (focus: "Body" | "Face") -> (),
	rotate: (radians: number) -> (),
	zoom: (amount: number) -> (),
	destroy: () -> (),
}

local ORIGIN = Vector3.new(0, 1600, 0)
local POSES: { [string]: Pose.Input } = {
	Stand = { stance = "Stand", pitch = 0, lean = 0, armed = false },
	Ready = { stance = "Stand", pitch = -0.05, lean = 0, armed = true },
	Crouch = { stance = "Crouch", pitch = 0, lean = 0, armed = true },
}

local Room = {}

local function slab(
	parent: Instance,
	name: string,
	size: Vector3,
	position: Vector3,
	color: Color3,
	material: Enum.Material
): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Size = size
	part.Position = ORIGIN + position
	part.Color = color
	part.Material = material
	part.Parent = parent
	return part
end

local function light(
	parent: Instance,
	position: Vector3,
	target: Vector3,
	brightness: number,
	color: Color3,
	angle: number
)
	local holder =
		slab(parent, "Lamp", Vector3.new(1, 1, 1), position, Color3.new(0, 0, 0), Enum.Material.SmoothPlastic)
	holder.Transparency = 1
	holder.CanCollide = false
	holder.CFrame = CFrame.lookAt(holder.Position, ORIGIN + target)
	local spot = Instance.new("SpotLight")
	spot.Face = Enum.NormalId.Front
	spot.Angle = angle
	spot.Brightness = brightness
	spot.Range = 40
	spot.Color = color
	spot.Shadows = true
	spot.Parent = holder
end

function Room.build(): Room
	local set = Instance.new("Model")
	set.Name = "AG_DressingRoom"
	local concrete = Color3.fromRGB(52, 52, 54)
	slab(set, "Floor", Vector3.new(40, 1, 40), Vector3.new(0, -0.5, 0), concrete, Enum.Material.Concrete)
	slab(
		set,
		"BackWall",
		Vector3.new(32, 22, 1),
		Vector3.new(0, 10, -15),
		Color3.fromRGB(40, 38, 44),
		Enum.Material.Concrete
	)
	slab(
		set,
		"LeftWall",
		Vector3.new(1, 22, 32),
		Vector3.new(-15, 10, 0),
		Color3.fromRGB(46, 44, 50),
		Enum.Material.Concrete
	)
	slab(
		set,
		"RightWall",
		Vector3.new(1, 22, 32),
		Vector3.new(15, 10, 0),
		Color3.fromRGB(46, 44, 50),
		Enum.Material.Concrete
	)
	slab(set, "Ceiling", Vector3.new(40, 1, 40), Vector3.new(0, 20, 0), concrete, Enum.Material.Concrete)
	slab(
		set,
		"FrontWall",
		Vector3.new(32, 22, 1),
		Vector3.new(0, 10, 15),
		Color3.fromRGB(40, 38, 44),
		Enum.Material.Concrete
	)
	light(set, Vector3.new(7, 11, 11), Vector3.new(0, 3, 0), 2.8, Color3.fromRGB(255, 236, 214), 50) -- key
	light(set, Vector3.new(-8, 8, 9), Vector3.new(0, 3, 0), 1.1, Color3.fromRGB(190, 210, 255), 70) -- fill
	light(set, Vector3.new(0, 12, -12), Vector3.new(0, 4, 0), 2.2, Color3.fromRGB(255, 160, 90), 60) -- rim
	set.Parent = Workspace

	local template = ReplicatedStorage:WaitForChild("AG_Rigs"):WaitForChild("Preview") :: Model
	local rig = template:Clone()
	local root = rig:FindFirstChild("HumanoidRootPart") :: BasePart
	local humanoid = rig:FindFirstChildOfClass("Humanoid") :: Humanoid
	root.Anchored = true
	-- facing +Z: toward the orbit camera's start and the key light
	rig:PivotTo(
		CFrame.new(ORIGIN + Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2, 0))
			* CFrame.Angles(0, math.pi, 0)
	)
	rig.Parent = set

	local poser = Pose.new(rig)
	local poseInput = POSES.Stand
	local yaw, distance, focusY = 0, 9, 3.2
	local targetYaw, targetDistance, targetFocusY = 0, 9, 3.2
	local camera = Workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Scriptable
	local previousFov = camera.FieldOfView
	camera.FieldOfView = 50

	local connections = {
		RunService.PreAnimation:Connect(function()
			if poser then
				poser:remove()
			end
		end),
		RunService.PreSimulation:Connect(function(dt: number)
			if poser then
				poser:apply(dt, poseInput)
			end
		end),
		RunService.RenderStepped:Connect(function(dt: number)
			local alpha = 1 - math.exp(-10 * dt)
			yaw += (targetYaw - yaw) * alpha
			distance += (targetDistance - distance) * alpha
			focusY += (targetFocusY - focusY) * alpha
			local focus = ORIGIN + Vector3.new(0, focusY + 0.1, 0)
			local eye = focus + Vector3.new(math.sin(yaw) * distance, 0.6, math.cos(yaw) * distance)
			camera.CFrame = CFrame.lookAt(eye, focus)
		end),
	}

	local version = 0
	local room: Room
	room = {
		rig = rig,
		dress = function(look: { [string]: string | number })
			version += 1
			local mine = version
			task.spawn(function()
				if mine == version and rig.Parent then
					Look.apply(rig, look)
				end
			end)
		end,
		setPose = function(id: string)
			poseInput = POSES[id] or POSES.Stand
		end,
		setFocus = function(focus: "Body" | "Face")
			-- the body shot frames head to hips, front on, as the reference creator does
			targetFocusY = if focus == "Face" then 4.9 else 3.9
			targetDistance = if focus == "Face" then 4 else 7.5
		end,
		rotate = function(radians: number)
			targetYaw += radians
		end,
		zoom = function(amount: number)
			targetDistance = math.clamp(targetDistance + amount, 3, 12)
		end,
		destroy = function()
			for _, connection in connections do
				connection:Disconnect()
			end
			if poser then
				poser:remove()
			end
			camera.FieldOfView = previousFov
			set:Destroy()
		end,
	}
	return room
end

return Room
