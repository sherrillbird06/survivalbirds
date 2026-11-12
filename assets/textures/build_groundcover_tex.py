"""Alpha textures for the ground-cover kit (assets/blender/scripts/build_groundcover.py): the dense
ferns, grass, wildflowers and clover the client grows round the player (FoliageController).

    python assets/textures/build_groundcover_tex.py

Ground cover is the one place alpha cards belong: dozens of them crossing in a clump, never one
lying flat. Each texture is drawn at 4x and filtered down, with tone varying leaf to leaf.

Frond.png       one fern frond, base at the bottom: a rachis and alternating pinnae, lobed
Blades.png      a fan of grass blades of different heights, darker at the root, drying at the tips
Umbel.png       a yarrow head from above: a dome of tiny white florets
Flowers.png     a spray of thin stems carrying small white five-petalled flowers and a few buds
Clover.png      a mat of trefoil leaves and a couple of round pink-white heads
Leaves.png      a leafy sprig for undershrubs: alternate leaves on a twig
Ivy.png         a clump of ivy leaves, three- and five-lobed, glossy dark green with pale veins
"""

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "groundcover")
SS = 4
rng = random.Random(77)


def canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def finish(img, name, w, h, bleed=(70, 84, 40)):
    """Downsample, then bleed edge colour into the transparent pixels so mips don't halo."""
    small = img.resize((w, h), Image.LANCZOS)
    arr = np.asarray(small).astype(np.float32)
    alpha = arr[..., 3:4] / 255
    rgb = arr[..., :3]
    blurred = np.asarray(Image.fromarray(np.clip(rgb * alpha, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32)
    weight = np.asarray(Image.fromarray((alpha[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32)[..., None] / 255
    fill = np.where(weight > 0.01, blurred / np.maximum(weight, 0.01), np.array(bleed, np.float32))
    rgb = rgb * alpha + fill * (1 - alpha)
    out = np.dstack([np.clip(rgb, 0, 255), arr[..., 3]]).astype(np.uint8)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(out, "RGBA").save(os.path.join(OUT, name))


def shade(col, k):
    return tuple(int(max(0, min(255, c * k))) for c in col)


def frond():
    w, h = 256, 1024
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    S = SS
    base = (52, 86, 34)
    # the rachis, bending slightly
    pts = []
    for i in range(41):
        t = i / 40
        x = w / 2 + math.sin(t * 2.2) * 6
        y = h * (0.98 - 0.95 * t)
        pts.append((x * S, y * S))
    d.line(pts, fill=(*shade(base, 0.7), 255), width=int(5 * S))
    # pinnae: alternate, longest a third of the way up, each lobed into segments
    for i in range(30):
        t = 0.05 + i / 30 * 0.9
        side = 1 if i % 2 else -1
        length = w * 0.47 * math.sin(math.pi * min(1, t * 1.15)) ** 0.8
        y0 = h * (0.98 - 0.95 * t)
        x0 = w / 2 + math.sin(t * 2.2) * 6
        tone = 0.85 + 0.35 * t + rng.uniform(-0.08, 0.08)
        col = shade(base, tone)
        angle = math.radians(rng.uniform(-28, -18))
        lobes = 7
        for k in range(lobes):
            u = (k + 0.5) / lobes
            cx = x0 + side * math.cos(angle) * length * u
            cy = y0 + math.sin(angle) * length * u
            r = (1 - u * 0.75) * h * 0.012 + 2
            d.ellipse([(cx - r * 1.3) * S, (cy - r) * S, (cx + r * 1.3) * S, (cy + r) * S], fill=(*shade(col, 1 + 0.06 * (k % 2)), 255))
        d.line([(x0 * S, y0 * S), ((x0 + side * math.cos(angle) * length) * S, (y0 + math.sin(angle) * length) * S)], fill=(*shade(col, 0.75), 255), width=int(2 * S))
    finish(img, "Frond.png", w, h, bleed=base)


def blades():
    w, h = 512, 512
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    S = SS
    for _ in range(46):
        x = rng.uniform(w * 0.06, w * 0.94)
        height = h * rng.uniform(0.45, 0.97)
        lean = rng.uniform(-0.35, 0.35)
        width = rng.uniform(5, 10)
        root = (40, 62, 26)
        tipc = (128, 136, 66) if rng.random() < 0.7 else (164, 148, 92)
        segs = 12
        prev = None
        for k in range(segs + 1):
            t = k / segs
            px = x + lean * height * t * t
            py = h - height * t
            half = width * (1 - t) ** 0.9 / 2 + 0.4
            if prev:
                col = tuple(int(root[c] * (1 - t) + tipc[c] * t) for c in range(3))
                (qx, qy, qh) = prev
                d.polygon([((qx - qh) * S, qy * S), ((qx + qh) * S, qy * S), ((px + half) * S, py * S), ((px - half) * S, py * S)], fill=(*col, 255))
            prev = (px, py, half)
    finish(img, "Blades.png", w, h, bleed=(60, 80, 36))


def umbel():
    w = h = 256
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    S = SS
    c = w / 2
    for _ in range(260):
        a = rng.uniform(0, math.tau)
        r = (rng.random() ** 0.6) * w * 0.44
        x, y = c + math.cos(a) * r, c + math.sin(a) * r
        size = rng.uniform(4, 7)
        tone = rng.uniform(0.86, 1.0) * (1 - 0.12 * r / (w * 0.44))
        col = shade((238, 236, 226), tone)
        d.ellipse([(x - size) * S, (y - size) * S, (x + size) * S, (y + size) * S], fill=(*col, 255))
        d.ellipse([(x - size * 0.3) * S, (y - size * 0.3) * S, (x + size * 0.3) * S, (y + size * 0.3) * S], fill=(196, 182, 120, 255))
    finish(img, "Umbel.png", w, h, bleed=(220, 218, 206))


def flowers():
    w, h = 512, 512
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    S = SS
    for _ in range(16):
        x0 = rng.uniform(w * 0.1, w * 0.9)
        top = (x0 + rng.uniform(-40, 40), rng.uniform(h * 0.08, h * 0.5))
        d.line([(x0 * S, h * S), (top[0] * S, top[1] * S)], fill=(76, 104, 46, 255), width=int(3 * S))
        # a few narrow leaves up the stem
        for k in range(3):
            t = rng.uniform(0.3, 0.8)
            px, py = x0 + (top[0] - x0) * t, h + (top[1] - h) * t
            side = rng.choice((-1, 1))
            d.polygon([(px * S, py * S), ((px + side * 26) * S, (py - 14) * S), ((px + side * 30) * S, (py - 18) * S), ((px + side * 4) * S, (py - 4) * S)], fill=(84, 116, 52, 255))
        for k in range(rng.randint(1, 3)):
            fx, fy = top[0] + rng.uniform(-14, 14), top[1] + rng.uniform(-8, 14) * k
            r = rng.uniform(9, 14)
            for p in range(5):
                a = p * math.tau / 5 + rng.uniform(-0.1, 0.1)
                px, py = fx + math.cos(a) * r * 0.55, fy + math.sin(a) * r * 0.55
                d.ellipse([(px - r * 0.42) * S, (py - r * 0.42) * S, (px + r * 0.42) * S, (py + r * 0.42) * S], fill=(244, 242, 234, 255))
            d.ellipse([(fx - r * 0.22) * S, (fy - r * 0.22) * S, (fx + r * 0.22) * S, (fy + r * 0.22) * S], fill=(210, 186, 70, 255))
    finish(img, "Flowers.png", w, h, bleed=(80, 108, 50))


def clover():
    w = h = 512
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    S = SS
    for _ in range(70):
        cx, cy = rng.uniform(30, w - 30), rng.uniform(30, h - 30)
        r = rng.uniform(13, 20)
        tone = rng.uniform(0.85, 1.15)
        col = shade((70, 110, 44), tone)
        for k in range(3):
            a = k * math.tau / 3 + rng.uniform(-0.2, 0.2)
            lx, ly = cx + math.cos(a) * r * 0.7, cy + math.sin(a) * r * 0.7
            d.ellipse([(lx - r * 0.62) * S, (ly - r * 0.62) * S, (lx + r * 0.62) * S, (ly + r * 0.62) * S], fill=(*col, 255))
            # the pale chevron on each leaflet
            d.arc([(lx - r * 0.35) * S, (ly - r * 0.35) * S, (lx + r * 0.35) * S, (ly + r * 0.35) * S], 0, 180, fill=(*shade(col, 1.35), 255), width=int(2 * S))
    for _ in range(6):
        cx, cy = rng.uniform(60, w - 60), rng.uniform(60, h - 60)
        for _ in range(40):
            a, rr = rng.uniform(0, math.tau), rng.random() ** 0.5 * 16
            x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            d.ellipse([(x - 3) * S, (y - 3) * S, (x + 3) * S, (y + 3) * S], fill=(236, 214, 218, 255))
    finish(img, "Clover.png", w, h, bleed=(66, 100, 42))


def leaves():
    w, h = 256, 512
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    S = SS
    d.line([(w / 2 * S, h * S), (w / 2 * S, h * 0.04 * S)], fill=(84, 66, 46, 255), width=int(4 * S))
    for i in range(12):
        t = 0.08 + i / 12 * 0.86
        y = h * (1 - t)
        side = 1 if i % 2 else -1
        length = w * 0.42 * (1 - t * 0.35)
        width = length * 0.42
        a = math.radians(rng.uniform(25, 45))
        tone = rng.uniform(0.85, 1.12)
        col = shade((64, 104, 40), tone)
        steps = 14
        left, right = [], []
        for k in range(steps + 1):
            u = k / steps
            px = w / 2 + side * math.cos(a) * length * u
            py = y - math.sin(a) * length * u
            half = width * math.sin(math.pi * min(1, u ** 0.8 * 1.02)) / 2
            nx, ny = -math.sin(a) * side, -math.cos(a)
            left.append(((px + nx * half) * S, (py + ny * half) * S))
            right.append(((px - nx * half) * S, (py - ny * half) * S))
        d.polygon(left + right[::-1], fill=(*col, 255))
        d.line([(w / 2 * S, y * S), ((w / 2 + side * math.cos(a) * length) * S, (y - math.sin(a) * length) * S)], fill=(*shade(col, 1.3), 255), width=int(2 * S))
    finish(img, "Leaves.png", w, h, bleed=(64, 100, 40))


def ivy():
    """Ivy: big overlapping palmate leaves, a long pointed tip lobe and shorter side lobes, a notch
    at the stalk, pale veins running out to each point, a little gloss."""
    w = h = 256
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    S = SS
    lobe_angles = (90, 35, 145, -15, 195)  # degrees: tip, upper pair, lower pair
    lobe_sizes = (1.0, 0.72, 0.72, 0.5, 0.5)
    for _ in range(8):
        cx, cy = rng.uniform(60, w - 60), rng.uniform(60, h - 60)
        size = rng.uniform(70, 104)
        rot = rng.uniform(-0.9, 0.9)
        tone = rng.uniform(0.72, 1.18)
        col = shade((42, 74, 32), tone)
        pts = []
        for i in range(120):
            a = i / 120 * 360
            r = 0.3
            for la, ls in zip(lobe_angles, lobe_sizes):
                diff = (a - la + 180) % 360 - 180
                r += ls * 0.62 * math.exp(-(diff / 26) ** 2)
            # notch at the stalk (straight down)
            diff = (a - 270 + 180) % 360 - 180
            r *= 1 - 0.55 * math.exp(-(diff / 18) ** 2)
            t = math.radians(a) + rot
            pts.append(((cx + math.cos(t) * r * size * 0.5) * S, (cy - math.sin(t) * r * size * 0.5) * S))
        d.polygon(pts, fill=(*col, 255))
        for la, ls in zip(lobe_angles, lobe_sizes):
            t = math.radians(la) + rot
            d.line([(cx * S, cy * S), ((cx + math.cos(t) * ls * size * 0.42) * S, (cy - math.sin(t) * ls * size * 0.42) * S)],
                   fill=(*shade(col, 1.55), 255), width=int(1.6 * S))
        t = math.radians(110) + rot
        d.ellipse([(cx + math.cos(t) * size * 0.12 - size * 0.1) * S, (cy - math.sin(t) * size * 0.12 - size * 0.06) * S,
                   (cx + math.cos(t) * size * 0.12 + size * 0.1) * S, (cy - math.sin(t) * size * 0.12 + size * 0.06) * S], fill=(*shade(col, 1.22), 255))
    finish(img, "Ivy.png", w, h, bleed=(42, 72, 32))


if __name__ == "__main__":
    ivy()
    frond()
    blades()
    umbel()
    flowers()
    clover()
    leaves()
    print("wrote", OUT)


def grime():
    """Grime.png, a 2 x 2 atlas of alpha grime laid over the town houses' walls:
    (0,0) a dirty wash and broad rain runs down from a sill or the eaves, (1,0) a dirt band rising from the
    foot of a wall, (0,1) a damp stain with a darker tide mark, (1,1) green algae."""
    size = 512
    nrng = np.random.default_rng(5)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)

    def noise(cx, cy, seed):
        local = np.random.default_rng(seed)
        n = local.random((cy, cx))
        n = np.vstack([n, n[:1]])
        n = np.hstack([n, n[:, :1]])
        big = Image.fromarray((n * 255).astype(np.uint8)).resize((size * (cx + 1) // cx, size * (cy + 1) // cy), Image.BICUBIC)
        return np.asarray(big, np.float32)[:size, :size] / 255

    cells = []
    fine = noise(110, 110, 21) * 0.55 + noise(260, 260, 22) * 0.45  # the mottle every cell shares

    def cover(density, strength=0.86, k=7.0):
        """Speckled coverage: a pixel shows where the mottle beats 1 - density."""
        c = np.clip((density - (1 - fine)) * k, 0, 1) * strength
        return np.asarray(Image.fromarray((c * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255

    # a dirty wash spreading down from the sill or eave, broad runs through it
    fade = np.clip(1 - yy / size, 0, 1)
    side = np.clip(np.minimum(xx, size - 1 - xx) / (size * 0.18), 0, 1)
    runs = np.clip((noise(9, 2, 2) - 0.45) * 2.2, 0, 1) * fade ** 0.6 * 0.5
    density = (fade ** 1.3 * (0.55 + 0.45 * noise(5, 2, 1)) * 0.75 + runs) * side * np.clip(yy / (size * 0.03), 0, 1)
    rgb = np.dstack([np.full((size, size), 92.0), np.full((size, size), 84.0), np.full((size, size), 68.0)])
    rgb *= (0.85 + 0.3 * noise(40, 40, 23))[..., None]
    cells.append((rgb, cover(density, 0.8)))
    # base dirt: thick at the foot, thinning up an uneven edge, a few splashes
    edge = 0.55 + 0.15 * noise(12, 2, 3) + 0.08 * noise(48, 4, 4)
    height = 1 - yy / size  # 0 at the foot of the cell, 1 at its top
    density = np.clip(1 - height / (edge * 0.8), 0, 1) ** 1.1 + (noise(64, 64, 6) > 0.88) * np.clip(0.5 - height, 0, 1)
    rgb = np.dstack([np.full((size, size), 78.0), np.full((size, size), 68.0), np.full((size, size), 52.0)])
    rgb *= (0.85 + 0.3 * noise(40, 40, 24))[..., None]
    cells.append((rgb, cover(density, 0.86)))
    # damp stain: an irregular blotch, a darker tide mark at its edge
    r = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / (size * 0.42)
    r = r + (noise(8, 8, 7) - 0.5) * 0.45
    density = np.clip((1 - r) * 2.2, 0, 1) * 0.7 + np.exp(-((r - 0.95) / 0.05) ** 2)
    rgb = np.dstack([np.full((size, size), 104.0), np.full((size, size), 92.0), np.full((size, size), 68.0)])
    rgb *= (1 - 0.3 * np.exp(-((r - 0.95) / 0.05) ** 2))[..., None]
    cells.append((rgb, cover(density, 0.82)))
    # algae: patchy green, heavier low down
    g = noise(10, 10, 8) * 0.6 + noise(40, 40, 9) * 0.4
    density = np.clip((g - 0.42) * 2.4, 0, 1) * np.clip(1.3 - yy / size, 0, 1)
    rgb = np.dstack([np.full((size, size), 70.0), np.full((size, size), 92.0), np.full((size, size), 46.0)])
    rgb = rgb * (0.8 + 0.4 * noise(80, 80, 10))[..., None]
    cells.append((rgb, cover(density, 0.88)))
    atlas = np.zeros((size * 2, size * 2, 4), np.float32)
    for k, (rgb, a) in enumerate(cells):
        ox, oy = (k % 2) * size, (k // 2) * size
        atlas[oy:oy + size, ox:ox + size, :3] = rgb
        atlas[oy:oy + size, ox:ox + size, 3] = a * 255
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(atlas, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "Grime.png"))


if __name__ == "__main__":
    grime()
