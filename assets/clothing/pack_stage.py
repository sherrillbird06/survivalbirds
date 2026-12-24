"""Packs a garment's staging data into a throwaway place, so it can be judged in Studio before import.

    python assets/clothing/pack_stage.py <repo> <work dir> <out.rbxl> <rojo.exe>

Meshes, poses and maps (from export_garment.py) go in as StringValues under ServerStorage.GarmentData,
zstd then base64, cut into pieces; scripts/studio/stage_garment.luau puts them back together.
"""

import base64
import json
import os
import shutil
import subprocess
import sys
from compression import zstd

import numpy as np

REPO, WORK, OUT, ROJO = (os.path.abspath(a) for a in sys.argv[1:5])
CHUNK = 180_000
KEEP = {"Color": 4, "Normal": 3, "Roughness": 1, "Metalness": 1}  # channels worth storing


def main():
    stage, data = os.path.join(WORK, "stage"), os.path.join(WORK, "stage_data")
    shutil.rmtree(data, ignore_errors=True)
    total = 0
    for name in sorted(os.listdir(stage)):
        stem, kind = os.path.splitext(name)
        raw = open(os.path.join(stage, name), "rb").read()
        if kind == ".b64":
            image = np.frombuffer(base64.b64decode(raw), np.uint8).reshape(-1, 4)
            raw = image[:, : KEEP[stem.rsplit("_", 1)[1]]].T.tobytes()  # one plane after another
        elif kind != ".json":
            continue
        text = base64.b64encode(zstd.compress(raw, 12)).decode()
        total += len(text)
        folder = os.path.join(data, stem.replace("@", "_").replace(".", "_"))
        os.makedirs(folder)
        for i in range(0, len(text), CHUNK):
            open(os.path.join(folder, f"{i // CHUNK + 1:03d}.txt"), "w", newline="").write(text[i:i + CHUNK])
    scripts = os.path.join(data, "Scripts")  # modules: require(game.ServerStorage.GarmentData.Scripts.stage_garment)
    os.makedirs(scripts)
    for name in ("stage_look", "stage_garment"):
        shutil.copy(os.path.join(REPO, "scripts", "studio", name + ".luau"), scripts)
    project = json.load(open(os.path.join(REPO, "default.project.json"), encoding="utf-8"))

    def absolute(node):
        for key, value in node.items():
            if key == "$path":
                path = value["optional"] if isinstance(value, dict) else value
                path = os.path.join(REPO, path)
                node[key] = {"optional": path} if isinstance(value, dict) else path
            elif isinstance(value, dict):
                absolute(value)

    absolute(project["tree"])
    project["tree"]["ServerStorage"] = {"$className": "ServerStorage", "GarmentData": {"$path": data}}
    path = os.path.join(WORK, "stage.project.json")
    json.dump(project, open(path, "w", encoding="utf-8"))
    subprocess.run([ROJO, "build", path, "-o", OUT], check=True)
    print(f"packed {total / 1e6:.1f} MB into {OUT}")


main()
