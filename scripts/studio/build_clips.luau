-- Studio step (Edit DataModel, via execute_luau): builds a KeyframeSequence from each clip the Blender
-- scripts export (assets/animations/<name>.json, assets/blender/scripts/build_weapon_clips.py
-- -- . export) and posts it, serialized, to the local receiver as <name>.rbxm, ready to upload.
-- Needs the repo served on 8767 and the receiver on 8766. Set the clip names first:
--     _G.AG_CLIPS = { "Knife_Swing1", "Knife_Swing2" }
--     return loadstring(HttpService:GetAsync("http://127.0.0.1:8767/scripts/studio/build_clips.luau", true))()
-- Returns one line per clip: its name, keyframe count and end time.

local HttpService = game:GetService("HttpService")
local SerializationService = game:GetService("SerializationService")
local EncodingService = game:GetService("EncodingService")

local SRC = "http://127.0.0.1:8767/assets/animations/"
local DST = "http://127.0.0.1:8766/"

-- each pose's parent pose: the rig's part tree, and the weapon's moving parts under its Handle
local PARENT = {
	LowerTorso = "HumanoidRootPart",
	UpperTorso = "LowerTorso",
	Head = "UpperTorso",
	LeftUpperArm = "UpperTorso",
	LeftLowerArm = "LeftUpperArm",
	LeftHand = "LeftLowerArm",
	RightUpperArm = "UpperTorso",
	RightLowerArm = "RightUpperArm",
	RightHand = "RightLowerArm",
	LeftUpperLeg = "LowerTorso",
	LeftLowerLeg = "LeftUpperLeg",
	LeftFoot = "LeftLowerLeg",
	RightUpperLeg = "LowerTorso",
	RightLowerLeg = "RightUpperLeg",
	RightFoot = "RightLowerLeg",
	Handle = "RightHand",
	Magazine = "Handle",
	Bolt = "Handle",
	Slide = "Handle",
	Hammer = "Handle",
}

local function build(data: any): KeyframeSequence
	local ks = Instance.new("KeyframeSequence")
	ks.Name = data.name
	ks.Loop = data.loop == true
	ks.Priority = (Enum.AnimationPriority :: any)[data.priority or "Action2"]
	local keyframes = {}
	for _, frame in data.frames do
		local kf = Instance.new("Keyframe")
		kf.Time = frame.t
		kf.Parent = ks
		table.insert(keyframes, kf)
		local made: { [string]: Pose } = {}
		local function get(part: string, weight: number): Pose
			local existing = made[part]
			if existing then
				if weight == 1 then
					existing.Weight = 1
				end
				return existing
			end
			local parentName = PARENT[part]
			assert(part == "HumanoidRootPart" or parentName, `no parent pose for {part}`)
			local p = Instance.new("Pose")
			p.Name = part
			p.Weight = weight
			p.EasingStyle = Enum.PoseEasingStyle.Linear
			p.Parent = if part == "HumanoidRootPart" then kf else get(parentName, 0)
			made[part] = p
			return p
		end
		get("HumanoidRootPart", 0)
		for part, c in frame.poses do
			get(part, 1).CFrame = CFrame.new(table.unpack(c))
		end
	end
	-- a marker goes on the keyframe nearest its time
	for _, m in data.markers do
		local best, bestGap = keyframes[1], math.huge
		for _, kf in keyframes do
			local gap = math.abs(kf.Time - m[2])
			if gap < bestGap then
				best, bestGap = kf, gap
			end
		end
		local marker = Instance.new("KeyframeMarker")
		marker.Name = m[1]
		best:AddMarker(marker)
	end
	return ks
end

-- scripts/studio/temp_clips.luau borrows the builder alone
if _G.AG_CLIP_BUILDER then
	return build :: any
end

local lines = {}
for _, name in _G.AG_CLIPS or {} do
	local data = HttpService:JSONDecode(HttpService:GetAsync(SRC .. name .. ".json", true))
	local ks = build(data)
	local raw = SerializationService:SerializeInstancesAsync({ ks })
	HttpService:PostAsync(DST .. name .. ".rbxm", buffer.tostring(EncodingService:Base64Encode(raw)))
	local last = ks:GetKeyframes()
	table.insert(lines, `{name}: {#last} keyframes, ends {data.frames[#data.frames].t}`)
	ks:Destroy()
end
return table.concat(lines, "\n")
