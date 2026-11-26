-- Studio command-bar step for the gear tiers (assets/blender/scripts/build_gear_tiers.py, wired in
-- Config/GearLooks): loads each uploaded model, scales it out of the FBX's centimetres, and makes
-- ReplicatedStorage.Assets.Gear.<Asset>: one MeshPart named Cloth (so Util/Look tints it by the
-- style's colour) placed relative to the UpperTorso, with its baked maps marked Painted, and
-- FitsR15 so Look doesn't squash it below the chin. Also makes tintable copies of the canvas chest
-- rig and rucksack. Then serialize Assets.Gear to assets/roblox/Gear.rbxm.

local InsertService = game:GetService("InsertService")
local gear = game.ReplicatedStorage.Assets.Gear

local function id(n: string): string
	return "rbxassetid://" .. n
end

-- asset -> { model upload, Color, Normal, Roughness, Metalness }
local TIERS: { [string]: { string } } = {
	PatchedVest = { "129997068178533", "100803638804620", "123924287478741", "106851124871834", "95276848500365" },
	PlateCarrier = { "82695061172796", "114512088806026", "95282720920517", "106554091979791", "96315839379318" },
}

local function surface(maps: { string }): SurfaceAppearance
	local look = Instance.new("SurfaceAppearance")
	look.ColorMap = id(maps[2])
	look.NormalMap = id(maps[3])
	look.RoughnessMap = id(maps[4])
	look.MetalnessMap = id(maps[5])
	look:SetAttribute("Painted", true)
	return look
end

local function finish(part: BasePart)
	part.Name = "Cloth"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CollisionFidelity = Enum.CollisionFidelity.Box
	part:SetAttribute("FitsR15", true)
end

local made = {}
for asset, maps in TIERS do
	local loaded = InsertService:LoadAsset(tonumber(maps[1]) :: number)
	local body: MeshPart? = nil
	for _, d in loaded:GetDescendants() do
		if d:IsA("MeshPart") and string.find(d.Name, "_Body$") then
			body = d
		end
	end
	assert(body, asset .. ": no _Body mesh")
	-- the FBX is in centimetres; it comes in facing -Z with its mount at the origin
	body.Size /= 100
	body.CFrame = CFrame.new(body.Position / 100) * body.CFrame.Rotation
	for _, child in body:GetChildren() do
		child:Destroy()
	end
	finish(body)
	surface(maps).Parent = body
	local old = gear:FindFirstChild(asset)
	if old then
		old:Destroy()
	end
	local model = Instance.new("Model")
	model.Name = asset
	body.Parent = model
	model.WorldPivot = CFrame.identity
	model.Parent = gear
	loaded:Destroy()
	table.insert(made, asset)
end

-- the Standard tier's canvas rig and rucksack, as copies Look can tint for the Specialized tier
for source, copy in { ChestRig = "ChestRigTinted", Rucksack = "RucksackTinted" } do
	local old = gear:FindFirstChild(copy)
	if old then
		old:Destroy()
	end
	local model = gear[source]:Clone()
	model.Name = copy
	for _, part in model:GetChildren() do
		if part:IsA("BasePart") then
			part.Name = "Cloth"
			local look = part:FindFirstChildOfClass("SurfaceAppearance")
			if look then
				look:SetAttribute("Painted", true)
			end
		end
	end
	model.Parent = gear
	table.insert(made, copy)
end

return made
