--!strict
-- How NPCs and creatures notice you (Phase 5: stealth and avoidance). Nobody is spotted the
-- instant they step into view any more: a watcher's awareness of each body it can see builds up
-- over time, and only when it's full does the watcher fight.
--
--   * Seen: awareness rises at GAIN per second, scaled by how far away you are (a fraction of
--     the watcher's sight range), your stance, how fast you're moving, the light (the dark hides
--     you; your own flashlight gives you away) and the watcher's own eyes (`sight`). What you
--     wear can blend you in: its concealment (0..CONCEALMENT_CAP, Config/Wearables) takes that
--     share off. Within CLOSE studs (less for a crouched or prone body) it fills almost at once,
--     whatever you wear.
--   * Heard: moving makes noise in a radius by stance and pace (sprinting is loud, a crouched
--     walk is nearly silent, prone is silent). Inside it, a watcher's awareness rises even
--     without line of sight, scaled by its ears (`hearing`); for people only up to HEARD_CAP, so
--     they come to look rather than knowing where you are, while creatures hunt by ear.
--   * SUSPICIOUS: the watcher stops, turns toward where it last glimpsed or heard you, raises
--     its weapon and comes to look (or takes cover facing it). That's your warning.
--   * Unseen and unheard, awareness drains at DECAY per second.
-- Being hit, or a round passing close, fills it at once.

local Stealth = {}

Stealth.GAIN = 2.2 -- awareness per second for a standing, walking body right in front, in daylight
Stealth.DECAY = 0.3
Stealth.SUSPICIOUS = 0.35
Stealth.CLOSE = 9 -- studs: within this a body is noticed almost at once
Stealth.CLOSE_GAIN = 6
Stealth.HEARD_CAP = 0.7 -- the most a person's awareness can rise on noise alone
Stealth.HEARD_GAIN = 1.2 -- per second at the edge of the noise radius .. twice this at its centre
Stealth.INVESTIGATE_SECONDS = 9

Stealth.STANCE = table.freeze({ Stand = 1, Crouch = 0.45, Prone = 0.2 }) :: { [string]: number }
-- by speed in studs/s: still, walking, sprinting (Config/Movement: walk 12, sprint 21)
Stealth.STILL = 0.45
Stealth.MOVING = 1
Stealth.SPRINTING = 1.7
Stealth.NIGHT = 0.45 -- in the dark, with no light of your own
Stealth.FLASHLIGHT = 1.6 -- your own beam, day or night (and it carries further: FLASHLIGHT_RANGE)
Stealth.FLASHLIGHT_RANGE = 1.3

-- Noise radius in studs by stance, at a walk; sprinting multiplies it. Still is silent.
Stealth.NOISE = table.freeze({ Stand = 11, Crouch = 3.5, Prone = 0 }) :: { [string]: number }
Stealth.SPRINT_NOISE = 2.6

export type Body = {
	stance: string,
	speed: number, -- horizontal studs/s
	lit: boolean, -- carrying a lit flashlight
	concealment: number, -- 0..1, from what's worn (the character's Concealment attribute)
}

-- What a watcher can tell about a body from its character.
function Stealth.read(model: Model): Body
	local root = model:FindFirstChild("HumanoidRootPart")
	local velocity = if root and root:IsA("BasePart") then root.AssemblyLinearVelocity else Vector3.zero
	local stance = model:GetAttribute("Stance")
	local concealment = model:GetAttribute("Concealment")
	return {
		stance = if type(stance) == "string" and Stealth.STANCE[stance] then stance else "Stand",
		speed = Vector2.new(velocity.X, velocity.Z).Magnitude,
		lit = model:GetAttribute("Flashlight") == true,
		concealment = if type(concealment) == "number" then math.clamp(concealment, 0, 1) else 0,
	}
end

local function motion(speed: number): number
	if speed < 2 then
		return Stealth.STILL
	elseif speed > 16 then
		return Stealth.SPRINTING
	end
	return Stealth.MOVING
end

-- Awareness per second for a body in plain view at `distance`, against a watcher whose sight
-- range is `range` and eyes `sight`, by day or `night`.
function Stealth.sightGain(body: Body, distance: number, range: number, sight: number, night: boolean): number
	local reach = range * (if body.lit then Stealth.FLASHLIGHT_RANGE else 1)
	local x = math.clamp(distance / math.max(1, reach), 0, 1)
	local falloff = (1 - x) ^ 1.5
	local light = if body.lit then Stealth.FLASHLIGHT elseif night then Stealth.NIGHT else 1
	local gain = Stealth.GAIN
		* falloff
		* Stealth.STANCE[body.stance]
		* motion(body.speed)
		* light
		* sight
		* (1 - body.concealment)
	if distance <= Stealth.CLOSE * Stealth.STANCE[body.stance] then
		gain = math.max(gain, Stealth.CLOSE_GAIN * sight)
	end
	return gain
end

-- How far the body's movement can be heard, in studs.
function Stealth.noiseRadius(body: Body): number
	if body.speed < 2 then
		return 0
	end
	local radius = Stealth.NOISE[body.stance] or 0
	return if body.speed > 16 then radius * Stealth.SPRINT_NOISE else radius
end

-- Awareness per second from noise heard at `distance` by ears `hearing` (0 outside the radius).
function Stealth.noiseGain(body: Body, distance: number, hearing: number): number
	local radius = Stealth.noiseRadius(body) * hearing
	if radius <= 0 or distance > radius then
		return 0
	end
	return Stealth.HEARD_GAIN * (2 - distance / radius)
end

return table.freeze(Stealth)
