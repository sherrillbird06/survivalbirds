-- Studio command-bar step for the gear tiers (assets/blender/scripts/build_gear_tiers.py, wired in
-- Config/GearLooks and Config/Accessories): loads each uploaded model, scales it out of the FBX's
-- centimetres and makes ReplicatedStorage.Assets.Gear.<name>: one MeshPart named Cloth (so
-- Util/Look tints it by the style's colour), placed relative to the body part it is worn on, with
-- its baked maps marked Painted, and FitsR15 so Look doesn't squash it below the chin. Boots are
-- two pieces, <Asset>Shaft on the shin and <Asset>Foot on the foot. Also makes tintable copies of
-- the canvas chest rig and rucksack. Then serialize Assets.Gear to assets/roblox/Gear.rbxm.

local InsertService = game:GetService("InsertService")
local gear = game.ReplicatedStorage.Assets.Gear

local function id(n: string): string
	return "rbxassetid://" .. n
end

-- Where each body part's centre was in the modelling space (build_gear_tiers.py MOUNTS), in
-- Roblox axes; X is mirrored to whichever side the mesh came in on.
local PART = {
	UpperTorso = Vector3.zero,
	LowerTorso = Vector3.new(0, -1, 0),
	Hand = Vector3.new(1.5, -1.48, 0),
	LowerLeg = Vector3.new(0.5, -3, 0),
	Foot = Vector3.new(0.5, -3.745, 0),
	Wrist = Vector3.zero, -- the watch: modelled round the forearm at the wrist point
}

-- asset -> { model upload, Color, Normal, Roughness, Metalness, mount }
local TIERS: { [string]: { string } } = {
	PatchedVest = {
		"129997068178533",
		"100803638804620",
		"123924287478741",
		"106851124871834",
		"95276848500365",
		"UpperTorso",
	},
	PlateCarrier = {
		"82695061172796",
		"114512088806026",
		"95282720920517",
		"106554091979791",
		"96315839379318",
		"UpperTorso",
	},
	FramePack = {
		"121962145564952",
		"120359195873202",
		"134950941951041",
		"84605205860183",
		"92892998130462",
		"UpperTorso",
	},
	RopeSack = {
		"77343998813867",
		"85141495675276",
		"79872066636775",
		"79228942162622",
		"95276848500365",
		"UpperTorso",
	},
	RopeBelt = {
		"117260736763700",
		"132847477589906",
		"87250333739400",
		"115706080819074",
		"120018244526641",
		"LowerTorso",
	},
	LeatherBelt = {
		"74297378356748",
		"94891738537045",
		"130997010855670",
		"138194780796780",
		"86328540940928",
		"LowerTorso",
	},
	BattleBelt = {
		"80059908506434",
		"97882250353908",
		"72337043674263",
		"90040541621176",
		"131396280055700",
		"LowerTorso",
	},
	WoolMitts = {
		"98922810939144",
		"120194471472488",
		"94713295311955",
		"101003723226251",
		"95276848500365",
		"Hand",
	},
	WorkGloves = {
		"109141328375054",
		"118443397058989",
		"88375804379408",
		"94171691540979",
		"95276848500365",
		"Hand",
	},
	TacGloves = {
		"123431999277850",
		"134085127124074",
		"105132454698000",
		"98857168550087",
		"95276848500365",
		"Hand",
	},
	WrappedBoots = {
		"139682686860529",
		"74722865226110",
		"79305589262019",
		"111455933425489",
		"95276848500365",
		"LowerLeg",
	},
	Kirza = {
		"77943574866075",
		"100924568762672",
		"111581727386735",
		"111451262836240",
		"95276848500365",
		"LowerLeg",
	},
	CombatBoots = {
		"129251662057862",
		"86683970376849",
		"87665134713098",
		"87073468671913",
		"75538826199450",
		"LowerLeg",
	},
	RDW7 = {
		"123649104142618",
		"70566218594487",
		"109306549545663",
		"120824516572871",
		"138357920385551",
		"Wrist",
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

local function place(name: string, body: MeshPart, maps: { string }, mount: string)
	-- the FBX is in centimetres; it comes in facing -Z, modelled round the fit rig
	body.Size /= 100
	local at = body.Position / 100
	local offset = PART[mount]
	if offset.X ~= 0 and at.X < 0 then
		offset = Vector3.new(-offset.X, offset.Y, offset.Z)
	end
	body.CFrame = CFrame.new(at - offset) * body.CFrame.Rotation
	for _, child in body:GetChildren() do
		child:Destroy()
	end
	body.Name = "Cloth"
	body.Anchored = true
	body.CanCollide = false
	body.CanQuery = false
	body.CanTouch = false
	body.Massless = true
	body.CollisionFidelity = Enum.CollisionFidelity.Box
	body:SetAttribute("FitsR15", true)
	surface(maps).Parent = body
	local old = gear:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local model = Instance.new("Model")
	model.Name = name
	body.Parent = model
	model.WorldPivot = CFrame.identity
	model.Parent = gear
end

local made = {}
for asset, maps in TIERS do
	local loaded = InsertService:LoadAsset(tonumber(maps[1]) :: number)
	for _, d in loaded:GetDescendants() do
		if d:IsA("MeshPart") then
			local piece = string.match(d.Name, "_(%a+)$")
			if piece == "Body" then
				place(asset, d, maps, maps[6])
				table.insert(made, asset)
			elseif piece == "Shaft" then
				place(asset .. "Shaft", d, maps, "LowerLeg")
				table.insert(made, asset .. "Shaft")
			elseif piece == "Foot" then
				place(asset .. "Foot", d, maps, "Foot")
				table.insert(made, asset .. "Foot")
			end
		end
	end
	loaded:Destroy()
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
