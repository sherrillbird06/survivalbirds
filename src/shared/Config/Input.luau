--!strict
-- Gameplay key bindings. Menus bind above PRIORITY to sink these while open.
-- `passThrough` actions let the input fall through to Roblox defaults when no
-- listener consumes it (Jump still jumps unless a vault happened).

export type Action =
	"Sprint"
	| "Crouch"
	| "Prone"
	| "Jump"
	| "Roll"
	| "Aim"
	| "LeanLeft"
	| "LeanRight"
	| "SwapShoulder"

export type Input = Enum.KeyCode | Enum.UserInputType

export type Binding = {
	keys: { Input },
	passThrough: boolean?,
}

local function keys(...: Input): { Input }
	return { ... }
end

local BINDINGS: { [Action]: Binding } = {
	Sprint = { keys = keys(Enum.KeyCode.LeftShift, Enum.KeyCode.ButtonL3) },
	Crouch = { keys = keys(Enum.KeyCode.C, Enum.KeyCode.ButtonB) },
	Prone = { keys = keys(Enum.KeyCode.Z) },
	Jump = { keys = keys(Enum.KeyCode.Space, Enum.KeyCode.ButtonA), passThrough = true },
	Roll = { keys = keys(Enum.KeyCode.LeftAlt, Enum.KeyCode.ButtonX) },
	Aim = { keys = keys(Enum.UserInputType.MouseButton2, Enum.KeyCode.ButtonL2) },
	LeanLeft = { keys = keys(Enum.KeyCode.Q) },
	LeanRight = { keys = keys(Enum.KeyCode.E) },
	SwapShoulder = { keys = keys(Enum.KeyCode.X, Enum.KeyCode.ButtonR3) },
}

return table.freeze({
	PRIORITY = Enum.ContextActionPriority.Medium.Value + 50,
	BINDINGS = table.freeze(BINDINGS),
})
