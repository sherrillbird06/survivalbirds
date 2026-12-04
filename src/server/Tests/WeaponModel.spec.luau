--!strict
-- WeaponModel: a gun is put where it will sit before it's joined to a body. Welding a model that
-- still stands at the world origin onto a player's character snaps it across the map and leaves the
-- character frozen until its body changes again (testers: "you get stuck pulling out a weapon").

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local WeaponModel = require(ReplicatedStorage.Shared.Util.WeaponModel)

local FAR = CFrame.new(3000, 10, -3000) * CFrame.Angles(0, 1, 0)

local function near(t: Spec.T, a: Vector3, b: Vector3, label: string)
	t.near((a - b).Magnitude, 0, 0.01, label)
end

return function(t: Spec.T)
	t.test("a slung gun is on its mount before it's welded", function()
		local def = Weapons.get("P9Sidearm")
		t.truthy(def ~= nil, "the P9 exists")
		local body = Instance.new("Part")
		body.CFrame = FAR
		local offset = CFrame.new(0.62, -0.05, 0.05) * CFrame.Angles(math.rad(-90), 0, 0)
		local model = WeaponModel.build(def :: any, false)
		local weld = WeaponModel.sling(model, body, offset)
		local handle = model:FindFirstChild("Handle") :: BasePart
		near(t, handle.Position, (FAR * offset).Position, "the handle sits at the mount")
		t.equal(weld.Part0, body)
		t.equal(weld.Part1, handle)
		t.equal(weld.C0, offset)
		t.equal(weld.Parent, handle)
		model:Destroy()
		body:Destroy()
	end)

	t.test("an item with a look of its own shows it, else its gun's", function()
		local Items = require(ReplicatedStorage.Shared.Config.Items)
		t.equal((Items.get("ScrapPistol") :: any).model, "ScrapPistol")
		t.equal((Items.get("ScrapCarbine") :: any).model, "ScrapCarbine")
		t.equal((Items.get("P9Sidearm") :: any).model, nil)
		local def = Weapons.get("P9Sidearm") :: any
		local assets = ReplicatedStorage:FindFirstChild("Assets")
		local folder = assets and assets:FindFirstChild("Weapons")
		if folder then
			local look = Instance.new("Model")
			look.Name = "SpecLook"
			local handle = Instance.new("Part")
			handle.Name = "Handle"
			handle.Parent = look
			look:SetAttribute("Spec", true)
			look.Parent = folder
			local built = WeaponModel.build(def, false, "SpecLook")
			t.truthy(built:GetAttribute("Spec") == true, "the item's own look")
			built:Destroy()
			look:Destroy()
		end
		local fallback = WeaponModel.build(def, false, "NoSuchLook")
		t.truthy(fallback:FindFirstChild("Handle") ~= nil, "a missing look falls back to the gun's")
		t.truthy(fallback:GetAttribute("Spec") == nil)
		fallback:Destroy()
		local tool = WeaponModel.buildTool(def, "NoSuchLook")
		t.truthy(tool:FindFirstChild("Handle") ~= nil, "a tool too")
		tool:Destroy()
	end)

	t.test("a drawn gun is in the hand before it's equipped", function()
		local def = Weapons.get("P9Sidearm")
		local character = Instance.new("Model")
		local hand = Instance.new("Part")
		hand.Name = "RightHand"
		hand.CFrame = FAR
		hand.Parent = character
		local grip = Instance.new("Attachment")
		grip.Name = "RightGripAttachment"
		grip.CFrame = CFrame.new(0, -0.2, 0) * CFrame.Angles(math.rad(-90), 0, 0)
		grip.Parent = hand
		local tool = WeaponModel.buildTool(def :: any)
		WeaponModel.placeInHand(character, tool)
		local handle = tool:FindFirstChild("Handle") :: BasePart
		near(
			t,
			handle.Position,
			(hand.CFrame * grip.CFrame * tool.Grip:Inverse()).Position,
			"the handle sits in the grip"
		)
		tool:Destroy()
		character:Destroy()
	end)
	t.test("a melee weapon's holster is its own model, and a gun has none", function()
		local folder = ReplicatedStorage:FindFirstChild("Assets")
			and ReplicatedStorage.Assets:FindFirstChild("Weapons")
		t.truthy(folder ~= nil, "Assets.Weapons")
		local fake = Instance.new("Model")
		fake.Name = "SpecBlade_Holster"
		local handle = Instance.new("Part")
		handle.Name = "Handle"
		handle.Anchored = true
		handle.Parent = fake
		fake.Parent = folder
		local built = WeaponModel.buildHolster("SpecBlade")
		fake:Destroy()
		t.truthy(built ~= nil, "built from Assets.Weapons.<id>_Holster")
		local part = (built :: Model):FindFirstChild("Handle") :: BasePart
		t.equal(part.Anchored, false, "loose, to be welded on")
		t.equal(part.CanQuery, false, "invisible to raycasts")
		t.equal(WeaponModel.buildHolster("P9Sidearm"), nil);
		(built :: Model):Destroy()
	end)
end
