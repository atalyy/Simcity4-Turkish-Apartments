"""Create editable Blender models and export evaluated triangles for the SC4 packer."""
import argparse
import json
from math import pi
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import COLORS, DESIGNS

import bpy

STOREY = 3.05


def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
        for block in list(collection):
            if not block.users:
                collection.remove(block)


def material(name):
    key = "KP " + name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    shade = tuple(channel / 255 for channel in COLORS[name])
    mat = bpy.data.materials.new(key)
    mat.diffuse_color = (*shade, 1)
    mat.use_nodes = True
    surface = mat.node_tree.nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = (*shade, 1)
    surface.inputs["Roughness"].default_value = .26 if name in ("glass", "glow") else .78
    if name == "glow":
        surface.inputs["Emission Color"].default_value = (1, .55, .20, 1)
        surface.inputs["Emission Strength"].default_value = .18
    if name in ("beige", "yellow", "pink", "cream", "grey", "tile", "stone", "concrete"):
        nodes = mat.node_tree.nodes
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 28
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .18
        bump.inputs["Distance"].default_value = .075
        mat.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs["Normal"], surface.inputs["Normal"])
    return mat


def shape(name, vertices, faces, finish):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material(finish))
    return obj


def box(name, x, y, z, width, depth, height, finish):
    dx, dy = width / 2, depth / 2
    vertices = [
        (x - dx, y - dy, z), (x + dx, y - dy, z),
        (x + dx, y + dy, z), (x - dx, y + dy, z),
        (x - dx, y - dy, z + height), (x + dx, y - dy, z + height),
        (x + dx, y + dy, z + height), (x - dx, y + dy, z + height),
    ]
    faces = [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    return shape(name, vertices, faces, finish)


def sign(label, x, y, z, width, height, finish="steel"):
    box("Sign fascia", x, y, z, width, .11, height, finish)
    text = bpy.data.curves.new(label, "FONT")
    text.body = label
    text.align_x = "CENTER"
    text.align_y = "CENTER"
    text.size = min(height * .63, width / max(4, len(label)) * 1.26)
    obj = bpy.data.objects.new(label, text)
    bpy.context.collection.objects.link(obj)
    obj.location = (x, y - .058, z + height * .5)
    obj.rotation_euler = (pi / 2, 0, 0)
    text.materials.append(material("white"))


def window(x, front, z, width, height, light, glazed="white"):
    box("PVC window frame", x, front, z, width, .105, height, glazed)
    box("Window pane", x, front - .062, z + .075, width - .15, .036, height - .15,
        "glow" if light else "glass")
    box("Window mullion", x, front - .086, z + .05, .055, .045, height - .10, glazed)
    box("Window sill", x, front - .039, z - .07, width + .18, .21, .081, "trim")


def balcony(x, front, z, width, style, laundry):
    depth = 1.03 if style == "glazed" else .86
    nose = front - depth
    box("Balcony slab", x, front - depth * .5, z, width, depth, .17, "concrete")
    if style == "concrete":
        box("Solid parapet", x, nose + .045, z + .17, width, .12, .86, "concrete")
    elif style == "enclosed":
        box("Enclosed balcony lower panel", x, nose + .075, z + .17, width, .12, .59, "trim")
        for side in (-.31, 0, .31):
            window(x + side * width, nose + .035, z + .76, width * .31, 1.30, False)
    else:
        infill = "glass" if style == "glazed" else "steel"
        if style == "glazed":
            box("Glass balustrade", x, nose + .033, z + .26, width, .035, .72, infill)
        for side in (-.48, -.24, 0, .24, .48):
            box("Balcony rail post", x + side * width, nose, z + .17, .045, .045, .93, "steel")
        box("Balcony handrail", x, nose, z + 1.04, width, .067, .077, "steel")
    if laundry and style != "enclosed":
        box("Clothesline", x, nose + .17, z + 1.63, width * .87, .018, .019, "steel")
        for offset, finish in ((-.26, "linen"), (.00, "blue"), (.24, "linen")):
            box("Hanging laundry", x + offset * width, nose + .17, z + 1.13,
                width * .18, .035, .49, finish)


def roof(width, depth, base, kind):
    box("Cornice", 0, 0, base - .06, width + .54, depth + .55, .24, "trim")
    if kind == "flat":
        box("Flat concrete roof", 0, 0, base + .18, width, depth, .19, "flat")
        for side in (-1, 1):
            box("Roof parapet", side * (width / 2 - .11), 0, base + .18, .22, depth, .64, "concrete")
            box("Roof parapet", 0, side * (depth / 2 - .11), base + .18, width, .22, .64, "concrete")
        box("Stairwell headhouse", width * .18, depth * .10, base + .38,
            min(width * .30, 4.2), 3.3, 1.19, "concrete")
        return
    x, y = (width + .55) / 2, (depth + .55) / 2
    ridge = y if kind == "gable" else y * .43
    rise = min(2.72, width * .17)
    vertices = [(-x, -y, base + .17), (x, -y, base + .17),
                (x, y, base + .17), (-x, y, base + .17),
                (0, -ridge, base + rise), (0, ridge, base + rise)]
    covers = [(3, 0, 4, 5), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)]
    shape("Terracotta roof", vertices, covers, "tile")
    box("Tile ridge", 0, 0, base + rise - .027, .22, ridge * 2, .11, "brick")
    for side in (-1, 1):
        for step in range(1, 7):
            f = step / 7
            box("Roof tile course", side * x * f, 0, base + rise + (.17 - rise) * f,
                .09, (ridge + (y - ridge) * f) * 1.98, .084, "brick" if step % 3 == 0 else "tile")


def add_scene(design):
    w, d = design.width, design.depth
    top = design.floors * STOREY
    front = -d / 2
    box("Stone plinth", 0, 0, 0, w + .25, d + .22, .27, "stone")
    setback = 1.04 if design.plan == "courtyard" else 0
    core_top = top - STOREY if design.plan == "stepped" else top
    box("Masonry main block", 0, setback / 2, .25, w, d - setback, core_top - .25, design.facade)
    cap_w, cap_d = w, d
    if design.plan == "stepped":
        cap_w, cap_d = w * .80, d * .86
        box("Setback roof floor", 0, .30, core_top, cap_w, cap_d, STOREY, design.facade)
    elif design.plan in ("bay", "wing"):
        box("Projecting facade bay", -.21 * w if design.plan == "wing" else 0,
            front + .04, .28, w * (.29 if design.plan == "wing" else .37), 1.13, top - .38,
            "cream" if design.facade != "cream" else "concrete")
    elif design.plan == "courtyard":
        for side in (-1, 1):
            box("Courtyard wing", side * w * .32, front + .39, .28, w * .33, 1.66, top - .40, design.facade)

    door_x = -.29 * w if design.shops else 0
    door_y = front - .38 if design.plan == "bay" else front + .95 if design.plan == "courtyard" else front
    box("Recessed apartment entry", door_x, door_y - .16, .26, 1.28, .37, 2.22, "door")
    box("Lobby glass", door_x, door_y - .36, .56, .94, .03, 1.66, "glow")
    box("Entry canopy", door_x, door_y - .41, 2.55, 1.93, .92, .15, "concrete")
    box("Entry step", door_x, door_y - .53, 0, 1.65, .92, .15, "stone")
    box("Door approach", door_x, front - 1.28, .002, 1.67, 1.84, .038, "concrete")
    sign(design.name, door_x, door_y - .12, 2.73, 3.38, .42)

    if design.shops:
        shop_width = w * .66 / len(design.shops)
        for index, shop in enumerate(design.shops):
            x = -.09 * w + shop_width * (index + .5)
            color = ("green", "red", "blue")[index]
            box("Shopfront glazing", x, front - .61, .30, shop_width - .36, .23, 2.15, "glow")
            box("Shopfront division", x + shop_width * .17, front - .75, .30, .12, .07, 2.15, "steel")
            box("Shop awning", x, front - .89, 2.54, shop_width - .22, .55, .16, color)
            sign(shop, x, front - .68, 2.78, shop_width - .23, .48, color)
    else:
        for side in (-1, 1):
            window(side * w * .27, front + (-.45 if design.plan == "courtyard" else 0),
                   .70, min(1.60, w / 6), 1.27, side == 1)

    for floor in range(1, design.floors):
        level = floor * STOREY
        stepped = design.plan == "stepped" and floor == design.floors - 1
        floor_w = cap_w if stepped else w
        floor_d = cap_d if stepped else d
        floor_front = .30 - floor_d / 2 if stepped else front
        box("Horizontal floor band", 0, .30 if stepped else 0, level, floor_w + .14, floor_d + .14, .12, "trim")
        for column in range(design.columns):
            x = (column - (design.columns - 1) / 2) * floor_w / (design.columns + .28)
            y = floor_front
            if design.plan == "bay" and abs(x) < w * .18:
                y -= .53
            elif design.plan == "wing" and abs(x + w * .21) < w * .14:
                y -= .51
            elif design.plan == "courtyard":
                y += -.45 if abs(x) > w * .16 else 1.04
            bw = min(2.13, floor_w / (design.columns + .45) - .12)
            has_balcony = (column + (floor if design.plan in ("bay", "stepped") else 0)) % 2 == 0
            window(x, y, level + (.20 if has_balcony else .72), bw * .78, 1.64,
                   (floor + column * 3) % 5 < 2, "trim")
            if has_balcony and floor < design.floors:
                balcony(x, y, level + .10, bw, design.balcony,
                        design.style in ("1980s", "1990s", "Garden") and (floor + column) % 3 == 0)
            if not has_balcony and (column + floor) % 3 == 0:
                box("AC condenser", x + bw * .32, y - .19, level + .45, .75, .38, .46, "trim")
                for slot in range(3):
                    box("Condenser vent", x + bw * .32, y - .387, level + .54 + .09 * slot,
                        .58, .027, .032, "steel")
        for side in (-1, 1):
            for row in (-.22, .24):
                px = side * (floor_w / 2 + .06)
                py = floor_d * row
                box("Side window frame", px, py, level + .65, .13, 1.42, 1.50, "trim")
                box("Side window pane", px + side * .083, py, level + .76, .046, 1.19, 1.29,
                    "glow" if (floor + side) % 3 == 0 else "glass")
                box("Side window mullion", px + side * .112, py, level + .73, .04, .065, 1.37, "trim")
            for col in (-.24, .26):
                px = floor_w * col
                py = (.30 if stepped else 0) + floor_d / 2 + .06
                box("Rear window surround", px, py, level + .66, 1.51, .12, 1.51, "trim")
                box("Rear glass", px, py + .07, level + .76, 1.30, .042, 1.32, "glass")

    roof(cap_w, cap_d, top, design.roof)
    for side in (-1, 1):
        bx = cap_w * side * .22
        box("Chimney stack", bx, d * .11, top + .45, .66, .74, 2.04, "brick")
        box("Chimney cap", bx, d * .11, top + 2.48, .84, .89, .15, "stone")
    pole_z = top + (1.11 if design.roof == "flat" else 2.01)
    box("Antenna mast", 1.9, -1.8, pole_z, .08, .083, 1.18, "steel")
    dish = [(1.9,-1.90,pole_z+.86)] + [
        (1.90 + dx, -2.07, pole_z + .86 + dz)
        for dx,dz in ((.41,0),(.29,.23),(0,.34),(-.29,.23),(-.41,0),(-.29,-.23),(0,-.34),(.29,-.23))]
    shape("Satellite dish", dish, [(0,n,1+n%8) for n in range(1,9)], "trim")

    if design.style == "Garden":
        for side in (-1,1):
            x = side * (w / 2 + 1.82)
            for y in (-d / 2 + .95, d / 2 - .6):
                box("Garden planter", x, y, .025, 2.27, 2.75, .22, "stone")
                box("Garden bed", x, y, .24, 2.12, 2.59, .12, "grass")
                box("Tree trunk", x, y, .31, .25, .28, 1.96, "bark")
                vertices = [(x,y,4.09),(x,y,.98),(x+1.12,y,2.49),(x,y+1.05,2.49),
                            (x-1.12,y,2.49),(x,y-1.05,2.49)]
                shape("Courtyard tree", vertices, [(0,n,2+(n-1)%4) for n in range(2,6)]
                      + [(1,2+(n-1)%4,n) for n in range(2,6)], "foliage")


def export(root, design):
    clear()
    bpy.context.scene.unit_settings.system = "METRIC"
    add_scene(design)
    graph = bpy.context.evaluated_depsgraph_get()
    triangles = []
    for obj in bpy.context.scene.objects:
        if obj.type not in {"MESH", "FONT"}:
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        mesh.calc_loop_triangles()
        for triangle in mesh.loop_triangles:
            finish = mesh.materials[triangle.material_index].name.removeprefix("KP ")
            coords = [
                [round(component, 4) for component in evaluated.matrix_world @ mesh.vertices[i].co]
                for i in triangle.vertices
            ]
            if len({tuple(v) for v in coords}) == 3:
                triangles.append([finish, coords])
        evaluated.to_mesh_clear()
    bpy.context.scene["SC4 Turkish Apartments"] = design.name
    bpy.context.scene["Lot footprint (tiles)"] = tuple(design.lot)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene.render.threads_mode = "FIXED"
    bpy.context.scene.render.threads = 1
    bpy.context.scene.render.filepath = "//"
    bpy.ops.wm.save_as_mainfile(filepath=str(root / "assets/models" / (design.slug + ".blend")), compress=True)
    mesh_path = root / "local" / (design.slug + ".mesh.json")
    mesh_path.parent.mkdir(exist_ok=True)
    mesh_path.write_text(json.dumps(triangles, separators=(",",":")), encoding="utf-8")
    print(f"SC4-MESH {design.slug}: {len(triangles)} triangles", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--root", type=Path, required=True)
    selection = cli.add_mutually_exclusive_group(required=True)
    selection.add_argument("--building", action="append")
    selection.add_argument("--all", action="store_true")
    cli.add_argument("--skip-bat", action="store_true")
    opts = cli.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    database = {design.slug: design for design in DESIGNS}
    for slug in database if opts.all else opts.building:
        if opts.skip_bat and slug == "04-yildiz":
            continue
        export(opts.root.resolve(), database[slug])
