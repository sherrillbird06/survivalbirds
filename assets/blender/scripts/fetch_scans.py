"""Downloads the CC0 Poly Haven scans the zone kit is sculpted from (docs/CREDITS.md lists them).

    python assets/blender/scripts/fetch_scans.py            skips files that are already there

Each lands in assets/blender/textures/source/<id>/<id>_{diff,disp,rough,nor_gl}_<res>.jpg.
"""

import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, "assets", "blender", "textures", "source")
MAPS = {"diff": "Diffuse", "disp": "Displacement", "rough": "Rough", "nor_gl": "nor_gl"}
SCANS = {
    # ground: one scan covers one 12-stud tile, so 1k is all the 1024 maps can hold
    "grass_ground": "1k",
    "withered_grass": "1k",
    "dirt": "1k",
    "brown_mud_02": "1k",
    "mud_cracked_dry_riverbed_002": "1k",
    "gravel_stones": "1k",
    "concrete_debris": "1k",
    "forest_leaves_03": "1k",
    "sand_02": "1k",
    "asphalt_02": "1k",
    # bark, and the halt's concrete, steel and planks
    "bark_willow": "1k",
    "dirty_concrete": "2k",
    "rusty_metal_02": "2k",
    "weathered_brown_planks": "2k",
}


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "scan-fetch/1.0"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        return reply.read()


def fetch(item):
    name, res = item
    folder = os.path.join(OUT, name)
    paths = {short: os.path.join(folder, f"{name}_{short}_{res}.jpg") for short in MAPS}
    if all(os.path.exists(p) for p in paths.values()):
        return f"{name}: already here"
    files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    os.makedirs(folder, exist_ok=True)
    size = 0
    for short, key in MAPS.items():
        data = get(files[key][res]["jpg"]["url"])
        assert data[:2] == b"\xff\xd8", f"{name} {short} is not a JPEG"
        with open(paths[short], "wb") as out:
            out.write(data)
        size += len(data)
    return f"{name}: {size / 1e6:.1f} MB"


if __name__ == "__main__":
    with ThreadPoolExecutor(5) as pool:
        for line in pool.map(fetch, SCANS.items()):
            print(line)
    sys.exit(0)
