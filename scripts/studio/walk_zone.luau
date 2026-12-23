-- Studio step (Edit DataModel, the blockout's local place): readies a walk down the zone's main route at
-- jogging speed for a recording. Press Play after it: the camera walks WALK at eye height, with the
-- clock, the distance and the nearest thing to search on screen. Studio records 30 seconds at a time, so
-- it stops every LEG seconds until workspace's "Leg" attribute (on the client) goes up by one. It takes the game's own scripts out
-- of this local copy, so never run it in a real place.

assert(game.PlaceId == 0, "only for a local place file")
assert(
	workspace:FindFirstChild("ZoneBlockout") or workspace:FindFirstChild("SuburbsPiece"),
	"nothing built to walk through"
)

local WALK = [[
-100,211 -58,211 -50,186 -68,80 -96,-20 -60,-124 60,-160 172,-182 300,-182 300,-106 372,-104 440,-62
540,-62 540,20 620,20 620,99 500,99 500,152 300,158 130,160 -68,80
]]

for _, service in { "ServerScriptService", "StarterPlayer", "ReplicatedFirst", "StarterGui" } do
	for _, item in game:GetService(service):GetDescendants() do
		if item:IsA("Script") then
			item.Enabled = false
		end
	end
end
game:GetService("Players").CharacterAutoLoads = false
workspace.StreamingEnabled = false

local old = game:GetService("ReplicatedFirst"):FindFirstChild("ZoneWalk")
if old then
	old:Destroy()
end
local walk = Instance.new("LocalScript")
walk.Name = "ZoneWalk"
walk:SetAttribute("Walk", WALK)
walk.Source = [[
local JOG, EYE, LEG = 16, 5, 28
local shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Layout = require(shared:WaitForChild("Util"):WaitForChild("ZoneLayout"))
local points = {}
for x, z in string.gmatch(script:GetAttribute("Walk"), "(-?%d+),(-?%d+)") do
	table.insert(points, Vector2.new(tonumber(x), tonumber(z)))
end
local searches, long = Layout.searches(), Layout.length(points)
local gui = Instance.new("ScreenGui")
gui.IgnoreGuiInset = true
local label = Instance.new("TextLabel")
label.Size, label.Position = UDim2.fromScale(0.5, 0.06), UDim2.fromScale(0.02, 0.92)
label.BackgroundTransparency, label.TextScaled = 1, true
label.TextXAlignment = Enum.TextXAlignment.Left
label.TextColor3, label.TextStrokeTransparency = Color3.new(1, 1, 1), 0.4
label.Font = Enum.Font.RobotoMono
label.Parent = gui
gui.Parent = game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui")
local camera = workspace.CurrentCamera
local onto = RaycastParams.new()
local looking, height = nil, nil
local gone, leg = 0, 0
game:GetService("RunService").RenderStepped:Connect(function(step)
	camera.CameraType = Enum.CameraType.Scriptable
	leg = workspace:GetAttribute("Leg") or 0
	gone = math.min(gone + step, math.max(gone, leg * LEG))
	local along = math.min(gone * JOG, long)
	local at = Layout.pointAt(points, along)
	local ahead = Layout.pointAt(points, math.min(along + 26, long))
	local from = Vector3.new(at.X, Layout.height(at.X, at.Y) + 14, at.Y)
	local hit = workspace:Raycast(from, Vector3.new(0, -30, 0), onto)
	local y = (if hit then hit.Position.Y else from.Y - 14) + EYE
	height = if height then height + (y - height) * math.min(step * 6, 1) else y
	local way = Vector3.new(ahead.X - at.X, 0, ahead.Y - at.Y)
	if way.Magnitude > 1 then
		looking = if looking then looking:Lerp(way.Unit, math.min(step * 2.5, 1)) else way.Unit
	end
	camera.FieldOfView = 70
	camera.CFrame = CFrame.lookAlong(Vector3.new(at.X, height, at.Y), looking)
	local near = math.huge
	for _, spot in searches do
		near = math.min(near, (spot - at).Magnitude)
	end
	label.Text = string.format("%d:%02d   %d studs   nearest search %d", gone // 60, gone % 60, along, near)
	workspace:SetAttribute("WalkDone", along >= long)
end)
]]
walk.Parent = game:GetService("ReplicatedFirst")
return "press Play"
