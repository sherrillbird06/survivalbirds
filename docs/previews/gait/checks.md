# Gait loops: section D checks (reference pack, Fluid animation)

Made by `blender -b --factory-startup --python assets/blender/scripts/gait_clips.py` (2026-12-18).
INFO lines have no pass range: they report against the sheet where the owner's contact call changed it.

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
| D4 | peak jerk / RMS (worst: RightHip.rZ) | 4.12 | 0.00 to 4.00 | FAIL |
| D4 | trail turn per frame (deg, worst: left foot) | 20.6 | 0.0 to 45.0 | PASS |
| D5 | chest after pelvis (steps) | 0.081 | 0.070 to 0.130 | PASS |
| D5 | head after pelvis (steps) | 0.185 | 0.130 to 0.200 | PASS |
| D5 | upper arm after thigh (steps) | 0.114 | 0.070 to 0.130 | PASS |
| D5 | forearm after thigh (steps) | 0.141 | 0.130 to 0.270 | PASS |
| D5 | hand after thigh (steps) | 0.205 | 0.200 to 0.330 | PASS |
| D6 | left vs right correlation | 0.9838 | 0.9700 to 0.9950 | PASS |
| D7 | hip bob (L) | 0.085 | 0.070 to 0.100 | PASS |
| D7 | pelvis side shift (L) | 0.028 | 0.025 to 0.035 | PASS |
| D7 | pelvis yaw (deg) | 6.3 | 5.0 to 7.0 | PASS |
| D7 | pelvis roll (deg) | 4.9 | 4.0 to 5.0 | PASS |
| D7 | shoulders vs pelvis (deg) | 13.8 | 10.0 to 14.0 | PASS |
| D7 | forward lean (deg) | 6.8 | 5.0 to 8.0 | PASS |
| D7 | knee at contact (deg) | 29.7 | 20.0 to 30.0 | PASS |
| D7 | knee in swing (deg) | 100.1 | 90.0 to 110.0 | PASS |
| D7 | shoulder forward (deg) | 39.3 | 30.0 to 40.0 | PASS |
| D7 | shoulder back (deg) | 30.4 | 30.0 to 40.0 | PASS |
| D7 | elbow least (deg) | 80.1 | 80.0 to 95.0 | PASS |
| D7 | elbow most (deg) | 93.0 | 80.0 to 95.0 | PASS |
| D7 | ankle at push-off (deg) | 24.4 | 20.0 to 30.0 | PASS |
| B | land ahead (L), sheet 0.15-0.3: planted contact sweeps 1.0 L, so the foot lands further ahead | 0.393 |  | INFO |
| B | Down (of contact) | 0.389 | 0.300 to 0.500 | PASS |
| B | knee at Down (deg) | 49.3 | 40.0 to 50.0 | PASS |
| B | hip behind at push (deg) | 14.5 | 10.0 to 20.0 | PASS |
| B | front thigh at peak (deg) | 63.4 | 45.0 to 65.0 | PASS |
| C2 | chest yaw vs pelvis yaw (deg apart) | 144 | 140 to 150 | PASS |
| C6 | head yaw off travel (deg) | 1.4 | 0.0 to 3.0 | PASS |
| C6 | head nod (deg) | 2.8 | 2.0 to 4.0 | PASS |
| D8 | airborne COM off its parabola (studs) | 0.000 | 0.000 to 0.020 | PASS |
| D8 | implied gravity (studs/s^2) | 19.0 | 15.0 to 60.0 | PASS |
| D8 | implied gravity, highest | 19.0 | 15.0 to 60.0 | PASS |
| D9 | first vs last frame (deg) | 0.000 | 0.000 to 0.100 | PASS |
| A | Config/Clips GAIT off this loop (speed, frames) | 0.0 | 0.0 to 0.0 | PASS |

**Walk: FAILS: peak jerk / RMS (worst: RightHip.rZ)**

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
| D4 | peak jerk / RMS (worst: RightAnkle.rX) | 3.95 | 0.00 to 4.00 | PASS |
| D4 | trail turn per frame (deg, worst: right foot) | 12.9 | 0.0 to 45.0 | PASS |
| D5 | chest after pelvis (steps) | 0.108 | 0.070 to 0.130 | PASS |
| D5 | head after pelvis (steps) | 0.180 | 0.130 to 0.200 | PASS |
| D5 | upper arm after thigh (steps) | 0.089 | 0.070 to 0.130 | PASS |
| D5 | forearm after thigh (steps) | 0.138 | 0.130 to 0.270 | PASS |
| D5 | hand after thigh (steps) | 0.202 | 0.200 to 0.330 | PASS |
| D6 | left vs right correlation | 0.9764 | 0.9700 to 0.9950 | PASS |
| D7 | hip bob (L) | 0.056 | 0.050 to 0.070 | PASS |
| D7 | pelvis side shift (L) | 0.023 | 0.015 to 0.025 | PASS |
| D7 | pelvis yaw (deg) | 7.3 | 6.0 to 9.0 | PASS |
| D7 | pelvis roll (deg) | 3.8 | 3.0 to 4.0 | PASS |
| D7 | shoulders vs pelvis (deg) | 16.1 | 12.0 to 18.0 | PASS |
| D7 | forward lean (deg) | 10.8 | 8.0 to 14.0 | PASS |
| D7 | knee at contact (deg) | 24.9 | 15.0 to 25.0 | PASS |
| D7 | knee in swing (deg) | 120.0 | 110.0 to 130.0 | PASS |
| D7 | shoulder forward (deg) | 59.3 | 45.0 to 60.0 | PASS |
| D7 | shoulder back (deg) | 38.9 | 30.0 to 45.0 | PASS |
| D7 | elbow least (deg) | 71.6 | 70.0 to 100.0 | PASS |
| D7 | elbow most (deg) | 98.1 | 70.0 to 100.0 | PASS |
| D7 | ankle at push-off (deg) | 29.3 | 25.0 to 35.0 | PASS |
| B | land ahead (L), sheet 0.15-0.3: planted contact sweeps 1.0 L, so the foot lands further ahead | 0.439 |  | INFO |
| B | Down (of contact) | 0.417 | 0.300 to 0.500 | PASS |
| B | knee at Down (deg) | 44.5 | 35.0 to 45.0 | PASS |
| B | hip behind at push (deg) | 17.7 | 10.0 to 20.0 | PASS |
| B | front thigh at peak (deg) | 63.6 | 45.0 to 65.0 | PASS |
| C2 | chest yaw vs pelvis yaw (deg apart) | 144 | 140 to 150 | PASS |
| C6 | head yaw off travel (deg) | 2.5 | 0.0 to 3.0 | PASS |
| C6 | head nod (deg) | 2.5 | 2.0 to 4.0 | PASS |
| D8 | airborne COM off its parabola (studs) | 0.000 | 0.000 to 0.020 | PASS |
| D8 | implied gravity (studs/s^2) | 24.0 | 15.0 to 60.0 | PASS |
| D8 | implied gravity, highest | 24.0 | 15.0 to 60.0 | PASS |
| D9 | first vs last frame (deg) | 0.000 | 0.000 to 0.100 | PASS |
| A | Config/Clips GAIT off this loop (speed, frames) | 0.0 | 0.0 to 0.0 | PASS |

**Run: all pass**

## CrouchWalk: 42 frames, 0.7000 s a cycle

| | check | value | pass | |
|---|---|---|---|---|
| D1 | steps/s | 2.86 | 2.52 to 3.08 | PASS |
| D1 | step (L) | 1.40 | 1.26 to 1.54 | PASS |
| D1 | airborne share | 0.00 | 0.00 to 0.00 | PASS |
| D1 | contact per foot (s) | 0.467 |  | INFO |
| D2 | planted toe drift (studs) | 0.000 | 0.000 to 0.050 | PASS |
| D2 | lowest sole under the floor (studs) | 0.014 | -1.000 to 0.020 | PASS |
| D3 | stalls | 0 | 0 to 0 | PASS |
| D4 | peak jerk / RMS (worst: LeftAnkle.rX) | 3.97 | 0.00 to 4.00 | PASS |
| D4 | trail turn per frame (deg, worst: right hand) | 9.5 | 0.0 to 45.0 | PASS |
| D5 | chest after pelvis (steps) | 0.098 | 0.070 to 0.130 | PASS |
| D5 | head after pelvis (steps) | 0.198 | 0.130 to 0.200 | PASS |
| D5 | upper arm after thigh (steps) | 0.121 | 0.070 to 0.130 | PASS |
| D5 | forearm after thigh (steps) | 0.169 | 0.130 to 0.270 | PASS |
| D5 | hand after thigh (steps) | 0.204 | 0.200 to 0.330 | PASS |
| D6 | left vs right correlation | 0.9870 | 0.9700 to 0.9950 | PASS |
| D7 | hip bob (L) | 0.020 | 0.020 to 0.030 | PASS |
| D7 | pelvis side shift (L) | 0.040 | 0.035 to 0.045 | PASS |
| D7 | pelvis yaw (deg) | 3.2 | 2.0 to 4.0 | PASS |
| D7 | pelvis roll (deg) | 2.7 | 2.0 to 3.0 | PASS |
| D7 | shoulders vs pelvis (deg) | 3.0 | 3.0 to 5.0 | PASS |
| D7 | forward lean (deg) | 20.0 | 15.0 to 25.0 | PASS |
| D7 | knee at contact (deg) | 48.8 | 60.0 to 90.0 | FAIL |
| D7 | knee in swing (deg) | 117.1 | 100.0 to 120.0 | PASS |
| D7 | shoulder forward (deg) | 14.2 | 10.0 to 15.0 | PASS |
| D7 | shoulder back (deg) | 10.3 | 10.0 to 15.0 | PASS |
| D7 | elbow least (deg) | 42.3 | 40.0 to 60.0 | PASS |
| D7 | elbow most (deg) | 59.4 | 40.0 to 60.0 | PASS |
| D7 | ankle at push-off (deg) | 10.7 | 10.0 to 15.0 | PASS |
| B | hips under standing (L) | 0.390 | 0.300 to 0.400 | PASS |
| B | swing lift peak (of swing) | 0.237 | 0.220 to 0.380 | PASS |
| B | least knee (deg) | 39.0 | 35.0 to 180.0 | PASS |
| C2 | chest yaw vs pelvis yaw (deg apart) | 80 | 30 to 90 | PASS |
| C6 | head yaw off travel (deg) | 0.1 | 0.0 to 3.0 | PASS |
| C6 | head nod (deg) | 2.6 | 2.0 to 4.0 | PASS |
| D8 | airborne COM (none airborne) | 0 |  | INFO |
| D9 | first vs last frame (deg) | 0.000 | 0.000 to 0.100 | PASS |
| A | Config/Clips GAIT off this loop (speed, frames) | 0.0 | 0.0 to 0.0 | PASS |

**CrouchWalk: FAILS: knee at contact (deg)**
