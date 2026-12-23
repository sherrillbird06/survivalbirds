--!strict
-- An NPC's hand-to-hand attack, as data: which clip it plays, when in that clip the blow is live
-- (the clip's HitStart and HitEnd markers, assets/blender/scripts/piece2_clips.py), and whether the
-- target is where the blow can land. The server (AiService/Agent) plays the clip from the tell and
-- takes the hit once, at HitStart; these numbers stand in when a marker never arrives, and the spec
-- holds every clip to the tell, live-frame and end-pose minimums.

local EnemyAttack = {}

export type Phases = {
	hitStart: number, -- the tell: the wind-up from WindupStart (0) to the first live frame
	hitEnd: number, -- the blow is live until here
	recoverEnd: number, -- the end pose held to here, then the return to guard
	length: number,
}

-- The authored marker times, seconds at speed 1 (piece2_clips.py: npc_cut, npc_heavy, npc_claw).
EnemyAttack.PHASES = table.freeze({
	Cut = table.freeze({ hitStart = 0.45, hitEnd = 0.5, recoverEnd = 0.72, length = 1.0 }),
	Heavy = table.freeze({ hitStart = 0.7, hitEnd = 0.75, recoverEnd = 1.25, length = 1.5 }),
	Claw = table.freeze({ hitStart = 0.45, hitEnd = 0.5, recoverEnd = 0.72, length = 1.0 }),
	ClawHeavy = table.freeze({ hitStart = 0.7, hitEnd = 0.75, recoverEnd = 1.25, length = 1.5 }),
} :: { [string]: Phases })

-- The quality bar's minimums: a tell of 0.34 s or more, the blow live 2 to 4 frames at 60 fps,
-- and 0.17 s or more of end pose and return after it.
EnemyAttack.MIN_TELL = 0.34
EnemyAttack.MIN_RECOVERY = 0.17
EnemyAttack.LIVE_FRAMES = table.freeze({ min = 2, max = 4 })

-- How far past its reach a target that stepped back during the tell is still caught, and the cone
-- in front of the attacker the blow covers (the cosine of its half-angle).
EnemyAttack.REACH_SLACK = 1.5
EnemyAttack.FRONT = math.cos(math.rad(75))

-- How long after HitStart was due the server stops waiting for the marker and resolves the blow
-- on time instead (a clip that never loaded, an id left "").
EnemyAttack.MARKER_GRACE = 0.15

function EnemyAttack.clipFor(blade: boolean, heavy: boolean): string
	if blade then
		return if heavy then "Heavy" else "Cut"
	end
	return if heavy then "ClawHeavy" else "Claw"
end

-- The playback speed that puts the clip's HitStart on `windup` seconds after the tell starts.
function EnemyAttack.speedFor(clip: string, windup: number): number
	local phases = EnemyAttack.PHASES[clip]
	if phases == nil or windup <= 0 then
		return 1
	end
	return phases.hitStart / windup
end

-- The phases in seconds as played at `speed`: tell, live frames at 60 fps and recovery (end pose
-- and return).
function EnemyAttack.measure(clip: string, speed: number): (number, number, number)
	local phases = EnemyAttack.PHASES[clip]
	assert(phases, `no attack clip {clip}`)
	local tell = phases.hitStart / speed
	local live = (phases.hitEnd - phases.hitStart) / speed * 60
	local recovery = (phases.length - phases.hitEnd) / speed
	return tell, live, recovery
end

function EnemyAttack.meetsMinimums(clip: string, speed: number): boolean
	local tell, live, recovery = EnemyAttack.measure(clip, speed)
	local frames = math.floor(live + 0.5)
	return tell >= EnemyAttack.MIN_TELL
		and frames >= EnemyAttack.LIVE_FRAMES.min
		and frames <= EnemyAttack.LIVE_FRAMES.max
		and recovery >= EnemyAttack.MIN_RECOVERY
end

-- Whether a blow from an attacker standing at `attacker` reaches `target`: within reach (plus the
-- slack) over the ground and inside the cone it faces.
function EnemyAttack.canHit(attacker: CFrame, target: Vector3, reach: number): boolean
	local offset = target - attacker.Position
	local flat = Vector3.new(offset.X, 0, offset.Z)
	if flat.Magnitude > reach + EnemyAttack.REACH_SLACK then
		return false
	end
	if flat.Magnitude < 0.5 then
		return true -- on top of it: no facing to speak of
	end
	local look = attacker.LookVector
	local ahead = Vector3.new(look.X, 0, look.Z)
	if ahead.Magnitude < 1e-3 then
		return true
	end
	return ahead.Unit:Dot(flat.Unit) >= EnemyAttack.FRONT
end

return table.freeze(EnemyAttack)
