--!strict
-- Damped springs with a closed-form step (exact for any dt, so frame hitches
-- never explode). `frequency` is angular speed, `damping` is the damping ratio:
-- 1 = critically damped, <1 overshoots, >1 sluggish. Used for camera and UI motion.

export type Spring = {
	position: number,
	velocity: number,
	target: number,
	frequency: number,
	damping: number,
	step: (self: Spring, dt: number) -> number,
	reset: (self: Spring, value: number) -> (),
}

export type Spring3 = {
	position: Vector3,
	velocity: Vector3,
	target: Vector3,
	frequency: number,
	damping: number,
	step: (self: Spring3, dt: number) -> Vector3,
	reset: (self: Spring3, value: Vector3) -> (),
}

-- Returns (posPos, posVel, velPos, velVel) so that
-- x' = x*posPos + v*posVel and v' = x*velPos + v*velVel, with x relative to target.
local function coefficients(frequency: number, damping: number, dt: number): (number, number, number, number)
	if frequency < 1e-4 then
		return 1, 0, 0, 1
	end

	if damping > 1 + 1e-4 then
		local za = -frequency * damping
		local zb = frequency * math.sqrt(damping * damping - 1)
		local z1, z2 = za - zb, za + zb
		local e1, e2 = math.exp(z1 * dt), math.exp(z2 * dt)
		local invTwoZb = 1 / (2 * zb)
		local e1Over = e1 * invTwoZb
		local e2Over = e2 * invTwoZb
		local z1e1Over = z1 * e1Over
		local z2e2Over = z2 * e2Over
		return e1Over * z2 - z2e2Over + e2,
			-e1Over + e2Over,
			(z1e1Over - z2e2Over + e2) * z2,
			-z1e1Over + z2e2Over
	elseif damping < 1 - 1e-4 then
		local omegaZeta = frequency * damping
		local alpha = frequency * math.sqrt(1 - damping * damping)
		local expTerm = math.exp(-omegaZeta * dt)
		local cosTerm = math.cos(alpha * dt)
		local sinTerm = math.sin(alpha * dt)
		local expSin = expTerm * sinTerm
		local expCos = expTerm * cosTerm
		local expOmegaZetaSinOverAlpha = expTerm * omegaZeta * sinTerm / alpha
		return expCos + expOmegaZetaSinOverAlpha,
			expSin / alpha,
			-expSin * alpha - omegaZeta * expOmegaZetaSinOverAlpha,
			expCos - expOmegaZetaSinOverAlpha
	else
		local expTerm = math.exp(-frequency * dt)
		local timeExp = dt * expTerm
		local timeExpFreq = timeExp * frequency
		return timeExpFreq + expTerm, timeExp, -frequency * timeExpFreq, -timeExpFreq + expTerm
	end
end

local function stepNumber(self: Spring, dt: number): number
	local pp, pv, vp, vv = coefficients(self.frequency, self.damping, dt)
	local offset = self.position - self.target
	local velocity = self.velocity
	self.position = offset * pp + velocity * pv + self.target
	self.velocity = offset * vp + velocity * vv
	return self.position
end

local function resetNumber(self: Spring, value: number)
	self.position = value
	self.target = value
	self.velocity = 0
end

local function stepVector(self: Spring3, dt: number): Vector3
	local pp, pv, vp, vv = coefficients(self.frequency, self.damping, dt)
	local offset = self.position - self.target
	local velocity = self.velocity
	self.position = offset * pp + velocity * pv + self.target
	self.velocity = offset * vp + velocity * vv
	return self.position
end

local function resetVector(self: Spring3, value: Vector3)
	self.position = value
	self.target = value
	self.velocity = Vector3.zero
end

local Spring = {}

function Spring.new(initial: number, frequency: number, damping: number): Spring
	return {
		position = initial,
		velocity = 0,
		target = initial,
		frequency = frequency,
		damping = damping,
		step = stepNumber,
		reset = resetNumber,
	}
end

function Spring.vector(initial: Vector3, frequency: number, damping: number): Spring3
	return {
		position = initial,
		velocity = Vector3.zero,
		target = initial,
		frequency = frequency,
		damping = damping,
		step = stepVector,
		reset = resetVector,
	}
end

return Spring
