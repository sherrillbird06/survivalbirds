--!strict
-- Builds weapon geometry. If ReplicatedStorage.Assets.Weapons has a Model named
-- after the weapon id (Blender export with a Handle part and Muzzle/Sight
-- attachments on it), that is cloned; otherwise the greybox in Config.Weapons is
-- assembled. Weapon parts never collide, never affect physics, and are invisible
-- to raycasts, so guns never block bullets, cameras or vault checks.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Weapons = require(script.Parent.Parent.Config.Weapons)

type WeaponDef = Weapons.WeaponDef

local WeaponModel = {}

-- The look of the gun a body holds: the item's own (CombatService sets WeaponModel), or nil for the
-- gun's. The two attributes land one at a time, so it only counts for the gun said to be in hand.
function WeaponModel.lookOf(character: Instance?, weaponId: string): string?
	if character == nil or character:GetAttribute("Weapon") ~= weaponId then
		return nil
	end
	local look = character:GetAttribute("WeaponModel")
	return if type(look) == "string" then look else nil
end

local function prepare(part: BasePart)
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = true
end

local function fromAsset(def: WeaponDef, look: string?): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("Weapons")
	-- the item's own look first (Config/Items `model`: a makeshift gun on a found gun's action)
	for _, name in { look, def.id } do
		local source = if folder and name then folder:FindFirstChild(name) else nil
		if source and source:IsA("Model") and source:FindFirstChild("Handle") then
			return source:Clone()
		end
	end
	return nil
end

local function fromGreybox(def: WeaponDef): Model
	local model = Instance.new("Model")
	model.Name = def.id

	-- The Handle (pistol grip) sits at the origin with identity rotation, so part
	-- offsets and attachment positions in the config are all Handle-relative.
	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = if def.class == "Pistol" then Vector3.new(0.16, 0.42, 0.26) else Vector3.new(0.2, 0.5, 0.3)
	handle.Color = Color3.fromRGB(28, 29, 31)
	handle.Material = Enum.Material.SmoothPlastic
	handle.CFrame = CFrame.new()
	handle.Parent = model
	model.PrimaryPart = handle

	for _, spec in def.model.parts do
		local part = Instance.new("Part")
		part.Name = spec.name
		part.Size = spec.size
		part.Color = spec.color
		part.Material = spec.material
		part.CFrame = spec.cframe
		part.Transparency = spec.transparency or 0
		part.Parent = model
	end

	local muzzle = Instance.new("Attachment")
	muzzle.Name = "Muzzle"
	muzzle.Position = def.model.muzzle
	muzzle.Parent = handle

	local sight = Instance.new("Attachment")
	sight.Name = "Sight"
	sight.Position = def.model.sight
	sight.Parent = handle

	-- everything is welded fast to the handle, except a bolt: it rides on a Motor6D from the handle
	-- (named for the clips' "Bolt" pose, so they can work it), with its other parts (the knob)
	-- welded to it
	local bolt = model:FindFirstChild("Bolt")
	for _, descendant in model:GetDescendants() do
		if not descendant:IsA("BasePart") or descendant == handle then
			continue
		end
		if descendant == bolt then
			local motor = Instance.new("Motor6D")
			motor.Name = "Bolt"
			motor.Part0 = handle
			motor.Part1 = descendant
			motor.C0 = handle.CFrame:ToObjectSpace(descendant.CFrame)
			motor.Parent = descendant
			continue
		end
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = if bolt
				and bolt:IsA("BasePart")
				and string.sub(descendant.Name, 1, 4) == "Bolt"
			then bolt
			else handle
		weld.Part1 = descendant
		weld.Parent = descendant
	end
	return model
end

-- A loose Model with PrimaryPart "Handle" and Muzzle/Sight attachments on the Handle.
-- `anchored` anchors the Handle (for client viewmodels moved with PivotTo). `look` is an item's own
-- model (Config/Items `model`), used when Assets.Weapons has it.
function WeaponModel.build(def: WeaponDef, anchored: boolean, look: string?): Model
	local model = fromAsset(def, look) or fromGreybox(def)
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("BasePart") then
			prepare(descendant)
			descendant.Anchored = false
		end
	end
	local handle = model:FindFirstChild("Handle") :: BasePart
	handle.Anchored = anchored
	return model
end

-- A melee weapon's holster (the machete's sheath, the club's back loop): Assets.Weapons.<id>_Holster,
-- built in the weapon's own frame with its Handle at the grip, so slung on the weapon's mount the
-- weapon sits in it. Nil when the weapon has none.
function WeaponModel.buildHolster(weaponId: string, look: string?): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("Weapons")
	for _, name in { look, weaponId } do
		local source = if folder and name then folder:FindFirstChild(name .. "_Holster") else nil
		if source and source:IsA("Model") and source:FindFirstChild("Handle") then
			local model = source:Clone()
			for _, descendant in model:GetDescendants() do
				if descendant:IsA("BasePart") then
					prepare(descendant)
					descendant.Anchored = false
				end
			end
			return model
		end
	end
	return nil
end

-- The same geometry wrapped in a Tool, for the character's hand. Firing is driven by
-- our own input, so the Tool never activates itself.
function WeaponModel.buildTool(def: WeaponDef, look: string?): Tool
	local model = WeaponModel.build(def, false, look)
	local tool = Instance.new("Tool")
	tool.Name = def.id
	tool.CanBeDropped = false
	tool.ManualActivationOnly = true
	tool.RequiresHandle = true
	tool.Grip = def.grip
	for _, child in model:GetChildren() do
		child.Parent = tool
	end
	model:Destroy()
	return tool
end

-- A gun is always put where it will sit before it's joined to a body: welding one that still
-- stands where it was built (the world origin) onto a player's character snaps it across the map,
-- and the character freezes until its body changes again (testers: "you get stuck pulling out a
-- weapon").

-- Hangs `model` on `body` at `offset` (a slung gun on the back, thigh or hip): placed, then welded.
function WeaponModel.sling(model: Model, body: BasePart, offset: CFrame): Weld
	local handle = model:FindFirstChild("Handle") :: BasePart
	model.PrimaryPart = handle
	model:PivotTo(body.CFrame * offset * handle.PivotOffset) -- the pivot is the handle's, offset
	local weld = Instance.new("Weld")
	weld.Part0 = body
	weld.Part1 = handle
	weld.C0 = offset
	weld.Parent = handle
	return weld
end

-- Puts `tool` in the right hand's grip, where Humanoid:EquipTool will weld it. Call just before.
function WeaponModel.placeInHand(character: Model, tool: Tool)
	local hand = character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm")
	local handle = tool:FindFirstChild("Handle")
	if not (hand and hand:IsA("BasePart") and handle and handle:IsA("BasePart")) then
		return
	end
	local grip = hand:FindFirstChild("RightGripAttachment")
	local frame = if grip and grip:IsA("Attachment")
		then hand.CFrame * grip.CFrame
		else hand.CFrame * CFrame.new(0, -1, 0) * CFrame.Angles(math.rad(-90), 0, 0)
	local target = frame * tool.Grip:Inverse()
	-- everything in the tool moves with its handle
	local offset = target * handle.CFrame:Inverse()
	for _, part in tool:GetDescendants() do
		if part:IsA("BasePart") then
			part.CFrame = offset * part.CFrame
		end
	end
end

-- The Tool's grip is a Weld, and animations can neither drive a Weld nor reach the parts beyond
-- it. Swap it for a Motor6D with the same frames (it holds the gun exactly as the weld did) so the
-- authored clips (Config/Clips) can move the gun's own parts on their motors from the Handle: the
-- magazine, the bolt, the slide. The motor lives under the Handle, so it leaves with the tool.
-- Call on the server after Humanoid:EquipTool; the engine makes its weld as the tool goes in.
function WeaponModel.motorGrip(character: Model, tool: Tool)
	local hand = character:FindFirstChild("RightHand")
	local handle = tool:FindFirstChild("Handle")
	if not (hand and handle and handle:IsA("BasePart")) then
		return
	end
	local function swap(): boolean
		local grip = hand:FindFirstChild("RightGrip")
		if grip and grip:IsA("Weld") and grip.Part1 == handle then
			local motor = Instance.new("Motor6D")
			motor.Name = "RightGrip"
			motor.Part0 = hand :: BasePart
			motor.Part1 = handle
			motor.C0 = grip.C0
			motor.C1 = grip.C1
			grip:Destroy()
			motor.Parent = handle
			return true
		end
		return false
	end
	if swap() then
		return
	end
	local connection: RBXScriptConnection
	connection = hand.ChildAdded:Connect(function(child)
		if child.Name == "RightGrip" and swap() then
			connection:Disconnect()
		end
	end)
	task.delay(2, function()
		if connection.Connected then
			connection:Disconnect()
		end
	end)
end

-- A machete for melee NPCs: blade along the handle's +Y, held near its base.
function WeaponModel.buildBlade(): Tool
	local tool = Instance.new("Tool")
	tool.Name = "Machete"
	tool.CanBeDropped = false
	tool.ManualActivationOnly = true
	tool.RequiresHandle = true
	tool.Grip = CFrame.new(0, -0.9, 0)
	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = Vector3.new(0.22, 0.9, 0.22)
	handle.Color = Color3.fromRGB(46, 34, 26)
	handle.Material = Enum.Material.Wood
	prepare(handle)
	handle.Parent = tool
	local blade = Instance.new("Part")
	blade.Name = "Blade"
	blade.Size = Vector3.new(0.08, 2.2, 0.42)
	blade.Color = Color3.fromRGB(150, 150, 146)
	blade.Material = Enum.Material.Metal
	blade.CFrame = handle.CFrame * CFrame.new(0, 1.55, 0.06)
	prepare(blade)
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = handle
	weld.Part1 = blade
	weld.Parent = blade
	blade.Parent = tool
	return tool
end

return WeaponModel
