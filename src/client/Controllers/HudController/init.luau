--!strict
-- What's on screen while playing (brief §7.2): one ScreenGui assembled from small widgets. Each
-- widget's mount(gui) builds its instances and may return a per-frame update.
-- There is no HUD (owner's call, 2026-11-16): no bars, hotbar, ammo count, crosshair, tracker or
-- hit markers. What's left is what happens to you, not a readout: messages (pickups, warnings),
-- the red at the screen's edge when you're hurt, and the mask's rim and fog (Radiation). Your
-- weapons are what's on your back, in your holster and in your sheath (keys 1, 2, 3; V puts away).
-- The other widgets' modules stay in the folder, unmounted.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")

local CombatHud = require(game:GetService("ReplicatedStorage").Shared.Util.CombatHud)
local WeaponController = require(script.Parent.WeaponController)
local HudStyle = require(script.HudStyle)

type Update = (dt: number) -> ()
type Widget = { mount: (gui: ScreenGui) -> Update? }
-- The armed readout: each widget puts its pieces in CanvasGroups directly under `combat`, and
-- those groups fade together with the weapon (Util/CombatHud).
type CombatWidget = { mount: (gui: ScreenGui, combat: Frame) -> Update? }

local WIDGETS: { Widget } = {
	require(script.DamageFeedback),
	require(script.Notices),
	require(script.Radiation),
}

local COMBAT_WIDGETS: { CombatWidget } = {}

local player = Players.LocalPlayer

-- When the weapon was last drawn or put away, and the last shot, reload, swing or hit taken.
local changedAt = -math.huge
local hurtAt = -math.huge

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

	local combat = Instance.new("Frame")
	combat.Name = "Combat"
	combat.Size = UDim2.fromScale(1, 1)
	combat.BackgroundTransparency = 1
	combat.Parent = gui
	for _, widget in COMBAT_WIDGETS do
		local update = widget.mount(gui, combat)
		if update then
			table.insert(updates, update)
		end
	end
	gui.Parent = player:WaitForChild("PlayerGui")

	WeaponController.EquippedChanged:Connect(function()
		changedAt = os.clock()
	end)
	player.CharacterAdded:Connect(function(character: Model)
		changedAt = os.clock()
		task.spawn(watchHealth, character)
	end)
	if player.Character then
		task.spawn(watchHealth, player.Character)
	end

	RunService.RenderStepped:Connect(function(dt: number)
		local now = os.clock()
		local armed = WeaponController.getEquipped() ~= nil
		local activity = math.max(WeaponController.getLastActivity(), hurtAt, changedAt)
		local alpha = CombatHud.alpha(armed, now - changedAt, now - activity)
		combat.Visible = alpha > 0
		combat:SetAttribute("Alpha", alpha)
		for _, child in combat:GetChildren() do
			if child:IsA("CanvasGroup") then
				child.GroupTransparency = 1 - alpha
			end
		end
		for _, update in updates do
			update(dt)
		end
	end)
end

return HudController
