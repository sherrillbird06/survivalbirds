--!strict
-- A zone's landmark shows from further than the place loads (owner, 2026-12-23: the Suburbs' water tower).
-- A plain copy of it is always there: a Persistent Model tagged LandmarkFar. While the real one, tagged
-- LandmarkNear with the same Landmark attribute, is loaded, this hides the copy on this client. The real one
-- must be an Atomic Model or a single part: any other model can be here with no parts in it.

local CollectionService = game:GetService("CollectionService")

local FAR, NEAR, NAME = "LandmarkFar", "LandmarkNear", "Landmark"

local LandmarkController = { priority = 95 }

local function show()
	local loaded: { [string]: boolean } = {}
	for _, near in CollectionService:GetTagged(NEAR) do
		local name = near:GetAttribute(NAME)
		if
			typeof(name) == "string"
			and (near:IsA("BasePart") or near:FindFirstChildWhichIsA("BasePart", true))
		then
			loaded[name] = true
		end
	end
	for _, far in CollectionService:GetTagged(FAR) do
		local name = far:GetAttribute(NAME)
		local hidden = typeof(name) == "string" and loaded[name] == true
		for _, part in far:GetDescendants() do
			if part:IsA("BasePart") then
				part.LocalTransparencyModifier = if hidden then 1 else 0
			end
		end
	end
end

function LandmarkController.start()
	for _, tag in { FAR, NEAR } do
		-- look once the signal has run: a new model may still lack its parts, and a removed one is still tagged
		for _, signal in
			{ CollectionService:GetInstanceAddedSignal(tag), CollectionService:GetInstanceRemovedSignal(tag) }
		do
			signal:Connect(function()
				task.defer(show)
			end)
		end
	end
	show()
end

return LandmarkController
