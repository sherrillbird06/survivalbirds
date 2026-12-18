# Gait loops: section D checks (reference pack, Fluid animation, then the video references)

Made by `blender -b --factory-startup --python assets/blender/scripts/gait_clips.py` (2026-12-18).
INFO lines have no pass range: they report against the sheet where the owner's contact call changed it.
Lines marked "video" use the range read off the saved game footage in
docs/references/slice/animation-video-notes.md, which wins over the sheet (CLAUDE.md: the image wins);
the sheet's own range is kept in the same cell. bob made the video ranges the standard (2026-12-18).

## Walk: 38 frames, 0.6333 s a cycle
| | check | value | pass | |
|---|---|---|---|---|
| D1 | steps/s | 3.16 | 2.88 to 3.52 | PASS |
| D1 | step (L) | 2.17 | 1.89 to 2.31 | PASS |
| D1 | airborne share (sheet 0.40) | 0.39 |  | INFO |
| D1 | contact per foot (s) | 0.183 |  | INFO |
| D2 | planted toe drift (studs) | 0.000 | 0.000 to 0.050 | PASS |
| D2 | lowest sole under the floor (studs) | 0.000 | -1.000 to 0.020 | PASS |
| D3 | stalls | 0 | 0 to 0 | PASS |
| D4 | peak jerk / RMS (worst: RightHip.rZ) | 4.14 | 0.00 to 4.00 | FAIL |
| D4 | trail turn per frame (deg, worst: left foot) | 21.6 | 0.0 to 45.0 | PASS |
| D5 | chest after pelvis (steps) | 0.083 | 0.070 to 0.130 | PASS |
| D5 | head after pelvis (steps) | 0.184 | 0.130 to 0.200 | PASS |
| D5 | upper arm after thigh (steps) | 0.113 | 0.070 to 0.130 | PASS |
| D5 | forearm after thigh (steps) | 0.153 | 0.130 to 0.270 | PASS |
| D5 | hand after thigh (steps) | 0.235 | 0.200 to 0.330 | PASS |
| D6 | left vs right correlation | 0.9841 | 0.9700 to 0.9950 | PASS |
| D7 | hip bob (L) | 0.079 | 0.070 to 0.100 | PASS |
| D7 | pelvis side shift (L) | 0.028 | 0.025 to 0.035 | PASS |
| D7 | pelvis yaw (deg) | 6.3 | 5.0 to 7.0 | PASS |
| D7 | pelvis roll (deg) | 4.9 | 4.0 to 5.0 | PASS |
| D7 | shoulders vs pelvis (deg) | 14.0 | 10.0 to 14.0 | PASS |
| D7 | forward lean (deg) | 11.8 | 10.0 to 15.0 (video: Breakpoint jog side-on; sheet 5.0 to 8.0) | PASS |
| D7 | knee at contact (deg) | 28.7 | 20.0 to 30.0 | PASS |
| D7 | knee in swing (deg) | 100.1 | 90.0 to 110.0 | PASS |
| D7 | shoulder forward (deg) | 33.9 | 30.0 to 40.0 | PASS |
| D7 | shoulder back (deg) | 33.6 | 30.0 to 40.0 | PASS |
| D7 | elbow least (deg) | 80.6 | 80.0 to 95.0 | PASS |
| D7 | elbow most (deg) | 94.6 | 80.0 to 95.0 | PASS |
| D7 | ankle at push-off (deg) | 24.4 | 20.0 to 30.0 | PASS |
| B | land ahead (L), sheet 0.15-0.3: planted contact sweeps 1.0 L, so the foot lands further ahead | 0.393 |  | INFO |
| B | Down (of contact) | 0.389 | 0.300 to 0.500 | PASS |
| B | knee at Down (deg) | 47.8 | 40.0 to 50.0 | PASS |
| B | hip behind at push (deg) | 15.5 | 10.0 to 20.0 | PASS |
| B | front thigh at peak (deg) | 63.4 | 45.0 to 65.0 | PASS |
| C2 | chest yaw vs pelvis yaw (deg apart) | 144 | 140 to 150 | PASS |
| C6 | head yaw off travel (deg) | 1.5 | 0.0 to 3.0 | PASS |
| C6 | head nod (deg) | 2.8 | 2.0 to 4.0 | PASS |
| D8 | airborne COM off its parabola (studs) | 0.000 | 0.000 to 0.020 | PASS |
| D8 | implied gravity (studs/s^2) | 19.0 | 15.0 to 60.0 | PASS |
| D8 | implied gravity, highest | 19.0 | 15.0 to 60.0 | PASS |
| D9 | first vs last frame (deg) | 0.000 | 0.000 to 0.100 | PASS |
| A | Config/Clips GAIT off this loop (speed, frames) | 0.0 | 0.0 to 0.0 | PASS |
Walk: FAILS: peak jerk / RMS (worst: RightHip.rZ)
## Run: 28 frames, 0.4667 s a cycle
| | check | value | pass | |
|---|---|---|---|---|
| D1 | steps/s | 4.29 | 3.78 to 4.62 | PASS |
| D1 | step (L) | 2.80 | 2.61 to 3.19 | PASS |
| D1 | airborne share (sheet 0.50) | 0.57 |  | INFO |
| D1 | contact per foot (s) | 0.100 |  | INFO |
| D2 | planted toe drift (studs) | 0.000 | 0.000 to 0.050 | PASS |
| D2 | lowest sole under the floor (studs) | 0.000 | -1.000 to 0.020 | PASS |
| D3 | stalls | 0 | 0 to 0 | PASS |
| D4 | peak jerk / RMS (worst: RightAnkle.rX) | 3.97 | 0.00 to 4.00 | PASS |
| D4 | trail turn per frame (deg, worst: left foot) | 16.1 | 0.0 to 45.0 | PASS |
| D5 | chest after pelvis (steps) | 0.112 | 0.070 to 0.130 | PASS |
| D5 | head after pelvis (steps) | 0.177 | 0.130 to 0.200 | PASS |
| D5 | upper arm after thigh (steps) | 0.092 | 0.070 to 0.130 | PASS |
| D5 | forearm after thigh (steps) | 0.157 | 0.130 to 0.270 | PASS |
| D5 | hand after thigh (steps) | 0.226 | 0.200 to 0.330 | PASS |
| D6 | left vs right correlation | 0.9791 | 0.9700 to 0.9950 | PASS |
| D7 | hip bob (L) | 0.050 | 0.050 to 0.070 | PASS |
| D7 | pelvis side shift (L) | 0.022 | 0.015 to 0.025 | PASS |
| D7 | pelvis yaw (deg) | 7.3 | 6.0 to 9.0 | PASS |
| D7 | pelvis roll (deg) | 3.7 | 3.0 to 4.0 | PASS |
| D7 | shoulders vs pelvis (deg) | 17.8 | 12.0 to 18.0 | PASS |
| D7 | forward lean (deg) | 16.7 | 15.0 to 25.0 (video: Deepwoken sprint; sheet 8.0 to 14.0) | PASS |
| D7 | knee at contact (deg) | 22.2 | 15.0 to 25.0 | PASS |
| D7 | knee in swing (deg) | 125.0 | 110.0 to 130.0 | PASS |
| D7 | shoulder forward (deg) | 57.8 | 45.0 to 60.0 | PASS |
| D7 | shoulder back (deg) | 43.8 | 30.0 to 45.0 | PASS |
| D7 | elbow least (deg) | 71.5 | 70.0 to 100.0 | PASS |
| D7 | elbow most (deg) | 98.0 | 70.0 to 100.0 | PASS |
| D7 | ankle at push-off (deg) | 29.3 | 25.0 to 35.0 | PASS |
| B | land ahead (L), sheet 0.15-0.3: planted contact sweeps 1.0 L, so the foot lands further ahead | 0.439 |  | INFO |
| B | Down (of contact) | 0.417 | 0.300 to 0.500 | PASS |
| B | knee at Down (deg) | 43.2 | 35.0 to 45.0 | PASS |
| B | hip behind at push (deg) | 18.4 | 10.0 to 20.0 | PASS |
| B | front thigh at peak (deg) | 68.9 | 60.0 to 80.0 (video: Deepwoken sprint, knee lift; sheet 45.0 to 65.0) | PASS |
| C2 | chest yaw vs pelvis yaw (deg apart) | 145 | 140 to 150 | PASS |
| C6 | head yaw off travel (deg) | 2.9 | 0.0 to 3.0 | PASS |
| C6 | head nod (deg) | 2.5 | 2.0 to 4.0 | PASS |
| D8 | airborne COM off its parabola (studs) | 0.000 | 0.000 to 0.020 | PASS |
| D8 | implied gravity (studs/s^2) | 25.6 | 15.0 to 60.0 | PASS |
| D8 | implied gravity, highest | 25.6 | 15.0 to 60.0 | PASS |
| D9 | first vs last frame (deg) | 0.000 | 0.000 to 0.100 | PASS |
| A | Config/Clips GAIT off this loop (speed, frames) | 0.0 | 0.0 to 0.0 | PASS |
Run: all pass
## CrouchWalk: 42 frames, 0.7000 s a cycle
| | check | value | pass | |
|---|---|---|---|---|
| D1 | steps/s | 2.86 | 2.52 to 3.08 | PASS |
| D1 | step (L) | 1.40 | 1.26 to 1.54 | PASS |
| D1 | airborne share | 0.00 | 0.00 to 0.00 | PASS |
| D1 | contact per foot (s) | 0.450 |  | INFO |
| D2 | planted toe drift (studs) | 0.000 | 0.000 to 0.050 | PASS |
| D2 | lowest sole under the floor (studs) | 0.019 | -1.000 to 0.020 | PASS |
| D3 | stalls | 0 | 0 to 0 | PASS |
| D4 | peak jerk / RMS (worst: LeftHip.rZ) | 3.84 | 0.00 to 4.00 | PASS |
| D4 | trail turn per frame (deg, worst: right foot) | 15.6 | 0.0 to 45.0 | PASS |
| D5 | chest after pelvis (steps) | 0.099 | 0.070 to 0.130 | PASS |
| D5 | head after pelvis (steps) | 0.199 | 0.130 to 0.200 | PASS |
| D5 | upper arm after thigh (steps) | 0.105 | 0.070 to 0.130 | PASS |
| D5 | forearm after thigh (steps) | 0.157 | 0.130 to 0.270 | PASS |
| D5 | hand after thigh (steps) | 0.224 | 0.200 to 0.330 | PASS |
| D6 | left vs right correlation | 0.9879 | 0.9700 to 0.9950 | PASS |
| D7 | hip bob (L) | 0.023 | 0.020 to 0.030 | PASS |
| D7 | pelvis side shift (L) | 0.040 | 0.035 to 0.045 | PASS |
| D7 | pelvis yaw (deg) | 3.2 | 2.0 to 4.0 | PASS |
| D7 | pelvis roll (deg) | 2.5 | 2.0 to 3.0 | PASS |
| D7 | shoulders vs pelvis (deg) | 3.0 | 3.0 to 5.0 | PASS |
| D7 | forward lean (deg) | 38.0 | 30.0 to 45.0 (video: Breakpoint crouch run, TLOU2 crouch; sheet 15.0 to 25.0) | PASS |
| D7 | knee at contact (deg) | 62.8 | 60.0 to 90.0 | PASS |
| D7 | knee in swing (deg) | 126.9 | 110.0 to 135.0 (video: Breakpoint crouch run; sheet 100.0 to 120.0) | PASS |
| D7 | shoulder forward (deg) | 39.2 | 25.0 to 45.0 (video: Breakpoint, TLOU2: hands held in front; sheet 10.0 to 15.0) | PASS |
| D7 | shoulder back (deg) | -4.4 | -15.0 to 5.0 (video: Breakpoint, TLOU2: the arm never swings behind; sheet 10.0 to 15.0) | PASS |
| D7 | elbow least (deg) | 72.3 | 65.0 to 95.0 (video: Breakpoint, TLOU2: elbows bent, hands forward; sheet 40.0 to 60.0) | PASS |
| D7 | elbow most (deg) | 89.4 | 65.0 to 95.0 (video: Breakpoint, TLOU2: elbows bent, hands forward; sheet 40.0 to 60.0) | PASS |
| D7 | ankle at push-off (deg) | 10.7 | 10.0 to 15.0 | PASS |
| B | hips under standing (L) | 0.480 | 0.420 to 0.520 (video: Breakpoint crouch run; sheet 0.300 to 0.400) | PASS |
| B | swing lift peak (of swing) | 0.237 | 0.220 to 0.380 | PASS |
| B | least knee (deg) | 54.0 | 35.0 to 180.0 | PASS |
| C2 | chest yaw vs pelvis yaw (deg apart) | 84 | 30 to 90 | PASS |
| C6 | head yaw off travel (deg) | 0.1 | 0.0 to 3.0 | PASS |
| C6 | head nod (deg) | 2.6 | 2.0 to 4.0 | PASS |
| D8 | airborne COM (none airborne) | 0 |  | INFO |
| D9 | first vs last frame (deg) | 0.000 | 0.000 to 0.100 | PASS |
| A | Config/Clips GAIT off this loop (speed, frames) | 0.0 | 0.0 to 0.0 | PASS |
CrouchWalk: all pass
