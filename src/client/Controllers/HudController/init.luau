--!strict
-- Gameplay HUD (brief §7.2): one ScreenGui assembled from small widgets. Each
-- widget's mount(gui) builds its instances and may return a per-frame update.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")

type Update = (dt: number) -> ()
type Widget = { mount: (gui: ScreenGui) -> Update? }

local WIDGETS: { Widget } = {
	require(script.Vitals),
	require(script.Hotbar),
	require(script.Crosshair),
	require(script.AmmoPanel),
	require(script.HitFeedback),
	require(script.DamageFeedback),
	require(script.Notices),
	require(script.QuestTracker),
	require(script.EventBanner),
	require(script.PvpStatus),
	require(script.Battery),
	require(script.Posture),
	require(script.Radiation),
}

local player = Players.LocalPlayer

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

	local updates: { Update } = {}
	for _, widget in WIDGETS do
		local update = widget.mount(gui)
		if update then
			table.insert(updates, update)
		end
	end
	gui.Parent = player:WaitForChild("PlayerGui")

	RunService.RenderStepped:Connect(function(dt: number)
		for _, update in updates do
			update(dt)
		end
	end)
end

return HudController
