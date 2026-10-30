--!strict
-- On-screen controls for touch devices (brief §10: mobile controls;
-- TouchController). Gameplay buttons press the same actions as the keyboard
-- (Config/Input); while a menu is open, its row of buttons presses that menu's
-- keys (each the KeyCode the menu's onKey already handles).

export type MenuButton = { key: Enum.KeyCode, label: string }

local K = Enum.KeyCode

local function b(key: Enum.KeyCode, label: string): MenuButton
	return { key = key, label = label }
end

return table.freeze({
	LOOK_RADIANS_PER_PIXEL = math.rad(0.22), -- swipe-to-look
	LOOK_ZONE = 0.4, -- touches starting right of this fraction of the screen turn the camera
	REFERENCE_HEIGHT = 414, -- the button layout is drawn for a landscape phone and scaled up on tablets
	-- Keyed by each menu's MenuController name.
	MENUS = table.freeze({
		Inventory = {
			b(K.Q, "< TAB"),
			b(K.E, "TAB >"),
			b(K.F, "EQUIP"),
			b(K.G, "STORE"),
			b(K.X, "DISCARD"),
			b(K.ButtonB, "CLOSE"),
		},
		Quests = {
			b(K.W, "UP"),
			b(K.S, "DOWN"),
			b(K.F, "OK"),
			b(K.T, "TRACK"),
			b(K.X, "ABANDON"),
			b(K.J, "CLOSE"),
		},
		Manhunt = { b(K.Q, "< TAB"), b(K.E, "TAB >"), b(K.A, "< WEEK"), b(K.D, "WEEK >"), b(K.M, "CLOSE") },
		MainMenu = { b(K.W, "UP"), b(K.S, "DOWN"), b(K.Return, "SELECT"), b(K.Backspace, "BACK") },
		Customizer = {
			b(K.Q, "< TAB"),
			b(K.E, "TAB >"),
			b(K.W, "UP"),
			b(K.S, "DOWN"),
			b(K.A, "<"),
			b(K.D, ">"),
			b(K.R, "RANDOM"),
			b(K.Return, "SAVE"),
			b(K.Backspace, "BACK"),
		},
	} :: { [string]: { MenuButton } }),
})
