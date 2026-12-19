# SPDX-License-Identifier: GPL-3.0-only
"""Import a generated campus GLB and prepare a local Blender scene."""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--render", type=Path, help="Optional path for a PNG proof")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not bpy.app.background:
        parser.error("Run this script in a separate Blender background process.")
    if args.source.suffix.lower() != ".glb" or args.destination.suffix.lower() != ".blend":
        parser.error("Expected input.glb and output.blend.")
    if not args.source.is_file():
        parser.error("Source file not found.")
    if args.destination.exists():
        parser.error("Choose a new .blend destination.")
    if args.render and (args.render.suffix.lower() != ".png" or args.render.exists()):
        parser.error("Choose a new .png destination.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(filepath=str(args.source.resolve()))
    if "FINISHED" not in result:
        raise RuntimeError("glTF import failed")
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    print(f"Imported {len(scene.objects)} objects and {len(bpy.data.meshes)} meshes")
    bpy.ops.object.camera_add(location=(43, -111, 75))
    scene.camera = bpy.context.object
    cam = scene.camera
    cam.rotation_euler = (Vector((0, 0, 4)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 127
    cam.data.clip_end = 600
    bpy.ops.object.light_add(type="SUN", location=(-35, -42, 50))
    sun = bpy.context.object
    sun.rotation_euler = Vector((32, 21, -50)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 3.1
    sun.data.angle = math.radians(7)
    scene.world = bpy.data.worlds.new("Morning")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (.73, .94, .98, 1)
    sky.inputs["Strength"].default_value = .76
    scene.view_settings.view_transform = "AgX"
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 8
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.wm.save_as_mainfile(filepath=str(args.destination.resolve()), compress=True)
    if args.render:
        scene.render.filepath = str(args.render.resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
