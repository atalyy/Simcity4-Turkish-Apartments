"""Headless CPU BAT camera renders. Run with Blender --background --threads 1."""
import argparse
import json
from itertools import product
from math import ceil, cos, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bat_lod import LOD_MAX, LOD_MIN
from yildiz_scene import WEATHER, build


CELL_PX = (8, 16, 32, 73, 146)
PITCH = (60, 55, 50, 45, 45)
DIRECTIONS = "SENW"


def camera_axes(zoom, rotation):
    yaw, pitch = radians(-67.5 + rotation*90), radians(PITCH[zoom])
    ca, sa, cp, sp = cos(yaw), sin(yaw), cos(pitch), sin(pitch)
    return ((-sa, ca, 0), (-ca*cp, -sa*cp, sp), (ca*sp, sa*sp, cp))


def frame(zoom, rotation):
    right, up, depth = map(Vector, camera_axes(zoom, rotation))
    ppm = CELL_PX[zoom] / (16*(abs(right.x)+abs(right.y)))
    corners = [Vector(xyz) for xyz in product(*zip(LOD_MIN, LOD_MAX))]
    xs, ys = [v.dot(right) for v in corners], [v.dot(up) for v in corners]
    width = 4*ceil(((max(xs)-min(xs))*ppm+8)/4)
    height = 4*ceil(((max(ys)-min(ys))*ppm+8)/4)
    cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    return (right, up, depth), (cx, cy, ppm, width, height)


def setup():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.adaptive_threshold = .025
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    scene.cycles.filter_width = 1.25
    scene.render.threads_mode = "AUTO"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100
    # Match BAT4Blender's calibrated Filmic / None / exposure 0.0 pipeline.
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    world = bpy.data.worlds.new("Diffuse sky fill")
    world.use_nodes = True
    scene.world = world
    world_shader = world.node_tree.nodes.get("Background")
    camera = bpy.data.objects.new("SC4 orthographic camera", bpy.data.cameras.new("SC4 orthographic"))
    camera.data.type = "ORTHO"
    camera.data.clip_end = 10000
    scene.collection.objects.link(camera)
    scene.camera = camera
    sun = bpy.data.objects.new("SC4 directional key", bpy.data.lights.new("SC4 sun", "SUN"))
    # Sharper solar disc for crisp native Maxis facade/balcony shadow definition.
    sun.data.angle = radians(1.2)
    scene.collection.objects.link(sun)
    fixtures = []
    for name, xyz, max_power in (
        ("Door porch", (.40,-9.60,3.51), 85),
        ("Open balcony fixture", (4.50,-9.38,10.77), 38),
        ("Stairwell landing fixture", (.40,-8.31,7.52), 26),
    ):
        lamp = bpy.data.objects.new(name, bpy.data.lights.new(name, "POINT"))
        scene.collection.objects.link(lamp)
        lamp.location = xyz
        lamp.data.color = (1,.66,.34)
        lamp.data.shadow_soft_size = .16
        fixtures.append((lamp, max_power))
    return scene, camera, sun, world_shader, fixtures


def lighting(rotation, night, sun, sky, fixtures, emitters):
    # Match BAT4Max/BAT4Blender sun orientation (-474, -352, 575) rotated per camera view.
    base_dir = Vector((-474.0, -352.0, 575.0)).normalized()
    angle = radians(rotation * 90)
    ca, sa = cos(angle), sin(angle)
    direction = Vector((
        base_dir.x * ca - base_dir.y * sa,
        base_dir.x * sa + base_dir.y * ca,
        base_dir.z,
    ))
    sun.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    # Calibrated against 11 native Maxis residential apartments:
    # neutral-warm crisp sunlit key vs cool sky-blue shadow fill (day),
    # and authentic cool blue-violet MaxisNite twilight (night).
    sun.data.energy = .52 if night else 5.40
    sun.data.color = (.34, .44, .95) if night else (1.0, .97, .91)
    sky.inputs["Color"].default_value = (.13, .18, .48, 1.0) if night else (.35, .49, .88, 1.0)
    sky.inputs["Strength"].default_value = .52 if night else .32
    for lamp, power in fixtures:
        lamp.data.energy = power if night else 0
    for shader, strength in emitters:
        shader.inputs["Emission Strength"].default_value = strength * 2.1 if night else 0


def position(scene, camera, axes, framing, supersampling):
    right, up, depth = axes
    cx, cy, ppm, width, height = framing
    camera.location = cx*right + cy*up + 120*depth
    camera.rotation_euler = (-depth).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale = max(width,height)/ppm
    scene.render.resolution_x = width*supersampling
    scene.render.resolution_y = height*supersampling


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def render_set(output, condition, source, old, draft, resume):
    output.mkdir(parents=True, exist_ok=True)
    emitters = build(condition)
    scene, camera, sun, sky, fixtures = setup()
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type == "MESH":
            for point in obj.evaluated_get(depsgraph).bound_box:
                xyz = obj.matrix_world @ Vector(point)
                if any(not LOD_MIN[i]-1e-5 <= xyz[i] <= LOD_MAX[i]+1e-5 for i in range(3)):
                    raise ValueError(f"{obj.name} extends outside BAT LOD: {xyz}")
    axes, framing = frame(4,0)
    position(scene,camera,axes,framing,1)
    lighting(0,False,sun,sky,fixtures,emitters)
    if source:
        bpy.context.preferences.filepaths.save_version = 0
        scene.render.filepath = "//"
        bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
    frames = {}
    for zoom, rotation in ([(4,0)] if draft else product(reversed(range(5)),range(4))):
        label = f"Z{zoom+1}{DIRECTIONS[rotation]}"
        axes, framing = frame(zoom,rotation)
        position(scene,camera,axes,framing,1 if zoom >= 3 else 2)
        frames[label] = {"axes":[list(axis) for axis in axes],"frame":framing,"zoom":zoom,"rotation":rotation}
        for night in ((False,) if draft else (False,True)):
            target = output / f"{label}-{'MN' if night else 'Day'}.png"
            if resume and target.is_file():
                continue
            lighting(rotation,night,sun,sky,fixtures,emitters)
            render(scene,target)
    (output/"frames.json").write_text(json.dumps(frames,indent=2),encoding="utf-8")
    if old:
        bpy.ops.wm.open_mainfile(filepath=str(old))
        scene, camera, sun, sky, fixtures = setup()
        axes, framing = frame(4,0)
        position(scene,camera,axes,framing,1)
        lighting(0,False,sun,sky,fixtures,[])
        render(scene,output/"before-Z5S-Day.png")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--condition", choices=WEATHER, default="normal")
    cli.add_argument("--source", type=Path)
    cli.add_argument("--old", type=Path)
    cli.add_argument("--draft", action="store_true", help="Render only the Z5 south daylight study")
    cli.add_argument("--resume", action="store_true", help="Reuse frames from the same scene, condition and settings")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    render_set(args.output.resolve(),args.condition,args.source and args.source.resolve(),
               args.old and args.old.resolve(),args.draft,args.resume)
