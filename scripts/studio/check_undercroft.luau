-- Server side, in Play in the Hub place: checks the Undercroft HubService built against its layout
-- (docs/superpowers/plans/2026-12-04-undercroft-station.md, Task 2). Returns "ok" or the problems.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Hub = require(ReplicatedStorage.Shared.Config.Hub)
local HubLayout = require(ReplicatedStorage.Shared.Util.HubLayout)
local CollectionService = game:GetService("CollectionService")
local hall = workspace:FindFirstChild("Undercroft")
if not hall then
	return "no Undercroft"
end
local problems = {}
local function fail(text)
	table.insert(problems, text)
end
local lights, fixtures, lit = 0, 0, 0
for _, d in hall:GetDescendants() do
	if d:IsA("Light") then
		lights += 1
		if d.Shadows then
			fail(`{d.Parent.Name}'s {d.ClassName} casts shadows`)
		end
	end
	if d:IsA("BasePart") and d.Name == "Fixture" then
		fixtures += 1
		-- a point light, so the ceiling and its beams catch the light as well as the floor
		if d:FindFirstChildOfClass("PointLight") then
			lit += 1
		end
		if d:FindFirstChildOfClass("SurfaceLight") then
			fail("a fixture throws its light only down: the ceiling goes black")
		end
	end
end
if lights > Hub.LIGHT_BUDGET then
	fail(`{lights} lights, over the budget`)
end
if lights ~= HubLayout.lightCount() then
	fail(`{lights} lights, the layout counts {HubLayout.lightCount()}`)
end
if fixtures ~= #HubLayout.fixtures() then
	fail(`{fixtures} fixtures, the layout has {#HubLayout.fixtures()}`)
end
if lit ~= #HubLayout.fixtures() - 2 then
	fail(`{lit} lit fixtures`)
end
if #CollectionService:GetTagged("StationFlicker") ~= 2 then
	fail(`{#CollectionService:GetTagged("StationFlicker")} flickering fixtures`)
end
local origin = Hub.ORIGIN
local reach = Hub.LENGTH / 2 + Hub.TUNNEL.length
for _, side in { -1, 1 } do
	-- past the barricade, the last few studs to the cap
	local far =
		workspace:Raycast(origin + Vector3.new(side * (reach - 1.5), 2, 0), Vector3.new(side * 6, 0, 0))
	if not (far and string.find(far.Instance.Name, "TunnelEnd")) then
		fail(`the {side} tunnel isn't closed (hit {far and far.Instance.Name or "nothing"})`)
	end
	local floor =
		workspace:Raycast(origin + Vector3.new(side * (Hub.LENGTH / 2 + 20), 6, 5), Vector3.new(0, -20, 0))
	if not (floor and math.abs(floor.Position.Y - (origin.Y - Hub.BED_DEPTH)) < 0.6) then
		fail(`the {side} tunnel has no floor at the bed's level`)
	end
end
-- walking east down the tunnel stops at the foot of the collapse
local heap = workspace:Raycast(origin + Vector3.new(Hub.LENGTH / 2 + 30, -2, 3), Vector3.new(20, 0, 0))
if
	not (
		heap
		and heap.Instance.Name == "EastCollapse"
		and math.abs(heap.Position.X - (origin.X + Hub.LENGTH / 2 + Hub.TUNNEL.collapse)) < 0.1
	)
then
	fail(`the east collapse isn't shut (hit {heap and heap.Instance.Name or "nothing"})`)
end
-- walk a player to each tunnel's end: they stay in
local player = game:GetService("Players"):GetPlayers()[1]
local character = player and player.Character
if character then
	for _, side in { -1, 1 } do
		character:PivotTo(CFrame.new(origin + Vector3.new(side * (reach - 2.5), -Hub.BED_DEPTH + 3.5, 0)))
		task.wait(3)
		if character:GetPivot().Position.Y < origin.Y - 10 then
			fail(`fell out of the {side} tunnel`)
		end
	end
	character:PivotTo(CFrame.new(origin + Hub.SPAWN + Vector3.new(0, 3, 0)))
else
	fail("no character to walk the tunnels")
end
return if #problems == 0 then "ok" else table.concat(problems, "\n")
