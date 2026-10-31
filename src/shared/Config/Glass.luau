--!strict
-- Breakable glass (M10e): clear panes in enterable buildings and on car windows.
-- A round cracks a pane and the next one shatters it. Bullets, the camera and line
-- of sight pass through glass; people don't, until it's broken. The server decides
-- every hit (GlassService); clients draw the cracks and shards from attributes.

local Glass = {}

Glass.TAG = "GlassPane"

-- Collision groups, registered in server Util/CollisionGroups. Rays use them too:
-- BULLETS ignores glass, RAY sees nothing else.
Glass.GROUP = "Glass"
Glass.BULLETS = "Bullets"
Glass.RAY = "GlassRay"
Glass.SHARDS = "GlassShards"

Glass.HITS_TO_BREAK = 2
Glass.THROUGH_SLACK = 3 -- studs past the end of a shot, for car windows inside their collider
Glass.MAX_PANES_PER_SHOT = 4
Glass.RESTORE_SECONDS = 600

Glass.PANE = table.freeze({
	color = Color3.fromRGB(150, 165, 170),
	transparency = 0.72,
	reflectance = 0.35,
	thickness = 0.3,
})

-- Windows in a shell's back and side walls: the ground floor only, up to `maxCount` a wall.
Glass.WINDOW = table.freeze({ width = 10, height = 7, sill = 2.6, margin = 3.5, maxCount = 3 })

Glass.CRACK = table.freeze({ texture = "rbxassetid://107004361437535", size = 7 })

Glass.SHARD = table.freeze({
	pool = 60,
	perStud = 0.7, -- per square stud of pane
	maxPerPane = 26,
	seconds = 3.5,
	maxDistance = 300,
	color = Color3.fromRGB(190, 204, 206),
	transparency = 0.3,
})

return table.freeze(Glass)
