-- Client side, in Play in the Hub place, after the server has put a test clock in the Undercroft
-- (or with the kit's ClockPost there): the hands read WorldClock.hour() through
-- HubLayout.clockAngles, and every flickering tube's light goes out at least once in 10 s.
-- Returns "ok" or the problems. (docs/superpowers/plans/2026-12-04-undercroft-station.md, Task 3)
local CollectionService = game:GetService("CollectionService")
local HubLayout = require(game.ReplicatedStorage.Shared.Util.HubLayout)
local WorldClock = require(game.ReplicatedStorage.Shared.Util.WorldClock)
local problems = {}
local hall = workspace:WaitForChild("Undercroft", 10)
local clock
for _, child in hall:GetChildren() do
	if child:IsA("Model") and child.Name == "ClockPost" then
		clock = child
	end
end
if not clock then
	table.insert(problems, "no clock")
else
	local t0 = WorldClock.hour()
	task.wait(1)
	local rate = math.abs(WorldClock.hour() - t0) -- game hours per second
	local hour, minute = HubLayout.clockAngles(WorldClock.hour())
	local checked = 0
	for _, hand in clock:GetChildren() do
		if hand.Name == "HourHand" or hand.Name == "MinuteHand" then
			checked += 1
			local face, nearest = nil, math.huge
			for _, f in clock:GetChildren() do
				if f.Name == "ClockFace" and (f.Position - hand.Position).Magnitude < nearest then
					face, nearest = f, (f.Position - hand.Position).Magnitude
				end
			end
			local s = face.Size
			local front = if s.X <= s.Y and s.X <= s.Z
				then face.CFrame.RightVector
				elseif s.Y <= s.Z then face.CFrame.UpVector
				else face.CFrame.LookVector
			local offset = hand.Position - face.Position
			if offset:Dot(front) < 0 then
				front = -front
			end
			local right = (-front):Cross(Vector3.yAxis).Unit
			local flat = offset - front * offset:Dot(front)
			local angle = math.deg(math.atan2(flat:Dot(right), flat:Dot(Vector3.yAxis))) % 360
			local want = if hand.Name == "MinuteHand" then minute else hour
			local slack = 1 + rate * 0.6 * (if hand.Name == "MinuteHand" then 360 else 30)
			local off = math.abs((angle - want + 180) % 360 - 180)
			if off > slack then
				table.insert(
					problems,
					`{hand.Name} at {math.floor(angle)}°, wants {math.floor(want)}° (slack {slack})`
				)
			end
		end
	end
	if checked < 2 then
		table.insert(problems, `{checked} clock hands to read`)
	end
end
local tubes = CollectionService:GetTagged("StationFlicker")
local seen = {}
local deadline = os.clock() + 10
while os.clock() < deadline do
	for _, tube in tubes do
		local light = tube:FindFirstChildWhichIsA("Light")
		if light and not light.Enabled then
			seen[tube] = true
		end
	end
	task.wait()
end
local count = 0
for _ in seen do
	count += 1
end
if #tubes ~= 2 or count ~= #tubes then
	table.insert(problems, `{count} of {#tubes} flickering tubes went out in 10 s`)
end
return if #problems == 0 then "ok" else table.concat(problems, "\n")
