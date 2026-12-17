"""Logs for the v2 log house: the seeded per-log table (SHEET: LOG TERRACE HOUSE, LOGS) and each
log's mesh (lofted irregular rings, taper, bend, cracks as real grooves).

Pure Python (math + random) so the table can be printed and tested outside Blender.

Axes: Blender, Z up, 1 unit = 1 stud. A wall is described by an origin, an along-axis `u`
(unit vector the logs run along) and an outward normal `n`; log axes sit one radius behind the
wall face so the log's outer surface touches the face plane.
"""

import math
import random

# atlas layout (SHEET: LOG TERRACE HOUSE, TEXTURES): 16 strips of 256 px in a 4096 map.
ATLAS = 4096
STRIP_PX = 256
SIDE_PX = 3584  # u range for log sides: 28 studs at 128 px/stud; the rest holds end-grain tiles
PX_PER_STUD = 128.0
STRIPS = {
    "clean": [0, 1, 2, 3, 4, 5],
    "wet": [6, 7, 8],
    "sheltered": [9, 10, 11],
    "sill": [12, 13],
    "rot": [14, 15],
}
# where the streak sits in a "sill" strip (studs from the strip's start)
SILL_STREAK_AT = 14.0
ARC = math.radians(115.0)  # each ring covers -115..+115 degrees round the outward normal


def end_tile(i):
    """(u0, v0, size) of end-grain tile i in atlas UV units (0-1). 32 tiles of 256 px."""
    col, row = divmod(i % 32, 16)
    u0 = (SIDE_PX + col * STRIP_PX) / ATLAS
    v0 = row * STRIP_PX / ATLAS
    return u0, v0, STRIP_PX / ATLAS


def course_heights(rng, z0, top, d_bottom, d_top, pitch_ratio=0.8):
    """Diameters and axis heights for a stack of round logs from z0 (bottom of the first log) to
    about `top`. Diameters shrink from d_bottom to d_top with +-0.04 jitter; the visible pitch is
    pitch_ratio x diameter (the upper log sits in a groove cut in its underside)."""
    est = max(2, round((top - z0) / (pitch_ratio * (d_bottom + d_top) / 2)))
    ds = []
    for k in range(est):
        f = k / max(1, est - 1)
        ds.append(d_bottom + (d_top - d_bottom) * f + rng.uniform(-0.12, 0.12))
    zs = []
    z = z0 + ds[0] / 2
    for k, d in enumerate(ds):
        if k:
            z += pitch_ratio * (ds[k - 1] + d) / 2
        zs.append(z)
    # stretch the stack so the top log's upper edge lands on `top`
    span = zs[-1] + ds[-1] / 2 - z0
    s = (top - z0) / span
    zs = [z0 + (z - z0) * s for z in zs]
    return ds, zs, s


def log_table(seed, wall, courses, spans, strip_of):
    """One row per log piece.

    courses: [(course_index, axis_z, diameter)]
    spans:   fn(course_index, axis_z, diameter) -> [(u0, u1, cap0, cap1)] pieces along the wall
    strip_of: fn(row) -> (strip_kind, strip_offset_studs or None)
    """
    rng = random.Random(seed)
    rows = []
    for k, z, d in courses:
        for p, (u0, u1, cap0, cap1) in enumerate(spans(k, z, d)):
            length = u1 - u0
            row = {
                "id": f"{wall}{k:02d}{'abcdefg'[p]}",
                "wall": wall,
                "course": k,
                "z": round(z, 3),
                "u0": round(u0, 3),
                "u1": round(u1, 3),
                "len": round(length, 3),
                "d": round(d, 3),
                # taper about 0.03 studs per 10 studs (1 cm/m); butt end alternates by course
                "taper": round(rng.uniform(0.06, 0.12) * length / 10.0, 4),
                "butt": 0 if k % 2 == 0 else 1,
                "bend": round(rng.uniform(0.06, 0.18), 3),
                "bend_dir": round(rng.uniform(-0.6, 0.6), 3),  # radians off the outward normal, toward up
                "bend_phase": round(rng.uniform(0.35, 0.65), 3),
                "twist": round(rng.uniform(0.2, 1.1) * rng.choice((-1, 1)), 3),
                "noise": round(rng.uniform(0.05, 0.1), 3),
                "noise_seed": rng.randrange(1 << 30),
                "sag": 0.0,
                "cap0": cap0,
                "cap1": cap1,
                "end_tiles": (rng.randrange(32), rng.randrange(32)),
            }
            n_cracks = rng.choice((2, 2, 3, 4)) if length > 1.2 else rng.choice((0, 1, 1))
            cracks = []
            slots = list(range(2, 9))  # base-angle intervals on the front of the log
            rng.shuffle(slots)
            for c in range(n_cracks):
                frac = rng.uniform(0.3, 0.8)
                start = rng.uniform(0.0, 1.0 - frac)
                cracks.append({
                    "slot": slots[c],
                    "start": round(start, 3),
                    "len": round(frac, 3),
                    "width": round(rng.uniform(0.03, 0.06), 3),
                    "depth": round(rng.uniform(0.03, 0.07), 3),
                    "wobble": round(rng.uniform(-0.3, 0.3), 3),
                })
            row["cracks"] = cracks
            kind, offset = strip_of(row)
            row["strip_kind"] = kind
            row["strip"] = rng.choice(STRIPS[kind])
            row["strip_off"] = round(offset if offset is not None else rng.uniform(0.0, max(0.0, 28.0 - length)), 3)
            row["flip"] = offset is None and rng.random() < 0.5
            rows.append(row)
    return rows


def print_table(rows):
    head = ("id", "z", "u0", "u1", "d", "taper", "bend", "twist", "noise", "cracks", "strip", "off", "flip")
    print("LOG_TABLE " + " | ".join(head))
    for r in rows:
        cr = ";".join(f"s{c['slot']}@{c['start']:.2f}+{c['len']:.2f}w{c['width']:.3f}" for c in r["cracks"]) or "-"
        print("LOG_TABLE " + " | ".join(str(x) for x in (
            r["id"], r["z"], r["u0"], r["u1"], r["d"], r["taper"], r["bend"], r["twist"], r["noise"], cr,
            f"{r['strip_kind']}{r['strip']}", r["strip_off"], int(r["flip"]))))


def _noise_fn(seed, amp):
    """Smooth periodic-in-angle radius noise, also varying along the log (t 0..1)."""
    rng = random.Random(seed)
    terms = []
    for k in range(2, 7):
        terms.append((k, rng.uniform(0, 6.283), rng.uniform(0.4, 1.0) / k ** 0.7, rng.uniform(0.5, 2.5), rng.uniform(0, 6.283)))
    norm = sum(t[2] for t in terms)

    def f(theta, t):
        s = 0.0
        for k, ph, a, wt, pt in terms:
            s += a * math.sin(k * theta + ph + 0.8 * math.sin(wt * t * 6.283 + pt))
        return amp * s / norm

    return f


def log_mesh(row, origin, u_axis, n_axis, rings_per_stud=2.0, base_segments=11, end_arc=ARC):
    """Vertices, faces, uvs (per face corner) and per-face material slot for one log piece.

    Returns dict(v=[(x,y,z)], f=[(i,...)], uv=[[(u,v),...] per face], mat=[0 side, 1 end])."""
    ox, oy, oz = origin
    ux, uy, uz = u_axis
    nx, ny, nz = n_axis
    zx, zy, zz = 0.0, 0.0, 1.0
    L = row["len"]
    r0 = row["d"] / 2
    noise = _noise_fn(row["noise_seed"], row["noise"])
    n_rings = max(3, int(math.ceil(L * rings_per_stud)) + 1)
    seg_ang = 2 * end_arc / base_segments
    # angle list: base angles plus 3 per crack (left lip, groove bottom, right lip)
    cracks = row["cracks"]

    def angles_at(t):
        out = [(-end_arc + i * seg_ang, None) for i in range(base_segments + 1)]
        for ci, c in enumerate(cracks):
            mid = -end_arc + (c["slot"] + 0.5 + 0.25 * c["wobble"] * math.sin(t * 9.0 + ci)) * seg_ang
            half = (c["width"] / 2) / r0
            out += [(mid - half, (ci, 0)), (mid, (ci, 1)), (mid + half, (ci, 2))]
        out.sort(key=lambda a: a[0])
        return out

    verts, faces, uvs, mats = [], [], [], []
    ring_idx = []
    strip_v0 = row["strip"] * STRIP_PX / ATLAS
    strip_h = STRIP_PX / ATLAS
    arc_len_full = 2 * end_arc * (r0 + 0.05)
    for j in range(n_rings):
        t = j / (n_rings - 1)
        s = t * L
        # taper: radius shrinks toward the top end
        tt = t if row["butt"] == 0 else 1 - t
        r = r0 - row["taper"] * tt + row["taper"] / 2
        # bend: a bow in the outward/up plane, peak at bend_phase
        ph = row["bend_phase"]
        tw = t / (2 * ph) if t < ph else 0.5 + (t - ph) / (2 * (1 - ph))  # peak of the bow at bend_phase
        bow = row["bend"] * math.sin(math.pi * tw)
        bd = row["bend_dir"]
        cn = bow * math.cos(bd)  # + is out of the wall
        cz = bow * math.sin(bd) * 0.6 - row.get("sag", 0.0) * math.sin(math.pi * t)
        cx = ox + ux * (row["u0"] + s) + nx * (-r0 + cn)
        cy = oy + uy * (row["u0"] + s) + ny * (-r0 + cn)
        czz = oz + row["z"] + cz
        twist = row["twist"] * t
        ring = []
        for a, tag in angles_at(t):
            rr = r * (1 + noise(a + twist, t))
            if tag is not None:
                ci, part = tag
                c = cracks[ci]
                lo, hi = c["start"], c["start"] + c["len"]
                if lo <= t <= hi:
                    e = math.sin(math.pi * (t - lo) / (hi - lo)) ** 0.6
                    if part == 1:
                        rr -= c["depth"] * e
            # point on the ring: outward n at a=0, up at a=+90
            ca, sa = math.cos(a), math.sin(a)
            px = cx + nx * rr * ca + zx * rr * sa
            py = cy + ny * rr * ca + zy * rr * sa
            pz = czz + nz * rr * ca + zz * rr * sa
            verts.append((px, py, pz))
            ring.append((len(verts) - 1, a))
        ring_idx.append(ring)
    # side faces
    off = row["strip_off"]
    for j in range(n_rings - 1):
        ra, rb = ring_idx[j], ring_idx[j + 1]
        ta, tb = j / (n_rings - 1), (j + 1) / (n_rings - 1)
        for i in range(len(ra) - 1):
            a0, a1 = ra[i], ra[i + 1]
            b0, b1 = rb[i], rb[i + 1]
            faces.append((a0[0], b0[0], b1[0], a1[0]))

            def uvp(t, ang):
                s = t * L
                if row["flip"]:
                    s = L - s
                u = (off + s) * PX_PER_STUD / ATLAS
                v = strip_v0 + strip_h * ((ang + end_arc) / (2 * end_arc))
                return (u, v)

            uvs.append([uvp(ta, a0[1]), uvp(tb, b0[1]), uvp(tb, b1[1]), uvp(ta, a1[1])])
            mats.append(0)
    # end caps: a fan from the axis point, slightly off square
    for end, j in ((0, 0), (1, n_rings - 1)):
        if not row["cap0" if end == 0 else "cap1"]:
            continue
        ring = ring_idx[j]
        cxs = sum(verts[i][0] for i, _ in ring) / len(ring)
        cys = sum(verts[i][1] for i, _ in ring) / len(ring)
        czs = sum(verts[i][2] for i, _ in ring) / len(ring)
        # pull the centre back a touch so the saw cut is not a flat disc (off square, checked end)
        back = 0.04 if end == 1 else -0.04
        verts.append((cxs + ux * back, cys + uy * back, czs))
        c = len(verts) - 1
        tu, tv, ts = end_tile(row["end_tiles"][end])
        for i in range(len(ring) - 1):
            a0, a1 = ring[i][0], ring[i + 1][0]
            f = (c, a1, a0) if end == 0 else (c, a0, a1)
            faces.append(f)

            def puv(idx):
                x, y, z = verts[idx]
                du = (x - cxs) * nx + (y - cys) * ny
                dv = z - czs
                return (tu + ts * (0.5 + du / (2.2 * r0)), tv + ts * (0.5 + dv / (2.2 * r0)))

            uvs.append([(tu + ts * 0.5, tv + ts * 0.5)] + [puv(k) for k in f[1:]])
            mats.append(1)
    # faces were wound for u x up == n; flip them where the wall's axes are the other hand
    cx_, cy_, cz_ = uy * zz - uz * zy, uz * zx - ux * zz, ux * zy - uy * zx
    if cx_ * nx + cy_ * ny + cz_ * nz < 0:
        faces = [tuple(reversed(f)) for f in faces]
        uvs = [list(reversed(u)) for u in uvs]
    return {"v": verts, "f": faces, "uv": uvs, "mat": mats}
