--!strict
-- Whether a house's furniture is drawn (Config/HouseInteriors), and which of its meshes are
-- furniture. Used by InteriorController.

local Config = require(script.Parent.Parent.Config.HouseInteriors)

local HouseInteriors = {}

-- Drawn at `distance` studs, given whether it is drawn now: shown stays shown out to HIDE,
-- hidden stays hidden in to SHOW.
function HouseInteriors.visible(distance: number, shown: boolean): boolean
	return distance <= (if shown then Config.HIDE else Config.SHOW)
end

-- The house's own furniture meshes (its direct MeshPart children with a furniture name; yard
-- models inside it are left alone).
function HouseInteriors.parts(house: Instance): { BasePart }
	local found: { BasePart } = {}
	for _, child in house:GetChildren() do
		if child:IsA("MeshPart") and Config.NAMES[child.Name] then
			table.insert(found, child)
		end
	end
	return found
end

return HouseInteriors
