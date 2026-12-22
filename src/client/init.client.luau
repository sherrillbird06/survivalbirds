--!strict
-- Client entry point. Rendering, input and UI live in Controllers/ and are
-- started by the shared two-phase Loader.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local Loader = require(ReplicatedStorage.Shared.Loader)
local Theme = require(ReplicatedStorage.Shared.Config.Theme)

-- Roblox's own chat in the menu font
for _, className in { "ChatWindowConfiguration", "ChatInputBarConfiguration", "BubbleChatConfiguration" } do
	local config = TextChatService:FindFirstChildOfClass(className)
	if config then
		(config :: any).FontFace = Theme.FONT
	end
end

Loader.load(script.Controllers, "Client")
-- the loading screen (ReplicatedFirst/Loader) waits for this
Players.LocalPlayer:SetAttribute("AG_ClientReady", true)
