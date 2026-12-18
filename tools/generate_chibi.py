#!/usr/bin/env python3
"""Chibi role characters matching Mafia-Russian models/ references -> GLB + previews.

Style target: models/chibi_classic.glb, chibi_mafia.glb — huge round head,
stub limbs, minimal face, muted palette.
Run:  LD_LIBRARY_PATH=tools/stubs .venv/bin/python tools/generate_chibi.py
"""
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "models")


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color, roughness=0.75):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = roughness
    return m


def aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def make_palette():
    return {
        "skin":   material("skin", (0.72, 0.51, 0.33), 0.8),
        "black":  material("black", (0.035, 0.032, 0.032), 0.7),
        "olive":  material("olive", (0.36, 0.29, 0.185), 0.8),
        "tan":    material("tan", (0.52, 0.40, 0.26), 0.8),
        "white":  material("white", (0.80, 0.79, 0.77), 0.7),
        "gray":   material("gray", (0.50, 0.50, 0.52), 0.75),
        "darkgray": material("darkgray", (0.16, 0.15, 0.15), 0.75),
        "hatbrown": material("hatbrown", (0.12, 0.09, 0.06), 0.75),
        "paper":  material("paper", (0.76, 0.72, 0.64), 0.85),
        "steel":  material("steel", (0.55, 0.55, 0.58), 0.4),
    }


class Rig:
    def __init__(self):
        self.parts = []

    def add(self, obj, mat, smooth=True):
        for p in obj.data.polygons:
            p.use_smooth = smooth
        obj.data.materials.append(mat)
        self.parts.append(obj)
        return obj


def sphere(r, loc, seg=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=seg, radius=r, location=loc)
    return bpy.context.active_object


def build_chibi(name, cfg):
    global P
    clean_scene()
    P = make_palette()
    r = Rig()
    skin = P["skin"]

    # ---- stub legs + shoes ----
    leg_mat = P[cfg.get("legs", "black")]
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.155, depth=0.52,
                                            location=(sx * 0.185, 0, 0.30))
        r.add(bpy.context.active_object, leg_mat, smooth=False).name = f"Leg{sx}"
        bpy.ops.mesh.primitive_cube_add(size=0.24, location=(sx * 0.185, -0.06, 0.06))
        shoe = bpy.context.active_object
        shoe.scale = (1.0, 1.5, 0.5)
        r.add(shoe, P["black"], smooth=False).name = f"Shoe{sx}"

    # ---- torso: rounded ----
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.42, depth=0.72,
                                        location=(0, 0, 0.94))
    torso = bpy.context.active_object
    torso.scale = (1.0, 0.86, 1.0)
    r.add(torso, P[cfg.get("top", "olive")]).name = "Torso"
    # shoulder pads (rounded top)
    for sx in (-1, 1):
        r.add(sphere(0.21, (sx * 0.36, 0, 1.20)), P[cfg.get("top", "olive")]).name = f"Sh{sx}"

    # coat hem (doctor/commissioner)
    if cfg.get("coat"):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.455, depth=0.55,
                                            location=(0, 0, 0.72))
        c = bpy.context.active_object
        c.scale = (1.0, 0.88, 1.0)
        r.add(c, P[cfg["coat"]]).name = "Coat"

    # ---- stub arms + round hands ----
    arm_mat = P[cfg.get("top", "olive")]
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.135, depth=0.60,
                                            location=(sx * 0.52, 0, 0.98))
        arm = bpy.context.active_object
        arm.rotation_euler = (0, sx * 0.14, 0)
        r.add(arm, arm_mat).name = f"Arm{sx}"
        r.add(sphere(0.145, (sx * 0.575, -0.02, 0.62)), skin).name = f"Hand{sx}"

    # ---- HUGE head ----
    r.add(sphere(0.52, (0, 0, 1.82)), skin).name = "Head"
    # tiny nose
    r.add(sphere(0.085, (0, -0.505, 1.78)), skin).name = "Nose"
    # ears
    for sx in (-1, 1):
        r.add(sphere(0.105, (sx * 0.505, 0.02, 1.80)), skin).name = f"Ear{sx}"
    # subtle eyes (dark, small)
    for sx in (-1, 1):
        r.add(sphere(0.048, (sx * 0.17, -0.475, 1.90)), P["black"]).name = f"Eye{sx}"

    # ---- hat variants (per reference models) ----
    hat = cfg.get("hat")
    hat_mat = P[cfg.get("hat_mat", "black")]
    if hat == "fedora":
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.50, depth=0.055,
                                            location=(0, 0, 2.16))
        r.add(bpy.context.active_object, hat_mat).name = "Brim"
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.315, depth=0.30,
                                            location=(0, 0, 2.30))
        r.add(bpy.context.active_object, hat_mat).name = "Crown"
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.33, depth=0.06,
                                            location=(0, 0, 2.20))
        r.add(bpy.context.active_object, P["black"]).name = "Band"
    elif hat == "flatcap":
        cap = sphere(0.475, (0, 0.06, 2.13))
        cap.scale = (1.0, 1.05, 0.62)
        r.add(cap, hat_mat).name = "Cap"
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.30, depth=0.045,
                                            location=(0, -0.36, 2.10))
        visor = bpy.context.active_object
        visor.scale = (1.0, 0.85, 1.0)
        r.add(visor, hat_mat).name = "Visor"
    elif hat == "bald_gray":
        # gray hair ring around head + bald top
        hair = sphere(0.525, (0, 0.045, 1.80))
        hair.scale = (1.02, 1.02, 0.96)
        r.add(hair, P["gray"]).name = "HairRing"
        face = sphere(0.50, (0, -0.02, 1.84))  # skin dome over ring (bald top)
        face.scale = (1.0, 1.0, 1.02)
        r.add(face, skin).name = "BaldTop"

    # ---- facial hair ----
    if cfg.get("goatee"):
        g = sphere(0.088, (0, -0.495, 1.635))
        g.scale = (0.85, 0.7, 1.0)
        r.add(g, P["black"]).name = "Goatee"
    if cfg.get("mustache"):
        bpy.ops.mesh.primitive_cube_add(size=0.16, location=(0, -0.52, 1.70))
        m = bpy.context.active_object
        m.scale = (1.25, 0.38, 0.36)
        r.add(m, P["black"], smooth=False).name = "Mustache"
    if cfg.get("beard"):
        b = sphere(0.30, (0, -0.32, 1.58))
        b.scale = (1.05, 0.85, 1.0)
        r.add(b, P["gray"]).name = "Beard"

    # ---- props ----
    if cfg.get("newspaper"):
        bpy.ops.mesh.primitive_cube_add(size=0.30, location=(0.58, -0.18, 0.72))
        n = bpy.context.active_object
        n.scale = (0.72, 0.07, 0.92)
        n.rotation_euler = (0.1, 0.5, 0.15)
        r.add(n, P["paper"], smooth=False).name = "Newspaper"
    if cfg.get("magnifier"):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.10, minor_radius=0.017,
                                         major_segments=20, minor_segments=8,
                                         location=(0.60, -0.16, 0.82))
        mg = bpy.context.active_object
        mg.rotation_euler = (0.4, 0.6, 0)
        r.add(mg, P["steel"]).name = "MagRim"
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.092, depth=0.012,
                                            location=(0.60, -0.16, 0.82))
        gl = bpy.context.active_object
        gl.rotation_euler = (0.4, 0.6, 0)
        r.add(gl, P["white"]).name = "Lens"
    if cfg.get("stethoscope"):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.02,
                                         major_segments=20, minor_segments=8,
                                         location=(0, -0.36, 1.22))
        st = bpy.context.active_object
        st.rotation_euler = (1.45, 0, 0)
        r.add(st, P["darkgray"]).name = "Stetho"
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.062, depth=0.025,
                                            location=(0.11, -0.40, 1.02))
        di = bpy.context.active_object
        di.rotation_euler = (1.35, 0, -0.35)
        r.add(di, P["steel"]).name = "Disc"

    # ---- export ----
    bpy.ops.object.select_all(action="DESELECT")
    for obj in r.parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = r.parts[0]
    path = os.path.join(OUT, f"{name}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB",
                              use_selection=True, export_apply=True)

    # ---- preview ----
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(material("fl", (0.82, 0.80, 0.78), 0.9))
    for nm, loc, pw, sz, col in (
            ("K", (2.6, -3.0, 3.4), 210, 2.8, (1.0, 0.95, 0.88)),
            ("F", (-2.8, -1.6, 2.2), 80, 3.2, (0.85, 0.88, 1.0)),
            ("R", (-1.0, 3.0, 2.8), 110, 2.2, (1.0, 0.85, 0.72))):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.size, ld.color = pw, sz, col
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        aim(lo, (0, 0, 1.1))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 40
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    cam.location = (1.75, -3.05, 2.05)
    aim(cam, (0, 0, 1.18))
    scene = bpy.context.scene
    scene.camera = cam
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.82, 0.80, 0.78, 1)
    scene.world = world

    prev = os.path.join(OUT, f"{name}_preview.png")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 560
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = prev
    bpy.ops.render.render(write_still=True)

    polys = sum(len(o.data.polygons) for o in r.parts)
    print(f"{name}: {len(r.parts)} parts, {polys} polys, {os.path.getsize(path) // 1024} KB")


ROLES = [
    ("role_mafia", {"top": "black", "legs": "black", "hat": "fedora",
                    "hat_mat": "black", "goatee": True}),
    ("role_commissioner", {"top": "tan", "legs": "darkgray", "coat": "tan",
                           "hat": "fedora", "hat_mat": "tan", "mustache": True,
                           "magnifier": True}),
    ("role_doctor", {"top": "white", "legs": "darkgray", "coat": "white",
                     "hat": "bald_gray", "beard": True, "stethoscope": True}),
    ("role_civilian", {"top": "olive", "legs": "black", "hat": "flatcap",
                       "hat_mat": "hatbrown", "newspaper": True}),
]

for nm, cfg in ROLES:
    build_chibi(nm, cfg)
print("ALL DONE")
