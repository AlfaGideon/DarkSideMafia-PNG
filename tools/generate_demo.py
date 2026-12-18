#!/usr/bin/env python3
"""Procedural 3D demo: headless Blender (pip `bpy`) -> GLB + Cycles preview.

Builds "Dark Sigil": a beveled dark-metal medallion (subdivision surfaces),
a gold rim, and a faceted violet crystal cluster (clean low-poly with
flat shading + PBR materials). Exports a .glb asset and renders a preview.

Run:  LD_LIBRARY_PATH=tools/stubs .venv/bin/python tools/generate_demo.py
"""
import math
import os
import random

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "demo")
os.makedirs(OUT, exist_ok=True)

random.seed(7)


# ---------------------------------------------------------------- helpers
def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smooth(obj, enabled=True):
    for p in obj.data.polygons:
        p.use_smooth = enabled


def add_bevel(obj, width, segments=4, angle=math.radians(40)):
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    m.angle_limit = angle


def add_subsurf(obj, levels=2):
    m = obj.modifiers.new("Subdivision", "SUBSURF")
    m.levels = levels
    m.render_levels = levels


def material(name, color, metallic=0.0, roughness=0.5, coat=0.0,
             noise_roughness=None):
    """Principled BSDF; noise_roughness=(scale, lo, hi) varies roughness."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if noise_roughness:
        scale, lo, hi = noise_roughness
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (lo, lo, lo, 1)
        ramp.color_ramp.elements[1].color = (hi, hi, hi, 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def aim(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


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


# ---------------------------------------------------------------- scene
clean_scene()
scene = bpy.context.scene

mat_dark = material("DarkMetal", (0.032, 0.032, 0.045), metallic=1.0,
                    roughness=0.38, noise_roughness=(14.0, 0.22, 0.55))
mat_gold = material("Gold", (0.86, 0.58, 0.22), metallic=1.0, roughness=0.24)
mat_crystal = material("VioletCrystal", (0.13, 0.03, 0.26), metallic=0.9,
                       roughness=0.12, coat=1.0)
mat_floor = material("Floor", (0.018, 0.018, 0.026), metallic=0.75,
                     roughness=0.3, noise_roughness=(3.0, 0.2, 0.42))

asset = []

# Medallion body
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.2, depth=0.28,
                                    location=(0, 0, 0))
medal = bpy.context.active_object
medal.name = "Medallion"
add_bevel(medal, 0.07, segments=5)
add_subsurf(medal, 2)
smooth(medal)
medal.data.materials.append(mat_dark)
asset.append(medal)

# Inset top plate
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.92, depth=0.07,
                                    location=(0, 0, 0.155))
plate = bpy.context.active_object
plate.name = "InsetPlate"
add_bevel(plate, 0.022, segments=3)
add_subsurf(plate, 1)
smooth(plate)
plate.data.materials.append(mat_dark)
asset.append(plate)

# Gold rim
bpy.ops.mesh.primitive_torus_add(major_radius=1.185, minor_radius=0.052,
                                 major_segments=128, minor_segments=32,
                                 location=(0, 0, 0.105))
rim = bpy.context.active_object
rim.name = "GoldRim"
smooth(rim)
rim.data.materials.append(mat_gold)
asset.append(rim)

# Gold accent ring on the plate
bpy.ops.mesh.primitive_torus_add(major_radius=0.82, minor_radius=0.018,
                                 major_segments=128, minor_segments=16,
                                 location=(0, 0, 0.196))
ring = bpy.context.active_object
ring.name = "AccentRing"
smooth(ring)
ring.data.materials.append(mat_gold)
asset.append(ring)

# Faceted crystal cluster (clean low-poly: flat shading + gloss)
shards = [
    # (x, y, height, radius, tilt)
    (0.00, 0.05, 1.05, 0.34, 0.10),
    (0.30, -0.12, 0.72, 0.26, -0.22),
    (-0.28, -0.05, 0.80, 0.27, 0.18),
    (0.08, 0.32, 0.58, 0.21, -0.30),
    (-0.12, -0.32, 0.62, 0.22, 0.26),
]
for i, (x, y, h, r, tilt) in enumerate(shards):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r,
                                          location=(x, y, 0.19 + h * 0.38))
    sh = bpy.context.active_object
    sh.name = f"Crystal_{i}"
    sh.scale = (1.0, 1.0, h / r * 0.62)
    sh.rotation_euler = (tilt * 0.6, tilt, random.uniform(0, math.pi))
    smooth(sh, enabled=False)  # crisp facets
    sh.data.materials.append(mat_crystal)
    asset.append(sh)

# A few tiny satellite shards on the plate
for i in range(4):
    ang = random.uniform(0, 2 * math.pi)
    d = random.uniform(0.55, 0.72)
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=1, radius=random.uniform(0.05, 0.09),
        location=(d * math.cos(ang), d * math.sin(ang), 0.23))
    sh = bpy.context.active_object
    sh.name = f"Chip_{i}"
    sh.scale = (1.0, 1.0, random.uniform(1.4, 2.1))
    sh.rotation_euler = (random.uniform(-0.4, 0.4),) * 3
    smooth(sh, enabled=False)
    sh.data.materials.append(mat_crystal)
    asset.append(sh)

# Floor (not part of the exported asset)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.165))
floor = bpy.context.active_object
floor.name = "Floor"
floor.data.materials.append(mat_floor)

# ---------------------------------------------------------------- lights
area_light("Key", (2.5, -2.7, 3.1), 520, 2.4, (1.0, 0.96, 0.9), (0, 0, 0.35))
area_light("Fill", (-3.0, -1.7, 1.9), 160, 3.0, (0.72, 0.78, 1.0), (0, 0, 0.35))
area_light("Rim", (-1.3, 3.0, 2.5), 380, 2.2, (0.62, 0.42, 1.0), (0, 0, 0.55))

# ---------------------------------------------------------------- camera
cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 44
cam = bpy.data.objects.new("Camera", cam_data)
bpy.context.collection.objects.link(cam)
cam.location = (2.45, -3.15, 2.05)
aim(cam, (0, 0, 0.42))
scene.camera = cam

# ---------------------------------------------------------------- world
world = bpy.data.worlds.new("World")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.006, 0.007, 0.013, 1.0)
bg.inputs["Strength"].default_value = 1.0
scene.world = world

# ---------------------------------------------------------------- export GLB
bpy.ops.object.select_all(action="DESELECT")
for obj in asset:
    obj.select_set(True)
bpy.context.view_layer.objects.active = asset[0]
glb_path = os.path.join(OUT, "dark_sigil.glb")
bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB",
                          use_selection=True, export_apply=True)
print("GLB exported:", glb_path)

# ---------------------------------------------------------------- render
preview = os.path.join(OUT, "dark_sigil_preview.png")
try:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 160
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 800
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = preview
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    bpy.ops.render.render(write_still=True)
    print("Preview rendered:", preview)
except Exception as exc:  # rendering is a bonus, GLB is the deliverable
    print("Render skipped:", exc)

# ---------------------------------------------------------------- stats
verts = sum(len(o.data.vertices) for o in asset)
polys = sum(len(o.data.polygons) for o in asset)
print(f"Asset: {len(asset)} objects, {verts} vertices, {polys} polygons (base meshes)")
for p in (glb_path, preview):
    if os.path.exists(p):
        print(f"  {os.path.basename(p)}: {os.path.getsize(p) / 1024:.0f} KB")
