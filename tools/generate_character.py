#!/usr/bin/env python3
"""DarkMafia character: beautiful low-poly hooded skull figure -> GLB + preview.

Run:  LD_LIBRARY_PATH=tools/stubs .venv/bin/python tools/generate_character.py
"""
import math
import os
import random

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "models")
os.makedirs(OUT, exist_ok=True)
random.seed(11)


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smooth(obj, enabled=True):
    for p in obj.data.polygons:
        p.use_smooth = enabled


def material(name, color, metallic=0.0, roughness=0.5, coat=0.0,
             emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def area_light(name, loc, power, size, color, target):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    aim(obj, target)
    return obj


clean_scene()
scene = bpy.context.scene

# ---- materials (flat-shaded low-poly palette: dark + violet + gold) ----
mat_cloak = material("CloakDark", (0.045, 0.03, 0.075), metallic=0.15, roughness=0.62)
mat_cloth = material("ClothViolet", (0.10, 0.035, 0.19), metallic=0.1, roughness=0.55)
mat_gold = material("Gold", (0.86, 0.58, 0.22), metallic=1.0, roughness=0.28)
mat_bone = material("Bone", (0.72, 0.68, 0.62), metallic=0.0, roughness=0.5)
mat_eye = material("GlowViolet", (0.35, 0.1, 0.9), roughness=0.3,
                   emission=(0.55, 0.25, 1.0), emission_strength=6.0)
mat_crystal = material("VioletCrystal", (0.13, 0.03, 0.26), metallic=0.9,
                       roughness=0.12, coat=1.0)
mat_dark = material("DarkMetal", (0.05, 0.05, 0.07), metallic=0.9, roughness=0.35)

asset = []
def add(obj, mat, flat=True):
    smooth(obj, enabled=not flat)
    obj.data.materials.append(mat)
    asset.append(obj)
    return obj

# ---- cloak: wide faceted cone skirt ----
bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.62, radius2=0.30,
                                depth=1.15, location=(0, 0, 0.575))
add(bpy.context.active_object, mat_cloak).name = "Cloak"

# ---- torso: faceted tapered cylinder ----
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.32, depth=0.62,
                                    location=(0, 0, 1.42))
add(bpy.context.active_object, mat_cloth).name = "Torso"

# ---- gold belt ----
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.345, depth=0.09,
                                    location=(0, 0, 1.14))
add(bpy.context.active_object, mat_gold).name = "Belt"

# ---- shoulders: faceted spheres ----
for sx, nm in ((-1, "ShoulderL"), (1, "ShoulderR")):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.20,
                                          location=(sx * 0.36, 0, 1.62))
    add(bpy.context.active_object, mat_cloth).name = nm

# ---- arms: angled cylinders + hands ----
for sx, nm in ((-1, "L"), (1, "R")):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.105, depth=0.62,
                                        location=(sx * 0.47, -0.05, 1.28))
    arm = bpy.context.active_object
    arm.rotation_euler = (0.12, sx * 0.35, 0)
    add(arm, mat_cloak).name = f"Arm{nm}"
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.115,
                                          location=(sx * 0.58, -0.12, 0.95))
    add(bpy.context.active_object, mat_bone).name = f"Hand{nm}"

# ---- legs: boots ----
for sx, nm in ((-1, "L"), (1, "R")):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.125, depth=0.52,
                                        location=(sx * 0.18, 0, 0.28))
    add(bpy.context.active_object, mat_dark).name = f"Leg{nm}"
    bpy.ops.mesh.primitive_cube_add(size=0.24, location=(sx * 0.18, -0.08, 0.07))
    boot = bpy.context.active_object
    boot.scale = (1.0, 1.55, 0.62)
    add(boot, mat_dark).name = f"Boot{nm}"

# ---- hood: faceted cone over the head ----
bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.34, radius2=0.07,
                                depth=0.72, location=(0, 0.06, 2.12))
hood = bpy.context.active_object
hood.rotation_euler = (0.22, 0, 0)
add(hood, mat_cloak).name = "Hood"

# ---- skull face: faceted icosphere, slightly forward ----
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.215,
                                      location=(0, -0.10, 1.94))
skull = bpy.context.active_object
skull.scale = (1.0, 0.92, 1.12)
add(skull, mat_bone).name = "Skull"

# jaw
bpy.ops.mesh.primitive_cube_add(size=0.20, location=(0, -0.16, 1.80))
jaw = bpy.context.active_object
jaw.scale = (0.85, 0.9, 0.55)
add(jaw, mat_bone).name = "Jaw"

# ---- glowing violet eyes ----
for sx in (-1, 1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.052,
                                          location=(sx * 0.085, -0.285, 1.965))
    add(bpy.context.active_object, mat_eye).name = f"Eye{'L' if sx < 0 else 'R'}"

# ---- gold trim: collar + shoulder shard ----
bpy.ops.mesh.primitive_torus_add(major_radius=0.30, minor_radius=0.035,
                                 major_segments=24, minor_segments=10,
                                 location=(0, 0, 1.72))
add(bpy.context.active_object, mat_gold).name = "Collar"

# ---- violet crystal on the belt + crystal staff in right hand ----
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.09,
                                      location=(0, -0.32, 1.14))
gem = bpy.context.active_object
gem.scale = (1, 0.7, 1.3)
add(gem, mat_crystal).name = "BeltGem"

bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.035, depth=1.55,
                                    location=(0.62, -0.14, 1.05))
staff = bpy.context.active_object
staff.rotation_euler = (0.10, 0.16, 0)
add(staff, mat_gold).name = "Staff"

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.16,
                                      location=(0.74, -0.22, 1.86))
cr = bpy.context.active_object
cr.scale = (1, 1, 1.65)
cr.rotation_euler = (0.18, 0.12, 0.4)
add(cr, mat_crystal).name = "StaffCrystal"

# small floating shards near the staff crystal
for i in range(3):
    ang = i * 2.1
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=1, radius=0.035 + 0.012 * i,
        location=(0.74 + 0.24 * math.cos(ang), -0.22 + 0.12 * math.sin(ang),
                  1.86 + 0.18 * math.sin(ang * 1.7)))
    sh = bpy.context.active_object
    sh.scale = (1, 1, 1.8)
    sh.rotation_euler = (random.uniform(0, 3),) * 3
    add(sh, mat_crystal).name = f"Shard{i}"

# ---- floor for the preview render only ----
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
floor = bpy.context.active_object
floor.name = "Floor"
floor.data.materials.append(material("Floor", (0.02, 0.02, 0.03),
                                     metallic=0.6, roughness=0.4))

# ---- lights + camera + world ----
area_light("Key", (3.2, -3.4, 3.6), 700, 2.6, (1.0, 0.95, 0.88), (0, 0, 1.2))
area_light("Fill", (-3.2, -1.8, 2.2), 200, 3.0, (0.72, 0.78, 1.0), (0, 0, 1.2))
area_light("Rim", (-1.2, 3.4, 3.0), 480, 2.2, (0.62, 0.42, 1.0), (0, 0, 1.5))

cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 50
cam = bpy.data.objects.new("Camera", cam_data)
bpy.context.collection.objects.link(cam)
cam.location = (2.9, -3.6, 2.1)
aim(cam, (0, 0, 1.15))
scene.camera = cam

world = bpy.data.worlds.new("World")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.006, 0.007, 0.013, 1.0)
scene.world = world

# ---- export GLB (character only) ----
bpy.ops.object.select_all(action="DESELECT")
for obj in asset:
    obj.select_set(True)
bpy.context.view_layer.objects.active = asset[0]
glb_path = os.path.join(OUT, "dark_mafia_character.glb")
bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB",
                          use_selection=True, export_apply=True)
print("GLB:", glb_path)

# ---- preview render ----
preview = os.path.join(OUT, "dark_mafia_character_preview.png")
try:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 800
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = preview
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    bpy.ops.render.render(write_still=True)
    print("Preview:", preview)
except Exception as exc:
    print("Render skipped:", exc)

verts = sum(len(o.data.vertices) for o in asset)
polys = sum(len(o.data.polygons) for o in asset)
print(f"Character: {len(asset)} objects, {verts} verts, {polys} polys")
for p in (glb_path, preview):
    if os.path.exists(p):
        print(f"  {os.path.basename(p)}: {os.path.getsize(p) / 1024:.0f} KB")
