-- Play, Server DataModel: defines _G.CaptureGo(area, i), the server half of the fixed capture set
-- (src/shared/Config/CaptureSpots.luau; plan docs/superpowers/plans/2026-12-09-roads-m0-m1.md,
-- Task 3). It deploys the first player if they aren't in the world yet, sets 13:00 and clear
-- weather, and stands them on the ground a few studs behind the spot's eye, so they're out of
-- shot. Returns the root's position. Then run capture_client.luau's _G.CaptureLook(area, i).
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local function spots()
	-- a fresh copy, so an edited config is read without restarting Play
	local module = ReplicatedStorage.Shared.Config.CaptureSpots:Clone()
	return (require :: any)(module).LIST
end

local function groundAt(x: number, z: number, exclude: { Instance }): number
	local rays = RaycastParams.new()
	rays.FilterType = Enum.RaycastFilterType.Exclude
	rays.FilterDescendantsInstances = exclude
	rays.IgnoreWater = false
	local hit = workspace:Raycast(Vector3.new(x, 1000, z), Vector3.new(0, -2000, 0), rays)
	return hit and hit.Position.Y or 0
end

_G.CaptureGo = function(area: string, i: number): string
	local list = spots()[area]
	local spot = list and list[i]
	if not spot then
		return `no spot {area} {i}`
	end
	local qa = ServerStorage:FindFirstChild("AG_DevQA") :: BindableFunction?
	local player = Players:GetPlayers()[1]
	if not qa or not player then
		return "no AG_DevQA or no player"
	end
	local character = player.Character
	if not character or not character:FindFirstChild("HumanoidRootPart") then
		qa:Invoke("deploy")
		local t = os.clock()
		repeat
			task.wait(0.25)
			character = player.Character
		until (character and character:FindFirstChild("HumanoidRootPart")) or os.clock() - t > 20
		if not character then
			return "no character after deploy"
		end
	end
	qa:Invoke("hour", 13)
	qa:Invoke("weather", "Clear")
	local flat = Vector3.new(spot.look.X - spot.eye.X, 0, spot.look.Z - spot.eye.Z)
	local back = flat.Magnitude > 0 and flat.Unit * -5 or Vector3.zero
	local x, z = spot.eye.X + back.X, spot.eye.Z + back.Z
	local y = groundAt(x, z, { character :: Instance })
	qa:Invoke("teleport", Vector3.new(x, y + 3.5, z))
	task.wait(0.5)
	local root = (character :: Model):FindFirstChild("HumanoidRootPart") :: BasePart?
	return root and tostring(root.Position) or "no root"
end
return "CaptureGo ready"
