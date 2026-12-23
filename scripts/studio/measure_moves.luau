-- Studio step (playtest Client: pasted into execute_luau, or required from a ModuleScript holding it). Defines
-- _G.AG_START(seconds, key?) and _G.AG_MEASURED(from?, to?) for slice piece 2's sheet table.
-- AG_START records the local character at every Heartbeat for `seconds`, noting the frame the
-- first press of `key` (a KeyCode or UserInputType name; any key if nil) lands on; press the
-- move's key (user_keyboard_input), wait, then AG_MEASURED reports:
--   fps        frames a second while recording
--   clip       each AG_Clip track that played: its priority, the frames it had weight, frames from
--              the key, its playback speed and its fade-in (frames from first weight to 0.95)
--   moved      frames from the key until the root's ground speed changed by 2 studs/s or it rose 0.3
--   slide      each foot's worst travel over the ground while planted, between frames from..to
--              (planted: its sole within 0.06 of the lowest it went in that span)
--   floor      how high the lowest sole stood over the floor under the root (a floating foot)
-- Each frame keeps every AG_Clip track's weight, speed and time, so a move's own phases (a swing's
-- markers, a roll's landing) can be read frame by frame from _G.AG_REC.frames.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

_G.AG_START = function(seconds, keyWanted)
	local character = Players.LocalPlayer.Character
	local animator = character:FindFirstChildOfClass("Humanoid"):FindFirstChildOfClass("Animator")
	local root = character.HumanoidRootPart
	local rec = { frames = {}, keyFrame = nil, keyName = nil }
	_G.AG_REC = rec
	local startedAt = os.clock()
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { character }
	params.FilterType = Enum.RaycastFilterType.Exclude
	local function sole(name)
		local foot = character:FindFirstChild(name)
		return (foot.CFrame * CFrame.new(0, -foot.Size.Y / 2, 0)).Position
	end
	local input = UserInputService.InputBegan:Connect(function(pressed)
		local wanted = keyWanted == nil
			or pressed.KeyCode.Name == keyWanted
			or pressed.UserInputType.Name == keyWanted
		if rec.keyFrame == nil and wanted then
			rec.keyFrame = #rec.frames + 1
			rec.keyName = keyWanted or pressed.KeyCode.Name
		end
	end)
	local beat
	beat = RunService.Heartbeat:Connect(function()
		local tracks = {}
		for _, track in animator:GetPlayingAnimationTracks() do
			local name = track.Animation and track.Animation.Name or "?"
			if string.sub(name, 1, 7) == "AG_Clip" then
				tracks[name] = {
					weight = track.WeightCurrent,
					speed = track.Speed,
					priority = track.Priority.Name,
					time = track.TimePosition,
				}
			end
		end
		local v = root.AssemblyLinearVelocity
		local hit = Workspace:Raycast(root.Position, Vector3.new(0, -12, 0), params)
		table.insert(rec.frames, {
			t = os.clock() - startedAt,
			speed = Vector3.new(v.X, 0, v.Z).Magnitude,
			root = root.Position,
			floor = if hit then hit.Position.Y else nil,
			left = sole("LeftFoot"),
			right = sole("RightFoot"),
			lhand = (character:FindFirstChild("LeftHand") :: BasePart).Position,
			rhand = (character:FindFirstChild("RightHand") :: BasePart).Position,
			tracks = tracks,
		})
		if os.clock() - startedAt >= seconds then
			beat:Disconnect()
			input:Disconnect()
		end
	end)
	return "recording"
end

local function slide(frames, key, from, to)
	local low = math.huge
	for i = from, to do
		low = math.min(low, frames[i][key].Y)
	end
	local worst, anchor = 0, nil
	for i = from, to do
		local p = frames[i][key]
		if p.Y < low + 0.06 then
			anchor = anchor or p
			worst = math.max(worst, Vector3.new(p.X - anchor.X, 0, p.Z - anchor.Z).Magnitude)
		else
			anchor = nil
		end
	end
	return worst
end
_G.AG_SLIDE = slide

_G.AG_MEASURED = function(from, to)
	local rec = _G.AG_REC
	local frames, keyFrame = rec.frames, rec.keyFrame
	local n = #frames
	from = from or 1
	to = math.min(to or n, n)
	local lines = {
		string.format(
			"%d frames over %.2f s: %.1f fps; key %s at frame %s",
			n,
			frames[n].t,
			n / frames[n].t,
			tostring(rec.keyName),
			tostring(keyFrame)
		),
	}
	local seen = {}
	for i, f in frames do
		for name, info in f.tracks do
			local s = seen[name]
			if s == nil and info.weight > 0.001 then
				s = { first = i, speed = info.speed, peak = 0, priority = info.priority }
				seen[name] = s
			end
			if s then
				s.peak = math.max(s.peak, info.weight)
				s.speed = info.speed
				if s.full == nil and info.weight >= 0.95 then
					s.full = i
				end
				if info.weight > 0.01 then
					s.last = i
				end
			end
		end
	end
	for name, s in seen do
		table.insert(
			lines,
			string.format(
				"clip %s [%s]: frames %d-%d (%s after key), speed %.2f, fade-in %s frames, peak %.2f",
				name,
				s.priority,
				s.first,
				s.last or s.first,
				if keyFrame then tostring(s.first - keyFrame) else "-",
				s.speed,
				if s.full then tostring(s.full - s.first) else "never full",
				s.peak
			)
		)
	end
	if keyFrame and keyFrame > 1 then
		local base = frames[keyFrame - 1].speed
		for i = keyFrame, n do
			if
				math.abs(frames[i].speed - base) >= 2
				or frames[i].root.Y - frames[keyFrame - 1].root.Y > 0.3
			then
				table.insert(lines, `moved {i - keyFrame} frames after key`)
				break
			end
		end
	end
	local total, gap, gaps = 0, 0, 0
	for i = from, to do
		local f = frames[i]
		total += f.speed
		if f.floor then
			gap += math.min(f.left.Y, f.right.Y) - f.floor
			gaps += 1
		end
	end
	table.insert(
		lines,
		string.format(
			"frames %d-%d: ground speed %.1f, slide left %.3f right %.3f, lowest sole over the floor %.3f",
			from,
			to,
			total / (to - from + 1),
			slide(frames, "left", from, to),
			slide(frames, "right", from, to),
			if gaps > 0 then gap / gaps else 0
		)
	)
	return table.concat(lines, "\n")
end

return "ready"
