-- Play, Client DataModel: defines _G.CaptureLook(area, i), the client half of the fixed capture set
-- (src/shared/Config/CaptureSpots.luau; plan docs/superpowers/plans/2026-12-09-roads-m0-m1.md,
-- Task 3). Run capture_server.luau's _G.CaptureGo(area, i) first. It hides the menu, HUD and blur,
-- holds the camera on the spot (eye and look Y are heights above the ground there), waits for the
-- ground cover to finish growing, then averages the render frame times over 3 s. Returns
-- "<name> cpu <ms> gpu <ms>". Take the screen_capture after it returns, with Studio in front.
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")

local function spots()
	local module = ReplicatedStorage.Shared.Config.CaptureSpots:Clone()
	return (require :: any)(module).LIST
end

local function groundAt(x: number, z: number): number
	local rays = RaycastParams.new()
	rays.FilterType = Enum.RaycastFilterType.Exclude
	local character = Players.LocalPlayer.Character
	rays.FilterDescendantsInstances = character and { character } or {}
	rays.IgnoreWater = false
	local hit = workspace:Raycast(Vector3.new(x, 1000, z), Vector3.new(0, -2000, 0), rays)
	return hit and hit.Position.Y or 0
end

local function hideOverlays()
	local gui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
	for _, name in { "AG_Departure", "AG_Hud" } do
		local screen = gui and gui:FindFirstChild(name)
		if screen and screen:IsA("ScreenGui") then
			screen.Enabled = false
		end
	end
	local blur = Lighting:FindFirstChild("AG_MenuBlur")
	if blur and blur:IsA("BlurEffect") then
		blur.Enabled = false
	end
end

-- frame times in ms: the render CPU and GPU times, or 1/fps for both when those aren't readable
local function frameTimes(seconds: number): (number, number, boolean)
	local readable = pcall(function()
		return Stats.RenderCPUFrameTime + Stats.RenderGPUFrameTime
	end)
	local cpu, gpu, n, t = 0, 0, 0, os.clock()
	while os.clock() - t < seconds do
		local dt = RunService.RenderStepped:Wait()
		if readable then
			cpu += Stats.RenderCPUFrameTime
			gpu += Stats.RenderGPUFrameTime
		else
			cpu += dt
			gpu += dt
		end
		n += 1
	end
	return cpu / n * 1000, gpu / n * 1000, readable
end

_G.CaptureLook = function(area: string, i: number): string
	local list = spots()[area]
	local spot = list and list[i]
	if not spot then
		return `no spot {area} {i}`
	end
	hideOverlays()
	local eye = Vector3.new(spot.eye.X, groundAt(spot.eye.X, spot.eye.Z) + spot.eye.Y, spot.eye.Z)
	local look = Vector3.new(spot.look.X, groundAt(spot.look.X, spot.look.Z) + spot.look.Y, spot.look.Z)
	_G.QACam = CFrame.lookAt(eye, look)
	local camera = workspace.CurrentCamera
	RunService:UnbindFromRenderStep("QACam")
	RunService:BindToRenderStep("QACam", Enum.RenderPriority.Last.Value + 50, function()
		camera.CameraType = Enum.CameraType.Scriptable
		camera.CFrame = _G.QACam
	end)
	-- the ground cover grows round the camera; wait until it stops changing (15 s at most)
	local cover = workspace:FindFirstChild("Groundcover")
	local t, last = os.clock(), -1
	while os.clock() - t < 15 do
		task.wait(1)
		local count = cover and #cover:GetChildren() or 0
		if count == last then
			break
		end
		last = count
	end
	local cpu, gpu, readable = frameTimes(3)
	local unit = readable and "" or " (1/fps)"
	return string.format("%s cpu %.2f gpu %.2f%s", spot.name, cpu, gpu, unit)
end
return "CaptureLook ready"
