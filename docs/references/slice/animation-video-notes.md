# Locomotion video references: jog, sprint, crouch run (2026-12-18)

bob, after the first gait redo: "it still looks kinda bad to me, research and find videos of games
like phantom forces and other third person fps games, deepwoken too".

These clips are for principles only: body mechanics (lean, arm carry, leg reach, timing). We copy
none of their art, rigs, names or exact animation. The frames in `animation-frames/` are cropped
contact sheets from the clips, kept as the saved reference that CLAUDE.md asks for.

## Videos used

| Game | Video | Part watched | What it was used for | Frames saved |
|---|---|---|---|---|
| Ghost Recon Breakpoint | "Movement", https://www.youtube.com/watch?v=3-BjGjK8Rxg | 2:28-3:18, side-on jog at 2:39.1-2:40.1 | jog: leg reach, heel fold, arm carry, lean | `grb_side_zoom.jpg` |
| Ghost Recon Breakpoint | "Crouch Movement 1", https://www.youtube.com/watch?v=6mJbZZj2HvY | 0:05.9-0:07.9, side-on | crouch run: depth, lean, step, arms | `grb_crouch_dense.jpg` |
| Deepwoken | "Reworked Sprint Animation Showcase", https://www.youtube.com/watch?v=2KGwdxnWNtU | 0:22.5-0:35, side views (dense 0:27.9-0:29.1) | sprint: lean, knee lift, scissor, arm pump | `dw_side_dense.jpg` |
| Deepwoken | "New Running Animations", https://www.youtube.com/watch?v=zmKZXBS4AWc | 0:15.6-0:16.8, front view | sprint: hands crossing the midline, shoulder turn | `dw_front_dense.jpg` |
| Phantom Forces | "Playing Phantom Forces in Third Person", https://www.youtube.com/watch?v=wiV3QshH8AE | 4:10-4:18, rear and front | blocky R15 like ours: pelvis roll, side sway, stride | `pf_250.jpg` |
| Phantom Forces | "phantom forces but 3rd person", https://www.youtube.com/watch?v=ZHPSBNI3qpw | skimmed | same as above, mostly rear views | none |
| The Last of Us Part II | "Seamless animations...", https://www.youtube.com/watch?v=B7zyQSXDFHE | 0:20-0:36 (dense 0:23-0:25.4) | crouch posture only (legs hidden in grass) | `tlou2_crouch_dense.jpg` |
| The Last of Us Part II Remastered | "Tutorial - Movements", https://www.youtube.com/watch?v=GecionZ8qrw | 2:50, 3:40, 4:00-5:10 | crouch and run from behind | none |
| The Last of Us Part I | https://www.youtube.com/watch?v=BigezlkJdyU | skimmed | rear view only, little use | none |
| Arma 3 | https://www.youtube.com/watch?v=qRub3MK2VYo | first 50 s | mostly rear and aiming, little use | none |

Not used: "Crouch Movement 2" (https://www.youtube.com/watch?v=CSUcOJ2oBS8) would not download.
No Metro Exodus or Tarkov clip with a clear side-on run turned up, so neither is in this list.

## What reads as fluid in them

**Cadence was already right.** Breakpoint's jog is about 19-20 frames a cycle at 30 fps (about
3.1 steps a second; ours 3.16). Deepwoken's sprint is about 7 frames a step at 30 fps (4.2-4.3
steps a second; ours 4.29). Breakpoint's crouch run is 12-13 frames a step at 30 fps (about 2.4;
ours 2.86, kept because ours moves at 7 studs a second). The timing was not the problem; the
shapes were.

**Jog (Breakpoint, side-on)**
- The torso leans forward about 10-15 degrees the whole time; the head stays up, eyes forward.
- The elbows are bent about 90 degrees with the upper arms close to the ribs. The hands stay at
  chest height, near the body, and swing front to back. The forearm turns in across the chest as
  the arm comes forward.
- The push-off leg ends straight behind, foot pointed. The heel then folds up behind toward the
  other knee, the knee comes through with the shin near vertical, and the foot reaches out to land
  a little ahead with the knee slightly bent.
- There are clear float frames with the legs apart, and the body stays fairly level.

**Sprint (Deepwoken, side and front)**
- A strong lean, about 20-25 degrees.
- A high knee: the front thigh comes close to level.
- A wide scissor at the extremes, both legs nearly straight.
- A big arm pump: the hands cross the midline in front, with a big shoulder turn against the hips.
- Bouncy.

**Phantom Forces (rear, blocky R15)**
- Clear pelvis roll and side-to-side sway, a long stride and fairly straight legs. It reads well
  on a blocky body because the hips move, not only the limbs.

**Crouch run (Breakpoint side, TLOU2 rear)**
- The torso is pitched about 35-45 degrees with a rounded back; the head is up, looking forward.
- The hips are much lower; the knees are bent about 70-100 degrees at contact.
- The steps are short and quick. The front foot lands flat on a bent knee, and the back heel lifts.
- The arms are tucked forward close to the body (holding the weapon in Breakpoint; hanging low and
  forward in TLOU2, with a visible shoulder roll). The arms never swing behind the body.

## Biggest differences from our loops (b3bed62), in plain words

1. **Arms held wide and high.** Ours held the upper arms out from the body (8-12 degrees), and the
   hands swung up to shoulder height out at the sides. In the videos the upper arms stay against
   the ribs and the hands come in front of the chest.
2. **Too upright.** Our lean was jog 7, sprint 11 and crouch 20 degrees, against about 10-15, 20-25
   and 35-45 in the videos.
3. **Sprint knee too low.** Our front thigh peaked at 63.6 degrees, where Deepwoken's comes close
   to level.
4. **Crouch too tall and stiff-legged.** Our hips were 0.39 of a leg below standing, with the knee
   only 49 degrees bent at contact. The videos sit lower, with more knee bend at contact.
5. **Crouch arms swinging like a walk.** Ours swung behind the body; in the videos they stay in front.
6. **Pelvis roll and sway** could be larger (Phantom Forces). Not changed this pass; see below.

## What changed (gait_clips.py SPEC), measured

| | Jog before | Jog after | Sprint before | Sprint after | Crouch before | Crouch after |
|---|---|---|---|---|---|---|
| Forward lean (deg) | 6.8 | 11.8 | 10.8 | 16.7 | 20.0 | 38.0 |
| Hands from chest centre (studs, closest to widest) | 1.40-1.80 | 0.85-1.55 | 1.31-1.91 | 0.87-1.53 | 1.71-1.82 | 1.00-1.51 |
| Highest hand vs shoulder (studs) | -0.06 | -0.32 | +0.20 | +0.05 | -1.08 | -0.74 |
| Front thigh at its peak (deg) | 63.4 | 63.4 | 63.6 | 68.9 | | |
| Swing knee fold (deg) | 100 | 100 | 120 | 125 | 117 | 127 |
| Hips under standing (of a leg) | | | | | 0.39 | 0.48 |
| Knee at contact (deg) | | | | | 48.8 | 62.8 |
| Arm behind the body at its furthest (deg) | 30.4 | 33.6 | 38.9 | 43.8 | 10.3 | -4.4 (stays in front) |

The new `arm_in` setting turns the forearm in across the chest as the arm comes forward and lets
it swing back along the side. It follows the arm's own swing, so it adds no corner to the motion.
Speeds, cycle lengths and cadence are unchanged, so Config/Clips GAIT and GAIT_ENTRY are unchanged.

Ranges where the video wins over the Fluid sheet are listed in `gait_checks.py` (`VIDEO`) and show
in `docs/previews/gait/checks.md` with both ranges. bob made them the standard for the jog, sprint
and crouch run (2026-12-18: "Use the video ranges").

## Not done, or unsure

- Pelvis roll and sway were left at the Fluid sheet's values (jog roll 4.9 degrees). Phantom Forces
  suggests more; that is the next lever if the hips still look stiff.
- The trailing thigh already reaches 34-37 degrees behind at its furthest, inside the 30-40 read off
  Breakpoint, so the push-off was left alone.
- The jog's hip jerk is still 4.14 against the sheet's 4.00 (4.12 before this pass).
- At the end of the backswing the sprint's forearm corner brushes the chest by up to 0.10 studs (the
  old loop had 0.05). Blocky arms swinging close to the ribs touch at that corner; it is under a
  tenth of a stud.
