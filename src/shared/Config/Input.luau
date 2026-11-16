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
	| "Fire"
	| "Reload"
	| "Block"
	| "Watch"
	| "WipeMask"
	| "Hotbar"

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
	Fire = { keys = keys(Enum.UserInputType.MouseButton1, Enum.KeyCode.ButtonR2) },
	Reload = { keys = keys(Enum.KeyCode.R, Enum.KeyCode.ButtonY) },
	-- tap to parry, hold to block (GuardController); F falls through to a pickup prompt in reach
	Block = { keys = keys(Enum.KeyCode.F, Enum.KeyCode.ButtonL1), passThrough = true },
	-- hold to raise your wrist and read the watch: filter time, the air (WatchController)
	Watch = { keys = keys(Enum.KeyCode.T, Enum.KeyCode.DPadLeft) },
	-- wipe the mask's glass with your hand (ActionController)
	WipeMask = { keys = keys(Enum.KeyCode.B, Enum.KeyCode.DPadDown) },
	-- V = holster (melee in a later milestone), 1-9 = hotbar slots; see HOTBAR_SLOTS.
	Hotbar = {
		keys = keys(
			Enum.KeyCode.V,
			Enum.KeyCode.One,
			Enum.KeyCode.Two,
			Enum.KeyCode.Three,
			Enum.KeyCode.Four,
			Enum.KeyCode.Five,
			Enum.KeyCode.Six,
			Enum.KeyCode.Seven,
			Enum.KeyCode.Eight,
			Enum.KeyCode.Nine
		),
	},
}

local HOTBAR_SLOTS: { [Enum.KeyCode]: number } = {
	[Enum.KeyCode.V] = 0,
	[Enum.KeyCode.One] = 1,
	[Enum.KeyCode.Two] = 2,
	[Enum.KeyCode.Three] = 3,
	[Enum.KeyCode.Four] = 4,
	[Enum.KeyCode.Five] = 5,
	[Enum.KeyCode.Six] = 6,
	[Enum.KeyCode.Seven] = 7,
	[Enum.KeyCode.Eight] = 8,
	[Enum.KeyCode.Nine] = 9,
}

return table.freeze({
	PRIORITY = Enum.ContextActionPriority.Medium.Value + 50,
	BINDINGS = table.freeze(BINDINGS),
	HOTBAR_SLOTS = table.freeze(HOTBAR_SLOTS),
})
