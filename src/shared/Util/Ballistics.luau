--!strict
-- Pure weapon math shared by client (prediction, crosshair) and server (damage).
-- No instances or services here, so it can be unit-tested anywhere.

local Weapons = require(script.Parent.Parent.Config.Weapons)

type WeaponDef = Weapons.WeaponDef

local Ballistics = {}

-- Damage for one round at `distance`, with linear falloff between falloffStart and falloffEnd.
function Ballistics.damageAt(def: WeaponDef, distance: number, headshot: boolean): number
	local scale = 1
	if distance > def.falloffStart then
		local t = math.clamp((distance - def.falloffStart) / (def.falloffEnd - def.falloffStart), 0, 1)
		scale = 1 + (def.minDamageScale - 1) * t
	end
	local damage = def.damage * scale * (if headshot then def.headshotMultiplier else 1)
	return math.floor(damage * 10 + 0.5) / 10
end

-- Current cone half-angle in degrees. `aim` is 0 (hip) .. 1 (fully aimed).
function Ballistics.spread(
	def: WeaponDef,
	aim: number,
	moving: boolean,
	crouched: boolean,
	bloom: number
): number
	local spread = def.spread.hip + (def.spread.ads - def.spread.hip) * aim
	if moving then
		spread += def.spread.moving * (1 - aim * 0.6)
	end
	if crouched then
		spread *= def.spread.crouchMultiplier
	end
	return spread + bloom
end

-- Random direction inside a cone of `angle` degrees around `direction`, uniform over its area.
function Ballistics.cone(direction: Vector3, angle: number, rng: Random): Vector3
	if angle <= 0 then
		return direction.Unit
	end
	local radius = math.sqrt(rng:NextNumber()) * math.tan(math.rad(angle))
	local theta = rng:NextNumber() * 2 * math.pi
	local frame = CFrame.lookAlong(Vector3.zero, direction)
	return frame:VectorToWorldSpace(Vector3.new(math.cos(theta) * radius, math.sin(theta) * radius, -1)).Unit
end

-- Shortest distance from `point` to the ray (origin, unit direction), clamped to the forward half.
function Ballistics.distanceFromRay(origin: Vector3, direction: Vector3, point: Vector3): number
	local along = math.max(0, (point - origin):Dot(direction))
	return (origin + direction * along - point).Magnitude
end

return Ballistics
