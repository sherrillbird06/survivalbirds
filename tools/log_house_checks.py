"""Checks for the v2 log house test piece (SHEET: BLENDER BUILD QUALITY C3-C4).

    python tools/log_house_checks.py [round_label] [whole]

Reads assets/blender/previews/loghouse_v2/C1..C5.png and C1_mask_surround.png, and the Tomsk photo.
Writes the comparison sheets (photo crop left, render right) and C1_overlay.png (photo and render
at 50%) to assets/blender/previews/loghouse_v2/, and prints C4's four numbers:
    wall region mean colour Delta E 2000 (pass <= 15)
    wall luminance SD ratio render/photo (pass 0.7-1.4)
    Sobel edge density ratio render/photo (pass 0.6-1.5)
    outline IoU of the carved surround's silhouette (pass >= 0.8). The test piece is one corner of
    the house, so the house outline the sheet names is measured on the part both images share: the
    window surround.
"""

import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREV = os.path.join(ROOT, "assets", "blender", "previews", "loghouse_v2")
# the whole house (Part 2): python tools/log_house_checks.py <label> whole
if len(sys.argv) > 2 and sys.argv[2] == "whole":
    PREV = os.path.join(ROOT, "assets", "blender", "previews", "loghouse_v2_whole")
PHOTO = os.path.join(ROOT, "docs", "references", "suburbs", "4-two-storey-log-row-tomsk.jpg")

# photo regions (pixels in the 1280 x 853 photo)
# Log wall boxes. The test piece's window sits 1.41 studs from the corner (the photo's ~4), so the
# same pixel box lands on different things; each box is logs only, beside the window's right side:
# photo (712,455)-(770,700); render = 3D x 7.6-8.6, z 4.6-9.8 on the front face, projected with
# the fitted C1 camera (render/c1_fit.txt).
WALL = (712, 455, 770, 700)
WALL_RENDER = (708, 462, 733, 630)
if len(sys.argv) > 2 and sys.argv[2] == "whole":
    # whole-house C1 frames the house wider; that box lands on the front door. Logs only, left of the
    # ground-floor window, between the downpipe and the surround
    WALL_RENDER = (486, 440, 512, 640)
SURROUND_BOX = (492, 318, 708, 738)  # the ground-floor window's surround
CROPS = {                            # the photo crop shown beside each render
    "C1": (0, 0, 1280, 853),
    "C2": (360, 230, 780, 800),
    "C3": (300, 200, 800, 800),
    "C4": (380, 440, 580, 780),
    "C5": (495, 318, 708, 740),
}


def load(path):
    return np.asarray(Image.open(path).convert("RGB"), np.float32) / 255.0


def srgb_to_lab(c):
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def delta_e2000(l1, l2):
    L1, a1, b1 = l1
    L2, a2, b2 = l2
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = a1 * (1 + G), a2 * (1 + G)
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1 = np.degrees(np.arctan2(b1, a1p)) % 360
    h2 = np.degrees(np.arctan2(b2, a2p)) % 360
    dL, dC = L2 - L1, C2p - C1p
    dh = h2 - h1
    dh = dh - 360 if dh > 180 else (dh + 360 if dh < -180 else dh)
    dH = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lb, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hb = (h1 + h2) / 2 if abs(h1 - h2) <= 180 else (h1 + h2 + 360) / 2
    Tt = 1 - 0.17 * np.cos(np.radians(hb - 30)) + 0.24 * np.cos(np.radians(2 * hb)) + 0.32 * np.cos(np.radians(3 * hb + 6)) - 0.2 * np.cos(np.radians(4 * hb - 63))
    Sl = 1 + 0.015 * (Lb - 50) ** 2 / np.sqrt(20 + (Lb - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * Tt
    Rt = -2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7)) * np.sin(np.radians(60 * np.exp(-(((hb - 275) / 25) ** 2))))
    return float(np.sqrt((dL / Sl) ** 2 + (dC / Sc) ** 2 + (dH / Sh) ** 2 + Rt * (dC / Sc) * (dH / Sh)))


def lum(c):
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def sobel_density(c, thr=0.12):
    y = lum(c)
    gx = (np.roll(y, -1, 1) - np.roll(y, 1, 1))[1:-1, 1:-1]
    gy = (np.roll(y, -1, 0) - np.roll(y, 1, 0))[1:-1, 1:-1]
    return float((np.hypot(gx, gy) > thr).mean())


def fill_holes(mask):
    """Everything not reachable from the border through ~mask is inside the silhouette."""
    free = ~mask
    reach = np.zeros_like(mask)
    reach[0, :], reach[-1, :], reach[:, 0], reach[:, -1] = free[0, :], free[-1, :], free[:, 0], free[:, -1]
    while True:
        g = reach.copy()
        g[1:] |= reach[:-1]
        g[:-1] |= reach[1:]
        g[:, 1:] |= reach[:, :-1]
        g[:, :-1] |= reach[:, 1:]
        g &= free
        if (g == reach).all():
            return ~reach
        reach = g


def surround_mask_photo(photo):
    x0, y0, x1, y1 = SURROUND_BOX
    c = photo[y0:y1, x0:x1]
    bright = lum(c) > 0.42  # cream paint and the snow lying on it; logs sit under 0.25
    m = np.zeros(photo.shape[:2], bool)
    m[y0:y1, x0:x1] = fill_holes(bright)
    return m


def surround_mask_render():
    a = np.asarray(Image.open(os.path.join(PREV, "C1_mask_surround.png")).convert("RGBA"), np.float32)[..., 3] / 255.0
    m = a > 0.5
    x0, y0, x1, y1 = SURROUND_BOX
    out = np.zeros_like(m)
    pad = 30
    out[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = fill_holes(m[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad])
    return out


def region(c, box):
    x0, y0, x1, y1 = box
    return c[y0:y1, x0:x1]


def c4(photo, render):
    pw, rw = region(photo, WALL), region(render, WALL_RENDER)
    de = delta_e2000(srgb_to_lab(pw.reshape(-1, 3).mean(0)), srgb_to_lab(rw.reshape(-1, 3).mean(0)))
    sd = float(lum(rw).std() / max(1e-6, lum(pw).std()))
    ed = sobel_density(rw) / max(1e-6, sobel_density(pw))
    mp, mr = surround_mask_photo(photo), surround_mask_render()
    iou = float((mp & mr).sum() / max(1, (mp | mr).sum()))
    vis = np.zeros(photo.shape, np.float32)
    vis[..., 0] = mp
    vis[..., 1] = mr
    Image.fromarray((vis * 255).astype(np.uint8)).save(os.path.join(PREV, "C1_outline_iou.png"))
    return {
        "deltaE2000_wall": round(de, 2), "deltaE_pass": de <= 15,
        "lum_sd_ratio": round(sd, 3), "lum_sd_pass": 0.7 <= sd <= 1.4,
        "edge_density_ratio": round(ed, 3), "edge_pass": 0.6 <= ed <= 1.5,
        "outline_iou_surround": round(iou, 3), "iou_pass": iou >= 0.8,
    }


def sheet(name, photo_img, render_img, label):
    x0, y0, x1, y1 = CROPS[name]
    p = photo_img.crop((x0, y0, x1, y1))
    h = 700
    p = p.resize((max(1, int(p.width * h / p.height)), h), Image.LANCZOS)
    r = render_img.resize((max(1, int(render_img.width * h / render_img.height)), h), Image.LANCZOS)
    out = Image.new("RGB", (p.width + r.width + 30, h + 40), (24, 24, 24))
    out.paste(p, (10, 30))
    out.paste(r, (p.width + 20, 30))
    d = ImageDraw.Draw(out)
    d.text((12, 8), f"REFERENCE: Tomsk photo (crop {x0},{y0}-{x1},{y1})", fill=(230, 230, 230))
    d.text((p.width + 22, 8), f"RENDER {name} ({label}): Cycles, AgX, overcast HDRI + sun", fill=(230, 230, 230))
    path = os.path.join(PREV, f"sheet_{name}.png")
    out.save(path)
    return path


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "round"
    photo_img = Image.open(PHOTO).convert("RGB")
    photo = np.asarray(photo_img, np.float32) / 255.0
    r1_img = Image.open(os.path.join(PREV, "C1.png")).convert("RGB")
    if r1_img.size != photo_img.size:
        r1_img = r1_img.resize(photo_img.size, Image.LANCZOS)
    res = c4(photo, np.asarray(r1_img, np.float32) / 255.0)
    Image.blend(photo_img, r1_img, 0.5).save(os.path.join(PREV, "C1_overlay.png"))
    paths = [sheet(n, photo_img, Image.open(os.path.join(PREV, f"{n}.png")).convert("RGB"), label) for n in CROPS]
    res["sheets"] = [os.path.relpath(p, ROOT).replace("\\", "/") for p in paths]
    print(json.dumps(res, indent=1))
    with open(os.path.join(PREV, f"checks_{label}.json"), "w") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
