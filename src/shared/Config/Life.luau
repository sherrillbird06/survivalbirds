--!strict
-- Small life around the player (LifeController): flies over rubbish (MapService/Fill tags it).

local Life = {}

Life.DOT = "rbxassetid://73260269089151"

Life.FLIES_TAG = "Flies"
Life.FLIES_RANGE = 70 -- swarms only buzz this close

return table.freeze(Life)
