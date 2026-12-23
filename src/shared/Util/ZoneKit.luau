--!strict
-- Dresses and places the zone kit's pieces (Config/ZoneKit). `dress` sets what an import can't carry:
-- collision, shadows, and the lamp's bulb. `place` puts a clone down by the point it was modelled
-- from (the foot of a post, the bottom of a slab), with its collider boxes under it.

local Config = require(script.Parent.Parent.Config.ZoneKit)
local NightLights = require(script.Parent.Parent.Config.NightLights)

local ZoneKit = {}

function ZoneKit.collides(name: string): boolean
	return Config.PIECES[name] ~= nil and not Config.NO_COLLIDE[name]
end

function ZoneKit.fidelity(name: string): Enum.CollisionFidelity
	if Config.PRECISE[name] then
		return Enum.CollisionFidelity.PreciseConvexDecomposition
	elseif Config.HULL[name] then
		return Enum.CollisionFidelity.Hull
	end
	return Enum.CollisionFidelity.Box
end

-- The bulb is what carries across a field at night: Neon close up, and a soft glow that never shrinks
-- under a few pixels far off. The spot is only the pool on the platform.
local function light(bulb: MeshPart, glow: Content)
	local lamp = Config.LAMP
	local skin = bulb:FindFirstChildOfClass("SurfaceAppearance")
	if skin then
		skin:Destroy()
	end
	bulb.Material = Enum.Material.Neon
	bulb.Color = lamp.bulb
	local spot = Instance.new("SpotLight")
	spot.Name = "Pool"
	spot.Face = Enum.NormalId.Bottom
	spot.Angle = lamp.angle
	spot.Range = lamp.range
	spot.Brightness = lamp.brightness
	spot.Color = lamp.color
	spot.Shadows = lamp.shadows
	spot:AddTag(NightLights.TAG)
	spot.Parent = bulb
	local halo = Instance.new("BillboardGui")
	halo.Name = "Glow"
	halo.Size = UDim2.new(lamp.glowStuds, lamp.glowPixels, lamp.glowStuds, lamp.glowPixels)
	halo.LightInfluence = 0
	halo.Brightness = lamp.glowBrightness
	halo.ResetOnSpawn = false
	halo.Parent = bulb
	local image = Instance.new("ImageLabel")
	image.Size = UDim2.fromScale(1, 1)
	image.BackgroundTransparency = 1
	image.ImageContent = glow
	image.ImageColor3 = lamp.color
	image.Parent = halo
end

function ZoneKit.dress(part: MeshPart, glow: Content)
	local solid = ZoneKit.collides(part.Name)
	part.Anchored = true
	part.CanTouch = false
	part.CanCollide = solid
	part.CanQuery = solid
	if Config.SEE_THROUGH[part.Name] then
		part.CollisionGroup = Config.RAILING
	end
	part.CastShadow = not Config.NO_SHADOW[part.Name]
	local piece = Config.PIECES[part.Name]
	if piece and Config.CUT[piece.sheet] then
		local skin = part:FindFirstChildOfClass("SurfaceAppearance")
		if skin then
			skin.AlphaMode = Enum.AlphaMode.Transparency
		end
		part.Transparency = 0.02 -- at 0 the paint's edge is cut hard, not blended
	end
	if part.Name == "Halt_Lamp_Bulb" then
		light(part, glow)
	end
end

function ZoneKit.place(kit: Instance, name: string, at: CFrame): MeshPart
	local source = kit:FindFirstChild(name)
	assert(source and source:IsA("MeshPart"), `the zone kit has no {name}`)
	local part = source:Clone()
	part.CFrame = at * CFrame.new(Config.PIECES[name].middle)
	if Config.SEE_THROUGH[name] then
		part.CollisionGroup = Config.RAILING -- again: a group set before it was registered may be lost
	end
	local boxes: { Config.Collider } = Config.COLLIDERS[name] or {}
	for _, box in boxes do
		local collider = Instance.new("Part")
		collider.Name = "Collider"
		collider.Size = box.size
		collider.CFrame = at * CFrame.new(box.at)
		collider.Transparency = 1
		collider.Material = box.material or Enum.Material.Concrete
		if Config.SEE_THROUGH[name] then
			collider.CollisionGroup = Config.RAILING
		end
		collider.Anchored, collider.CanTouch, collider.CastShadow = true, false, false
		collider.Parent = part
	end
	return part
end

return ZoneKit
