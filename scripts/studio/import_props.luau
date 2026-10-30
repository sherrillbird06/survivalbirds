-- Studio command-bar step after importing assets/export/Props_Kit.fbx (see
-- assets/blender/Props_Kit.md): turns the imported Props_Kit model into one
-- Model per prop under ReplicatedStorage.Assets.Props, with Config/Props looks
-- and collision baked in, then selects the folder for Save to File.

local LOOKS = require(game.ReplicatedStorage.Shared.Config.Props:Clone()).LOOKS -- clone: the bar caches requires
local kit = workspace.Props_Kit
local origin = kit.Origin_Marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("Props")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Props"
local models = {}
for _, part in kit:GetChildren() do
	if part:IsA("MeshPart") and part.Name ~= "Origin_Marker" then
		local prop, piece = part.Name:match("^(%w+)_(%w+)$")
		local look = LOOKS[prop] and LOOKS[prop][piece]
		if not look then
			warn("no look in Config/Props for", part.Name)
			continue
		end
		local model = models[prop]
		if not model then
			model = Instance.new("Model")
			model.Name = prop
			model.WorldPivot = CFrame.new(origin) -- bottom centre, as modelled in Blender
			model.Parent = folder
			models[prop] = model
		end
		for _, child in part:GetChildren() do
			child:Destroy()
		end
		part.Name = piece
		part.Anchored = true
		part.TextureID = ""
		part.Material = look.material
		part.Color = look.color or Color3.fromRGB(150, 150, 150)
		part.Transparency = look.transparency or 0
		part.CastShadow = look.shadow ~= false
		part.CanTouch = false
		if look.tint then
			part:SetAttribute("Tint", true)
		end
		part.CanCollide = look.collide ~= nil
		part.CanQuery = look.collide ~= nil
		part.CollisionFidelity = if look.collide == "Hull"
			then Enum.CollisionFidelity.Hull
			else Enum.CollisionFidelity.Box
		part.Parent = model
	end
end
for _, model in models do
	model:PivotTo(CFrame.identity)
end
folder.Parent = assets
kit:Destroy()
game:GetService("Selection"):Set({ folder })
