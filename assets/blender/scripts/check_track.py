"""Measures the finished track as a train meets it: gauge, rail height, ends that join, a clear way.

    blender -b --factory-startup --python-exit-code 1 --python assets/blender/scripts/check_track.py

Reads the game meshes in Zone_Halt_Track.blend. Fails when a wheel would leave the rail by eye.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
import sheet_lib as S
from build_halt import GAUGE, RAIL_HEAD

SEGMENT, CAR = 20.0, 9.5
SINK, SWAY, FLANGE = 0.05, 0.03, 0.12  # the most a rail may dip or stray; how far a wheel's rim hangs inside it


def samples(obj, step=0.02):
    """Points all over the mesh, close enough to catch a stone's corner."""
    me = obj.data
    me.calc_loop_triangles()
    co = np.array([v.co[:] for v in me.vertices])
    tri = co[np.array([t.vertices[:] for t in me.loop_triangles])]
    near = (tri[..., 2].max(axis=1) > RAIL_HEAD - 0.25) & (np.abs(tri[..., 1]).min(axis=1) < CAR / 2)
    out = [co]
    for a, b, c in tri[near]:
        n = int(np.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / step))
        n = min(n, 500)
        u, v = np.meshgrid(np.arange(n + 1) / n, np.arange(n + 1) / n)
        keep = u + v <= 1
        out.append(a + u[keep][:, None] * (b - a) + v[keep][:, None] * (c - a))
    return np.concatenate(out)


def main():
    with bpy.data.libraries.load(os.path.join(S.ROOT, "assets", "blender", "Zone_Halt_Track.blend")) as (source, into):
        into.objects = [n for n in source.objects if n.startswith("Halt_Track")]
    bad = []
    for obj in into.objects:
        p = samples(obj)
        say = [obj.name]
        for side in (-1, 1):
            head = p[(np.abs(p[:, 1] * side - GAUGE / 2 - 0.125) < 0.2) & (p[:, 2] > RAIL_HEAD - 0.16)]
            ends = head[:, 0].min(), head[:, 0].max()
            bins = np.floor((head[:, 0] + SEGMENT / 2) / 0.5).astype(int)
            top = np.array([head[bins == i, 2].max() for i in range(40)])
            inner = np.array([(head[bins == i, 1] * side).min() for i in range(40)])
            say.append(f"rail {side:+d}: ends {ends[0]:.3f} to {ends[1]:.3f}, head {top.min():.3f} to {top.max():.3f}, inner face {inner.min():.3f} to {inner.max():.3f}")
            over = max(-ends[0], ends[1]) - SEGMENT / 2, SEGMENT / 2 - min(-ends[0], ends[1])
            if over[0] > 0.005 or over[1] > 0.05:
                bad.append(f"{obj.name}: rail {side:+d} runs {over[0]:.3f} past the joint, or stops {over[1]:.3f} short")
            if np.abs(top - RAIL_HEAD).max() > SINK:
                bad.append(f"{obj.name}: rail {side:+d} is {np.abs(top - RAIL_HEAD).max():.3f} off its height")
            if np.abs(inner - GAUGE / 2).max() > SWAY:
                bad.append(f"{obj.name}: rail {side:+d} strays {np.abs(inner - GAUGE / 2).max():.3f}")
        wide = np.abs(p[:, 1])
        over = p[(wide < CAR / 2) & (p[:, 2] > RAIL_HEAD + 0.03)]
        rim = p[(wide > GAUGE / 2 - 0.25) & (wide < GAUGE / 2 - SWAY - 0.01) & (p[:, 2] > RAIL_HEAD - FLANGE)]
        say.append(f"in the car's way {len(over)}, in the wheel rims' way {len(rim)}")
        if len(over) or len(rim):
            bad.append(f"{obj.name}: something stands in the way")
        print(*say, sep="\n    ")
    print("TRACK", "FAILED\n" + "\n".join(bad) if bad else f"OK: {len(into.objects)} pieces, gauge {GAUGE}")
    assert into.objects and not bad


main()
