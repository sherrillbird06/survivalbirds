--!strict
-- Small life around the player (LifeController): leaves falling under the trees, dust and
-- pollen drifting in the light, and flies over rubbish (MapService/Fill tags it). All of it
-- drifts with Workspace.GlobalWind (Config/WorldLook.WIND).

local Life = {}

Life.LEAF_SPRITE = "rbxassetid://113131547020944" -- 2 x 2 flipbook, assets/textures/build_flora_tex.py
Life.DOT = "rbxassetid://73260269089151"

-- Falling leaves per district style (particles a second over the box round the camera).
Life.LEAVES = table.freeze({
	Forest = 14,
	Suburbs = 5,
	Hospital = 2,
	Downtown = 2,
	Reservoir = 3,
} :: { [string]: number })
Life.LEAF_BOX = Vector3.new(90, 2, 90) -- emitter area, centred above the camera
Life.LEAF_HEIGHT = 26

Life.DUST_RATE = 18
Life.DUST_BOX = Vector3.new(60, 24, 60)

Life.FLIES_TAG = "Flies"
Life.FLIES_RANGE = 70 -- swarms only buzz this close

return table.freeze(Life)
