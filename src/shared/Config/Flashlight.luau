--!strict
-- Flashlight and battery (brief §5.4: dark interiors, creatures that react to
-- light). Toggled with L; the beam drains the battery, which recharges while
-- the light is off. Light-shy creatures react to anything inside the beam.

return table.freeze({
	KEY = Enum.KeyCode.L,
	RANGE = 60, -- studs
	HALF_ANGLE = 28, -- degrees off the beam's axis that still count as lit
	BATTERY = 240, -- seconds of light on a full charge
	RECHARGE = 0.4, -- battery seconds regained per second while off
	BRIGHTNESS = 3,
})
