-- Server side, in Play: a stand-in for the kit's ClockPost (two faces, a pair of hands at twelve on
-- each) at Hub.CLOCK, so check_station_client.luau can read the hands before the kit has its clock.
local Hub = require(game.ReplicatedStorage.Shared.Config.Hub)
local hall = workspace.Undercroft
local model = Instance.new("Model")
model.Name = "ClockPost"
local centre = Hub.ORIGIN + Hub.CLOCK + Vector3.new(0, 9, 0)
local function part(name, size, at)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.Size = size
	p.Position = at
	p.Parent = model
end
for _, side in { -1, 1 } do
	part("ClockFace", Vector3.new(0.2, 3, 3), centre + Vector3.new(side * 0.3, 0, 0))
	part("HourHand", Vector3.new(0.1, 0.9, 0.15), centre + Vector3.new(side * 0.45, 0.45, 0))
	part("MinuteHand", Vector3.new(0.1, 1.3, 0.1), centre + Vector3.new(side * 0.5, 0.65, 0))
end
model.Parent = hall
return "clock placed"
