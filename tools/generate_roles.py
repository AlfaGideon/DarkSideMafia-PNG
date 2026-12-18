#!/usr/bin/env python3
"""Mafia game role characters (low-poly) from art/ references -> GLB + previews.

Roles: civilian, mafia, doctor, commissioner.
Run:  LD_LIBRARY_PATH=tools/stubs .venv/bin/python tools/generate_roles.py
"""
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "models")
os.makedirs(OUT, exist_ok=True)


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color, metallic=0.0, roughness=0.55):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = roughness
    return mat


def aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


# ---------------- shared palette (from game art) ----------------
def make_palette():
    return {
    "skin":      material("skin", (0.80, 0.55, 0.40), roughness=0.6),
    "skin_dark": material("skinD", (0.62, 0.40, 0.28), roughness=0.6),
    "suit_gray": material("suitGray", (0.30, 0.29, 0.31)),
    "suit_black": material("suitBlack", (0.055, 0.055, 0.07)),
    "vest":      material("vest", (0.10, 0.085, 0.08)),
    "shirt":     material("shirt", (0.82, 0.80, 0.76)),
    "tie":       material("tie", (0.16, 0.05, 0.06)),
    "coat_tan":  material("coatTan", (0.52, 0.40, 0.26)),
    "coat_white": material("coatWhite", (0.80, 0.80, 0.82)),
    "apron":     material("apron", (0.74, 0.72, 0.68)),
    "hair_dark": material("hairDark", (0.07, 0.055, 0.05)),
    "hair_gray": material("hairGray", (0.52, 0.52, 0.55)),
    "hat_gray":  material("hatGray", (0.13, 0.115, 0.105)),
    "hat_tan":   material("hatTan", (0.42, 0.31, 0.19)),
    "black":     material("black", (0.03, 0.03, 0.035)),
    "paper":     material("paper", (0.78, 0.74, 0.66)),
    "glass":     material("glass", (0.65, 0.72, 0.80), metallic=0.4, roughness=0.15),
    "steel":     material("steel", (0.55, 0.55, 0.60), metallic=0.9, roughness=0.3),
    "gold":      material("gold", (0.85, 0.60, 0.25), metallic=1.0, roughness=0.3),
    }

P = None


class Rig:
    def __init__(self):
        self.parts = []

    def add(self, obj, mat, smooth=False):
        for p in obj.data.polygons:
            p.use_smooth = smooth
        obj.data.materials.append(mat)
        self.parts.append(obj)
        return obj


def build_character(name, cfg):
    """cfg: dict with outfit/face options."""
    global P
    clean_scene()
    P = make_palette()
    r = Rig()

    # ---- legs & shoes ----
    leg_mat = P[cfg.get("legs", "suit_black")]
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.135, depth=0.72,
                                            location=(sx * 0.17, 0, 0.36))
        r.add(bpy.context.active_object, leg_mat).name = f"Leg{sx}"
        bpy.ops.mesh.primitive_cube_add(size=0.26, location=(sx * 0.17, -0.09, 0.08))
        shoe = bpy.context.active_object
        shoe.scale = (1.0, 1.6, 0.55)
        r.add(shoe, P["black"]).name = f"Shoe{sx}"

    # ---- torso: jacket ----
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.36, depth=0.78,
                                        location=(0, 0, 1.10))
    torso = bpy.context.active_object
    torso.scale = (1.0, 0.78, 1.0)
    r.add(torso, P[cfg.get("jacket", "suit_gray")]).name = "Torso"

    # shirt V + tie
    bpy.ops.mesh.primitive_cube_add(size=0.24, location=(0, -0.265, 1.32))
    shirt = bpy.context.active_object
    shirt.scale = (0.85, 0.28, 1.5)
    r.add(shirt, P["shirt"]).name = "Shirt"
    bpy.ops.mesh.primitive_cube_add(size=0.10, location=(0, -0.315, 1.22))
    tie = bpy.context.active_object
    tie.scale = (0.85, 0.35, 2.3)
    tie.rotation_euler = (0.06, 0, 0)
    r.add(tie, P[cfg.get("tie", "tie")]).name = "Tie"

    # vest (over shirt sides) for mafia
    if cfg.get("vest"):
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(size=0.22, location=(sx * 0.155, -0.245, 1.18))
            v = bpy.context.active_object
            v.scale = (1.15, 0.32, 2.6)
            r.add(v, P["vest"]).name = f"Vest{sx}"

    # apron for civilian
    if cfg.get("apron"):
        bpy.ops.mesh.primitive_cube_add(size=0.42, location=(0, -0.30, 1.02))
        ap = bpy.context.active_object
        ap.scale = (0.92, 0.14, 1.55)
        r.add(ap, P["apron"]).name = "Apron"

    # long coat for commissioner
    if cfg.get("coat_tan"):
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.46, radius2=0.38,
                                        depth=1.05, location=(0, 0, 0.72))
        c = bpy.context.active_object
        c.scale = (1.0, 0.82, 1.0)
        r.add(c, P["coat_tan"]).name = "Coat"
        # collar lapels
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(size=0.16, location=(sx * 0.14, -0.33, 1.38))
            lp = bpy.context.active_object
            lp.scale = (1.0, 0.28, 1.9)
            lp.rotation_euler = (0, sx * 0.35, 0)
            r.add(lp, P["coat_tan"]).name = f"Lapel{sx}"

    # white doctor coat
    if cfg.get("coat_white"):
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.43, radius2=0.37,
                                        depth=0.95, location=(0, 0, 0.78))
        c = bpy.context.active_object
        c.scale = (1.0, 0.84, 1.0)
        r.add(c, P["coat_white"]).name = "Coat"
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(size=0.15, location=(sx * 0.135, -0.325, 1.34))
            lp = bpy.context.active_object
            lp.scale = (1.0, 0.26, 1.8)
            lp.rotation_euler = (0, sx * 0.32, 0)
            r.add(lp, P["coat_white"]).name = f"Lapel{sx}"

    # ---- shoulders & arms ----
    arm_mat = P[cfg.get("jacket", "suit_gray")]
    hand_mat = P[cfg.get("skin", "skin")]
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.185,
                                              location=(sx * 0.415, 0, 1.42))
        r.add(bpy.context.active_object, arm_mat).name = f"Shoulder{sx}"
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.115, depth=0.60,
                                            location=(sx * 0.50, -0.04, 1.10))
        arm = bpy.context.active_object
        arm.rotation_euler = (0.10, sx * 0.30, 0)
        r.add(arm, arm_mat).name = f"Arm{sx}"
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.115,
                                              location=(sx * 0.60, -0.12, 0.80))
        r.add(bpy.context.active_object, hand_mat).name = f"Hand{sx}"

    # ---- neck & head (cartoon proportions: big head) ----
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.115, depth=0.16,
                                        location=(0, 0, 1.545))
    r.add(bpy.context.active_object, P[cfg.get("skin", "skin")]).name = "Neck"

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.30,
                                          location=(0, -0.02, 1.87))
    head = bpy.context.active_object
    head.scale = (0.95, 0.92, 1.06)
    r.add(head, P[cfg.get("skin", "skin")]).name = "Head"

    # nose
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.055, radius2=0.012,
                                    depth=0.12, location=(0, -0.315, 1.86))
    nose = bpy.context.active_object
    nose.rotation_euler = (-math.pi / 2 + 0.25, 0, 0)
    r.add(nose, P[cfg.get("skin", "skin")]).name = "Nose"

    # brows
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=0.09, location=(sx * 0.115, -0.275, 1.965))
        br = bpy.context.active_object
        br.scale = (1.25, 0.35, 0.42)
        br.rotation_euler = (0, 0, sx * cfg.get("brow_tilt", 0.12))
        r.add(br, P[cfg.get("hair", "hair_dark")]).name = f"Brow{sx}"

    # eyes: whites + dark pupils
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.055,
                                              location=(sx * 0.115, -0.272, 1.905))
        r.add(bpy.context.active_object, P["shirt"], smooth=True).name = f"Eye{sx}"
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.026,
                                              location=(sx * 0.115, -0.318, 1.905))
        r.add(bpy.context.active_object, P["black"], smooth=True).name = f"Pupil{sx}"

    # ---- hair styles ----
    hair = P[cfg.get("hair", "hair_dark")]
    style = cfg.get("hairstyle", "sleek")
    if style == "sleek":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.315,
                                              location=(0, 0.015, 1.945))
        h = bpy.context.active_object
        h.scale = (0.97, 0.95, 0.88)
        r.add(h, hair).name = "Hair"
    elif style == "gray_swept":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.32,
                                              location=(0, 0.03, 1.96))
        h = bpy.context.active_object
        h.scale = (1.0, 0.98, 0.85)
        r.add(h, hair).name = "Hair"
        for sx in (-1, 1):  # sideburns
            bpy.ops.mesh.primitive_cube_add(size=0.09, location=(sx * 0.285, -0.10, 1.83))
            sb = bpy.context.active_object
            sb.scale = (0.55, 1.1, 1.5)
            r.add(sb, hair).name = f"Side{sx}"
    elif style == "bald_gray":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.312,
                                              location=(0, 0.055, 1.93))
        h = bpy.context.active_object
        h.scale = (1.0, 0.92, 0.80)
        r.add(h, hair).name = "Hair"

    # ---- facial hair ----
    fh = cfg.get("facial")
    if fh == "goatee":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.085,
                                              location=(0, -0.26, 1.70))
        g = bpy.context.active_object
        g.scale = (0.9, 0.75, 1.25)
        r.add(g, hair).name = "Goatee"
    elif fh == "mustache":
        bpy.ops.mesh.primitive_cube_add(size=0.14, location=(0, -0.305, 1.795))
        m = bpy.context.active_object
        m.scale = (1.35, 0.42, 0.42)
        r.add(m, hair).name = "Mustache"
    elif fh == "full_beard":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.235,
                                              location=(0, -0.135, 1.735))
        b = bpy.context.active_object
        b.scale = (1.02, 0.92, 1.02)
        r.add(b, hair).name = "Beard"
        # carve face front: pull beard back a touch
        b.location.y = -0.10

    # ---- hats ----
    hat = cfg.get("hat")
    if hat == "fedora":
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.40, depth=0.045,
                                            location=(0, -0.01, 2.10))
        r.add(bpy.context.active_object, P[cfg.get("hat_mat", "hat_gray")]).name = "Brim"
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.235, depth=0.22,
                                            location=(0, -0.01, 2.20))
        crown = bpy.context.active_object
        crown.scale = (1.0, 1.05, 1.0)
        r.add(crown, P[cfg.get("hat_mat", "hat_gray")]).name = "Crown"
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.245, depth=0.05,
                                            location=(0, -0.01, 2.13))
        r.add(bpy.context.active_object, P["black"]).name = "Band"

    # ---- props ----
    prop = cfg.get("prop")
    if prop == "newspaper":
        bpy.ops.mesh.primitive_cube_add(size=0.34, location=(0.60, -0.30, 0.95))
        n = bpy.context.active_object
        n.scale = (0.75, 0.06, 1.0)
        n.rotation_euler = (0.15, 0.35, 0.12)
        r.add(n, P["paper"]).name = "Newspaper"
    elif prop == "magnifier":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.105, minor_radius=0.018,
                                         major_segments=20, minor_segments=8,
                                         location=(0.62, -0.28, 1.02))
        mg = bpy.context.active_object
        mg.rotation_euler = (0.3, 0.5, 0)
        r.add(mg, P["steel"]).name = "MagnifierRim"
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.095, depth=0.012,
                                            location=(0.62, -0.28, 1.02))
        gl = bpy.context.active_object
        gl.rotation_euler = (0.3, 0.5, 0)
        r.add(gl, P["glass"]).name = "Lens"
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.022, depth=0.16,
                                            location=(0.70, -0.22, 0.90))
        hd = bpy.context.active_object
        hd.rotation_euler = (0.3, 0.5, 0)
        r.add(hd, P["black"]).name = "Handle"
    elif prop == "stethoscope":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.145, minor_radius=0.016,
                                         major_segments=20, minor_segments=8,
                                         location=(0, -0.245, 1.42))
        st = bpy.context.active_object
        st.rotation_euler = (1.35, 0, 0)
        r.add(st, P["black"]).name = "StethoLoop"
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.014, depth=0.22,
                                            location=(0.09, -0.30, 1.22))
        tb = bpy.context.active_object
        tb.rotation_euler = (0.35, 0, -0.4)
        r.add(tb, P["black"]).name = "Tube"
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.055, depth=0.022,
                                            location=(0.125, -0.335, 1.11))
        di = bpy.context.active_object
        di.rotation_euler = (1.2, 0, -0.4)
        r.add(di, P["steel"]).name = "Disc"

    # ---- export ----
    bpy.ops.object.select_all(action="DESELECT")
    for obj in r.parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = r.parts[0]
    path = os.path.join(OUT, f"{name}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB",
                              use_selection=True, export_apply=True)

    # ---- preview render ----
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(material("fl", (0.12, 0.10, 0.09), roughness=0.5))

    for nm, loc, pw, sz, col in (
            ("K", (2.6, -3.0, 3.2), 650, 2.6, (1.0, 0.93, 0.82)),
            ("F", (-2.8, -1.6, 2.0), 180, 3.0, (0.75, 0.78, 1.0)),
            ("R", (-1.0, 3.0, 2.8), 380, 2.2, (1.0, 0.75, 0.55))):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.size, ld.color = pw, sz, col
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        aim(lo, (0, 0, 1.2))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 48
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    cam.location = (2.05, -3.35, 2.15)
    aim(cam, (0, 0, 1.12))
    scene = bpy.context.scene
    scene.camera = cam
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.017, 0.015, 0.02, 1)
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
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    bpy.ops.render.render(write_still=True)

    polys = sum(len(o.data.polygons) for o in r.parts)
    print(f"{name}: {len(r.parts)} parts, {polys} polys, "
          f"{os.path.getsize(path) // 1024} KB, preview ok")


ROLES = [
    ("role_mafia", {  # тёмный жилет, эспаньолка, шрам (по арту «Мафия»)
        "jacket": "suit_black", "vest": True, "hair": "hair_dark", "hairstyle": "sleek",
        "facial": "goatee", "brow_tilt": 0.22, "prop": None}),
    ("role_commissioner", {  # федора, бежевый плащ, лупа
        "jacket": "coat_tan", "coat_tan": True, "hat": "fedora", "hat_mat": "hat_tan",
        "hair": "hair_dark", "hairstyle": "sleek", "facial": "mustache",
        "prop": "magnifier", "brow_tilt": 0.15}),
    ("role_doctor", {  # белый халат, седая борода, стетоскоп
        "jacket": "coat_white", "coat_white": True, "hair": "hair_gray",
        "hairstyle": "bald_gray", "facial": "full_beard", "prop": "stethoscope",
        "brow_tilt": 0.05}),
    ("role_civilian", {  # серый костюм, фартук, газета
        "jacket": "suit_gray", "apron": True, "hair": "hair_dark",
        "hairstyle": "sleek", "prop": "newspaper", "brow_tilt": 0.30}),
]

for name, cfg in ROLES:
    build_character(name, cfg)

print("ALL DONE")
