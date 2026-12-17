--!strict
-- Lag compensation. Every combatant's root is recorded a few times a second; when a shot comes
-- in, the target is looked at where the shooter saw it (their ping plus the interpolation delay
-- back), so a fair hit on a moving target isn't thrown out and the hit tolerance can stay tight.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local CombatConfig = require(ReplicatedStorage.Shared.Config.Combat)

type Sample = { t: number, cf: CFrame }

local STEP = 0.05 -- seconds between samples
local KEEP = 1.0 -- seconds of history

local history: { [Model]: { Sample } } = setmetatable({}, { __mode = "k" }) :: any

local Rewind = {}

-- Where `model`'s root was at time `t` (os.clock), interpolated; nil without history.
function Rewind.rootAt(model: Model, t: number): CFrame?
	local samples = history[model]
	if samples == nil or #samples == 0 then
		return nil
	end
	for i = #samples, 1, -1 do
		local s = samples[i]
		if s.t <= t then
			local after = samples[i + 1]
			if after == nil then
				return s.cf
			end
			local alpha = (t - s.t) / math.max(1e-3, after.t - s.t)
			return s.cf:Lerp(after.cf, math.clamp(alpha, 0, 1))
		end
	end
	return samples[1].cf
end

-- Where `part` (on `model`) was at time `t`, assuming it kept its place relative to the root.
function Rewind.partAt(model: Model, part: BasePart, t: number): Vector3?
	local root = model:FindFirstChild("HumanoidRootPart")
	if root == nil or not root:IsA("BasePart") then
		return nil
	end
	local past = Rewind.rootAt(model, t)
	if past == nil then
		return nil
	end
	return (past * root.CFrame:ToObjectSpace(part.CFrame)).Position
end

-- How far back to look for a shot from `player`.
function Rewind.delayFor(player: Player): number
	local ok, ping = pcall(function()
		return player:GetNetworkPing()
	end)
	local oneWay = if ok and type(ping) == "number" then ping else 0.1
	return math.clamp(oneWay + CombatConfig.REWIND_INTERP, 0, CombatConfig.REWIND_MAX)
end

function Rewind.start()
	local acc = 0
	local function profiledRewind(dt: number)
		acc += dt
		if acc < STEP then
			return
		end
		acc = 0
		local now = os.clock()
		for _, model in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
			if model:IsA("Model") then
				local root = model:FindFirstChild("HumanoidRootPart")
				if root and root:IsA("BasePart") then
					local samples = history[model]
					if samples == nil then
						samples = {}
						history[model] = samples
					end
					table.insert(samples, { t = now, cf = root.CFrame })
					while #samples > 0 and now - samples[1].t > KEEP do
						table.remove(samples, 1)
					end
				end
			end
		end
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Rewind")
		profiledRewind(dt)
		debug.profileend()
	end)
end

return Rewind
