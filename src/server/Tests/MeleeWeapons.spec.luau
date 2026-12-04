--!strict
-- Makeshift melee weapons (docs/superpowers/specs/2026-12-03-clothing-loading-melee-design.md §3):
-- the Scrap Machete and the Pipe Club, bench-made, each with its own moves and a holster on the body.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Pose = require(ReplicatedStorage.Shared.Util.Pose)
local Melee = require(ReplicatedStorage.Shared.Config.Melee)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Crafting = require(ReplicatedStorage.Shared.Config.Crafting)
local Guard = require(ReplicatedStorage.Shared.Config.Guard)
local Clips = require(ReplicatedStorage.Shared.Config.Clips)

local BLADES = { "Knife", "ScrapMachete", "PipeClub" }
local R15 = {
	UpperTorso = true,
	LowerTorso = true,
	RightUpperLeg = true,
	LeftUpperLeg = true,
}

-- Where a part is as its joints place it, up to the root, not where the physics last put it:
-- nothing steps the joints in a spec. Joints are Motor6Ds or, on upgraded avatars,
-- AnimationConstraints (Util/Pose drives both through Transform).
local function jointFrame(part: BasePart): CFrame
	for _, joint in part:GetChildren() do
		if joint:IsA("Motor6D") and joint.Part1 == part and joint.Part0 then
			return jointFrame(joint.Part0) * joint.C0 * joint.Transform * joint.C1:Inverse()
		elseif joint:IsA("AnimationConstraint") and joint.Attachment1 and joint.Attachment0 then
			local a0, a1 = joint.Attachment0 :: Attachment, joint.Attachment1 :: Attachment
			if a1.Parent == part and a0.Parent and a0.Parent:IsA("BasePart") then
				return jointFrame(a0.Parent) * a0.CFrame * joint.Transform * a1.CFrame:Inverse()
			end
		end
	end
	return part.CFrame
end

local function handPositions(rig: Model): (Vector3, Vector3)
	local left = rig:FindFirstChild("LeftHand") :: BasePart
	local right = rig:FindFirstChild("RightHand") :: BasePart
	return jointFrame(left).Position, jointFrame(right).Position
end

local function checkKeys(t: Spec.T, label: string, keys: { Melee.Key })
	t.truthy(#keys >= 3, `{label}: a wind-up and a strike`)
	t.equal(keys[1].t, 0, `{label} starts at the hold`)
	t.equal(keys[#keys].t, 1, `{label} ends at the hold`)
	t.truthy(keys[1].at == Melee.REST_AT and keys[#keys].at == Melee.REST_AT, `{label} rests at the hold`)
	for i = 2, #keys do
		t.truthy(keys[i].t >= keys[i - 1].t, `{label}: key {i} in order`)
	end
end

return function(t: Spec.T)
	t.test("each melee weapon has its own moves, each starting and ending at the hold", function()
		for _, id in BLADES do
			local set = Melee.setFor(id)
			t.truthy(#set.combo >= 3, `{id} strings at least three swings`)
			for i, move in set.combo do
				checkKeys(t, `{id} swing {i}`, move.keys)
				t.truthy(move.damage > 0, `{id} swing {i} hurts`)
			end
			checkKeys(t, `{id} critical`, set.crit.keys)
			t.truthy(set.crit.windup < set.crit.duration, `{id}: the tell comes before the end`)
		end
		t.truthy(Melee.setFor("ScrapMachete") ~= Melee.setFor("Knife"), "the machete swings its own way")
		t.truthy(Melee.setFor("PipeClub") ~= Melee.setFor("ScrapMachete"), "and the club its own")
	end)

	t.test("anything else swings like the knife", function()
		t.equal(Melee.setFor("R4Carbine"), Melee.setFor("Knife"))
		t.equal(Melee.setFor(nil), Melee.setFor("Knife"))
		t.equal(Melee.setFor("Knife").combo, Melee.COMBO, "the knife's moves are the old ones")
	end)

	t.test("the heavier the weapon, the slower it swings, the harder and further it hits", function()
		local knife = Weapons.get("Knife") :: Weapons.WeaponDef
		local machete = Weapons.get("ScrapMachete") :: Weapons.WeaponDef
		local club = Weapons.get("PipeClub") :: Weapons.WeaponDef
		t.truthy(machete ~= nil and club ~= nil, "both are weapons")
		t.truthy(knife.rpm > machete.rpm and machete.rpm > club.rpm, "slower")
		t.truthy(knife.damage < machete.damage and machete.damage < club.damage, "harder")
		t.truthy(knife.range < machete.range and machete.range < club.range, "further")
		t.truthy(Melee.setFor("PipeClub").crit.windup > Melee.setFor("Knife").crit.windup, "a slower tell")
	end)

	t.test("every melee weapon is held in the right hand alone", function()
		local rig = Players:CreateHumanoidModelFromDescription(
			Instance.new("HumanoidDescription"),
			Enum.HumanoidRigType.R15
		)
		rig:PivotTo(CFrame.new(0, 500, 0))
		for _, part in rig:GetDescendants() do
			if part:IsA("BasePart") then
				part.Anchored = part.Name == "HumanoidRootPart"
			end
		end
		rig.Parent = workspace
		local ok, err = pcall(function()
			for _, id in BLADES do
				local def = Weapons.get(id) :: Weapons.WeaponDef
				t.truthy(def.melee, `{id} is hand to hand`)
				local tool = Instance.new("Tool")
				tool.Name = id
				tool.Grip = def.grip
				local handle = Instance.new("Part")
				handle.Name = "Handle"
				handle.Size = Vector3.new(0.2, 0.2, 1)
				handle.Parent = tool
				tool.Parent = rig
				local poser = Pose.new(rig) :: Pose.Poser
				for _ = 1, 90 do
					poser:remove()
					poser:apply(1 / 60, { stance = "Stand", pitch = 0, lean = 0, armed = true })
				end
				local left, right = handPositions(rig)
				t.truthy(
					(left - right).Magnitude > 1,
					`{id}: the left hand stays off it ({(left - right).Magnitude})`
				)
				poser:remove()
				tool:Destroy()
			end
		end)
		rig:Destroy()
		if not ok then
			error(err, 0)
		end
	end)

	t.test("every hand-to-hand weapon counts as melee for the guard", function()
		for _, def in Weapons.all() do
			if def.melee then
				t.truthy(Guard.MELEE_IDS[def.id] == true, def.id)
			end
		end
	end)

	t.test("each melee weapon rides on the body in its own holster", function()
		for _, id in BLADES do
			local sling = Melee.setFor(id).sling
			t.truthy(R15[sling.part] == true, `{id} hangs from {sling.part}`)
		end
		t.equal(Melee.setFor("ScrapMachete").holster, "Sheath")
		t.equal(Melee.setFor("PipeClub").holster, "Loop")
		t.equal(Melee.setFor("PipeClub").sling.part, "UpperTorso", "the club on the back")
	end)

	t.test("every move of every melee weapon has its authored clip", function()
		for _, id in BLADES do
			local set = Clips.get(id)
			t.truthy(set ~= nil, `{id} has clips`)
			local clips = set :: Clips.Set
			local swings = { clips.Swing1, clips.Swing2, clips.Swing3, clips.Swing4 }
			for i = 1, #Melee.setFor(id).combo do
				local clip = swings[i]
				t.truthy(clip ~= nil and string.match(clip, "^rbxassetid://%d+$") ~= nil, `{id} swing {i}`)
			end
			local crit = clips.Critical
			t.truthy(crit ~= nil and string.match(crit, "^rbxassetid://%d+$") ~= nil, `{id} critical`)
		end
	end)

	t.test("every melee move owns the body", function()
		for _, id in BLADES do
			local moves = { "Critical" }
			for i = 1, #Melee.setFor(id).combo do
				table.insert(moves, `Swing{i}`)
			end
			for _, move in moves do
				local regions = Clips.OWNS[move] or {}
				t.truthy(table.find(regions, "stance") ~= nil, `{id} {move} owns the stance`)
				t.truthy(table.find(regions, "waist") ~= nil, `{id} {move} owns the waist`)
			end
		end
	end)

	t.test("makeshift melee weapons are bench-made from scrap", function()
		for _, id in { "ScrapMachete", "PipeClub" } do
			local recipe = Crafting.get(id)
			t.truthy(recipe ~= nil, `{id} has a recipe`)
			local r = recipe :: Crafting.Recipe
			t.truthy(r.bench, `{id} needs the bench`)
			t.truthy((r.inputs.Scrap or 0) > 0, `{id} is made of scrap`)
			local template = Items.get(r.output or "")
			t.truthy(template ~= nil and template.kind == "Weapon", `{id} makes a weapon`)
			local item = template :: any
			t.equal(item.slot, "Melee", id)
			t.truthy(item.crafted, `{id} is crafted`)
			local def = Weapons.get(item.weaponId)
			t.truthy(def ~= nil and def.melee == true, `{id} is a blade or a club`)
		end
	end)
end
