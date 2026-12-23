--!strict
-- One effect of a kind under Lighting (or Terrain), however the place was saved. A place staged or
-- baked in Studio keeps the WorldGrade and WorldBloom it was given; making new ones on every start
-- stacked a second grade under the sky's, and its contrast crushed dark ground to black.

local Effect = {}

local function keep(parent: Instance, className: string, name: string, mine: (Instance) -> boolean): Instance
	local kept: Instance? = nil
	for _, child in parent:GetChildren() do
		if mine(child) then
			if kept == nil and child.ClassName == className then
				kept = child
			else
				child:Destroy()
			end
		end
	end
	local found = kept or Instance.new(className :: any)
	found.Name = name
	found.Parent = parent
	return found
end

-- The first `className` child called `name`, made if missing; other children of that name go.
function Effect.one(parent: Instance, className: string, name: string): Instance
	return keep(parent, className, name, function(child)
		return child.Name == name
	end)
end

-- The only `className` child, whatever it was called (a Sky, an Atmosphere, Clouds): made if
-- missing, the others go.
function Effect.only(parent: Instance, className: string, name: string): Instance
	return keep(parent, className, name, function(child)
		return child.ClassName == className
	end)
end

return Effect
