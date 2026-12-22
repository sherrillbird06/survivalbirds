--!strict
-- Player settings: defaults for new profiles and the rules the server enforces
-- on every client update. Adding a setting = add it to Types.Settings, DEFAULTS
-- and RULES; no other code changes.

local Types = require(script.Parent.Parent.Types)

export type Rule = { kind: "number", min: number, max: number } | { kind: "boolean" }

local DEFAULTS: Types.Settings = {
	mouseSensitivity = 1,
	aimSensitivity = 0.6,
	fieldOfView = 70,
	rightShoulder = true,
	toggleAim = false,
	toggleCrouch = true,
	cameraShake = 1,
	vibration = true,
}

local RULES: { [string]: Rule } = {
	mouseSensitivity = { kind = "number", min = 0.1, max = 5 },
	aimSensitivity = { kind = "number", min = 0.1, max = 2 },
	fieldOfView = { kind = "number", min = 60, max = 90 },
	rightShoulder = { kind = "boolean" },
	toggleAim = { kind = "boolean" },
	toggleCrouch = { kind = "boolean" },
	cameraShake = { kind = "number", min = 0, max = 1 },
	vibration = { kind = "boolean" },
}

return table.freeze({
	DEFAULTS = table.freeze(DEFAULTS),
	RULES = table.freeze(RULES),
})
