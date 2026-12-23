--!strict
-- Whether a house's furniture and far detail are drawn (Config/HouseInteriors), and which of its
-- meshes are which. Used by InteriorController.

local Config = require(script.Parent.Parent.Config.HouseInteriors)

local HouseInteriors = {}

-- Drawn at `distance` studs, given whether it is drawn now: shown stays shown out to `hide`,
-- hidden stays hidden in to `show` (the furniture's HIDE and SHOW unless given).
function HouseInteriors.visible(distance: number, shown: boolean, show: number?, hide: number?): boolean
	return distance <= (if shown then hide or Config.HIDE else show or Config.SHOW)
end

-- How much nearer a view of `fov` degrees brings things: 1 at the plain view and wider, less when
-- zoomed (a K-91's sight makes 220 studs look like about 40).
function HouseInteriors.zoom(fov: number): number
	return math.min(1, math.tan(math.rad(fov) / 2) / math.tan(math.rad(Config.FOV) / 2))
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

-- The house's meshes that only matter from its own street (Config.FAR_NAMES) and its yard's small
-- things: direct MeshPart children, never furniture (that has its own, nearer range) and never a yard
-- mesh that is solid or stops a shot.
function HouseInteriors.far(house: Instance): { BasePart }
	local found: { BasePart } = {}
	for _, child in house:GetChildren() do
		if not child:IsA("MeshPart") or Config.NAMES[child.Name] then
			continue
		end
		local far = Config.FAR_NAMES[child.Name] == true
		local solid = child.CanCollide or child.CanQuery
		local small = math.max(child.Size.X, child.Size.Y, child.Size.Z) < Config.FAR_YARD_SIZE
		if not far and small and not solid then
			for _, pattern in Config.FAR_YARD do
				far = far or string.find(child.Name, pattern) ~= nil
			end
		end
		if far then
			table.insert(found, child)
		end
	end
	return found
end

return HouseInteriors
