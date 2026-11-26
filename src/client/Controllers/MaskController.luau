--!strict
-- Puts each character's gas mask on their head, from the owner's models (src/shared/Models, built
-- by Util/MeshKit): the server says which as the character's MaskModel attribute
-- (AppearanceService, from the brand of what's in the Mask slot). Built on every client for every
-- character, like the watch; your own is hidden in first person with the rest of your head.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local MeshKit = require(ReplicatedStorage.Shared.Util.MeshKit)
local Models = ReplicatedStorage.Shared.Models

-- studs per metre: the masks are made for a real head; a blocky head is a wide box, so the mask
-- is scaled up past it (about 8.5 times) to sit on its face rather than sink into it
local SCALE = 8.5
-- where the eye lenses sit on the head (head space, -z forward); masks without lenses centre on it
local EYES_AT = Vector3.new(0, 0.1, -0.66)

local RETRY_SECONDS = 5

local worn: { [Model]: { name: string, model: Model } } = setmetatable({}, { __mode = "k" }) :: any

local MaskController = { priority = 74 }

local function clear(character: Model)
	local current = worn[character]
	if current then
		current.model:Destroy()
		worn[character] = nil
	end
end

local function fit(character: Model)
	local wanted = character:GetAttribute("MaskModel")
	local current = worn[character]
	if current and current.name == wanted then
		return
	end
	clear(character)
	if type(wanted) ~= "string" then
		return
	end
	local head = character:FindFirstChild("Head")
	local source = Models:FindFirstChild(wanted)
	if head == nil or not head:IsA("BasePart") or source == nil or not source:IsA("ModuleScript") then
		return
	end
	local data = require(source) :: any
	local model = MeshKit.build(data, SCALE)
	if model == nil or model.PrimaryPart == nil then
		return
	end
	if model:FindFirstChild("Mesh") == nil then
		-- the client's mesh budget was full: try again in a while
		model:Destroy()
		task.delay(RETRY_SECONDS, fit, character)
		return
	end
	-- the model faces +z; turn it to face the head's -z, and put its eyes where the head's are
	local anchor: Vector3 = data.anchor or (data.min + data.span / 2)
	local turned = CFrame.Angles(0, math.pi, 0)
	local offset = CFrame.new(EYES_AT) * turned * CFrame.new(-anchor * SCALE)
	model:PivotTo(head.CFrame * offset)
	local origin = model.PrimaryPart :: BasePart
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = head
	weld.Part1 = origin
	weld.Parent = origin
	model.Name = "AG_Mask"
	model.Parent = character
	worn[character] = { name = wanted, model = model }
end

local function track(character: Model)
	task.spawn(function()
		if character:WaitForChild("Head", 10) == nil then
			return
		end
		fit(character)
		character:GetAttributeChangedSignal("MaskModel"):Connect(function()
			fit(character)
		end)
	end)
end

local function watchPlayer(player: Player)
	player.CharacterAdded:Connect(track)
	if player.Character then
		track(player.Character)
	end
end

function MaskController.start()
	Players.PlayerAdded:Connect(watchPlayer)
	for _, player in Players:GetPlayers() do
		watchPlayer(player)
	end
	-- first person (Config/Camera) hides your head; the mask goes with it
	RunService.RenderStepped:Connect(function()
		local mine = Players.LocalPlayer.Character
		local current = mine and worn[mine]
		local head = mine and mine:FindFirstChild("Head")
		if current and head and head:IsA("BasePart") then
			for _, part in current.model:GetDescendants() do
				if part:IsA("BasePart") then
					part.LocalTransparencyModifier = head.LocalTransparencyModifier
				end
			end
		end
	end)
end

return MaskController
