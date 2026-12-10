--!strict
-- Small life around the player (Config/Life): flies over rubbish piles, only near you. (The
-- drifting dust and falling leaves round the camera were taken out at the owner's word,
-- 2026-12-09: no particles hanging in the air.)

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Life = require(Shared.Config.Life)

local LifeController = { priority = 90 }

local function flies(target: Instance)
	local anchor = if target:IsA("BasePart") then target else target:FindFirstChildWhichIsA("BasePart", true)
	if anchor == nil or anchor:FindFirstChild("Flies") then
		return
	end
	local at = Instance.new("Attachment")
	at.Name = "Flies"
	at.WorldPosition = (if target:IsA("Model") then target:GetPivot().Position else anchor.Position)
		+ Vector3.new(0, 1.8, 0)
	at.Parent = anchor
	local e = Instance.new("ParticleEmitter")
	e.Texture = Life.DOT
	e.Rate = 9
	e.Lifetime = NumberRange.new(0.8, 1.6)
	e.Speed = NumberRange.new(2, 4)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Drag = 5
	e.RotSpeed = NumberRange.new(-400, 400)
	e.Size = NumberSequence.new(0.07)
	e.Color = ColorSequence.new(Color3.fromRGB(18, 18, 18))
	e.LightInfluence = 0
	e.Parent = at
end

function LifeController.start()
	-- flies over rubbish, but only near you: swarms far away cost nothing
	task.spawn(function()
		while true do
			task.wait(1.5)
			local camera = Workspace.CurrentCamera
			if camera then
				local at = camera.CFrame.Position
				for _, target in CollectionService:GetTagged(Life.FLIES_TAG) do
					local where = if target:IsA("Model")
						then target:GetPivot().Position
						elseif target:IsA("BasePart") then target.Position
						else nil
					if where and (where - at).Magnitude < Life.FLIES_RANGE then
						flies(target)
					end
				end
			end
		end
	end)
end

return LifeController
