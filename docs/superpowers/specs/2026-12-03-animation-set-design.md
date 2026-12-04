# Animation set: combat in the reference's style, the rest grounded

Status: proposed 2026-12-03, waiting on the owner's approval.

## Intent

The owner asked for better animations for: the watch check, gas mask on and off, running,
crouching, taking out weapons, M1s, crits, and blocking and parrying. They sent one reference for
the combat: a 56 s clip of a one-handed sword combat system made in Roblox Studio
(youtube.com/watch?v=Oc3ROKbO1II). Today only the gun clips and the melee swings are authored.
Everything else is moved by code (Util/Pose, ActionController, WatchController, GuardController).

## What the reference shows

- **M1s.** Fast and committed, about 0.4 to 0.5 s each. The wind-up is short. The blade sweeps the
  whole width of the body with the arm fully out. The follow-through ends low and wide, the blade
  near-flat by the opposite hip. The torso twists hard into each cut. The lead foot steps in, the
  stance is wide and the knees bend. The free arm is flung out the other way for balance. The cuts
  alternate: forehand across, backhand back, then a diagonal chop.
- **Crit.** A held coil: the blade cocked high behind the shoulder, the body crouched and turned
  away. Then a long lunging step and one big low sweep that ends deep in the lunge.
- **Block.** The blade raised across the face on a diagonal, tip up and over the off shoulder, the
  weapon arm high. The pose holds while blocking. A blocked hit shoves the blocker back a little.
- **Parry.** A short snap of the blade out from the block, with a bright flash. The attacker who got
  parried recoils hard: the weapon arm is thrown up and back, the chest arches and they stagger a
  step back.
- **Moving.** Running with the blade trailed low at the side, leaning forward, the free arm pumping.

## Goals

1. **M1s, redone for all three weapons in the reference's style.** Each M1 is keyed on the whole
   body, not only the arms: wind-up, strike, follow-through, recovery, with the torso twist, the
   step-in and the free arm. The order is forehand across, then backhand rising, then a diagonal
   chop, then (knife and machete) a lunging thrust to finish. The knife is tighter and quicker. The
   machete is the reference's weight. The club winds up further and follows through heavier.
2. **Crits** in the reference's shape: the coil held through the existing tell (Melee `windup`),
   then the lunge and the low sweep.
3. **Block:** the raised diagonal guard, held while blocking, plus a small shove-back when a hit is
   blocked. **Parry:** the snap out of the guard, plus a recoil clip on the attacker who got parried,
   lasting the parry stun.
4. **Draws:** the knife from the hip, the machete from the sheath, the club off the back. Each is a
   reach, a grip and a pull that flows into the hold, fitted to DrawHip, DrawSheath and DrawBack.
5. **Watch check:** the left wrist comes up and turns, and the head tips down to read it. It holds
   while the key is held, then lowers.
6. **Gas mask on and off:** both hands bring the mask up to the face and pull the straps back over
   the head. Off is the reverse. Fitted to the times the game already uses.
7. **Run and crouch-walk:** looping full-body clips. Running with a melee weapon trails it low.
   With a gun, the clip keys only the legs and torso, and the gun holds stay as they are. The
   crouch-walk is deep-kneed, with short steps and a hunched back.

## Non-goals

- No timing or balance changes. The parry window (0.22 s), stuns, damage and swing rates stay.
- The hold (how each weapon is carried when idle) stays as it is now.
- No copying the reference's assets, VFX or character look. It is used for the movement feel only.
- No gore. Mobile is not a concern for now.

## Approaches

- **A. Authored clips through the existing pipeline (chosen).** Built in Blender on the game's rig,
  exported to JSON, turned into KeyframeSequences in Studio, uploaded through Open Cloud and played
  by ClipController. This is how the gun and melee clips are made, so the tooling exists and is
  proven. It is the only option that gives full-body, hand-tuned motion.
- B. Better procedural keys in Util/Pose. Cheap, but it can't reach the weight and follow-through the
  reference has. That limit is why the owner asked for better animations in the first place.
- C. Studio's animation generator. The results are unpredictable and not made for this rig.

## How it fits

- ClipController grows from "weapon clips that own the arms" to clips that can also own the torso
  and the legs. Each clip says which parts it owns. Util/Pose fades its own work out on exactly
  those parts while the clip plays, as it already does for the arms. Aim pitch still turns the upper
  body on top, so cuts go where the player looks.
- Non-weapon clips (watch, mask, recoil, run, crouch) live in Config/Clips beside the weapon sets.
- The parry recoil plays on the parried player's own client, which replicates it to everyone.

## Order

1. M1s, crits, block and parry: the reference's moves.
2. Draws, watch, mask.
3. Run and crouch-walk.

The work is checked and committed after each step. The test game is published once, at the end.

## Done means

- Specs: every move of every melee weapon, every draw, block, parry, recoil, watch, mask, run and
  crouch has an authored clip id. Each clip fits its move's time. Pose yields only the parts a clip
  owns.
- In play: captures of each move, side by side with the reference frames, show the same arc,
  twist, step-in and follow-through.

## Left to the builder

The exact keys and curves, the per-weapon arc angles, and how the loops blend in and out.
