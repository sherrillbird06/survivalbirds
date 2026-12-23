-- Studio command-bar step for the gas masks (assets/blender/scripts/build_masks.py, refitted to the
-- round head by fit_masks_round_head.py; worn by rarity through Config/Masks and Config/GearLooks).
-- Import assets/export/weapons/Masks_RoundHead.fbx first (Import 3D, Insert Using Scene Position):
-- it leaves workspace.Masks_RoundHead with all six masks' pieces. This scales each out of the FBX's
-- centimetres and makes ReplicatedStorage.Assets.Gear.<asset>, placed relative to the head:
--   Cloth   the mask, its baked maps marked Painted (Util/Look tints it by the style's colour)
--   Cloth   the filter canister(s), the same maps, marked Filter (a swap animation unscrews it)
--   Lens    the glass: Glass material, a little see-through and reflective, no maps
-- Then serialize Assets.Gear to assets/roblox/Gear.rbxm.

local gear = game.ReplicatedStorage.Assets.Gear
local source = workspace:FindFirstChild("Masks_RoundHead") or error("import Masks_RoundHead.fbx first")

local function id(n: string): string
	return "rbxassetid://" .. n
end

-- the head's centre in the modelling space (build_masks.py HEAD_C), Roblox axes
local HEAD = Vector3.new(0, 1.4, 0)

-- asset -> { the first box-head upload (replaced by Masks_RoundHead), Color, Normal, Roughness,
-- Metalness }: the round-head fit keeps the UVs, so the baked maps are the same
local MASKS: { [string]: { string } } = {
	MaskGM41Shakhta = {
		"106141992911297",
		"137884203790688",
		"79574682338106",
		"81503345668339",
		"99721373342707",
	},
	MaskGM41SBokovoy = {
		"139705092941011",
		"109173159345688",
		"112875733641236",
		"128563867879899",
		"121447072544540",
	},
	MaskPV9Panorama = {
		"115889726370013",
		"96530644898071",
		"114990733986166",
		"118691141808066",
		"97106072037843",
	},
	MaskPV12Dvoyka = {
		"126233864477370",
		"83303648533515",
		"138334113090558",
		"76065998384837",
		"72032017304300",
	},
	MaskIMPSavan = {
		"137166554846773",
		"86881956444695",
		"77111741279668",
		"138752951408721",
		"106536746741192",
	},
	MaskIMPStrannik = {
		"139267318980094",
		"119700810595726",
		"121473429460394",
		"79182064942805",
		"128066740881120",
	},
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

local function prepare(part: MeshPart)
	part.Size /= 100
	part.CFrame = CFrame.new(part.Position / 100 - HEAD) * part.CFrame.Rotation
	for _, child in part:GetChildren() do
		child:Destroy()
	end
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CollisionFidelity = Enum.CollisionFidelity.Box
	part:SetAttribute("FitsR15", true)
end

local made = {}
for asset, maps in MASKS do
	local old = gear:FindFirstChild(asset)
	if old then
		old:Destroy()
	end
	local model = Instance.new("Model")
	model.Name = asset
	for _, found in source:GetDescendants() do
		local d = if found:IsA("MeshPart") and string.sub(found.Name, 1, #asset + 1) == asset .. "_"
			then found:Clone()
			else nil
		local piece = if d then string.match(d.Name, "_(%w+)$") else nil
		if d and (piece == "Body" or piece == "Lens" or piece == "Filter" or piece == "Filter2") then
			prepare(d)
			if piece == "Lens" then
				d.Name = "Lens"
				d.Material = Enum.Material.Glass
				d.Color = Color3.fromRGB(46, 54, 58)
				d.Transparency = 0.25
				d.Reflectance = 0.2
			elseif piece == "Body" or piece == "Filter" or piece == "Filter2" then
				d.Name = "Cloth"
				surface(maps).Parent = d
				if piece ~= "Body" then
					d:SetAttribute("Filter", true)
				end
			end
			d.Parent = model
		end
	end
	model.WorldPivot = CFrame.identity
	model.Parent = gear
	table.insert(made, asset)
end

return made
