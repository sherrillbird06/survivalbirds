--!strict
-- Hair from the Roblox catalog, loaded the supported way: the server asks the avatar
-- system for each accessory and keeps a copy in ReplicatedStorage, so characters, NPCs
-- and client previews can all clone it. Nothing is extracted or re-uploaded. An id that
-- fails to load simply isn't there, and Look falls back to the style's own pieces.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local FOLDER = "AG_CatalogHair"

local CatalogHair = {}

-- Server only. Yields while it loads. Ids already loaded are skipped, so it can be called again
-- (each player's own hair, AvatarLook).
function CatalogHair.preload(ids: { number })
	local existing = ReplicatedStorage:FindFirstChild(FOLDER)
	local folder = if existing and existing:IsA("Folder") then existing else Instance.new("Folder")
	folder.Name = FOLDER
	for _, id in ids do
		if folder:FindFirstChild(tostring(id)) then
			continue
		end
		local loaded, problem = pcall(function()
			local description = Instance.new("HumanoidDescription")
			description.HairAccessory = tostring(id)
			local rig = Players:CreateHumanoidModelFromDescription(description, Enum.HumanoidRigType.R15)
			local accessory = rig:FindFirstChildOfClass("Accessory")
			if accessory then
				accessory.Name = tostring(id)
				accessory.Parent = folder
			end
			rig:Destroy()
		end)
		if not loaded then
			warn(`[CatalogHair] {id} failed: {problem}`)
		end
	end
	folder.Parent = ReplicatedStorage
end

function CatalogHair.clone(id: number): Accessory?
	local folder = ReplicatedStorage:FindFirstChild(FOLDER)
	local source = folder and folder:FindFirstChild(tostring(id))
	return if source and source:IsA("Accessory") then source:Clone() else nil
end

return CatalogHair
