--!strict
-- Breakable glass (Config/Glass). CombatService reports every round; this finds the
-- panes along it, cracks each on its first hit and shatters it on the next. Clients
-- see the CrackAt and BrokenAt attributes (GlassController draws them); a broken pane
-- stops colliding, so people can climb through, and comes back after a while.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local GlassConfig = require(ReplicatedStorage.Shared.Config.Glass)

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude
rayParams.CollisionGroup = GlassConfig.RAY

local GlassService = {}

local function restore(pane: BasePart, transparency: number, collides: boolean)
	if pane.Parent == nil then
		return
	end
	pane.Transparency = transparency
	pane.CanCollide = collides
	pane.CanQuery = true
	pane:SetAttribute("Hits", nil)
	pane:SetAttribute("CrackAt", nil)
	pane:SetAttribute("BrokenAt", nil)
end

local function shatter(pane: BasePart, point: Vector3)
	local transparency, collides = pane.Transparency, pane.CanCollide
	pane.Transparency = 1
	pane.CanCollide = false
	pane.CanQuery = false
	pane:SetAttribute("BrokenAt", point)
	task.delay(GlassConfig.RESTORE_SECONDS, restore, pane, transparency, collides)
end

local function hit(pane: BasePart, point: Vector3)
	local previous = pane:GetAttribute("Hits")
	local hits = (if type(previous) == "number" then previous else 0) + 1
	pane:SetAttribute("Hits", hits)
	if hits >= GlassConfig.HITS_TO_BREAK then
		shatter(pane, point)
	else
		pane:SetAttribute("CrackAt", point)
	end
end

-- One round flew from `origin` to `endPoint`: damages every pane on the way.
function GlassService.shot(origin: Vector3, endPoint: Vector3)
	local offset = endPoint - origin
	local left = offset.Magnitude + GlassConfig.THROUGH_SLACK
	if left <= GlassConfig.THROUGH_SLACK then
		return
	end
	local direction = offset.Unit
	local from = origin
	for _ = 1, GlassConfig.MAX_PANES_PER_SHOT do
		local result = Workspace:Raycast(from, direction * left, rayParams)
		if result == nil then
			return
		end
		hit(result.Instance :: BasePart, result.Position)
		local step = result.Distance + GlassConfig.PANE.thickness + 0.05
		from += direction * step
		left -= step
		if left <= 0 then
			return
		end
	end
end

return GlassService
