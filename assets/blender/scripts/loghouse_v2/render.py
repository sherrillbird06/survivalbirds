"""Lit check renders for the v2 log house test piece (SHEET: BLENDER BUILD QUALITY C1-C2).

Cycles, 128 samples, OpenImageDenoise, AgX, the overcast CC0 HDRI (kloofendal_overcast_puresky) plus
one low sun from the front-left as in the Tomsk photo. Five fixed cameras saved in the .blend:
    C1 matched to the photo (camera fitted to 6 photo points: the glazed opening's corners and the
       corner casing's front edge, focal length free), 1280 x 853 like the photo
    C2 front, 30 studs out, eye height 5
    C3 corner three-quarter, 15 studs, eye height 5
    C4 close-up 3 studs from the corner
    C5 close-up 4 studs from the window
Masks for C4's outline check are rendered from C1 (the surround alone, film transparent).
"""

import math
import os

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from . import layout as L

W, H = 1280, 853
SENSOR = 36.0

# (world point, photo pixel) for the C1 fit; z of the casing points from the glazing's 33.7 px/stud
FIT = [
    ((L.WIN_X - L.WIN_W / 2, 0.35, L.WIN_Z0), (549, 644)),
    ((L.WIN_X + L.WIN_W / 2, 0.35, L.WIN_Z0), (646, 644)),
    ((L.WIN_X - L.WIN_W / 2, 0.35, L.WIN_Z1), (554, 435)),
    ((L.WIN_X + L.WIN_W / 2, 0.35, L.WIN_Z1), (650, 441)),
    ((L.CASING_W, -L.CASING_OUT, L.WIN_Z0), (458, 644)),
    ((L.CASING_W, -L.CASING_OUT, L.WIN_Z1), (470, 438)),
]
# From the photo's vanishing points: verticals (casing edge, glazing edge) meet at (615, -2140); the
# glazing's top and bottom meet at (3898, 644). Two orthogonal vanishing points give the focal
# length, f = sqrt(-(v1 - p).(v2 - p)) = 800 px = 22.5 mm on a 36 mm sensor; the vertical one gives
# the upward tilt, atan(800 / 2566) = 17.3 deg; the front wall's one gives the yaw, the view axis
# 14 deg off the wall's normal toward +x. Only the camera position is fitted to the points.
C1_FOCAL = 22.5
C1_PITCH = math.radians(90 + 17.3)
C1_YAW = math.radians(-14.0)


def project(params, pts):
    x, y, z, yaw, pitch, roll, f = params
    rot = Euler((pitch, roll, yaw), "XYZ").to_matrix()
    rt = rot.transposed()
    loc = Vector((x, y, z))
    fpx = f / SENSOR * W
    out = []
    for p in pts:
        c = rt @ (Vector(p) - loc)
        if c.z > -1e-3:
            return None
        out.append((W / 2 + fpx * c.x / -c.z, H / 2 - fpx * c.y / -c.z))
    return np.array(out)


def fit_c1():
    pts = [p for p, _ in FIT]
    tgt = np.array([q for _, q in FIT], float)

    def err(loc):
        pj = project((loc[0], loc[1], loc[2], C1_YAW, C1_PITCH, 0.0, C1_FOCAL), pts)
        if pj is None:
            return 1e9
        return float(((pj - tgt) ** 2).sum())

    # Nelder-Mead on the position only, from street level front-left of the corner
    x0 = np.array([-2.0, -16.0, 3.0])
    steps = np.array([2.0, 2.0, 1.0])
    simplex = [x0] + [x0 + np.eye(3)[i] * steps[i] for i in range(3)]
    vals = [err(s) for s in simplex]
    for _ in range(6000):
        order = np.argsort(vals)
        simplex = [simplex[i] for i in order]
        vals = [vals[i] for i in order]
        c = np.mean(simplex[:-1], axis=0)
        xr = c + (c - simplex[-1])
        fr = err(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - simplex[-1])
            fe = err(xe)
            simplex[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            simplex[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (simplex[-1] - c)
            fc = err(xc)
            if fc < vals[-1]:
                simplex[-1], vals[-1] = xc, fc
            else:
                simplex = [simplex[0]] + [simplex[0] + 0.5 * (s - simplex[0]) for s in simplex[1:]]
                vals = [vals[0]] + [err(s) for s in simplex[1:]]
    best = np.concatenate([simplex[int(np.argmin(vals))], [C1_YAW, C1_PITCH, 0.0, C1_FOCAL]])
    rms = math.sqrt(min(vals) / len(FIT))
    print("C1FIT loc (%.2f %.2f %.2f) yaw %.1f pitch %.1f roll %.1f focal %.1f mm rms %.1f px" % (
        best[0], best[1], best[2], math.degrees(best[3]), math.degrees(best[4]), math.degrees(best[5]), best[6], rms))
    return best, rms


def camera(name, loc, target=None, lens=24.0, rot=None):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.sensor_width = SENSOR
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.clip_start = 0.05
    cam.location = loc
    if rot is not None:
        cam.rotation_euler = rot
    else:
        d = Vector(target) - Vector(loc)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return cam


def setup_world(src):
    sc = bpy.context.scene
    w = sc.world or bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(src, "hdri", "kloofendal_overcast_puresky_1k.hdr"), check_existing=True)
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs[0])
    sun = bpy.data.objects.get("Sun")
    if sun is None:
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        sc.collection.objects.link(sun)
    sun.data.energy = 3.0
    sun.data.angle = math.radians(2.0)
    # low winter sun from the front-left of the corner (photo: lit front faces, long eave shadow)
    d = Vector((0.55, 0.75, -0.38)).normalized()
    sun.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def setup_ground():
    """Render-only ground (not part of the model, never exported): wet earth and dead grass."""
    ob = bpy.data.objects.get("RenderOnly_Ground")
    if ob is None:
        bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -0.04))
        ob = bpy.context.active_object
        ob.name = "RenderOnly_Ground"
    m = bpy.data.materials.get("RenderOnly_Ground") or bpy.data.materials.new("RenderOnly_Ground")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.6
    nz.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.035, 0.03, 0.022, 1)
    ramp.color_ramp.elements[1].color = (0.11, 0.1, 0.06, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.9
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.4
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], bs.inputs["Normal"])
    nt.links.new(bs.outputs[0], out.inputs[0])
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


def assert_lit_and_textured():
    sc = bpy.context.scene
    assert sc.render.engine != "BLENDER_WORKBENCH", "C1: Workbench is never evidence"
    assert sc.render.engine in ("CYCLES", "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"), sc.render.engine
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob.name.startswith("RenderOnly_"):
            continue
        for m in ob.data.materials:
            assert m is not None and m.use_nodes, f"{ob.name}: no node material"
            imgs = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None and n.image.size[0] > 0]
            assert len(imgs) >= 3, f"{ob.name}/{m.name}: material lacks its image textures"
            bsdf = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]
            assert bsdf and bsdf[0].inputs["Base Color"].is_linked, f"{m.name}: flat colour"
    print("ASSERT engine", sc.render.engine, "and image textures on every material: OK")


def render_to(cam, path, samples, scale=100):
    sc = bpy.context.scene
    sc.camera = cam
    sc.cycles.samples = samples
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = scale
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", os.path.basename(path), flush=True)


def setup_and_render(root, src, tex, prev, quick=False):
    from .textures import _cycles

    sc = bpy.context.scene
    _cycles(128)
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    sc.cycles.max_bounces = 8
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    setup_world(src)
    ground = setup_ground()
    best, rms = fit_c1()
    x, y, z, yaw, pitch, roll, f = best
    cams = {
        "C1": camera("C1", (x, y, z), lens=f, rot=Euler((pitch, roll, yaw), "XYZ")),
        "C2": camera("C2", (L.WIN_X, -30.0, 5.0), (L.WIN_X, 0.0, 9.0), lens=35.0),
        "C3": camera("C3", (-10.6, -10.6, 5.0), (2.5, 1.0, 8.5), lens=28.0),
        "C4": camera("C4", (-2.2, -2.2, 5.0), (0.3, 0.3, 4.3), lens=24.0),
        "C5": camera("C5", (L.WIN_X - 0.6, -4.0, 6.6), (L.WIN_X, 0.0, 7.0), lens=24.0),
    }
    assert_lit_and_textured()
    samples = 32 if quick else 128
    scale = 50 if quick else 100
    for name, cam in cams.items():
        render_to(cam, os.path.join(prev, f"{name}.png"), samples, scale)
    # C4 outline mask: the surround alone from C1, film transparent
    sc.render.film_transparent = True
    hidden = []
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name != "Surround":
            ob.hide_render = True
            hidden.append(ob)
    sc.cycles.use_denoising = False
    render_to(cams["C1"], os.path.join(prev, "C1_mask_surround.png"), 4, 100)
    for ob in hidden:
        ob.hide_render = False
    sc.render.film_transparent = False
    sc.cycles.use_denoising = True
    with open(os.path.join(prev, "c1_fit.txt"), "w") as fh:
        fh.write("loc %.3f %.3f %.3f yaw %.2f pitch %.2f roll %.2f focal %.2f rms_px %.2f\n" % (
            x, y, z, math.degrees(yaw), math.degrees(pitch), math.degrees(roll), f, rms))
    return ground
