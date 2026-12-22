--!strict
-- The lamps people still keep: settlements and the odd fire are the only warm light at night.
-- MapService tags a lamp's Light with TAG; NightLightController switches it by the sun.

local NightLights = {}

NightLights.TAG = "AG_NightLight"

NightLights.LAMP = Color3.fromRGB(255, 150, 60) -- sodium
NightLights.WINDOW = Color3.fromRGB(255, 190, 130)
NightLights.MAX_RANGE = 60

-- They come on one by one, over `stagger` seconds from the sun being `from` degrees down, and go off
-- the same way so that the last is out at `from` at dawn.
NightLights.SWITCH = table.freeze({ from = -4, stagger = 90 })

-- Your flashlight is the fourth light that may cast shadows at once.
NightLights.SHADOWS = 3
NightLights.SHADOW_REACH = 220 -- studs from the camera past which no lamp needs any

-- The Config/Map.SITES people live in, and how far round one its streets are still lit.
NightLights.SETTLEMENTS = table.freeze({
	"Haven",
	"Clinic",
	"Shelter",
	"MilitiaPost",
	"FuelDepot",
	"RustYard",
	"RaiderDen",
})
NightLights.MARGIN = 150

return table.freeze(NightLights)
