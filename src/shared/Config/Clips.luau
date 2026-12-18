--!strict
-- Authored weapon animations (uploaded Roblox animations, R15, built to docs/RIG_PROPORTIONS.md
-- with the gun in the right hand). Put each weapon's animation ids here; a clip left out keeps
-- the procedural pose layer's version (Util/Pose).
--
--   Reload   R with rounds to load: stretched or squeezed to the server's reload time
--   Clear    R on a jammed gun: stretched to Upkeep.CLEAR_TIME
--   Fire     each shot from the hip
--   FireAim  each shot aimed down the sights (left out: aimed shots keep the procedural kick)
--
-- While a clip plays it owns the arms: the pose layer fades its own arm work out (the hands on
-- the gun, the reload reach, the recoil kick) and turns the whole upper body with the aim
-- instead, so arms keyed in the upper torso's space still point the gun at the crosshair. The gun
-- is welded to the right hand, so it goes wherever the clip puts that hand. ClipController plays
-- them on the local character's Animator, which replicates them to everyone; every client's
-- pose layer sees them playing by name (PREFIX), or on another player's rig by id (Clips.nameOf).

export type Set = {
	Reload: string?,
	Clear: string?,
	Fire: string?,
	FireAim: string?,
	-- melee: the M1 combo's four swings and the R critical (Config/Melee), each fitted to the
	-- swing's length (60 / rpm; CRIT.duration)
	Swing1: string?,
	Swing2: string?,
	Swing3: string?,
	Swing4: string?,
	Critical: string?,
	-- melee: taken out of its holster (fitted to its Config/Actions draw), the guard held (looped),
	-- the guard going up (the parry), a parry landing, a hit landing on the guard, and being parried
	Draw: string?,
	-- a gun put back where it rides (Clips.HOLSTER_TIME)
	Holster: string?,
	Block: string?,
	Parry: string?,
	Deflect: string?,
	Blocked: string?,
	Recoil: string?,
}

-- The parts of the body a clip takes from the pose layer while it plays (Util/Pose lets go of
-- them by as much as the clip's weight): each arm, the waist (the shoulders' turn and bend), the
-- stance (the pelvis and the legs, only while standing still: on the move the gait keeps them, so
-- a swing never skates its step-in) and the gait (the pelvis and the legs, moving or not: the
-- run and crouch-walk loops).
export type Region = "leftArm" | "rightArm" | "waist" | "stance" | "gait"
export type Owned = { leftArm: number, rightArm: number, waist: number, stance: number, gait: number }

local Guard = require(script.Parent.Guard)

local Clips = {}

Clips.PREFIX = "AG_Clip" -- Animation instances named this way own the regions Clips.OWNS gives
Clips.FADE_IN = 0.12
Clips.FADE_OUT = 0.18
Clips.FIRE_FADE = 0.04
Clips.HIT_FADE = 0.06 -- a hit reaction and the guard's beats: in at once, so the blow reads on its frame
Clips.PRIORITY = Enum.AnimationPriority.Action2

local ARMS: { Region } = { "leftArm", "rightArm" }
local BODY_MOVE: { Region } = { "leftArm", "rightArm", "waist", "stance" }
local LEFT: { Region } = { "leftArm" }
local LOOP_ALL: { Region } = { "leftArm", "rightArm", "waist", "gait" }
local LOOP_LEGS: { Region } = { "waist", "gait" }
-- the whole body, made standing still (searching, picking up)
local STILL_BOTH: { Region } = { "leftArm", "rightArm", "waist", "stance", "gait" }
local TRUNK: { Region } = { "waist", "stance" }
-- a move the body makes at speed (the roll, the slide, the vault, the mantle) has the legs as a gait
-- loop has them: a stance clip gives them back to the layer's stride on the move (Util/Pose)
local MOVE_BOTH: { Region } = { "leftArm", "rightArm", "waist", "gait" }
local MOVE: { Region } = { "leftArm", "waist", "gait" }

-- Which regions each clip owns, by its name (the part after the set in AG_Clip_<set>_<clip>), so
-- every client reads it off any rig's playing tracks.
Clips.OWNS = table.freeze({
	Reload = ARMS,
	Clear = ARMS,
	Fire = ARMS,
	FireAim = ARMS,
	Draw = ARMS,
	Holster = ARMS,
	Swing1 = BODY_MOVE,
	Swing2 = BODY_MOVE,
	Swing3 = BODY_MOVE,
	Swing4 = BODY_MOVE,
	Critical = BODY_MOVE,
	Block = BODY_MOVE,
	Parry = BODY_MOVE,
	Deflect = BODY_MOVE,
	Blocked = BODY_MOVE,
	Recoil = BODY_MOVE,
	WatchRaise = LEFT,
	WatchHold = LEFT,
	WatchLower = LEFT,
	MaskOn = ARMS,
	MaskOff = ARMS,
	MaskOnOneHand = LEFT,
	MaskOffOneHand = LEFT,
	Run = LOOP_ALL,
	CrouchWalk = LOOP_ALL,
	Walk = LOOP_ALL,
	RunLegs = LOOP_LEGS,
	CrouchWalkLegs = LOOP_LEGS,
	WalkLegs = LOOP_LEGS,
	-- the vault and the mantle take the body and the left hand; a weapon in the right hand keeps
	-- its hold (the mantle with nothing in hand puts both hands on the top)
	Vault = MOVE,
	MantleOneHand = MOVE,
	Mantle = MOVE_BOTH,
	-- the dive roll tumbles the whole body (a weapon in hand goes over with it); the slide keeps a
	-- weapon's hold in the right hand
	Roll = MOVE_BOTH,
	Slide = MOVE,
	-- a blow landing: the trunk and the legs reel, the arms keep what they were doing (the pose
	-- layer's flinch kicks the whole body on top)
	HitLight = TRUNK,
	HitHeavy = TRUNK,
	-- the hold-F interactions (InteractController) take the whole body while the hold lasts
	SearchMid = STILL_BOTH,
	SearchLow = STILL_BOTH,
	SearchPull = STILL_BOTH,
	Pickup = STILL_BOTH,
	OpenPack = STILL_BOTH,
	DoorOpen = STILL_BOTH,
	DoorClose = STILL_BOTH,
	HouseDoorPush = STILL_BOTH,
	HouseDoorPull = STILL_BOTH,
	GaragePush = STILL_BOTH,
	GaragePull = STILL_BOTH,
	LootBody = STILL_BOTH,
	-- the NPCs' hand-to-hand attacks (AG_Clip_Npc_<clip>, played on the server): arms and trunk,
	-- the legs stay with the chase
	Cut = BODY_MOVE,
	Heavy = BODY_MOVE,
	Claw = BODY_MOVE,
	ClawHeavy = BODY_MOVE,
} :: { [string]: { Region } })

-- Each clip's priority over the Animator's own (Clips.PRIORITY for any left out): the loops sit
-- over the default walk, the watch and the mask over the loops, the combat over those, and the
-- hits that interrupt a swing over the swing; the guard's beats play over the held block.
Clips.PRIORITY_OF = table.freeze({
	Run = Enum.AnimationPriority.Movement,
	RunLegs = Enum.AnimationPriority.Movement,
	CrouchWalk = Enum.AnimationPriority.Movement,
	CrouchWalkLegs = Enum.AnimationPriority.Movement,
	Walk = Enum.AnimationPriority.Movement,
	WalkLegs = Enum.AnimationPriority.Movement,
	WatchRaise = Enum.AnimationPriority.Action,
	WatchHold = Enum.AnimationPriority.Action,
	WatchLower = Enum.AnimationPriority.Action,
	MaskOn = Enum.AnimationPriority.Action,
	MaskOff = Enum.AnimationPriority.Action,
	MaskOnOneHand = Enum.AnimationPriority.Action,
	MaskOffOneHand = Enum.AnimationPriority.Action,
	-- a reload or a jam cleared plays over the fire and the swings (Action3, the quality bar's map)
	Reload = Enum.AnimationPriority.Action3,
	Clear = Enum.AnimationPriority.Action3,
	Parry = Enum.AnimationPriority.Action3,
	Deflect = Enum.AnimationPriority.Action3,
	Blocked = Enum.AnimationPriority.Action3,
	Recoil = Enum.AnimationPriority.Action3,
	Vault = Enum.AnimationPriority.Action4,
	Mantle = Enum.AnimationPriority.Action4,
	MantleOneHand = Enum.AnimationPriority.Action4,
	Roll = Enum.AnimationPriority.Action4,
	Slide = Enum.AnimationPriority.Action4,
	HitLight = Enum.AnimationPriority.Action3,
	HitHeavy = Enum.AnimationPriority.Action3,
	SearchMid = Enum.AnimationPriority.Action,
	SearchLow = Enum.AnimationPriority.Action,
	SearchPull = Enum.AnimationPriority.Action,
	Pickup = Enum.AnimationPriority.Action,
	OpenPack = Enum.AnimationPriority.Action,
	DoorOpen = Enum.AnimationPriority.Action,
	DoorClose = Enum.AnimationPriority.Action,
	HouseDoorPush = Enum.AnimationPriority.Action,
	HouseDoorPull = Enum.AnimationPriority.Action,
	GaragePush = Enum.AnimationPriority.Action,
	GaragePull = Enum.AnimationPriority.Action,
	LootBody = Enum.AnimationPriority.Action,
} :: { [string]: Enum.AnimationPriority })

-- The clips that loop until stopped.
Clips.LOOPED = table.freeze({
	Block = true,
	WatchHold = true,
	Run = true,
	RunLegs = true,
	CrouchWalk = true,
	CrouchWalkLegs = true,
	Walk = true,
	WalkLegs = true,
} :: { [string]: boolean })

-- How long each guard clip is authored (assets/blender/scripts/guard_clips.py): the parry, the deflect
-- and the blocked play at their own length; the recoil is fitted to the stun left.
Clips.TIMES = table.freeze({
	Parry = 0.35,
	Deflect = 0.3,
	Blocked = 0.3,
	Recoil = Guard.PARRY_STUN,
} :: { [string]: number })

Clips.NONE = table.freeze({ leftArm = 0, rightArm = 0, waist = 0, stance = 0, gait = 0 }) :: Owned

-- The AK and P9 clips are built by assets/blender/scripts/build_weapon_clips.py: keyed against this
-- rig with Util/Pose's own arm solver, so they start and end on its hold. They key the arms and the
-- gun's moving parts (Magazine, Bolt, Slide, Hammer on Motor6Ds from the Handle, reached through
-- the Motor6D grip from WeaponModel.motorGrip); the torso, aim and legs stay with the pose layer.
local WEAPONS: { [string]: Set } = {
	R4Carbine = {
		Draw = "rbxassetid://85276312585937",
		Holster = "rbxassetid://91360933251593",
		Reload = "rbxassetid://103434911412599",
		Clear = "rbxassetid://126297015515753",
		Fire = "rbxassetid://90815244401796",
		FireAim = "rbxassetid://128744072524273",
	},
	P9Sidearm = {
		Draw = "rbxassetid://137785007351349",
		Holster = "rbxassetid://137795845793833",
		Reload = "rbxassetid://133212892717487",
		Clear = "rbxassetid://105296097087790",
		Fire = "rbxassetid://83840297934316",
		FireAim = "rbxassetid://116771979764881",
	},
	K91Rifle = {
		Draw = "rbxassetid://83207323246353",
		Holster = "rbxassetid://76677768281440",
		Reload = "rbxassetid://135443506221868",
		Clear = "rbxassetid://137362310947931",
		Fire = "rbxassetid://116664095686124",
		FireAim = "rbxassetid://86475193190900",
	},
	-- assets/blender/scripts/combat_clips.py: full-body moves in the owner's reference style (the
	-- wind-up coiled on the back foot, the cut swept at full reach with the shoulders unwinding,
	-- the lead foot stepping in and the body dropping into it, the free arm flung back, a low
	-- wide follow-through); the critical coils through the tell and lunges into a low sweep.
	-- guard_clips.py: the guard raised across the face with the free forearm behind the flat, the
	-- parry snapping out across the line, the deflect's outward beat, the blocked shove, the recoil
	-- throwing the weapon arm up and back
	Knife = {
		Swing1 = "rbxassetid://118698041285058",
		Swing2 = "rbxassetid://123449108408027",
		Swing3 = "rbxassetid://105532740466180",
		Swing4 = "rbxassetid://117184845783025",
		Critical = "rbxassetid://89253781893136",
		Block = "rbxassetid://130325543851637",
		Parry = "rbxassetid://140281275857991",
		Deflect = "rbxassetid://108053417863020",
		Blocked = "rbxassetid://106548117762976",
		Recoil = "rbxassetid://135266107295699",
		Draw = "rbxassetid://139362378816005",
	},
	ScrapMachete = {
		Swing1 = "rbxassetid://139364626531440",
		Swing2 = "rbxassetid://83106799047587",
		Swing3 = "rbxassetid://89504564996558",
		Swing4 = "rbxassetid://74649207328989",
		Critical = "rbxassetid://95815443178001",
		Block = "rbxassetid://121017824174134",
		Parry = "rbxassetid://113068592961971",
		Deflect = "rbxassetid://96159524963106",
		Blocked = "rbxassetid://88487215361078",
		Recoil = "rbxassetid://91078709332652",
		Draw = "rbxassetid://140196503254268",
	},
	PipeClub = {
		Swing1 = "rbxassetid://82962110525176",
		Swing2 = "rbxassetid://71394604392517",
		Swing3 = "rbxassetid://139221168669670",
		Critical = "rbxassetid://77847113074877",
		Block = "rbxassetid://73830751840464",
		Parry = "rbxassetid://92417252247215",
		Deflect = "rbxassetid://134842883474710",
		Blocked = "rbxassetid://103111635167366",
		Recoil = "rbxassetid://140161423301940",
		Draw = "rbxassetid://108851480142440",
	},
}
Clips.WEAPONS = table.freeze(WEAPONS)

-- Clips that go with no weapon (AG_Clip_Body_<clip>): reading the watch (up, held, down), the gas
-- mask on and off (with both hands, or the left alone with a weapon in the right), the run and
-- crouch-walk loops (the Legs ones leave the arms to a weapon's hold) and the vault and the mantle
-- (MovementController's, fitted to their move). An id left "" isn't played.
Clips.BODY = table.freeze({
	-- assets/blender/scripts/action_clips.py
	WatchRaise = "rbxassetid://102515382746509",
	WatchHold = "rbxassetid://119434795125307",
	WatchLower = "rbxassetid://77610417984459",
	MaskOn = "rbxassetid://90386311778188",
	MaskOff = "rbxassetid://89229256639816",
	MaskOnOneHand = "rbxassetid://122143349551893",
	MaskOffOneHand = "rbxassetid://95028844025736",
	-- assets/blender/scripts/gait_clips.py
	Run = "rbxassetid://124185457475711",
	RunLegs = "rbxassetid://138855928066422",
	CrouchWalk = "rbxassetid://87315734896879",
	CrouchWalkLegs = "rbxassetid://97813933336139",
	-- the planted walk (slice piece 2): Util/Pose draws the walk until it is uploaded
	Walk = "",
	WalkLegs = "",
	-- assets/blender/scripts/vault_clips.py
	Vault = "rbxassetid://113335254692483",
	Mantle = "rbxassetid://126394493599949",
	MantleOneHand = "rbxassetid://78003825185689",
	-- assets/blender/scripts/piece2_clips.py (slice piece 2; "" until uploaded: the move plays
	-- without a clip, as before)
	Roll = "",
	Slide = "",
	HitLight = "",
	HitHeavy = "",
	SearchMid = "",
	SearchLow = "",
	SearchPull = "",
	Pickup = "",
	OpenPack = "",
	DoorOpen = "",
	DoorClose = "",
	HouseDoorPush = "",
	HouseDoorPull = "",
	GaragePush = "",
	GaragePull = "",
	LootBody = "",
} :: { [string]: string })

-- The NPCs' hand-to-hand attacks (AG_Clip_Npc_<clip>; piece2_clips.py): the cut and the heavy
-- blow for armed fighters, the claw and its heavy for the bare-handed (AiRoles melee.blade false).
-- Each carries WindupStart, HitStart, HitEnd and RecoverEnd markers: the server takes the hit once,
-- at HitStart (Util/EnemyAttack); HitEnd and RecoverEnd mark the live frames' end and the end pose
-- the clip holds (checked in EnemyAttack.spec). "" until uploaded: the stock slash and the timed
-- hit stand in.
Clips.NPC = table.freeze({
	Cut = "",
	Heavy = "",
	Claw = "",
	ClawHeavy = "",
} :: { [string]: string })

-- How hard a blow (CombatService's HitPower, 0.12-1) has to be to reel the body (HitHeavy)
-- rather than jolt it (HitLight).
Clips.HIT_HEAVY_POWER = 0.5

-- The clip each hold-F interaction plays (InteractController), by what the prompt is: a loot
-- pickup, a death pack, a body gone through. A search picks its clip by the searched thing's shape
-- instead (Clips.searchClip), a hinged leaf by its kind and its handle (Clips.doorClip).
Clips.INTERACT = table.freeze({
	pickup = "Pickup",
	pack = "OpenPack",
	body = "LootBody",
} :: { [string]: string })

-- A hinged leaf's clips by its kind, pushed (its handle goes away from the body: stepping in) or
-- pulled (toward it: stepping back), whether it is opening or shutting. A gate swings at a touch;
-- a house's front door is unlatched by its lever first; a garage's steel leaf is driven or heaved
-- with both hands (piece2_clips.py house_door, garage_push, garage_pull).
export type DoorKind = "gate" | "house" | "garage"
type DoorPair = { push: string, pull: string }
Clips.DOORS = table.freeze({
	gate = table.freeze({ push = "DoorOpen", pull = "DoorClose" }),
	house = table.freeze({ push = "HouseDoorPush", pull = "HouseDoorPull" }),
	garage = table.freeze({ push = "GaragePush", pull = "GaragePull" }),
} :: { gate: DoorPair, house: DoorPair, garage: DoorPair })

function Clips.doorClip(kind: DoorKind, pushes: boolean): string
	local clips = Clips.DOORS[kind]
	return if pushes then clips.push else clips.pull
end

-- The search clip for a searched thing whose middle sits `centre` studs above the feet and which
-- stands `height` studs tall: a tall door (fridge, wardrobe) is pulled open by its handle, anything
-- low (boxes, base units, a crate) is crouched to, the rest (shelves, drawers, wall cupboards)
-- is reached into at chest height.
Clips.SEARCH_TALL = 4.5
Clips.SEARCH_LOW = 1.8
function Clips.searchClip(centre: number, height: number): string
	if height >= Clips.SEARCH_TALL then
		return "SearchPull"
	elseif centre < Clips.SEARCH_LOW then
		return "SearchLow"
	end
	return "SearchMid"
end

-- The Body clip a movement move plays (MovementController.ActionStarted): the vault one-handed
-- always (the left hand plants), the mantle with both hands unless a weapon is in the right.
function Clips.forMove(move: string, armed: boolean): string?
	if move == "Vault" then
		return "Vault"
	elseif move == "Mantle" then
		return if armed then "MantleOneHand" else "Mantle"
	elseif move == "Roll" or move == "Slide" then
		return move
	end
	return nil
end

-- The gait loops' authored pace (assets/blender/scripts/gait_clips.py, reference pack "Fluid
-- animation"): one cycle (two steps) is a whole number of 60 fps frames at the sheet's cadence, and
-- covers the ground the body moves at `speed` studs/s: the jog 38 frames (3.16 steps/s, 3.8 stud
-- steps at 12), the sprint 28 (4.29 steps/s, 4.9 stud steps at 21), the crouched run 42 (2.86
-- steps/s, 2.45 stud steps at 7). A loop played at gaitSpeed keeps the feet planted at any pace.
-- Playback goes by `speed` (gaitSpeed) and the uploaded clip's own length; `cycle` records the clip's
-- length, which gait_checks.py checks against gait_clips.py.
Clips.GAIT = table.freeze({
	Run = table.freeze({ speed = 21, cycle = 28 / 60 }),
	CrouchWalk = table.freeze({ speed = 7, cycle = 42 / 60 }),
	Walk = table.freeze({ speed = 12, cycle = 38 / 60 }),
} :: { [string]: { speed: number, cycle: number } })
Clips.GAIT_MIN = 0.08 -- below the slowest a loop holds on at (GAIT_HOLD), so it never outpaces the feet
Clips.GAIT_MAX = 1.6

-- When the gait loops take the legs (GaitController): the run while sprinting ahead, the crouch-walk
-- while crouched and going ahead, the walk while walking ahead; a loop already playing holds on a
-- little slower and a little wider, so slowing to a stop never flickers it on and off. Sideways,
-- backing up, sliding and the rest are the pose layer's (and anything whose loop isn't uploaded).
-- Speeds in studs/s over the ground; `forward` is the part of it the body faces.
Clips.GAIT_START = table.freeze({ Run = 8, CrouchWalk = 1.5, Walk = 2.5 })
Clips.GAIT_HOLD = table.freeze({ Run = 5, CrouchWalk = 0.6, Walk = 1.5 })
Clips.GAIT_AHEAD = table.freeze({ start = math.cos(math.rad(60)), hold = math.cos(math.rad(75)) })

function Clips.chooseGait(state: string, speed: number, forward: number, playing: string?): string?
	local clip = if state == "Sprint"
		then "Run"
		elseif state == "Crouch" then "CrouchWalk"
		elseif state == "Walk" then "Walk"
		else nil
	if clip == nil then
		return nil
	end
	local holding = playing == clip
	local fast = if holding then Clips.GAIT_HOLD[clip] else Clips.GAIT_START[clip]
	local ahead = if holding then Clips.GAIT_AHEAD.hold else Clips.GAIT_AHEAD.start
	if speed > fast and forward > 0 and forward >= speed * ahead then
		return clip
	end
	return nil
end

-- Whether a Body clip is one of the gait loops GaitController plays (the jog, the run and the
-- crouch-walk, with or without the arms); the vault and the mantle own the gait too, but ClipController plays them.
function Clips.isGaitLoop(clip: string): boolean
	return Clips.GAIT[(string.gsub(clip, "Legs$", ""))] ~= nil
end

-- Where in its cycle (0..1) a gait loop picks up when a move hands the legs back to it, so the loop's
-- feet start where the move's last frame (its Out marker) left them and neither slides: the roll
-- (piece2_clips.py) ends with the left foot planted 0.43 studs behind the hips and the right swinging
-- forward, which is where the jog's planted left foot is at 0.645 of its cycle and the sprint's at
-- 0.625 (gait_clips.py; the right foot lands at 0, the left half a cycle and 0.7 frames later). The
-- slide rises with the right foot planted 0.89 behind the hips and the left swinging through: the
-- crouched run's right foot at 0.417. The vault lands with the left foot planted 0.5 ahead and the
-- right 0.5 behind (vault_clips.py): the jog's left foot just down, 0.518 (it lands 0.61 ahead, so
-- 0.11 studs short of the vault's).
Clips.GAIT_ENTRY = table.freeze({
	Roll = table.freeze({ Walk = 0.645, Run = 0.625 }),
	Slide = table.freeze({ CrouchWalk = 0.417 }),
	Vault = table.freeze({ Walk = 0.518 }),
} :: { [string]: { [string]: number } })
-- A move's own clip (the roll, the slide, the vault) fades out this fast over the gait loop, which comes in at
-- its entry at full weight beneath it (GaitController).
Clips.MOVE_OUT_FADE = 0.1
-- Seconds of clip after such a move's own end (its Out marker): the feet go on standing where they
-- are while it fades out (a clip that has ended holds its last pose, which would drag a planted
-- foot along with the body). Longer than MOVE_OUT_FADE; the move's time is fitted to the rest.
-- A kneeling search or pack (SearchLow, OpenPack) has one too: it stands back up, the stepped foot
-- lifted home, after the part fitted to the hold (ending on the kneel, its fade-out dragged that
-- foot 0.6 studs along the floor).
Clips.MOVE_TAIL = table.freeze({
	Roll = 0.12,
	Slide = 0.12,
	Vault = 0.12,
	SearchLow = 0.35,
	OpenPack = 0.35,
	LootBody = 0.35,
} :: { [string]: number })

function Clips.gaitEntry(from: string?, clip: string): number?
	local entries = if from then Clips.GAIT_ENTRY[from] else nil
	if entries == nil then
		return nil
	end
	return entries[(string.gsub(clip, "Legs$", ""))]
end

-- The leg (thigh plus shin, studs) of the body the gait loops were made on: the players' blocky R15
-- body (assets/blender/scripts/anim_lib.py PLAYER_JOINTS). Their planted feet sweep as far back as
-- that leg reaches; a body's own legs (its avatar's proportions) sweep in proportion to their length.
Clips.GAIT_LEG = 0.822 + 0.926

-- The playback speed of a gait loop (Run or CrouchWalk, or their Legs variants) for the body
-- moving over the ground at groundSpeed studs/s, on legs `leg` studs long (thigh plus shin; the
-- clip rig's if not given): shorter legs step faster, so the planted feet keep up with the ground.
function Clips.gaitSpeed(clip: string, groundSpeed: number, leg: number?): number
	local base = string.gsub(clip, "Legs$", "")
	local gait = Clips.GAIT[base]
	if gait == nil then
		return 1
	end
	local reach = if leg and leg > 0 then Clips.GAIT_LEG / leg else 1
	return math.clamp(groundSpeed / gait.speed * reach, Clips.GAIT_MIN, Clips.GAIT_MAX)
end

-- How long each gun's holster clip takes to put it back where it rides (the rifles onto the back,
-- the pistol into the thigh holster). The server keeps the gun in hand for that long, unusable
-- (Util/Holster); a gun with no Holster clip goes at once.
Clips.HOLSTER_TIME = table.freeze({
	R4Carbine = 0.5,
	P9Sidearm = 0.4,
	K91Rifle = 0.55,
} :: { [string]: number })

-- The sound each clip marker plays (Config/Audio), so a clip's sounds sit on its own timeline: the
-- whoosh at the cut, the draw as the hand closes on the grip, the bolt as it's worked. Markers not
-- here are silent: the shot (Fire), the mask swap (Swap) and the crit's tell (Tell) sound on their
-- own events, and the reloads' MagOut, MagIn and Slap are carried by the whole recorded reload
-- (SoundController RELOADS) laid over the clip.
Clips.MARKER_SOUNDS = table.freeze({
	Strike = "Swing",
	Grab = "Draw",
	Seat = "Draw",
	BoltOpen = "Bolt_Open",
	RoundsIn = "Bolt_Insert",
	BoltClose = "Bolt_Close",
	BoltCycle = "Bolt_Cycle",
} :: { [string]: string })

-- Which of a weapon's event sounds its uploaded clips voice from their markers instead (Swing: the
-- whoosh; Draw; Holster; Bolt: a bolt-action's bolt after the shot; Reload: the reload's steps). Only clips that carry the
-- markers belong here, or the sound would go missing.
Clips.VOICED = table.freeze({
	Knife = table.freeze({ Swing = true }),
	ScrapMachete = table.freeze({ Swing = true }),
	PipeClub = table.freeze({ Swing = true }),
	R4Carbine = table.freeze({ Draw = true, Holster = true }),
	P9Sidearm = table.freeze({ Draw = true, Holster = true }),
	K91Rifle = table.freeze({ Draw = true, Holster = true, Bolt = true, Reload = true }),
} :: { [string]: { [string]: boolean } })

function Clips.get(weaponId: string): Set?
	return WEAPONS[weaponId]
end

-- The clip name in an animation's name (AG_Clip_<set>_<clip>), or nil for anything else.
function Clips.clipNameOf(animationName: string): string?
	if string.sub(animationName, 1, #Clips.PREFIX + 1) ~= Clips.PREFIX .. "_" then
		return nil
	end
	return string.match(animationName, "_([%w]+)$")
end

-- Every clip's full name (AG_Clip_<set>_<clip>) by the asset number in its id.
local NAME_OF_ASSET: { [string]: string } = {}
local function addNames(set: { [string]: string }, label: string)
	for clip, id in set do
		local asset = string.match(id, "%d+$")
		if asset then
			NAME_OF_ASSET[asset] = `{Clips.PREFIX}_{label}_{clip}`
		end
	end
end
for weaponId, set in WEAPONS do
	addNames(set :: { [string]: string }, weaponId)
end
addNames(Clips.BODY, "Body")
addNames(Clips.NPC, "Npc")

-- The name a playing animation goes by here: a track played on this client keeps the name it was
-- given, but one replicated from another player's client arrives renamed "Animation" with only its
-- id, so a clip is known by its id too. Anything else keeps its own name.
function Clips.nameOf(animationName: string, animationId: string): string
	if Clips.clipNameOf(animationName) then
		return animationName
	end
	local asset = string.match(animationId, "%d+$")
	return (asset and NAME_OF_ASSET[asset]) or animationName
end

-- How much of each region the given tracks own: the strongest track owning a region wins it.
function Clips.ownership(entries: { { name: string, weight: number } }): Owned
	local owned = { leftArm = 0, rightArm = 0, waist = 0, stance = 0, gait = 0 }
	for _, entry in entries do
		local clip = Clips.clipNameOf(entry.name)
		local regions = if clip then Clips.OWNS[clip] else nil
		if regions then
			local weight = math.clamp(entry.weight, 0, 1)
			for _, region in regions do
				owned[region] = math.max(owned[region], weight)
			end
		end
	end
	return owned :: Owned
end

-- How much of each region the clips playing on a rig own right now.
function Clips.ownedBy(animator: Animator?): Owned
	if animator == nil then
		return Clips.NONE
	end
	local entries = {}
	for _, track in animator:GetPlayingAnimationTracks() do
		local animation = track.Animation
		if animation then
			table.insert(
				entries,
				{ name = Clips.nameOf(animation.Name, animation.AnimationId), weight = track.WeightCurrent }
			)
		end
	end
	return Clips.ownership(entries)
end

return table.freeze(Clips)
