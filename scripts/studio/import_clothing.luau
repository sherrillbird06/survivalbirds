-- Studio step (Edit DataModel) for the baked clothes (assets/clothing/bake_body_pbr.py, worn through
-- Config/ClothingMaps and Util/Look): makes ReplicatedStorage.Assets.Clothing.<garment>.<atlas>, a
-- SurfaceAppearance per atlas from the uploaded maps (assets/clothing/pbr/<garment>/<atlas>_*.png):
--   <atlas>         AlphaMode Overlay: worn on the body part itself, the skin showing where there's
--                   no cloth
--   <atlas>_Shell   AlphaMode Transparency: worn on a shell over another garment, which shows through
-- Then serialize Assets.Clothing to assets/roblox/Clothing.rbxm.

local assets = game.ReplicatedStorage:FindFirstChild("Assets") or error("no Assets")

-- garment -> atlas -> { Color, Normal, Roughness } (upload_image ids)
local MAPS: { [string]: { [string]: { string } } } = {
	Telogreika = {
		Torso = { "103705598048551", "131174491398628", "99695830143815" },
		LeftArm = { "130427682827652", "93725074650906", "113279398999532" },
		RightArm = { "123938332257339", "93767177946584", "88099835442769" },
	},
	PaddedTrousers = {
		Torso = { "90338466736463", "81299637136391", "121904572965599" },
		LeftLeg = { "140399863260966", "116669375293063", "137417217623597" },
		RightLeg = { "79449433542459", "120410107680685", "106479846469465" },
	},
	BDUPantsWoodland = {
		Torso = { "112261611489135", "84415368967831", "70958342355081" },
		LeftLeg = { "110369970049317", "124986929846543", "135542699090945" },
		RightLeg = { "93898739903319", "132038358325648", "108811561623644" },
	},
	BDUWoodland = {
		Torso = { "112171820828512", "89601589028228", "88181682285132" },
		LeftArm = { "120507561417369", "124909280996987", "70828096141915" },
		RightArm = { "99705788261471", "114106247183473", "109759927426839" },
	},
	RagsPants = {
		Torso = { "92177458775594", "75900686683142", "107255449921536" },
		LeftLeg = { "98466626764867", "137273731685943", "96567187291547" },
		RightLeg = { "80970923176013", "90200319054619", "131181573879238" },
	},
	Rags = {
		Torso = { "129676885890005", "93724890603555", "137441267514568" },
		LeftArm = { "130991420909089", "127382026069926", "77543604166769" },
		RightArm = { "128752301158904", "130758054838373", "114895251908449" },
	},
	SweaterMoss = {
		Torso = { "112823809332860", "81854676730308", "111126167308724" },
		LeftArm = { "120526159941788", "107179213703148", "77716386486336" },
		RightArm = { "71836758753933", "111824529221519", "108846272066495" },
	},
	CargoKhaki = {
		Torso = { "75469598196204", "137885267582977", "85693779663635" },
		LeftLeg = { "110375598706176", "132760521645846", "127197261175410" },
		RightLeg = { "120964935094996", "98483137266653", "129879863008275" },
	},
	LeatherBlack = {
		Torso = { "125151298487257", "140014507435236", "100388534872274" },
		LeftArm = { "139559489525036", "81381036775512", "132622960179906" },
		RightArm = { "85621734421813", "117278434529898", "118995976293335" },
	},
	ScrubsTeal = {
		Torso = { "115018457021338", "110865742318595", "116181584472377" },
		LeftArm = { "74947725297935", "115124575375789", "82410997467421" },
		RightArm = { "134047012500015", "132961040292887", "122908996132704" },
	},
	CoverallGrey = {
		Torso = { "90279004081018", "112748065863741", "111792938079350" },
		LeftArm = { "87609420733531", "82922044050787", "127487177409917" },
		RightArm = { "86158826838685", "122696674650569", "109719888589310" },
	},
	WorkDuck = {
		Torso = { "125122183262721", "94295298085341", "113900046100562" },
		LeftLeg = { "108916142324716", "136294413344163", "111680126434745" },
		RightLeg = { "74490574314318", "88727517520387", "84343467323349" },
	},
	RobePants = {
		Torso = { "90339117690444", "70920572391116", "94792421192857" },
		LeftLeg = { "94635798574745", "95631277119678", "118727583267207" },
		RightLeg = { "104430128400559", "79059430398928", "115590918041805" },
	},
	CoverallPantsGrey = {
		Torso = { "99940100698318", "104580283704296", "136640896066887" },
		LeftLeg = { "121049746655041", "135953827831312", "106922187765935" },
		RightLeg = { "128679904984765", "99661084190988", "78408010301078" },
	},
	Hazmat = {
		Torso = { "116136470812674", "98318088798453", "101114285949101" },
		LeftArm = { "139799901101055", "110765866159914", "107667928129318" },
		RightArm = { "72007336841701", "125568948274357", "107903513927333" },
	},
	Robe = {
		Torso = { "118120381206240", "94916145390483", "77674882857778" },
		LeftArm = { "133965791612377", "103356770625523", "71485880579264" },
		RightArm = { "97431969561657", "138639496544768", "97660485743616" },
	},
	HazmatPants = {
		Torso = { "111146599784093", "127984547724784", "102859726770549" },
		LeftLeg = { "84996626795330", "133353430804655", "90613070697923" },
		RightLeg = { "100538973728637", "71616926420723", "81038897993285" },
	},
}

local function id(n: string): string
	return "rbxassetid://" .. n
end

local library = assets:FindFirstChild("Clothing")
if library == nil then
	library = Instance.new("Folder")
	library.Name = "Clothing"
	library.Parent = assets
end

local made = {}
for garment, atlases in MAPS do
	local old = library:FindFirstChild(garment)
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = garment
	for atlas, maps in atlases do
		for _, shell in { false, true } do
			local look = Instance.new("SurfaceAppearance")
			look.Name = if shell then atlas .. "_Shell" else atlas
			look.ColorMap = id(maps[1])
			look.NormalMap = id(maps[2])
			look.RoughnessMap = id(maps[3])
			look.AlphaMode = if shell then Enum.AlphaMode.Transparency else Enum.AlphaMode.Overlay
			look.Parent = folder
		end
	end
	folder.Parent = library
	table.insert(made, garment)
end

return made
