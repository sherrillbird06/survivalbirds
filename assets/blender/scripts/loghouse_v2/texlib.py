"""numpy texture helpers for the v2 log house (inside Blender: images in and out through bpy).

Arrays are float32, rows bottom-up (Blender / OpenGL order), values as stored (colour maps sRGB-
encoded 0-1, data maps linear 0-1)."""

import math

import bpy
import numpy as np


def load(path, size=None):
    img = bpy.data.images.load(path, check_existing=False)
    if size and (img.size[0] != size[0] or img.size[1] != size[1]):
        img.scale(size[0], size[1])
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def save(arr, path, non_color=False):
    h, w = arr.shape[:2]
    if arr.ndim == 2:
        arr = np.dstack([arr, arr, arr, np.ones_like(arr)])
    elif arr.shape[2] == 3:
        arr = np.dstack([arr, np.ones(arr.shape[:2], np.float32)])
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    img = bpy.data.images.get(name)
    if img is not None:
        bpy.data.images.remove(img)
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    img.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def srgb(c):
    """(r, g, b) in 0-255 sRGB -> float array 0-1 (stored values)."""
    return np.array(c, np.float32) / 255.0


# ------------------------------------------------------------------ value noise
_PERM = None


def _perm(seed=1):
    global _PERM
    rng = np.random.default_rng(seed)
    p = rng.permutation(256).astype(np.int64)
    _PERM = np.concatenate([p, p])
    return _PERM


def _hash(ix, iy, iz):
    p = _PERM if _PERM is not None else _perm()
    return p[(p[(p[ix & 255] + iy) & 255] + iz) & 255] / 255.0


def vnoise(x, y, z=0.0):
    """Smooth value noise in 3D, 0-1, vectorised."""
    x = np.asarray(x, np.float64)
    y = np.asarray(y, np.float64)
    z = np.asarray(z, np.float64) + np.zeros_like(x)
    ix, iy, iz = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = x - ix, y - iy, z - iz
    ux, uy, uz = (fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10),
                  fz * fz * fz * (fz * (fz * 6 - 15) + 10))  # quintic: no creases on the lattice
    out = 0.0
    for dx in (0, 1):
        wx = ux if dx else 1 - ux
        for dy in (0, 1):
            wy = uy if dy else 1 - uy
            for dz in (0, 1):
                wz = uz if dz else 1 - uz
                out = out + wx * wy * wz * _hash(ix + dx, iy + dy, iz + dz)
    return out.astype(np.float32)


def fbm(x, y, z=0.0, octaves=4, lac=2.0, gain=0.5, seed=0):
    amp, freq, tot, norm = 1.0, 1.0, 0.0, 0.0
    x = np.asarray(x, np.float64)
    y = np.asarray(y, np.float64)
    for o in range(octaves):
        # each octave turned a little so lattice rows never line up into visible ticks
        a = 0.53 * (o + 1) + seed * 0.31
        ca, sa = math.cos(a), math.sin(a)
        xr, yr = x * ca - y * sa, x * sa + y * ca
        tot = tot + amp * vnoise(xr * freq + seed * 17.3 + o * 5.1, yr * freq + seed * 9.7 + o * 3.3, z * freq + o * 1.9)
        norm += amp
        amp *= gain
        freq *= lac
    return (tot / norm).astype(np.float32)


def ridge(x, y, z=0.0, octaves=3, seed=0):
    """Thin network lines (craquelure, cracks): 1 on a line, 0 off it."""
    n = fbm(x, y, z, octaves, seed=seed)
    return np.clip(1.0 - np.abs(n - 0.5) * 18.0, 0.0, 1.0)


# ------------------------------------------------------------------ sampling
def sample(tex, x, y):
    """Bilinear, wrapping; x, y in texel units (x along columns, y along rows)."""
    h, w = tex.shape[:2]
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx = (x - x0)[..., None].astype(np.float32)
    fy = (y - y0)[..., None].astype(np.float32)
    x0 %= w
    y0 %= h
    x1 = (x0 + 1) % w
    y1 = (y0 + 1) % h
    a = tex[y0, x0]
    b = tex[y0, x1]
    c = tex[y1, x0]
    d = tex[y1, x1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def luminance(c):
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


# ------------------------------------------------------------------ normals
def normal_from_height(h, strength=1.0):
    """Tangent-space (OpenGL, +Y up the image) normal map 0-1 from a height field in texels."""
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    n = np.dstack([-gx * strength, -gy * strength, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def blend_normals(base, detail):
    """Reoriented normal blending of two 0-1 tangent normal maps."""
    t = base[..., :3] * np.array([2, 2, 2], np.float32) + np.array([-1, -1, 0], np.float32)
    u = detail[..., :3] * np.array([-2, -2, 2], np.float32) + np.array([1, 1, -1], np.float32)
    r = t * np.sum(t * u, axis=2, keepdims=True) / np.maximum(t[..., 2:3], 1e-4) - u
    r /= np.linalg.norm(r, axis=2, keepdims=True)
    return r * 0.5 + 0.5


def to_rgba(c, a=None):
    if a is None:
        a = np.ones(c.shape[:2], np.float32)
    return np.dstack([c[..., 0], c[..., 1], c[..., 2], a])


# ------------------------------------------------------------------ checks (B1, B6)
def block_test(color, block=64, valid=None):
    """B1: luminance standard deviation (8-bit) of every 64 x 64 block that is at least 90% used
    texels (UV gutters are not surface); returns the minimum, the share under 6 and the count."""
    lum = luminance(color) * 255.0
    h, w = lum.shape
    sds = []
    for y in range(0, h - block + 1, block):
        for x in range(0, w - block + 1, block):
            if valid is not None:
                vb = valid[y:y + block, x:x + block]
                if vb.mean() < 0.9:
                    continue
                sds.append(float(lum[y:y + block, x:x + block][vb].std()))
            else:
                sds.append(float(lum[y:y + block, x:x + block].std()))
    sds = np.array(sds)
    return float(sds.min()), float((sds < 6).mean()), len(sds)


def albedo_range(color, mask=None):
    """B6: share of texels outside 30-240 sRGB (any channel), and the 1st/99th percentiles."""
    c = color[..., :3] * 255.0
    if mask is not None:
        c = c[mask]
    else:
        c = c.reshape(-1, 3)
    out = ((c < 30) | (c > 240)).any(axis=-1).mean()
    return float(out), np.percentile(c, 1).item(), np.percentile(c, 99).item()
