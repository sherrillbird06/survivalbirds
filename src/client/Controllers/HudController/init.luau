--!strict
-- What's on screen while playing (brief §7.2): one ScreenGui assembled from small widgets. Each
-- widget's mount(gui) builds its instances and may return a per-frame update.
-- No HUD while unarmed (owner's calls, 2026-11-16 and 2026-12-10): exploring shows only what
-- happens to you, not a readout: messages (pickups, warnings), the red at the screen's edge when
-- you're hurt, the mask's rim and fog (Radiation), and E prompts on the things you can use.
-- With a weapon out (keys 1, 2, 3; V puts it away), a compact combat HUD fades in on its own
-- ScreenGui, AG_Combat: the reticle, hit marks and kill lines, and the weapon, ammo and health
-- cluster bottom right. It dims after a few idle seconds and fades out on a holster. There are
-- still no bars, hotbar, tracker or damage numbers. The other widgets' modules stay in the
-- folder, unmounted.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")

local CombatHud = require(game:GetService("ReplicatedStorage").Shared.Util.CombatHud)
local WeaponController = require(script.Parent.WeaponController)
local HudStyle = require(script.HudStyle)

type Update = (dt: number) -> ()
type Widget = { mount: (gui: ScreenGui) -> Update? }
-- The armed readout: each widget puts its pieces in one positioned Frame (a holder) directly under
-- `combat`, and the holders fade together with the weapon (Util/CombatHud).
type CombatWidget = { mount: (gui: ScreenGui, combat: Frame) -> Update? }

local WIDGETS: { Widget } = {
	require(script.DamageFeedback),
	require(script.Notices),
	require(script.Radiation),
	require(script.Prompts),
	require(script.Scope),
}

local COMBAT_WIDGETS: { CombatWidget } = {
	require(script.Crosshair),
	require(script.HitFeedback),
	require(script.CombatCluster),
}

local player = Players.LocalPlayer

-- When the weapon was last drawn or put away (the server puts it away on a death too), the alpha
-- shown then, and the last hit taken while armed.
local changedAt = -math.huge
local fadeFrom = 0
local hurtAt = -math.huge
local shownAlpha = 0

local function changed()
	changedAt = os.clock()
	fadeFrom = shownAlpha
end

-- Text drawn through a CanvasGroup goes soft (its texture's resolution is capped), so a holder's
-- pieces sit in the holder itself at full strength and move into a CanvasGroup only to fade.
-- Backings (attribute Backing) stay out of it: the group would clip them to the holder and turn
-- their black grey, so they fade by their own transparency instead.
local function fade(holder: GuiObject, alpha: number)
	local found = holder:FindFirstChild("Fader")
	local fader: CanvasGroup
	if found and found:IsA("CanvasGroup") then
		fader = found
	else
		fader = Instance.new("CanvasGroup")
		fader.Name = "Fader"
		fader.Size = UDim2.fromScale(1, 1)
		fader.BackgroundTransparency = 1
		fader.Parent = holder
	end
	local fading = alpha < 1
	if holder:GetAttribute("Fading") ~= fading then
		local from: Instance = if fading then holder else fader
		local to: Instance = if fading then fader else holder
		for _, child in from:GetChildren() do
			if child ~= fader and not child:IsA("UIComponent") and not child:GetAttribute("Backing") then
				child.Parent = to
			end
		end
		holder:SetAttribute("Fading", fading)
	end
	fader.Visible = fading
	fader.GroupTransparency = 1 - alpha
	for _, child in holder:GetChildren() do
		if child:GetAttribute("Backing") then
			for _, strip in child:GetChildren() do
				local strength = strip:GetAttribute("Strength")
				if strip:IsA("GuiObject") and type(strength) == "number" then
					strip.BackgroundTransparency =
						CombatHud.backingTransparency(HudStyle.BACKING, alpha * strength)
				end
			end
		end
	end
end

local function watchHealth(character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	if not (humanoid and humanoid:IsA("Humanoid")) then
		return
	end
	local last = humanoid.Health
	humanoid.HealthChanged:Connect(function(health: number)
		if health < last and WeaponController.getEquipped() ~= nil then
			hurtAt = os.clock()
		end
		last = health
	end)
end

local HudController = { priority = 70 }

function HudController.start()
	-- Our vitals and hotbar replace these Roblox defaults.
	StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Health, false)
	StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)

	local gui = Instance.new("ScreenGui")
	gui.Name = "AG_Hud"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	HudStyle.link(gui)

	local updates: { Update } = {}
	for _, widget in WIDGETS do
		local update = widget.mount(gui)
		if update then
			table.insert(updates, update)
		end
	end

	-- The armed readout has a ScreenGui of its own with no safe-area inset, so its centre
	-- is the camera's own and the reticle lands where shots go.
	local combatGui = Instance.new("ScreenGui")
	combatGui.Name = "AG_Combat"
	combatGui.IgnoreGuiInset = true
	combatGui.ScreenInsets = Enum.ScreenInsets.None
	combatGui.ResetOnSpawn = false
	combatGui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	HudStyle.link(combatGui)
	local combat = Instance.new("Frame")
	combat.Name = "Combat"
	combat.Size = UDim2.fromScale(1, 1)
	combat.BackgroundTransparency = 1
	combat.Visible = false
	combat.Parent = combatGui
	for _, widget in COMBAT_WIDGETS do
		local update = widget.mount(gui, combat)
		if update then
			table.insert(updates, update)
		end
	end
	gui.Parent = player:WaitForChild("PlayerGui")
	combatGui.Parent = gui.Parent

	WeaponController.EquippedChanged:Connect(changed)
	player.CharacterAdded:Connect(function(character: Model)
		changed()
		task.spawn(watchHealth, character)
	end)
	if player.Character then
		task.spawn(watchHealth, player.Character)
	end

	local faded = -1
	local function profiledHud(dt: number)
		local now = os.clock()
		local armed = WeaponController.getEquipped() ~= nil
		local activity = math.max(WeaponController.getLastActivity(), hurtAt, changedAt)
		local alpha = CombatHud.alpha(armed, now - changedAt, now - activity, fadeFrom)
		shownAlpha = alpha
		if alpha ~= faded then
			faded = alpha
			combat.Visible = alpha > 0
			combat:SetAttribute("Alpha", alpha)
			for _, holder in combat:GetChildren() do
				if holder:IsA("GuiObject") then
					fade(holder, alpha)
				end
			end
		end
		for _, update in updates do
			update(dt)
		end
	end
	RunService.RenderStepped:Connect(function(dt: number)
		debug.profilebegin("AG_Hud")
		profiledHud(dt)
		debug.profileend()
	end)
end

return HudController
