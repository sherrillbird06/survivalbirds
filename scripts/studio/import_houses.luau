-- Studio command bar, after inserting the house kit's uploaded models (assets/export/houses/
-- Houses_<Type>.fbx, one Open Cloud Model upload each) into the workspace, named HouseKit_<Type>:
-- puts each back at true size, splits it into one Model per asset (each house state, each fence
-- piece) pivoted on the kit's origin, names every part after its look and dresses it
-- (house_looks.luau, pasted in below as Looks), and leaves them in ReplicatedStorage.Assets.Town,
-- selected for Save to File as assets/roblox/Town.rbxm.
--
-- OWN holds each house's uploaded painted textures (build_houses.py writes them to
-- assets/textures/houses/<Asset>_<Weather|Roof|Inside>[2].png).

local Looks = require(game.ServerStorage:WaitForChild("HouseLooks")) -- house_looks.luau as a ModuleScript

local OWN: { [string]: { [string]: string } } = {
	TownRender = {
		Inside = "rbxassetid://93019161719504",
		Roof = "rbxassetid://103450465011076",
		Weather = "rbxassetid://73697799087460",
	},
	TownRenderDamaged = {
		Inside = "rbxassetid://140297234554887",
		Roof = "rbxassetid://86140598464220",
		Weather = "rbxassetid://138671432022303",
	},
	TownRenderRuin = {
		Inside = "rbxassetid://82012861060846",
		Roof = "rbxassetid://74988748144760",
		Weather = "rbxassetid://99451130297422",
	},
	TownBoard = {
		Inside = "rbxassetid://88276617006360",
		Roof = "rbxassetid://76684485808447",
		Weather = "rbxassetid://109902139242559",
	},
	TownBoardDamaged = {
		Inside = "rbxassetid://71712509104290",
		Roof = "rbxassetid://109823613246963",
		Weather = "rbxassetid://106143886714782",
	},
	TownBoardRuin = {
		Inside = "rbxassetid://95013379366218",
		Roof = "rbxassetid://111341131159833",
		Weather = "rbxassetid://89238901153785",
	},
	TownRenderWide = {
		Inside = "rbxassetid://123606678930325",
		Roof = "rbxassetid://87106928360472",
		Weather = "rbxassetid://117317648295166",
	},
	TownRenderWideDamaged = {
		Inside = "rbxassetid://86741932710485",
		Roof = "rbxassetid://132220224931233",
		Weather = "rbxassetid://119852759365914",
	},
	TownRenderWideRuin = {
		Inside = "rbxassetid://72167618888425",
		Roof = "rbxassetid://73626483707782",
		Weather = "rbxassetid://119190571802452",
	},
	TownBungalow = {
		Inside = "rbxassetid://103846408560495",
		Roof = "rbxassetid://75036670371902",
		Weather = "rbxassetid://134398666378437",
	},
	TownBungalowDamaged = {
		Inside = "rbxassetid://92479990685842",
		Roof = "rbxassetid://98421626282944",
		Weather = "rbxassetid://102026657936023",
	},
	TownBungalowRuin = {
		Inside = "rbxassetid://91021447727637",
		Roof = "rbxassetid://112343367748051",
		Weather = "rbxassetid://99200902629586",
	},
	TownTerrace = {
		Inside = "rbxassetid://79485014002604",
		Inside2 = "rbxassetid://132675432981168",
		Roof = "rbxassetid://96809052780478",
		Roof2 = "rbxassetid://96753342388365",
		Weather = "rbxassetid://120145794120027",
		Weather2 = "rbxassetid://112604488197235",
	},
	TownTerraceDamaged = {
		Inside = "rbxassetid://98497550731470",
		Inside2 = "rbxassetid://86293828329408",
		Roof = "rbxassetid://96563077924874",
		Roof2 = "rbxassetid://86603190013129",
		Weather = "rbxassetid://100276785469795",
		Weather2 = "rbxassetid://121945285924740",
	},
	TownTerraceRuin = {
		Inside = "rbxassetid://101727949708604",
		Inside2 = "rbxassetid://99676480512905",
		Roof = "rbxassetid://70749847434768",
		Roof2 = "rbxassetid://85391570016713",
		Weather = "rbxassetid://109379098678551",
		Weather2 = "rbxassetid://83920512471790",
	},
	TownFarm = {
		Inside = "rbxassetid://81368654569027",
		Roof = "rbxassetid://73026782006745",
		Weather = "rbxassetid://105340517902916",
	},
	TownFarmDamaged = {
		Inside = "rbxassetid://103633724288190",
		Roof = "rbxassetid://108130314593172",
		Weather = "rbxassetid://124929103300528",
	},
	TownFarmRuin = {
		Inside = "rbxassetid://91989877760221",
		Roof = "rbxassetid://102788236824020",
		Weather = "rbxassetid://102487529270608",
	},
	TownLodge = {
		Inside = "rbxassetid://113806145865796",
		Roof = "rbxassetid://81737121186450",
		Weather = "rbxassetid://137909109823454",
	},
	TownLodgeDamaged = {
		Inside = "rbxassetid://112472963572694",
		Roof = "rbxassetid://134438997884965",
		Weather = "rbxassetid://80535041936131",
	},
	TownLodgeRuin = {
		Inside = "rbxassetid://134641706907279",
		Roof = "rbxassetid://137567087892561",
		Weather = "rbxassetid://83447255710062",
	},
}

for asset, set in OWN do
	Looks.OWN[asset] = set
end

local assets = game.ReplicatedStorage:FindFirstChild("Assets") or Instance.new("Folder")
assets.Name = "Assets"
assets.Parent = game.ReplicatedStorage
local old = assets:FindFirstChild("Town")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Town"
local models: { [string]: Model } = {}
local missing = {}
for _, kit in workspace:GetChildren() do
	if not (kit:IsA("Model") and kit.Name:match("^HouseKit_")) then
		continue
	end
	Looks.settle(kit, CFrame.identity)
	for _, part in kit:GetDescendants() do
		if not part:IsA("MeshPart") or part.Name:find("Origin") then
			continue
		end
		local asset, piece = part.Name:match("^(%a+)%d*_(%w+)$")
		if not asset then
			table.insert(missing, part.Name)
			continue
		end
		if not Looks.apply(part, asset, piece) then
			table.insert(missing, part.Name)
		end
		local model = models[asset]
		if not model then
			model = Instance.new("Model")
			model.Name = asset
			model.WorldPivot = CFrame.identity
			model.Parent = folder
			models[asset] = model
		end
		part.Name = piece
		part.Parent = model
	end
	kit:Destroy()
end
folder.Parent = assets
game:GetService("Selection"):Set({ folder })
return #folder:GetChildren() .. " models; unmapped: " .. table.concat(missing, ", ")
