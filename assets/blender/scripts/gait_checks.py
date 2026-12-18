"""The reference pack's "Fluid animation" checks (section D) for one baked gait loop (gait_clips.Gait):
one table per loop, every line PASS or FAIL with its number. Run through gait_clips.py -- check.

How each is measured (the sheet leaves some of it open):
  - D1 a foot is down while its lowest corner is within 0.01 studs of the floor; airborne frames have
    neither down. Ranges are the sheet's +-10%; the jog's and the sprint's airborne share is the
    owner's call of 2026-12-18 (cadence kept, contact as long as a planted foot reaches), shown as INFO.
  - D2 the toe edge's world position (the HumanoidRootPart going -Z at the loop's speed) over each
    contact, against where it landed.
  - D3 / D4 every exported rotation channel (Euler XYZ of each joint's transform, kept continuous)
    and the Root's translation that moves at least VISIBLE degrees (0.02 studs), as one loop; the
    trails are world paths of the head, hands, feet and pelvis, judged except within 2 frames of a
    foot landing or leaving (a contact).
  - D5 each part's pitch against its driver's (circular cross-correlation, sub-frame peak), in steps:
    chest and head against the pelvis, the upper arm, forearm and hand against the opposite thigh.
  - D6 every leg and arm channel, the left mirrored (Y and Z negated) and half a cycle on.
"""

import math
import os
import re

from mathutils import Vector

import anim_lib as A
import body_lib
import gait_clips as G

DETAIL = bool(os.environ.get("AG_GAIT_DETAIL"))
# D3 and D4 judge channels that move at least this much (deg); smaller ones (the ankle's twist as the
# pelvis turns) don't read on screen and are listed apart
VISIBLE = 5.0
# sheet lines the owner's call of 2026-12-18 (cadence kept, contact as long as a planted foot reaches)
# moves: shown, not judged
OWNER_CALL = {"land ahead (L)": "planted contact sweeps 1.0 L, so the foot lands further ahead"}
TARGET = {  # sheet A, per kind: steps/s, step (L), airborne share of a step
    "Walk": (3.2, 2.1, 0.40), "Run": (4.2, 2.9, 0.50), "CrouchWalk": (2.8, 1.4, 0.0),
}
# sheet B amplitudes: (low, high) per kind, keyed as the sheet's rows
RANGES = {
    "hip bob (L)": {"Walk": (0.07, 0.10), "Run": (0.05, 0.07), "CrouchWalk": (0.02, 0.03)},
    "pelvis side shift (L)": {"Walk": (0.025, 0.035), "Run": (0.015, 0.025), "CrouchWalk": (0.035, 0.045)},
    "pelvis yaw (deg)": {"Walk": (5, 7), "Run": (6, 9), "CrouchWalk": (2, 4)},
    "pelvis roll (deg)": {"Walk": (4, 5), "Run": (3, 4), "CrouchWalk": (2, 3)},
    "shoulders vs pelvis (deg)": {"Walk": (10, 14), "Run": (12, 18), "CrouchWalk": (3, 5)},
    "forward lean (deg)": {"Walk": (5, 8), "Run": (8, 14), "CrouchWalk": (15, 25)},
    "knee at contact (deg)": {"Walk": (20, 30), "Run": (15, 25), "CrouchWalk": (60, 90)},
    "knee in swing (deg)": {"Walk": (90, 110), "Run": (110, 130), "CrouchWalk": (100, 120)},
    "shoulder forward (deg)": {"Walk": (30, 40), "Run": (45, 60), "CrouchWalk": (10, 15)},
    "shoulder back (deg)": {"Walk": (30, 40), "Run": (30, 45), "CrouchWalk": (10, 15)},
    "elbow least (deg)": {"Walk": (80, 95), "Run": (70, 100), "CrouchWalk": (40, 60)},
    "elbow most (deg)": {"Walk": (80, 95), "Run": (70, 100), "CrouchWalk": (40, 60)},
    "ankle at push-off (deg)": {"Walk": (20, 30), "Run": (25, 35), "CrouchWalk": (10, 15)},
}
POSES = {  # sheet B poses
    "Walk": {"land ahead (L)": (0.15, 0.3), "Down (of contact)": (0.3, 0.5), "knee at Down (deg)": (40, 50),
             "hip behind at push (deg)": (10, 20), "front thigh at peak (deg)": (45, 65)},
    "Run": {"land ahead (L)": (0.15, 0.3), "Down (of contact)": (0.3, 0.5), "knee at Down (deg)": (35, 45),
            "hip behind at push (deg)": (10, 20), "front thigh at peak (deg)": (45, 65)},
    "CrouchWalk": {"hips under standing (L)": (0.3, 0.4), "swing lift peak (of swing)": (0.22, 0.38),
                   "least knee (deg)": (35, 180)},
}
LAGS = {  # C1, in steps
    "chest after pelvis": (0.07, 0.13), "head after pelvis": (0.13, 0.20), "upper arm after thigh": (0.07, 0.13),
    "forearm after thigh": (0.13, 0.27), "hand after thigh": (0.20, 0.33),
}
CHEST_PHASE = {"Walk": (140, 150), "Run": (140, 150), "CrouchWalk": (30, 90)}


def unwrap(xs):
    out = [xs[0]]
    for x in xs[1:]:
        d = x - out[-1]
        d -= 2 * math.pi * round(d / (2 * math.pi))
        out.append(out[-1] + d)
    return out


def pitch_of(frame, down=True):
    """Forward tilt (deg) of a limb's long axis (its -Y, from the joint down) or a torso's up (+Y)."""
    axis = -frame.col[1].xyz if down else frame.col[1].xyz
    if down:
        return math.degrees(math.atan2(-axis.z, -axis.y))
    return math.degrees(math.atan2(-axis.z, axis.y))


def yaw_of(frame):
    look = -frame.col[2].xyz
    return math.degrees(math.atan2(-look.x, -look.z))


def roll_of(frame):
    right = frame.col[0].xyz
    return math.degrees(math.asin(max(-1.0, min(1.0, right.y))))


def bend(a, b):
    """The angle (deg) between two parts' long axes."""
    u, v = -a.col[1].xyz, -b.col[1].xyz
    return math.degrees(u.angle(v))


def xcorr_lag(parent, child, span):
    """The child's lag (frames) behind the parent where they correlate best, searched over +-span,
    to a fraction of a frame."""
    n = len(parent)
    mp, mc = sum(parent) / n, sum(child) / n
    p = [x - mp for x in parent]
    c = [x - mc for x in child]

    def corr(k):
        return sum(p[i] * c[(i + k) % n] for i in range(n))

    best = max(range(-span, span + 1), key=corr)
    y0, y1, y2 = corr(best - 1), corr(best), corr(best + 1)
    denom = y0 - 2 * y1 + y2
    return best + (0.5 * (y0 - y2) / denom if denom else 0.0)


def phase_between(a, b):
    """Phase (deg) between two one-per-cycle signals, from their first Fourier terms."""
    n = len(a)

    def first(xs):
        re = sum(x * math.cos(2 * math.pi * i / n) for i, x in enumerate(xs))
        im = sum(x * math.sin(2 * math.pi * i / n) for i, x in enumerate(xs))
        return math.atan2(im, re)

    d = math.degrees(first(b) - first(a)) % 360
    return min(d, 360 - d)


# Where the video references (docs/references/slice/animation-video-notes.md) show a different range
# from the sheet, the video wins (CLAUDE.md: the image wins over a written description). Ranges read
# by eye off the saved frames; the sheet's range is kept in the line so both show. The owner made
# these the standard for the jog, sprint and crouch run (bob, 2026-12-18: "Use the video ranges").
VIDEO = {
    ("Walk", "forward lean (deg)"): (10.0, 15.0, "Breakpoint jog side-on"),
    ("Run", "forward lean (deg)"): (15.0, 25.0, "Deepwoken sprint"),
    ("Run", "front thigh at peak (deg)"): (60.0, 80.0, "Deepwoken sprint, knee lift"),
    ("CrouchWalk", "forward lean (deg)"): (30.0, 45.0, "Breakpoint crouch run, TLOU2 crouch"),
    ("CrouchWalk", "hips under standing (L)"): (0.42, 0.52, "Breakpoint crouch run"),
    ("CrouchWalk", "knee in swing (deg)"): (110.0, 135.0, "Breakpoint crouch run"),
    ("CrouchWalk", "shoulder forward (deg)"): (25.0, 45.0, "Breakpoint, TLOU2: hands held in front"),
    ("CrouchWalk", "shoulder back (deg)"): (-15.0, 5.0, "Breakpoint, TLOU2: the arm never swings behind"),
    ("CrouchWalk", "elbow least (deg)"): (65.0, 95.0, "Breakpoint, TLOU2: elbows bent, hands forward"),
    ("CrouchWalk", "elbow most (deg)"): (65.0, 95.0, "Breakpoint, TLOU2: elbows bent, hands forward"),
}


class Line:
    def __init__(self, sec, name, value, lo=None, hi=None, info=False, fmt="{:.3f}"):
        self.sec, self.name, self.value, self.lo, self.hi, self.info, self.fmt = sec, name, value, lo, hi, info, fmt
        self.video = None

    @property
    def ok(self):
        if self.info or self.lo is None:
            return True
        return self.lo <= self.value <= self.hi

    def text(self):
        want = "" if self.lo is None else f"{self.fmt.format(self.lo)} to {self.fmt.format(self.hi)}"
        verdict = "INFO" if self.info else ("PASS" if self.ok else "FAIL")
        if self.video:
            lo, hi, sheet_lo, sheet_hi, source = self.video
            want = f"{self.fmt.format(lo)} to {self.fmt.format(hi)} (video: {source}; sheet {self.fmt.format(sheet_lo)} to {self.fmt.format(sheet_hi)})"
        return f"| {self.sec} | {self.name} | {self.fmt.format(self.value)} | {want} | {verdict} |"


def measure(g):
    n, cycle, speed, kind = g.n, g.cycle, g.speed, g.kind
    frames = [body_lib.body_frames(p) for p in g.poses]
    lines = []
    step_frames = n / 2

    # D1 cadence
    down = {s: [G.lowest_corner(f[s + "Foot"], s + "Foot") < G.GROUND + 0.01 for f in frames] for s in G.SIDES}
    air = [not down["Left"][i] and not down["Right"][i] for i in range(n)]
    sps, stride_l, air_share = TARGET[kind]
    lines.append(Line("D1", "steps/s", 2 / cycle, sps * 0.9, sps * 1.1, fmt="{:.2f}"))
    lines.append(Line("D1", "step (L)", speed * cycle / 2 / G.LEG, stride_l * 0.9, stride_l * 1.1, fmt="{:.2f}"))
    share = sum(air) / n
    contact_s = sum(down["Right"]) / G.FPS
    if kind == "CrouchWalk":
        lines.append(Line("D1", "airborne share", share, 0.0, 0.0, fmt="{:.2f}"))
    else:
        lines.append(Line("D1", f"airborne share (sheet {air_share:.2f})", share, info=True, fmt="{:.2f}"))
    lines.append(Line("D1", "contact per foot (s)", contact_s, info=True, fmt="{:.3f}"))

    # D2 drift and sinking
    worst_drift = 0.0
    for side in G.SIDES:
        start = None
        for i in range(n + 1):
            k = i % n
            if g.planted(side, k / n):
                toe = frames[k][side + "Foot"] @ G.TOE
                world = Vector((toe.x, toe.y, toe.z - speed * i / G.FPS))
                if start is None:
                    start = world
                worst_drift = max(worst_drift, (world - start).length)
            else:
                start = None
    lines.append(Line("D2", "planted toe drift (studs)", worst_drift, 0.0, 0.05))
    sink = min(G.lowest_corner(f[s + "Foot"], s + "Foot") for f in frames for s in G.SIDES) - G.GROUND
    lines.append(Line("D2", "lowest sole under the floor (studs)", -sink, -1.0, 0.02))

    # channels: every exported joint's Euler XYZ, the Root's translation
    channels = {}
    for j in G.JOINTS:
        eulers = []
        prev = g.poses[-1][j].to_3x3().to_euler("XYZ")
        for p in g.poses:
            prev = p[j].to_3x3().to_euler("XYZ", prev)
            eulers.append(prev)
        for a, axis in enumerate("XYZ"):
            channels[f"{j}.r{axis}"] = (unwrap([e[a] for e in eulers]), True)
    for a, axis in enumerate("XYZ"):
        channels[f"Root.p{axis}"] = ([p["Root"].translation[a] for p in g.poses], False)

    # D3 stalls
    stalls, stall_names = 0, []
    for name, (xs, is_rot) in channels.items():
        if (max(xs) - min(xs)) < (math.radians(VISIBLE) if is_rot else 0.02):
            continue
        vel = [(xs[(i + 1) % n] - xs[i - 1]) / 2 for i in range(n)]
        peak = max(abs(v) for v in vel)
        slow = [abs(v) < 0.05 * peak for v in vel]
        i = 0
        while i < n:
            if slow[i] and not slow[i - 1]:
                j = i
                while slow[j % n] and j < i + n:
                    j += 1
                before, after = vel[i - 1], vel[j % n]
                if before * after > 0:
                    stalls += 1
                    stall_names.append(name)
                    if DETAIL:
                        print(f"  stall {name} frames {i}-{j - 1} range {math.degrees(max(xs) - min(xs)):.1f}"
                              f" peak speed {math.degrees(peak):.1f}/frame")
                i = j
            i += 1
    lines.append(Line("D3", "stalls" + (f" ({', '.join(sorted(set(stall_names)))})" if stall_names else ""),
                      stalls, 0, 0, fmt="{:.0f}"))

    # D4 spikes
    worst_ratio, worst_name = 0.0, ""
    for name, (xs, is_rot) in channels.items():
        if (max(xs) - min(xs)) < (math.radians(VISIBLE) if is_rot else 0.02):
            continue
        jerk = [xs[(i + 2) % n] - 3 * xs[(i + 1) % n] + 3 * xs[i] - xs[i - 1] for i in range(n)]
        rms = math.sqrt(sum(j * j for j in jerk) / n)
        ratio = max(abs(j) for j in jerk) / rms if rms > 1e-9 else 0.0
        if DETAIL and ratio > 4:
            at = max(range(n), key=lambda i: abs(jerk[i]))
            print(f"  jerk {name} {ratio:.2f} at frame {at} range {math.degrees(max(xs) - min(xs)) if is_rot else max(xs) - min(xs):.2f}")
        if ratio > worst_ratio:
            worst_ratio, worst_name = ratio, name
    lines.append(Line("D4", f"peak jerk / RMS (worst: {worst_name})", worst_ratio, 0.0, 4.0, fmt="{:.2f}"))
    contacts = set()
    for side in G.SIDES:
        for i in range(n):
            if g.planted(side, i / n) != g.planted(side, (i - 1) / n):
                contacts.update({(i + k) % n for k in range(-2, 3)})
    worst_turn, worst_trail = 0.0, ""
    trails = {"head": "Head", "right hand": "RightHand", "left hand": "LeftHand", "right foot": "RightFoot",
              "left foot": "LeftFoot", "pelvis": "LowerTorso"}
    for label, part in trails.items():
        pts = [A.pos(frames[i % n][part]) - Vector((0, 0, speed * i / G.FPS)) for i in range(n + 2)]
        for i in range(1, n + 1):
            if i % n in contacts:
                continue
            v0, v1 = pts[i] - pts[i - 1], pts[i + 1] - pts[i]
            if v0.length * G.FPS < 0.3 or v1.length * G.FPS < 0.3:
                continue
            turn = math.degrees(v0.angle(v1))
            if DETAIL and turn > 45:
                print(f"  trail {label} frame {i % n} turns {turn:.1f}")
            if turn > worst_turn:
                worst_turn, worst_trail = turn, label
    lines.append(Line("D4", f"trail turn per frame (deg, worst: {worst_trail})", worst_turn, 0.0, 45.0,
                      fmt="{:.1f}"))

    # D5 offsets (pitch signals)
    pelvis = [pitch_of(f["LowerTorso"], down=False) for f in frames]
    chest = [pitch_of(f["UpperTorso"], down=False) for f in frames]
    head = [pitch_of(f["Head"], down=False) for f in frames]
    quarter = int(n / 4)
    lag_chest = xcorr_lag(pelvis, chest, quarter) / step_frames
    lag_head = xcorr_lag(pelvis, head, quarter) / step_frames
    lines.append(Line("D5", "chest after pelvis (steps)", lag_chest, *LAGS["chest after pelvis"]))
    lines.append(Line("D5", "head after pelvis (steps)", lag_head, *LAGS["head after pelvis"]))
    arm_lags = {}
    for side, other in (("Right", "Left"), ("Left", "Right")):
        thigh = [pitch_of(f[other + "UpperLeg"]) for f in frames]
        for label, part in (("upper arm", "UpperArm"), ("forearm", "LowerArm"), ("hand", "Hand")):
            sig = [pitch_of(f[side + part]) for f in frames]
            arm_lags.setdefault(label, []).append(xcorr_lag(thigh, sig, int(n / 2) - 1) / step_frames)
    for label in ("upper arm", "forearm", "hand"):
        lag = sum(arm_lags[label]) / 2
        lines.append(Line("D5", f"{label} after thigh (steps)", lag, *LAGS[f"{label} after thigh"]))

    # D6 twinning
    right, left = [], []
    half = n // 2
    for j in ("Hip", "Knee", "Ankle", "Shoulder", "Elbow", "Wrist"):
        for a, sign in ((0, 1), (1, -1), (2, -1)):
            rs = channels[f"Right{j}.r{'XYZ'[a]}"][0]
            ls = channels[f"Left{j}.r{'XYZ'[a]}"][0]
            mr, ml = sum(rs) / n, sum(ls) / n
            right += [x - mr for x in rs]
            left += [sign * (ls[(i + half) % n] - ml) for i in range(n)]
    num = sum(a * b for a, b in zip(right, left))
    den = math.sqrt(sum(a * a for a in right) * sum(b * b for b in left))
    lines.append(Line("D6", "left vs right correlation", num / den, 0.97, 0.995, fmt="{:.4f}"))

    # D7 amplitudes
    lt = [A.pos(f["LowerTorso"]) for f in frames]
    vals = {
        "hip bob (L)": (max(p.y for p in lt) - min(p.y for p in lt)) / G.LEG,
        "pelvis side shift (L)": (max(p.x for p in lt) - min(p.x for p in lt)) / 2 / G.LEG,
    }
    pyaw = [yaw_of(f["LowerTorso"]) for f in frames]
    cyaw = [yaw_of(f["UpperTorso"]) for f in frames]
    proll = [roll_of(f["LowerTorso"]) for f in frames]
    rel = [c - p for c, p in zip(cyaw, pyaw)]
    vals["pelvis yaw (deg)"] = (max(pyaw) - min(pyaw)) / 2
    vals["pelvis roll (deg)"] = (max(proll) - min(proll)) / 2
    vals["shoulders vs pelvis (deg)"] = (max(rel) - min(rel)) / 2
    vals["forward lean (deg)"] = sum(chest) / n
    knee = {s: [bend(f[s + "UpperLeg"], f[s + "LowerLeg"]) for f in frames] for s in G.SIDES}
    landings = {s: [i for i in range(n) if g.planted(s, i / n) and not g.planted(s, (i - 1) / n)] for s in G.SIDES}
    leaves = {s: [i for i in range(n) if g.planted(s, i / n) and not g.planted(s, (i + 1) / n)] for s in G.SIDES}
    vals["knee at contact (deg)"] = sum(knee[s][landings[s][0]] for s in G.SIDES) / 2
    vals["knee in swing (deg)"] = max(max(knee[s]) for s in G.SIDES)
    fwd, back, elbows = [], [], []
    for s in G.SIDES:
        for f in frames:
            arm = f["UpperTorso"].inverted() @ f[s + "UpperArm"]
            fwd.append(pitch_of(arm))
            elbows.append(bend(f[s + "UpperArm"], f[s + "LowerArm"]))
    vals["shoulder forward (deg)"] = max(fwd)
    vals["shoulder back (deg)"] = -min(fwd)
    vals["elbow least (deg)"] = min(elbows)
    vals["elbow most (deg)"] = max(elbows)

    def foot_tilt(f, s):
        toe_dir = -f[s + "Foot"].col[2].xyz
        return math.degrees(math.atan2(-toe_dir.y, math.hypot(toe_dir.x, toe_dir.z)))

    vals["ankle at push-off (deg)"] = sum(foot_tilt(frames[leaves[s][0]], s) for s in G.SIDES) / 2
    for name, ranges in RANGES.items():
        lo, hi = ranges[kind]
        lines.append(Line("D7", name, vals[name], lo, hi, fmt="{:.3f}" if "(L)" in name else "{:.1f}"))

    # sheet B poses
    hip_mid = [(A.pos(f["LowerTorso"] @ A.c0("LeftHip")) + A.pos(f["LowerTorso"] @ A.c0("RightHip"))) / 2
               for f in frames]
    poses = {}
    if kind != "CrouchWalk":
        r0 = landings["Right"][0]
        poses["land ahead (L)"] = (hip_mid[r0].z - A.pos(frames[r0]["RightFoot"]).z) / G.LEG  # midfoot
        stance = [i for i in range(n) if g.planted("Right", i / n)]
        low = min(stance, key=lambda i: lt[i].y)
        poses["Down (of contact)"] = (stance.index(low) + 0.5) / len(stance)
        poses["knee at Down (deg)"] = knee["Right"][low]
        leave = leaves["Right"][0]
        poses["hip behind at push (deg)"] = -pitch_of(frames[leave]["RightUpperLeg"])
        mids = []
        for i in range(n):
            if air[i] and not air[i - 1]:
                j = i
                while air[j % n] and j < i + n:
                    j += 1
                mids.append(((i + j - 1) // 2) % n)
        poses["front thigh at peak (deg)"] = sum(max(pitch_of(frames[m][s + "UpperLeg"]) for s in G.SIDES)
                                                 for m in mids) / max(len(mids), 1)
    else:
        hips = sum(h.y for h in hip_mid) / n
        poses["hips under standing (L)"] = (G.STAND_HIP_Y - hips) / G.LEG
        swing = [i for i in range(n) if not g.planted("Right", i / n)]
        ys = [A.pos(frames[i]["RightFoot"] @ A.c1("RightAnkle")).y for i in swing]
        poses["swing lift peak (of swing)"] = (ys.index(max(ys)) + 0.5) / len(swing)
        poses["least knee (deg)"] = min(min(knee[s]) for s in G.SIDES)
    for name, (lo, hi) in POSES[kind].items():
        fmt = "{:.3f}" if "(L)" in name or "of " in name else "{:.1f}"
        if name in OWNER_CALL:
            lines.append(Line("B", f"{name}, sheet {lo}-{hi}: {OWNER_CALL[name]}", poses[name], info=True, fmt=fmt))
        else:
            lines.append(Line("B", name, poses[name], lo, hi, fmt=fmt))
    lo, hi = CHEST_PHASE[kind]
    lines.append(Line("C2", "chest yaw vs pelvis yaw (deg apart)", phase_between(pyaw, cyaw), lo, hi, fmt="{:.0f}"))
    hyaw = [yaw_of(f["Head"]) for f in frames]
    lines.append(Line("C6", "head yaw off travel (deg)", max(abs(y) for y in hyaw), 0.0, 3.0, fmt="{:.1f}"))
    hp = [x - sum(head) / n for x in head]
    lines.append(Line("C6", "head nod (deg)", (max(hp) - min(hp)) / 2, 2.0, 4.0, fmt="{:.1f}"))

    # D8 centre of mass in the air
    coms = [g.com(p).y for p in g.poses]
    if any(air):
        worst_res, gs = 0.0, []
        i = 0
        while i < n:
            if air[i] and not air[i - 1]:
                run = []
                j = i
                while air[j % n] and len(run) < n:
                    run.append(j)
                    j += 1
                if len(run) >= 4:
                    ts = [k / G.FPS for k in range(len(run))]
                    ys = [coms[k % n] for k in run]
                    fit = quad_fit(ts, ys)
                    worst_res = max(worst_res, max(abs(fit(t) - y) for t, y in zip(ts, ys)))
                    gs.append(-2 * fit.a)
                i = j
            else:
                i += 1
        lines.append(Line("D8", "airborne COM off its parabola (studs)", worst_res, 0.0, 0.02))
        lines.append(Line("D8", "implied gravity (studs/s^2)", min(gs), 15, 60, fmt="{:.1f}"))
        lines.append(Line("D8", "implied gravity, highest", max(gs), 15, 60, fmt="{:.1f}"))
    else:
        lines.append(Line("D8", "airborne COM (none airborne)", 0.0, info=True, fmt="{:.0f}"))

    # D9 seam: the exported last frame is the first's sample (sample(T) = frame 0)
    last = g.sample(cycle)
    seam = max(math.degrees((last[j].to_3x3().inverted() @ g.poses[0][j].to_3x3()).to_quaternion().angle)
               for j in G.JOINTS)
    lines.append(Line("D9", "first vs last frame (deg)", seam, 0.0, 0.1, fmt="{:.3f}"))
    # the game plays the loop by Config/Clips GAIT: its speed and cycle must be this loop's
    clips = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "src", "shared", "Config",
                         "Clips.luau")
    with open(clips, encoding="utf-8") as f:
        found = re.search(r"\b" + kind + r" = table\.freeze\(\{ speed = ([\d.]+), cycle = (\d+) / 60 \}\)", f.read())
    off = 1.0 if found is None else abs(float(found.group(1)) - speed) + abs(int(found.group(2)) - n)
    lines.append(Line("A", "Config/Clips GAIT off this loop (speed, frames)", off, 0.0, 0.0, fmt="{:.1f}"))
    used = set()
    for line in lines:
        if (kind, line.name) in VIDEO:
            lo, hi, source = VIDEO[(kind, line.name)]
            line.video = (lo, hi, line.lo, line.hi, source)
            line.lo, line.hi = lo, hi
            used.add(line.name)
    unused = [name for k, name in VIDEO if k == kind and name not in used]
    assert not unused, f"VIDEO ranges that match no {kind} check (a renamed line?): {unused}"
    return lines


class quad_fit:
    def __init__(self, ts, ys):
        n = len(ts)
        sx = [sum(t ** k for t in ts) for k in range(5)]
        sy = [sum(y * t ** k for t, y in zip(ts, ys)) for k in range(3)]
        m = [[sx[4], sx[3], sx[2]], [sx[3], sx[2], sx[1]], [sx[2], sx[1], n]]
        self.a, self.b, self.c = solve3(m, [sy[2], sy[1], sy[0]])

    def __call__(self, t):
        return self.a * t * t + self.b * t + self.c


def solve3(m, v):
    def det(a):
        return (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
                + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))

    d = det(m)
    out = []
    for k in range(3):
        mk = [row[:] for row in m]
        for r in range(3):
            mk[r][k] = v[r]
        out.append(det(mk) / d)
    return out


def report(g):
    lines = measure(g)
    print(f"\n### {g.kind}: {g.n} frames, {g.cycle:.4f} s a cycle")
    print("| | check | value | range | |")
    print("|---|---|---|---|---|")
    for line in lines:
        print(line.text())
    ok = all(line.ok for line in lines)
    print(f"{g.kind}: {'all pass' if ok else 'FAILS: ' + ', '.join(l.name for l in lines if not l.ok)}")
    return ok
