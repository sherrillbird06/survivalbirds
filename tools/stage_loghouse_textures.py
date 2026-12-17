"""Packs the v2 log house's texture sets for Studio staging (scripts/studio/stage_loghouse_v2.luau).

EditableImage is capped at 1024 px, so each map is resized to at most 1024 and written as raw RGBA,
base64, beside a copy of the export's JSON meshes. Staging only: the shipped upload uses the full
maps. Usage:
    python tools/stage_loghouse_textures.py <out_dir>
then serve <out_dir> on 127.0.0.1:8770.
"""

import base64
import os
import shutil
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "assets", "blender", "textures", "loghouse_v2")
JSON = os.path.join(ROOT, "assets", "export", "loghouse_v2", "json")
SETS = ["LH_Logs", "LH_Roof", "LH_Trim", "LH_Plinth", "LH_Glass", "LH_Metal"]
CAP = 1024


def pack(src, dst):
    im = Image.open(src).convert("RGBA")
    if im.width > CAP:
        im = im.resize((CAP, CAP), Image.LANCZOS)
    with open(dst, "wb") as fh:
        fh.write(base64.b64encode(im.tobytes()))
    return im.width


def main(out):
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(JSON):
        shutil.copy(os.path.join(JSON, f), os.path.join(out, f))
    for s in SETS:
        for kind in ("color", "normal", "rough"):
            src = os.path.join(TEX, f"{s}_{kind}.png")
            px = pack(src, os.path.join(out, f"{s}_{kind}.b64"))
            print(s, kind, px)


if __name__ == "__main__":
    main(sys.argv[1])
