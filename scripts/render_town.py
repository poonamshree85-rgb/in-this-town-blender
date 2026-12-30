#!/usr/bin/env python3
import argparse
import json
import math
import os
import sys
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
FACES_DIR = BUILD / "faces"


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.65, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def add_box(name, size, loc, mat, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def build_golden_hour_lighting(scene):
    world = bpy.data.worlds.new("GoldenHour")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    bg = nodes.get("Background")
    bg.inputs["Color"].default_value = (1.0, 0.72, 0.48, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    # Primary hard sun
    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 4.2
    sun_data.color = (1.0, 0.85, 0.65)
    sun_data.angle = math.radians(1.5)
    sun = bpy.data.objects.new("SunKey", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52), math.radians(18), math.radians(32))

    # Weak cool fill light so shadows never go black
    fill_data = bpy.data.lights.new("FillLight", type="SUN")
    fill_data.energy = 0.55
    fill_data.color = (0.65, 0.78, 1.0)
    fill = bpy.data.objects.new("FillLight", fill_data)
    scene.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(65), math.radians(-20), math.radians(-145))


def build_environment():
    road_mat = make_mat("Road", (0.16, 0.17, 0.19), roughness=0.85)
    sidewalk_mat = make_mat("Sidewalk", (0.68, 0.66, 0.62), roughness=0.82)
    grass_mat = make_mat("Grass", (0.24, 0.48, 0.20), roughness=0.92)
    stripe_mat = make_mat("Stripe", (0.95, 0.85, 0.30), roughness=0.5)
    bldg_mats = [
        make_mat("Bldg1", (0.86, 0.62, 0.48), roughness=0.78),
        make_mat("Bldg2", (0.55, 0.66, 0.78), roughness=0.78),
        make_mat("Bldg3", (0.88, 0.80, 0.62), roughness=0.78),
    ]
    win_mat = make_mat("Window", (0.98, 0.82, 0.52), roughness=0.2, metallic=0.1)
    trunk_mat = make_mat("Trunk", (0.34, 0.22, 0.14), roughness=0.9)
    leaf_mat = make_mat("Leaves", (0.28, 0.55, 0.22), roughness=0.85)
    pole_mat = make_mat("Pole", (0.18, 0.20, 0.22), roughness=0.4, metallic=0.6)
    lamp_mat = make_mat("LampGlow", (1.0, 0.88, 0.55), roughness=0.1)
    banner_mat = make_mat("Banner", (0.92, 0.24, 0.28), roughness=0.6)

    # Ground planes
    add_box("Road", (12, 48, 0.2), (0, 0, -0.1), road_mat)
    add_box("SidewalkL", (6, 48, 0.32), (-8.5, 0, -0.02), sidewalk_mat)
    add_box("SidewalkR", (6, 48, 0.32), (8.5, 0, -0.02), sidewalk_mat)
    add_box("GrassL", (24, 48, 0.22), (-23, 0, -0.08), grass_mat)
    add_box("GrassR", (24, 48, 0.22), (23, 0, -0.08), grass_mat)

    for y in range(-18, 22, 4):
        add_box(f"Stripe_{y}", (0.25, 1.8, 0.22), (0, y, -0.07), stripe_mat)

    # Buildings lining the street
    for i, y in enumerate(range(-12, 16, 7)):
        add_box(f"BldgL_{i}", (5.5, 5.8, 8.0 + (i % 2) * 2.5), (-11.5, y, 4.0), bldg_mats[i % 3])
        add_box(f"BldgR_{i}", (5.5, 5.8, 7.5 + ((i + 1) % 2) * 3.0), (11.5, y, 3.8), bldg_mats[(i + 1) % 3])
        add_box(f"WinL_{i}", (0.2, 2.2, 1.6), (-8.7, y, 4.8), win_mat)
        add_box(f"WinR_{i}", (0.2, 2.2, 1.6), (8.7, y, 4.8), win_mat)

    # Streetlamps & Trees
    for y in (-8, 0, 8, 16):
        for side in (-5.2, 5.2):
            add_box(f"Pole_{side}_{y}", (0.18, 0.18, 4.8), (side, y, 2.4), pole_mat)
            add_box(f"Lamp_{side}_{y}", (0.55, 0.55, 0.35), (side, y, 4.9), lamp_mat)
        for side in (-6.8, 6.8):
            add_box(f"Trunk_{side}_{y}", (0.45, 0.45, 2.2), (side, y + 3.0, 1.1), trunk_mat)
            add_box(f"Crown_{side}_{y}", (2.2, 2.2, 2.0), (side, y + 3.0, 3.0), leaf_mat)

    # Town Banner high above the street
    add_box("TownBanner", (9.6, 0.15, 1.1), (0, -2.0, 4.6), banner_mat)


def make_face_material(face_name: str):
    mat = bpy.data.materials.new(f"Face_{face_name}")
    mat.use_nodes = True
    mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else "HASHED"
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img_path = FACES_DIR / f"{face_name}.png"
    if not img_path.exists():
        img_path = FACES_DIR / "smile.png"
    img = bpy.data.images.load(str(img_path), check_existing=True)
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.4
    return mat


def build_character(name, skin, shirt, pants, hair, has_backpack=False):
    root = bpy.data.objects.new(f"Char_{name}", None)
    bpy.context.scene.collection.objects.link(root)

    skin_m = make_mat(f"{name}_skin", skin, roughness=0.55)
    shirt_m = make_mat(f"{name}_shirt", shirt, roughness=0.82)
    pants_m = make_mat(f"{name}_pants", pants, roughness=0.88)
    hair_m = make_mat(f"{name}_hair", hair, roughness=0.65)

    # Classic blocky Roblox R6 proportions
    torso = add_box(f"{name}_Torso", (1.0, 0.55, 1.1), (0, 0, 1.55), shirt_m, root)
    head = add_box(f"{name}_Head", (0.72, 0.72, 0.72), (0, 0, 2.48), skin_m, root)
    add_box(f"{name}_HairTop", (0.78, 0.78, 0.28), (0, -0.02, 2.86), hair_m, root)
    arm_l = add_box(f"{name}_ArmL", (0.42, 0.42, 1.05), (-0.74, 0, 1.55), shirt_m, root)
    arm_r = add_box(f"{name}_ArmR", (0.42, 0.42, 1.05), (0.74, 0, 1.55), shirt_m, root)
    leg_l = add_box(f"{name}_LegL", (0.46, 0.48, 1.0), (-0.26, 0, 0.5), pants_m, root)
    leg_r = add_box(f"{name}_LegR", (0.46, 0.48, 1.0), (0.26, 0, 0.5), pants_m, root)

    if has_backpack:
        pack_m = make_mat(f"{name}_pack", (0.42, 0.16, 0.12), roughness=0.9)
        add_box(f"{name}_Backpack", (0.78, 0.42, 0.92), (0, -0.45, 1.55), pack_m, root)

    # Face plane on +Y front of head
    bpy.ops.mesh.primitive_plane_add(size=0.68, location=(0, 0.37, 2.48))
    face_plane = bpy.context.active_object
    face_plane.name = f"{name}_Face"
    face_plane.rotation_euler = (math.radians(90), 0, 0)
    face_plane.parent = root
    face_plane.data.materials.append(make_face_material("smile"))

    return {
        "root": root,
        "head": head,
        "face": face_plane,
        "arm_l": arm_l,
        "arm_r": arm_r,
        "leg_l": leg_l,
        "leg_r": leg_r,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seg-index", type=int, default=0)
    parser.add_argument("--seg-count", type=int, default=1)
    parser.add_argument("--scale", type=int, default=50, help="Resolution percentage")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    timings = json.loads((BUILD / "timings.json").read_text(encoding="utf-8"))
    fps = timings["fps"]
    total_frames = timings["total_frames"]

    seg_len = math.ceil(total_frames / args.seg_count)
    f_start = args.seg_index * seg_len + 1
    f_end = min((args.seg_index + 1) * seg_len, total_frames)

    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 16
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = False
        if hasattr(scene.eevee, "shadow_ray_count"):
            scene.eevee.shadow_ray_count = 1
        if hasattr(scene.eevee, "shadow_step_count"):
            scene.eevee.shadow_step_count = 4
    scene.render.resolution_x = timings["width"]
    scene.render.resolution_y = timings["height"]
    scene.render.resolution_percentage = args.scale
    scene.render.fps = fps
    scene.frame_start = f_start
    scene.frame_end = f_end
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"

    out_dir = BUILD / "segments"
    out_dir.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_dir / f"seg_{args.seg_index:02d}.mp4")

    build_golden_hour_lighting(scene)
    build_environment()

    cast = {
        "aven": build_character("aven", (0.98, 0.80, 0.65), (0.96, 0.44, 0.14), (0.14, 0.16, 0.22), (0.08, 0.08, 0.10), has_backpack=True),
        "rose": build_character("rose", (0.98, 0.84, 0.72), (0.12, 0.12, 0.16), (0.78, 0.16, 0.20), (0.10, 0.08, 0.10)),
        "leo": build_character("leo", (0.96, 0.78, 0.62), (0.18, 0.22, 0.26), (0.10, 0.78, 0.88), (0.08, 0.09, 0.12)),
        "mina": build_character("mina", (0.98, 0.85, 0.74), (0.58, 0.88, 0.72), (0.28, 0.30, 0.36), (0.22, 0.16, 0.12)),
    }

    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.lens = 28.0
    cam = bpy.data.objects.new("MainCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Animate every beat frame-by-frame
    for beat in timings["beats"]:
        b_start = max(1, int(round(beat["start"] * fps)) + 1)
        b_end = max(b_start, int(round(beat["end"] * fps)))
        actors = beat["actors"]

        for name, c in cast.items():
            if name in actors:
                info = actors[name]
                px, py, pz = info["pos"]
                c["root"].hide_render = False
                c["root"].location = (px, py, pz)
                c["face"].data.materials[0] = make_face_material(info["face"])
                c["root"].keyframe_insert(data_path="location", frame=b_start)
                # Continuous bob & arm/leg motion across beat
                mid = (b_start + b_end) // 2
                c["root"].location = (px, py, pz + 0.16)
                c["root"].keyframe_insert(data_path="location", frame=mid)
                c["root"].location = (px, py, pz + 0.04)
                c["root"].keyframe_insert(data_path="location", frame=b_end)

                c["arm_l"].rotation_euler = (math.radians(-45), 0, 0)
                c["arm_r"].rotation_euler = (math.radians(45), 0, 0)
                c["arm_l"].keyframe_insert(data_path="rotation_euler", frame=b_start)
                c["arm_r"].keyframe_insert(data_path="rotation_euler", frame=b_start)
                c["arm_l"].rotation_euler = (math.radians(55), 0, 0)
                c["arm_r"].rotation_euler = (math.radians(-55), 0, 0)
                c["arm_l"].keyframe_insert(data_path="rotation_euler", frame=b_end)
                c["arm_r"].keyframe_insert(data_path="rotation_euler", frame=b_end)
            else:
                c["root"].location = (999, 999, -999)
                c["root"].keyframe_insert(data_path="location", frame=b_start)
                c["root"].keyframe_insert(data_path="location", frame=b_end)

        # Dynamic snx-style LINEAR camera push-in on +Y side looking at focus actor
        focus = beat["focus"]
        fx, fy, fz = actors.get(focus, {"pos": [0, 0, 1.5]})["pos"]
        dutch = math.radians(beat.get("dutch", 0.0))
        cam_mode = beat.get("cam", "push_in")
        y_start = fy + (6.8 if cam_mode != "close_push" else 4.6)
        y_end = fy + (5.0 if cam_mode != "crash_push" else 3.4)

        cam.location = (fx + 0.35, y_start, fz + 1.8)
        direction = Vector((fx, fy, fz + 1.7)) - cam.location
        rot = direction.to_track_quat("-Z", "Y").to_euler()
        rot.y += dutch
        cam.rotation_euler = rot
        cam.keyframe_insert(data_path="location", frame=b_start)
        cam.keyframe_insert(data_path="rotation_euler", frame=b_start)

        cam.location = (fx - 0.15, y_end, fz + 1.75)
        direction = Vector((fx, fy, fz + 1.75)) - cam.location
        rot = direction.to_track_quat("-Z", "Y").to_euler()
        rot.y -= dutch * 0.4
        cam.rotation_euler = rot
        cam.keyframe_insert(data_path="location", frame=b_end)

    # Set LINEAR interpolation for all camera keys
    if cam.animation_data and cam.animation_data.action:
        for fc in cam.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    bpy.ops.render.render(animation=True)
    print(f"Rendered segment {args.seg_index}: frames {f_start}..{f_end}")


if __name__ == "__main__":
    main()
