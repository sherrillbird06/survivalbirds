"""Rectify the Tomsk photo's ground-floor window surround to a front-on crop in studs
(carving method step 1, SHEET: LOG TERRACE HOUSE).

The glazed opening's four corners, read off the photo (docs/references/suburbs/
4-two-storey-log-row-tomsk.jpg, 1280 x 853), map to the game's opening, 3.6 x 6.2 studs; the
homography carries the rest of the surround with them.

    python tools/rectify_surround.py <out.png> [px_per_stud]
"""
import sys

import numpy as np
from PIL import Image

PHOTO = "docs/references/suburbs/4-two-storey-log-row-tomsk.jpg"
# (photo x, photo y) -> (stud x, stud y); stud y up from the sill top, x from the opening centre
PAIRS = [((554, 435), (-1.8, 6.2)), ((650, 441), (1.8, 6.2)), ((549, 644), (-1.8, 0.0)), ((646, 644), (1.8, 0.0))]
X0, X1, Y0, Y1 = -3.5, 3.5, -2.8, 10.2


def homography(src, dst):
    a = []
    for (x, y), (u, v) in zip(src, dst):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.array(a, float))
    return vt[-1].reshape(3, 3) / vt[-1][-1]


def rectify(px=60):
    im = Image.open(PHOTO).convert("RGB")
    w, h = int((X1 - X0) * px), int((Y1 - Y0) * px)
    # output pixel -> stud -> photo pixel
    studs = [((X0 + s[0] - X0), s[1]) for _, s in PAIRS]
    out_px = [((s[0] - X0) * px, (Y1 - s[1]) * px) for _, s in PAIRS]
    H = homography(out_px, [p for p, _ in PAIRS])
    coeffs = (H.flatten()[:8]).tolist()
    return im.transform((w, h), Image.PERSPECTIVE, coeffs, Image.BICUBIC), px


if __name__ == "__main__":
    px = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    img, _ = rectify(px)
    img.save(sys.argv[1])
    print("rectified", img.size, "px/stud", px, "x", X0, X1, "y", Y0, Y1)
