--!strict
-- Server-simulated thrown weapons (Config/Throwables): a physical projectile
-- lobbed on an arc to land at a point. Grenades blink and explode after their
-- fuse; firebombs burst into a burning patch where they land. Damage goes
-- through CombatService (armor first, kill credit) and spares the thrower's
-- own faction, like NPC gunfire.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ThrowablesConfig = require(ReplicatedStorage.Shared.Config.Throwables)
local CombatService = require(script.Parent.Parent.CombatService)
local Hostility = require(script.Parent.Parent.Parent.Util.Hostility)

type Throwable = ThrowablesConfig.Throwable

local folder = Instance.new("Folder")
folder.Name = "Throwables"

local Throwables = {}

local function alive(model: Model?): Model?
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	return if model and model.Parent and humanoid and humanoid.Health > 0 then model else nil
end

-- Everyone `faction` may hurt within `radius` of `center` and in the open from it.
local function victims(
	center: Vector3,
	radius: number,
	faction: string?
): { { model: Model, distance: number } }
	local list = {}
	for _, model in Hostility.living() do
		local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
		local distance = if root then (root.Position - center).Magnitude else math.huge
		if
			root
			and distance <= radius
			and (faction == nil or model:GetAttribute("Faction") ~= faction)
			and CombatService.lineOfSight(center + Vector3.yAxis * 1.5, root.Position)
		then
			table.insert(list, { model = model, distance = distance })
		end
	end
	return list
end

local function blast(def: Throwable, center: Vector3, thrower: Model?, faction: string?)
	local explosion = Instance.new("Explosion")
	explosion.BlastPressure = 0 -- visual only; damage is ours
	explosion.DestroyJointRadiusPercent = 0
	explosion.BlastRadius = def.radius
	explosion.Position = center
	explosion.Parent = Workspace
	for _, hit in victims(center, def.radius, faction) do
		local falloff = 1 - (hit.distance / def.radius) ^ 1.5
		CombatService.damage(hit.model, def.damage * falloff, alive(thrower), def.id, false)
	end
end

local function burn(def: Throwable, center: Vector3, thrower: Model?, faction: string?)
	local patch = Instance.new("Part")
	patch.Name = "Fire"
	patch.Anchored = true
	patch.CanCollide = false
	patch.CanQuery = false
	patch.CanTouch = false
	patch.Transparency = 1
	patch.Size = Vector3.new(def.radius * 2, 1, def.radius * 2)
	patch.Position = center
	local flames = Instance.new("Fire")
	flames.Size = def.radius * 1.2
	flames.Heat = 12
	flames.Parent = patch
	local glow = Instance.new("PointLight")
	glow.Color = Color3.fromRGB(255, 140, 60)
	glow.Range = def.radius * 2.5
	glow.Brightness = 2
	glow.Parent = patch
	local embers = Instance.new("ParticleEmitter")
	embers.Shape = Enum.ParticleEmitterShape.Box
	embers.Rate = 40
	embers.Lifetime = NumberRange.new(0.6, 1.4)
	embers.Speed = NumberRange.new(2, 6)
	embers.Size = NumberSequence.new(0.25, 0)
	embers.Color = ColorSequence.new(Color3.fromRGB(255, 170, 70), Color3.fromRGB(200, 60, 30))
	embers.LightEmission = 1
	embers.Parent = patch
	patch.Parent = folder
	local burnTime = def.burnTime or 5
	local tick = def.tick or 0.5
	task.spawn(function()
		local endsAt = os.clock() + burnTime
		while os.clock() < endsAt do
			for _, hit in victims(center, def.radius, faction) do
				CombatService.damage(hit.model, def.damage, alive(thrower), def.id, false)
			end
			task.wait(tick)
		end
		embers.Enabled = false
		flames.Enabled = false
		task.delay(2, function()
			patch:Destroy()
		end)
	end)
end

-- Lobs `id` from `origin` to land at `target`. `faction` is spared by the damage.
function Throwables.throw(id: string, origin: Vector3, target: Vector3, thrower: Model?, faction: string?)
	local def = ThrowablesConfig.get(id)
	if def == nil then
		return
	end
	if folder.Parent == nil then
		folder.Parent = Workspace
	end
	local offset = target - origin
	local flat = Vector3.new(offset.X, 0, offset.Z).Magnitude
	local flight = math.clamp(flat / 30, def.flightTime.min, def.flightTime.max)
	local gravity = Workspace.Gravity
	local velocity = offset / flight + Vector3.yAxis * (0.5 * gravity * flight)

	local projectile = Instance.new("Part")
	projectile.Name = def.id
	projectile.Shape = Enum.PartType.Ball
	projectile.Size = Vector3.one * def.size
	projectile.Color = def.color
	projectile.Material = Enum.Material.SmoothPlastic
	projectile.CanQuery = false
	projectile.CanTouch = def.kind == "Fire"
	projectile.CustomPhysicalProperties = PhysicalProperties.new(2, 0.6, 0.15)
	projectile.CFrame = CFrame.new(origin)
	projectile.Parent = folder
	projectile:SetNetworkOwner(nil)
	projectile.AssemblyLinearVelocity = velocity
	projectile.AssemblyAngularVelocity = Vector3.new(8, 0, 4)

	if def.kind == "Blast" then
		local blink = Instance.new("PointLight")
		blink.Color = Color3.fromRGB(255, 50, 40)
		blink.Range = 6
		blink.Brightness = 3
		blink.Parent = projectile
		task.spawn(function()
			local fuseEnds = os.clock() + (def.fuse or 2.5)
			while os.clock() < fuseEnds and projectile.Parent do
				blink.Enabled = not blink.Enabled
				task.wait(math.max(0.08, (fuseEnds - os.clock()) / 8))
			end
			if projectile.Parent then
				local at = projectile.Position
				projectile:Destroy()
				blast(def, at, thrower, faction)
			end
		end)
	else
		local landed = false
		local function land()
			if landed or projectile.Parent == nil then
				return
			end
			landed = true
			local at = projectile.Position
			projectile:Destroy()
			burn(def, at, thrower, faction)
		end
		projectile.Touched:Connect(function(other: BasePart)
			if thrower == nil or not other:IsDescendantOf(thrower) then
				land()
			end
		end)
		task.delay(flight + 0.4, land)
	end
end

return Throwables
