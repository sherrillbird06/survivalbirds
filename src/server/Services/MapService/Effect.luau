--!strict
-- One post effect of a name under Lighting, however the place was saved. A place staged or baked
-- in Studio keeps the WorldGrade and WorldBloom it was given; making new ones on every start
-- stacked a second grade under the sky's, and its contrast crushed dark ground to black.

local Effect = {}

-- The first `className` child called `name`, made if missing; other children of that name go.
function Effect.one(parent: Instance, className: string, name: string): Instance
	local kept: Instance? = nil
	for _, child in parent:GetChildren() do
		if child.Name == name then
			if kept == nil and child.ClassName == className then
				kept = child
			else
				child:Destroy()
			end
		end
	end
	if kept then
		return kept
	end
	local made = Instance.new(className :: any)
	made.Name = name
	made.Parent = parent
	return made
end

return Effect
