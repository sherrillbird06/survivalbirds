"""Builds each exported clip (assets/animations/<name>.json, from build_weapon_clips.py -- . export) into
build/clips/<name>.rbxm offline, with Rojo: the same KeyframeSequence scripts/studio/build_clips.luau
makes in Studio (one Keyframe a frame, a Pose per part under its parent's, Linear easing, a parent
pose weighted 0 unless it is keyed too, each marker on the keyframe nearest its time).

    python tools/clips_to_rbxm.py [--out DIR] Body_Walk Body_Run ...

Needs rojo on PATH. Studio's execute_luau can no longer reach localhost, so this replaces the
build_clips.luau + receiver round trip for writing the .rbxm files bob uploads.
"""

import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "assets", "animations")
DST = os.path.join(ROOT, "build", "clips")

PARENT = {
    "LowerTorso": "HumanoidRootPart", "UpperTorso": "LowerTorso", "Head": "UpperTorso",
    "LeftUpperArm": "UpperTorso", "LeftLowerArm": "LeftUpperArm", "LeftHand": "LeftLowerArm",
    "RightUpperArm": "UpperTorso", "RightLowerArm": "RightUpperArm", "RightHand": "RightLowerArm",
    "LeftUpperLeg": "LowerTorso", "LeftLowerLeg": "LeftUpperLeg", "LeftFoot": "LeftLowerLeg",
    "RightUpperLeg": "LowerTorso", "RightLowerLeg": "RightUpperLeg", "RightFoot": "RightLowerLeg",
    "Handle": "RightHand", "Magazine": "Handle", "Bolt": "Handle", "Slide": "Handle", "Hammer": "Handle",
}
IDENTITY = [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]


def cframe(c):
    x, y, z, *r = c
    return {"CFrame": {"position": [x, y, z], "orientation": [r[0:3], r[3:6], r[6:9]]}}


def keyframe(frame, markers):
    poses = {}

    def get(part, weight):
        if part in poses:
            if weight == 1:
                poses[part]["properties"]["Weight"] = {"Float32": 1.0}
            return poses[part]
        node = {
            "name": part,
            "className": "Pose",
            "properties": {
                "Weight": {"Float32": float(weight)},
                "EasingStyle": {"Enum": 0},  # PoseEasingStyle.Linear
                "CFrame": cframe(IDENTITY),
            },
            "children": [],
        }
        poses[part] = node
        if part != "HumanoidRootPart":
            get(PARENT[part], 0)["children"].append(node)
        return node

    root = get("HumanoidRootPart", 0)
    for part, c in frame["poses"].items():
        get(part, 1)["properties"]["CFrame"] = cframe(c)
    children = [root] + [{"name": m, "className": "KeyframeMarker", "properties": {"Value": {"String": ""}}}
                         for m in markers]
    return {"name": "Keyframe", "className": "Keyframe", "properties": {"Time": {"Float32": frame["t"]}},
            "children": children}


PRIORITY = {"Idle": 0, "Movement": 1, "Action": 2, "Action2": 3, "Action3": 4, "Action4": 5, "Core": 1000}


def model(data):
    frames = data["frames"]
    on = {i: [] for i in range(len(frames))}
    for name, t in data["markers"]:
        best = min(range(len(frames)), key=lambda i: abs(frames[i]["t"] - t))
        on[best].append(name)
    return {
        "className": "KeyframeSequence",
        "properties": {
            "Loop": {"Bool": data.get("loop") is True},
            "Priority": {"Enum": PRIORITY[data.get("priority") or "Action2"]},
        },
        "children": [keyframe(f, on[i]) for i, f in enumerate(frames)],
    }


def build(name, work, dst):
    with open(os.path.join(SRC, name + ".json"), encoding="utf-8") as f:
        data = json.load(f)
    path = os.path.join(work, name + ".model.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(model(data), f)
    project = os.path.join(work, name + ".project.json")
    with open(project, "w", encoding="utf-8") as f:
        json.dump({"name": name, "tree": {"$path": name + ".model.json"}}, f)
    out = os.path.join(dst, name + ".rbxm")
    subprocess.run(["rojo", "build", project, "-o", out], check=True, capture_output=True)
    print(f"{name}: {len(data['frames'])} keyframes, ends {data['frames'][-1]['t']} -> {out}")


def main():
    args = sys.argv[1:]
    dst = DST
    if args[:1] == ["--out"]:
        dst, args = os.path.abspath(args[1]), args[2:]
    os.makedirs(dst, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        for name in args:
            build(name, work, dst)


if __name__ == "__main__":
    main()
