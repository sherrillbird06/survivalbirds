-- Server side, in Play in the Hub place with the rebuilt kit in ReplicatedStorage.Assets.Hub: every
-- station piece HubService places is in Workspace.Undercroft as often as it's placed, and the words
-- painted on them are there (docs/superpowers/plans/2026-12-04-undercroft-station.md, Task 5).
-- Paste into execute_luau on the Server (it can't load over HTTP). Returns "ok" or the problems.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Hub = require(ReplicatedStorage.Shared.Config.Hub)
local HubLayout = require(ReplicatedStorage.Shared.Util.HubLayout)
local hall = workspace:FindFirstChild("Undercroft")
if not hall then
	return "no Undercroft"
end
local expected = {
	Hall = 1,
	Tunnel = 2,
	Collapse = 1,
	BrickFront = 1,
	CanopyBay = #Hub.CANOPY.xs,
	Pendant = #HubLayout.pendants(),
	Bench = #Hub.BENCHES,
	Bin = 1,
	ClockPost = 1,
	DangerSign = 1,
	FencePanel = #HubLayout.fencePanels(),
	Barricade = 1,
}
local counts = {}
for _, child in hall:GetChildren() do
	if child:IsA("Model") then
		counts[child.Name] = (counts[child.Name] or 0) + 1
	end
end
local problems = {}
for name, n in expected do
	if (counts[name] or 0) ~= n then
		table.insert(problems, `{counts[name] or 0} {name}, expected {n}`)
	end
end
local words = {}
for _, child in hall:GetChildren() do
	if child.Name == "BoardText" then
		local label = child:FindFirstChildWhichIsA("TextLabel", true)
		if label then
			words[label.Text] = (words[label.Text] or 0) + 1
		end
	end
end
for text, n in { ["HAVEN CROSS"] = 8, ["DANGER"] = 1, ["KEEP OFF THE TRACK"] = 1, ["NO WAY THROUGH"] = 1 } do
	if (words[text] or 0) ~= n then
		table.insert(problems, `{words[text] or 0} boards saying {text}, expected {n}`)
	end
end
-- the north name boards sit above the canopy, the south ones at eye height
for _, child in hall:GetChildren() do
	local label = child.Name == "BoardText" and child:FindFirstChildWhichIsA("TextLabel", true)
	if label and label.Text == "HAVEN CROSS" then
		local at = child.Position - Hub.ORIGIN
		local want = if at.Z > 0 then 18.2 else 12.2
		if math.abs(at.Y - want) > 0.1 then
			table.insert(problems, `a HAVEN CROSS board at {at.Y}, expected {want}`)
		end
	end
end
return if #problems == 0 then "ok" else table.concat(problems, "\n")
