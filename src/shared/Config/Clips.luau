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
-- pose layer sees them playing by name (PREFIX).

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
}

local Clips = {}

Clips.PREFIX = "AG_Clip" -- Animation instances named this way own the arms while they play
Clips.FADE_IN = 0.12
Clips.FADE_OUT = 0.18
Clips.FIRE_FADE = 0.04
Clips.PRIORITY = Enum.AnimationPriority.Action2

-- The AK and P9 clips are built by assets/blender/scripts/build_weapon_clips.py: keyed against this
-- rig with Util/Pose's own arm solver, so they start and end on its hold. They key the arms and the
-- gun's moving parts (Magazine, Bolt, Slide, Hammer on Motor6Ds from the Handle, reached through
-- the Motor6D grip from WeaponModel.motorGrip); the torso, aim and legs stay with the pose layer.
local WEAPONS: { [string]: Set } = {
	R4Carbine = {
		Reload = "rbxassetid://103434911412599",
		Clear = "rbxassetid://126297015515753",
		Fire = "rbxassetid://90815244401796",
		FireAim = "rbxassetid://128744072524273",
	},
	P9Sidearm = {
		Reload = "rbxassetid://133212892717487",
		Clear = "rbxassetid://105296097087790",
		Fire = "rbxassetid://83840297934316",
		FireAim = "rbxassetid://116771979764881",
	},
	K91Rifle = {},
	-- assets/blender/scripts/knife_clips.py: Config/Melee's moves with a curved blade path, the
	-- wind-up, the strike at STRIKE_AT, the follow-through and the free arm counter-swinging; the
	-- body's twist and lean stay with Util/Pose
	Knife = {
		Swing1 = "rbxassetid://122433207417157",
		Swing2 = "rbxassetid://139351084846130",
		Swing3 = "rbxassetid://106353376537850",
		Swing4 = "rbxassetid://126708641461647",
		Critical = "rbxassetid://103160574952195",
	},
	-- assets/blender/scripts/melee_clips.py: the machete's longer, heavier cuts; the club's
	-- two-handed swings with the left hand kept on the pipe below the right
	ScrapMachete = {
		Swing1 = "rbxassetid://137109775566785",
		Swing2 = "rbxassetid://113765899993537",
		Swing3 = "rbxassetid://90111584425372",
		Swing4 = "rbxassetid://134277140458708",
		Critical = "rbxassetid://109224129598722",
	},
	PipeClub = {
		Swing1 = "rbxassetid://125974817849384",
		Swing2 = "rbxassetid://89549337059587",
		Swing3 = "rbxassetid://135718167053193",
		Critical = "rbxassetid://126327444525402",
	},
}
Clips.WEAPONS = table.freeze(WEAPONS)

function Clips.get(weaponId: string): Set?
	return WEAPONS[weaponId]
end

-- How much a rig's playing clips own its arms right now, 0..1.
function Clips.weightOf(animator: Animator?): number
	if animator == nil then
		return 0
	end
	local weight = 0
	for _, track in animator:GetPlayingAnimationTracks() do
		local animation = track.Animation
		if animation and string.sub(animation.Name, 1, #Clips.PREFIX) == Clips.PREFIX then
			weight = math.max(weight, track.WeightCurrent)
		end
	end
	return math.clamp(weight, 0, 1)
end

return table.freeze(Clips)
