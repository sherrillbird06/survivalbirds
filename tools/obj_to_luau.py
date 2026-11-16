"""OBJ + MTL -> a Luau data module of meshes, one per material, for Util/MeshKit to build at
runtime with EditableMesh (no upload needed).

    python tools/obj_to_luau.py <in.obj> <out.luau> [--cell 0.004] [--skip name,name] [--anchor objname]

Faces are triangulated; vertices are merged on a grid of `--cell` (model units) per material, so
small detail survives and tiny slivers collapse; positions are stored as int16 within the model's
bounding box and triangles as uint16 indices, base64 in the module. `--skip` drops objects by
name prefix (the watch's printed needle, which the game draws live). `--anchor` records the centre
of the named objects (prefix) so the game can line the model up by it.
"""
import argparse, base64, struct, math, os, re

def load_mtl(path):
    mats = {}
    cur = None
    if not os.path.exists(path):
        return mats
    for line in open(path, encoding="utf-8", errors="ignore"):
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "newmtl":
            cur = parts[1]
            mats[cur] = {"kd": (0.5, 0.5, 0.5), "d": 1.0, "ns": 10.0}
        elif cur and parts[0] == "Kd":
            mats[cur]["kd"] = tuple(float(x) for x in parts[1:4])
        elif cur and parts[0] == "d":
            mats[cur]["d"] = float(parts[1])
        elif cur and parts[0] == "Ns":
            mats[cur]["ns"] = float(parts[1])
    return mats

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("obj"); ap.add_argument("out")
    ap.add_argument("--cell", type=float, default=0.004)
    ap.add_argument("--skip", default="")
    ap.add_argument("--anchor", default="")
    a = ap.parse_args()
    skips = [s for s in a.skip.split(",") if s]
    anchors = [s for s in a.anchor.split(",") if s]
    mtl_path = None
    verts = []
    groups = {}  # material -> list of tris (global vertex indices)
    obj = ""; mat = "default"
    anchor_pts = []
    for line in open(a.obj, encoding="utf-8", errors="ignore"):
        if line.startswith("v "):
            _, x, y, z = line.split()[:4]
            verts.append((float(x), float(y), float(z)))
        elif line.startswith("f "):
            if any(obj.startswith(s) for s in skips):
                continue
            idx = [int(p.split("/")[0]) for p in line.split()[1:]]
            idx = [i - 1 if i > 0 else len(verts) + i for i in idx]
            tris = groups.setdefault(mat, [])
            for k in range(1, len(idx) - 1):
                tris.append((idx[0], idx[k], idx[k + 1]))
            if any(obj.startswith(s) for s in anchors):
                anchor_pts.extend(verts[i] for i in idx)
        elif line.startswith("o "):
            obj = line[2:].strip()
        elif line.startswith("usemtl"):
            mat = line.split()[1]
        elif line.startswith("mtllib"):
            mtl_path = os.path.join(os.path.dirname(a.obj), line.split(None, 1)[1].strip())
    mats = load_mtl(mtl_path) if mtl_path else {}
    used = [i for tris in groups.values() for t in tris for i in t]
    lo = [min(verts[i][k] for i in used) for k in range(3)]
    hi = [max(verts[i][k] for i in used) for k in range(3)]
    span = [max(1e-6, hi[k] - lo[k]) for k in range(3)]

    def q(v):
        return tuple(int(round((v[k] - lo[k]) / span[k] * 65534)) - 32767 for k in range(3))

    out_groups = []
    total = 0
    for name, tris in groups.items():
        cell = a.cell
        remap = {}
        positions = []
        sums = []
        new_tris = set()
        for t in tris:
            ids = []
            for i in t:
                v = verts[i]
                key = (math.floor(v[0] / cell), math.floor(v[1] / cell), math.floor(v[2] / cell))
                j = remap.get(key)
                if j is None:
                    j = len(positions); remap[key] = j
                    positions.append(list(v)); sums.append(1)
                else:
                    p = positions[j]; n = sums[j]
                    positions[j] = [(p[k] * n + v[k]) / (n + 1) for k in range(3)]; sums[j] = n + 1
                ids.append(j)
            if len(set(ids)) == 3:
                key = tuple(ids)
                rot = min(key[i:] + key[:i] for i in range(3))
                new_tris.add(rot)
        if not new_tris:
            continue
        tri_list = sorted(new_tris)
        if len(positions) > 65000:
            raise SystemExit(f"{name}: {len(positions)} vertices, raise --cell")
        vb = b"".join(struct.pack("<hhh", *q(p)) for p in positions)
        tb = b"".join(struct.pack("<HHH", *t) for t in tri_list)
        m = mats.get(name, {"kd": (0.5, 0.5, 0.5), "d": 1.0, "ns": 10.0})
        # MTL colours are linear; the game wants sRGB
        srgb = [min(1.0, max(0.0, c)) ** (1 / 2.2) for c in m["kd"]]
        out_groups.append((name, srgb, 1 - m["d"], m["ns"], len(positions), len(tri_list), base64.b64encode(vb).decode(), base64.b64encode(tb).decode()))
        total += len(tri_list)
    anchor = None
    if anchor_pts:
        anchor = [sum(p[k] for p in anchor_pts) / len(anchor_pts) for k in range(3)]
    base = os.path.splitext(os.path.basename(a.obj))[0]
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("--!strict\n")
        f.write(f"-- {base}: generated by tools/obj_to_luau.py from the owner's OBJ/MTL; built by Util/MeshKit.\n")
        f.write(f"-- {total} triangles in {len(out_groups)} materials. Units are the source's (metres).\n")
        f.write("return {\n")
        f.write(f'\tname = "{base}",\n')
        f.write(f"\tmin = Vector3.new({lo[0]!r}, {lo[1]!r}, {lo[2]!r}),\n")
        f.write(f"\tspan = Vector3.new({span[0]!r}, {span[1]!r}, {span[2]!r}),\n")
        if anchor:
            f.write(f"\tanchor = Vector3.new({anchor[0]!r}, {anchor[1]!r}, {anchor[2]!r}),\n")
        f.write("\tgroups = {\n")
        for name, srgb, transp, ns, nv, nt, vb, tb in out_groups:
            f.write("\t\t{\n")
            f.write(f'\t\t\tmaterial = "{name}",\n')
            f.write(f"\t\t\tcolor = Color3.new({srgb[0]:.4f}, {srgb[1]:.4f}, {srgb[2]:.4f}),\n")
            f.write(f"\t\t\ttransparency = {transp:.3f},\n")
            f.write(f"\t\t\tshine = {ns:.1f},\n")
            f.write(f"\t\t\tvertices = {nv},\n\t\t\ttriangles = {nt},\n")
            f.write(f'\t\t\tpositions = "{vb}",\n')
            f.write(f'\t\t\tindices = "{tb}",\n')
            f.write("\t\t},\n")
        f.write("\t},\n}\n")
    print(f"{base}: {total} tris, {len(out_groups)} groups, {os.path.getsize(a.out)//1024} KB")

main()
