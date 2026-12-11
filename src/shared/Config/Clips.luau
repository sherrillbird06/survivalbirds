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
Clips.PRIORITY = Enum.AnimationPriority.Action2

local ARMS: { Region } = { "leftArm", "rightArm" }
local BODY_MOVE: { Region } = { "leftArm", "rightArm", "waist", "stance" }
local LEFT: { Region } = { "leftArm" }
local LOOP_ALL: { Region } = { "leftArm", "rightArm", "waist", "gait" }
local LOOP_LEGS: { Region } = { "waist", "gait" }
local CLIMB: { Region } = { "leftArm", "waist", "stance", "gait" }
local CLIMB_BOTH: { Region } = { "leftArm", "rightArm", "waist", "stance", "gait" }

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
	RunLegs = LOOP_LEGS,
	CrouchWalkLegs = LOOP_LEGS,
	-- the vault and the mantle take the body and the left hand; a weapon in the right hand keeps
	-- its hold (the mantle with nothing in hand puts both hands on the top)
	Vault = CLIMB,
	MantleOneHand = CLIMB,
	Mantle = CLIMB_BOTH,
} :: { [string]: { Region } })

-- Each clip's priority over the Animator's own (Clips.PRIORITY for any left out): the loops sit
-- over the default walk, the watch and the mask over the loops, the combat over those, and the
-- hits that interrupt a swing over the swing; the guard's beats play over the held block.
Clips.PRIORITY_OF = table.freeze({
	Run = Enum.AnimationPriority.Movement,
	RunLegs = Enum.AnimationPriority.Movement,
	CrouchWalk = Enum.AnimationPriority.Movement,
	CrouchWalkLegs = Enum.AnimationPriority.Movement,
	WatchRaise = Enum.AnimationPriority.Action,
	WatchHold = Enum.AnimationPriority.Action,
	WatchLower = Enum.AnimationPriority.Action,
	MaskOn = Enum.AnimationPriority.Action,
	MaskOff = Enum.AnimationPriority.Action,
	MaskOnOneHand = Enum.AnimationPriority.Action,
	MaskOffOneHand = Enum.AnimationPriority.Action,
	Parry = Enum.AnimationPriority.Action3,
	Deflect = Enum.AnimationPriority.Action3,
	Blocked = Enum.AnimationPriority.Action3,
	Recoil = Enum.AnimationPriority.Action3,
	Vault = Enum.AnimationPriority.Action4,
	Mantle = Enum.AnimationPriority.Action4,
	MantleOneHand = Enum.AnimationPriority.Action4,
} :: { [string]: Enum.AnimationPriority })

-- The clips that loop until stopped.
Clips.LOOPED = table.freeze({
	Block = true,
	WatchHold = true,
	Run = true,
	RunLegs = true,
	CrouchWalk = true,
	CrouchWalkLegs = true,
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
	-- assets/blender/scripts/vault_clips.py
	Vault = "rbxassetid://113335254692483",
	Mantle = "rbxassetid://126394493599949",
	MantleOneHand = "rbxassetid://78003825185689",
} :: { [string]: string })

-- The Body clip a movement move plays (MovementController.ActionStarted): the vault one-handed
-- always (the left hand plants), the mantle with both hands unless a weapon is in the right.
function Clips.forMove(move: string, armed: boolean): string?
	if move == "Vault" then
		return "Vault"
	elseif move == "Mantle" then
		return if armed then "MantleOneHand" else "Mantle"
	end
	return nil
end

-- The gait loops' authored pace: one cycle (two steps) covers the ground the body moves at
-- `speed` studs/s (Config/Movement: a sprint's 7 stud steps at 21; a crouch's 4.4 x 0.6 stud
-- steps at 7), so a loop played at gaitSpeed keeps the feet planted at any pace.
Clips.GAIT = table.freeze({
	Run = table.freeze({ speed = 21, cycle = 2 * 7 / 21 }),
	CrouchWalk = table.freeze({ speed = 7, cycle = 2 * 4.4 * 0.6 / 7 }),
} :: { [string]: { speed: number, cycle: number } })
Clips.GAIT_MIN = 0.08 -- below the slowest a loop holds on at (GAIT_HOLD), so it never outpaces the feet
Clips.GAIT_MAX = 1.6

-- When the gait loops take the legs (GaitController): the run while sprinting ahead, the crouch-walk
-- while crouched and going ahead; a loop already playing holds on a little slower and a little
-- wider, so slowing to a stop never flickers it on and off. Sideways, backing up, walking, sliding
-- and the rest are the pose layer's. Speeds in studs/s over the ground; `forward` is the part of
-- it the body faces.
Clips.GAIT_START = table.freeze({ Run = 8, CrouchWalk = 1.5 })
Clips.GAIT_HOLD = table.freeze({ Run = 5, CrouchWalk = 0.6 })
Clips.GAIT_AHEAD = table.freeze({ start = math.cos(math.rad(60)), hold = math.cos(math.rad(75)) })

function Clips.chooseGait(state: string, speed: number, forward: number, playing: string?): string?
	local clip = if state == "Sprint" then "Run" elseif state == "Crouch" then "CrouchWalk" else nil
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

-- Whether a Body clip is one of the gait loops GaitController plays (the run and the crouch-walk, with
-- or without the arms); the vault and the mantle own the gait too, but ClipController plays them.
function Clips.isGaitLoop(clip: string): boolean
	return Clips.GAIT[(string.gsub(clip, "Legs$", ""))] ~= nil
end

-- The playback speed of a gait loop (Run or CrouchWalk, or their Legs variants) for the body
-- moving over the ground at groundSpeed studs/s.
function Clips.gaitSpeed(clip: string, groundSpeed: number): number
	local base = string.gsub(clip, "Legs$", "")
	local gait = Clips.GAIT[base]
	if gait == nil then
		return 1
	end
	return math.clamp(groundSpeed / gait.speed, Clips.GAIT_MIN, Clips.GAIT_MAX)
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
