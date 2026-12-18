--!strict
-- The interaction prompts (docs/superpowers/specs/2026-12-10-combat-ui-design.md): every
-- ProximityPrompt is made with Style Custom and drawn here, armed or not, in the combat HUD's type
-- — a small outlined key box that fills while held, and the action on a dark backing, with the
-- object's name small above it. A click or tap on the prompt works it too.

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local CombatHud = require(ReplicatedStorage.Shared.Util.CombatHud)
local HudStyle = require(script.Parent.HudStyle)

local KEY_SIZE = 22
local GAP = 6

type Entry = {
	billboard: BillboardGui,
	fill: Frame,
	heldAt: number?,
	connections: { RBXScriptConnection },
}

local Prompts = {}

local function keyFace(box: GuiButton, prompt: ProximityPrompt, inputType: Enum.ProximityPromptInputType)
	for _, child in box:GetChildren() do
		if child.Name == "Face" then
			child:Destroy()
		end
	end
	if inputType == Enum.ProximityPromptInputType.Gamepad then
		local image = Instance.new("ImageLabel")
		image.Name = "Face"
		image.AnchorPoint = Vector2.new(0.5, 0.5)
		image.Position = UDim2.fromScale(0.5, 0.5)
		image.Size = UDim2.fromOffset(KEY_SIZE - 6, KEY_SIZE - 6)
		image.BackgroundTransparency = 1
		image.Image = UserInputService:GetImageForKeyCode(prompt.GamepadKeyCode)
		image.Parent = box
		return
	end
	local label = Instance.new("TextLabel")
	label.Name = "Face"
	label.Size = UDim2.fromScale(1, 1)
	label.Text = if inputType == Enum.ProximityPromptInputType.Touch
		then "TAP"
		else CombatHud.keyLabel(
			prompt.KeyboardKeyCode.Name,
			UserInputService:GetStringForKeyCode(prompt.KeyboardKeyCode)
		)
	HudStyle.tag(label, "Hud", "HudSmall")
	label.FontFace = HudStyle.FONT_BOLD
	label.TextScaled = #label.Text > 2
	label.Parent = box
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, 2)
	pad.PaddingRight = UDim.new(0, 2)
	pad.Parent = label
end

local function build(
	prompt: ProximityPrompt,
	inputType: Enum.ProximityPromptInputType,
	parent: Instance
): Entry?
	local adornee = prompt.Parent
	if
		adornee == nil or not (adornee:IsA("BasePart") or adornee:IsA("Attachment") or adornee:IsA("Model"))
	then
		return nil
	end

	local billboard = Instance.new("BillboardGui")
	billboard.Name = "Prompt"
	billboard.Adornee = adornee
	billboard.AlwaysOnTop = true
	billboard.LightInfluence = 0
	billboard.Active = true
	billboard.ResetOnSpawn = false
	billboard.Size = UDim2.fromOffset(260, 44)
	billboard.SizeOffset = Vector2.new(0.5 - KEY_SIZE / 2 / 260, 0) -- the key box sits on the object
	billboard.MaxDistance = prompt.MaxActivationDistance * 2
	HudStyle.link(billboard)

	local row = Instance.new("Frame")
	row.Name = "Row"
	row.Size = UDim2.fromScale(1, 1)
	row.BackgroundTransparency = 1
	row.Parent = billboard
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.VerticalAlignment = Enum.VerticalAlignment.Center
	layout.Padding = UDim.new(0, GAP)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = row

	local box = Instance.new("TextButton")
	box.Name = "Key"
	box.Text = ""
	box.AutoButtonColor = false
	box.Size = UDim2.fromOffset(KEY_SIZE, KEY_SIZE)
	box.LayoutOrder = 1
	box.BackgroundColor3 = Color3.new(0, 0, 0)
	box.BackgroundTransparency = 0.55
	box.BorderSizePixel = 0
	box.ClipsDescendants = true
	box.Parent = row
	local outline = Instance.new("UIStroke")
	outline.Color = HudStyle.WHITE
	outline.Transparency = 0.3
	outline.Thickness = 1
	outline.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	outline.Parent = box

	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.AnchorPoint = Vector2.new(0, 1)
	fill.Position = UDim2.fromScale(0, 1)
	fill.Size = UDim2.fromScale(1, 0)
	fill.BackgroundColor3 = HudStyle.WHITE
	fill.BackgroundTransparency = 0.6
	fill.BorderSizePixel = 0
	fill.ZIndex = 0
	fill.Parent = box
	keyFace(box, prompt, inputType)

	local backing = Instance.new("Frame")
	backing.Name = "Text"
	backing.AutomaticSize = Enum.AutomaticSize.XY
	backing.Size = UDim2.fromOffset(0, 0)
	backing.LayoutOrder = 2
	HudStyle.tag(backing, "HudBacking")
	backing.Parent = row
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, 7)
	pad.PaddingRight = UDim.new(0, 7)
	pad.PaddingTop = UDim.new(0, 3)
	pad.PaddingBottom = UDim.new(0, 3)
	pad.Parent = backing
	local stack = Instance.new("UIListLayout")
	stack.SortOrder = Enum.SortOrder.LayoutOrder
	stack.Parent = backing

	local object = Instance.new("TextLabel")
	object.Name = "Object"
	object.AutomaticSize = Enum.AutomaticSize.XY
	object.Size = UDim2.fromOffset(0, 0)
	object.LayoutOrder = 1
	HudStyle.tag(object, "Hud", "HudSmall")
	object.TextSize = 12
	object.TextTransparency = 0.35
	object.Parent = backing
	local action = Instance.new("TextLabel")
	action.Name = "Action"
	action.AutomaticSize = Enum.AutomaticSize.XY
	action.Size = UDim2.fromOffset(0, 0)
	action.LayoutOrder = 2
	HudStyle.tag(action, "Hud")
	action.TextSize = 16
	action.Parent = backing

	local function texts()
		object.Text = string.upper(prompt.ObjectText)
		object.Visible = prompt.ObjectText ~= ""
		action.Text = prompt.ActionText
	end
	texts()

	local entry: Entry = { billboard = billboard, fill = fill, heldAt = nil, connections = {} }
	local function on(signal: RBXScriptSignal, handler: (...any) -> ())
		table.insert(entry.connections, signal:Connect(handler))
	end
	on(prompt:GetPropertyChangedSignal("ActionText"), texts)
	on(prompt:GetPropertyChangedSignal("ObjectText"), texts)
	on(prompt.PromptButtonHoldBegan, function()
		entry.heldAt = os.clock()
	end)
	on(prompt.PromptButtonHoldEnded, function()
		entry.heldAt = nil
	end)
	on(prompt.Triggered, function()
		entry.heldAt = nil
	end)
	-- a click or a tap on the key box works the prompt as the key would
	on(box.InputBegan, function(input: InputObject)
		local kind = input.UserInputType
		if kind == Enum.UserInputType.MouseButton1 or kind == Enum.UserInputType.Touch then
			prompt:InputHoldBegin()
		end
	end)
	on(box.InputEnded, function(input: InputObject)
		local kind = input.UserInputType
		if kind == Enum.UserInputType.MouseButton1 or kind == Enum.UserInputType.Touch then
			prompt:InputHoldEnd()
		end
	end)

	billboard.Parent = parent
	return entry
end

function Prompts.mount(_gui: ScreenGui): ((dt: number) -> ())?
	-- PlayerGui drops a plain Folder on every respawn (a deploy respawns you), taking every drawn
	-- prompt with it, so the holder is made again whenever it has gone.
	local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
	local folder: Folder? = nil
	local function holder(): Folder
		local current = folder
		if current and current.Parent == playerGui then
			return current
		end
		local made = Instance.new("Folder")
		made.Name = "AG_Prompts"
		made.Parent = playerGui
		folder = made
		return made
	end

	local shown: { [ProximityPrompt]: Entry } = {}

	local function hide(prompt: ProximityPrompt)
		local entry = shown[prompt]
		if entry then
			shown[prompt] = nil
			for _, connection in entry.connections do
				connection:Disconnect()
			end
			entry.billboard:Destroy()
		end
	end

	ProximityPromptService.PromptShown:Connect(
		function(prompt: ProximityPrompt, inputType: Enum.ProximityPromptInputType)
			if prompt.Style ~= Enum.ProximityPromptStyle.Custom then
				return
			end
			hide(prompt)
			local entry = build(prompt, inputType, holder())
			if entry then
				shown[prompt] = entry
			end
		end
	)
	ProximityPromptService.PromptHidden:Connect(hide)

	return function()
		local now = os.clock()
		for prompt, entry in shown do
			local held = if entry.heldAt then now - entry.heldAt else nil
			entry.fill.Size = UDim2.fromScale(1, CombatHud.holdFill(held, prompt.HoldDuration))
		end
	end
end

return Prompts
