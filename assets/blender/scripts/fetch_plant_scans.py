"""Downloads the CC0 leaf and grass scans the plant atlases are cut from (docs/CREDITS.md lists them).

    python assets/blender/scripts/fetch_plant_scans.py            skips files that are already there

Each lands in assets/blender/textures/source/<id>/ as color, alpha, normal (OpenGL) and rough, 2048 px.
"""

import io
import json
import os
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, "assets", "blender", "textures", "source")
HAVEN = {"color": "Diffuse", "alpha": "Alpha", "normal": "nor_gl", "rough": "Rough"}
BARK = {"diff": "Diffuse", "disp": "Displacement", "rough": "Rough"}  # as sheet_lib.scan reads them
AMBIENT = {"color": "Color", "alpha": "Opacity", "normal": "NormalGL", "rough": "Roughness"}
SCANS = {
    "nettle_plant": "polyhaven",
    "shrub_03": "polyhaven",
    "LeafSet014": "ambientcg",
    "Foliage001": "ambientcg",
    "Foliage002": "ambientcg",
    "Foliage003": "ambientcg",
    "LeafSet001": "ambientcg",
    "LeafSet004": "ambientcg",
    "LeafSet008": "ambientcg",
    "LeafSet011": "ambientcg",
    "LeafSet012": "ambientcg",
    "LeafSet013": "ambientcg",
    "LeafSet020": "ambientcg",
    "LeafSet021": "ambientcg",
    "LeafSet023": "ambientcg",
    "LeafSet024": "ambientcg",
    "pine_bark": "bark",
    "bark_willow_02": "bark",
}


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "scan-fetch/1.0"})
    with urllib.request.urlopen(request, timeout=120) as reply:
        return reply.read()


def fetch(item):
    name, site = item
    folder = os.path.join(OUT, name)
    paths = {kind: os.path.join(folder, f"{name}_{kind}{'_1k' if site == 'bark' else ''}.jpg") for kind in (BARK if site == "bark" else HAVEN)}
    if all(os.path.exists(p) for p in paths.values()):
        return f"{name}: already here"
    if site != "ambientcg":
        files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
        size, wanted = ("1k", BARK) if site == "bark" else ("2k", HAVEN)
        maps = {kind: get(files[key][size]["jpg"]["url"]) for kind, key in wanted.items()}
    else:
        pack = zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={name}_2K-JPG.zip")))
        maps = {kind: pack.read(f"{name}_2K-JPG_{key}.jpg") for kind, key in AMBIENT.items()}
    os.makedirs(folder, exist_ok=True)
    for kind, data in maps.items():
        assert data[:2] == b"\xff\xd8", f"{name} {kind} is not a JPEG"
        with open(paths[kind], "wb") as out:
            out.write(data)
    return f"{name}: {sum(map(len, maps.values())) / 1e6:.1f} MB"


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(fetch, SCANS.items()):
            print(line)
