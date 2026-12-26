"""Build original SC4Model, SC4Desc and growable SC4Lot packages from Blender meshes."""
import argparse
import json
from math import ceil
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import unicodedata

from PIL import Image

from bat_lod import LOD_MAX, LOD_MIN
from bat_pipeline import build_model, previews
from catalog import DESIGNS
from dbpf import write_package
from exemplar import COHORT, EXEMPLAR, FLOAT32, SINT32, SINT64, STRING, UINT8, UINT32, encode
from graphics import atlas, design_preview, fsh, ground, model, render
from ids import (ASSET_IID, ATLAS_IID, CS_GROUP, FSH, LOT_GROUP, LOT_TILE, LTEXT,
                 MODEL_IID, MODEL_NAMESPACE, RES_GROUP, RKT0, RKT1, S3D, TERRAIN_GROUP, TERRAIN_IID,
                 YILDIZ)

LOT_COHORT = (COHORT, LOT_GROUP, 0x6A11C2DB)


def identities(design, commercial=False):
    index = int(design.slug[:2], 10)
    slot = index * 16 + (8 if commercial else 0)
    return MODEL_NAMESPACE + index, ASSET_IID + slot, ASSET_IID + slot + 1, ASSET_IID + slot + 2


def text_resource(text):
    text = text.encode("utf-16-le")
    return pack("<HH", len(text) // 2, 0x1000) + text


def ascii_name(name):
    name = name.replace("ı", "i").replace("İ", "I")
    return unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()


def dimensions(triangles):
    by_axis = list(zip(*(vertex for _, face in triangles for vertex in face)))
    xmin, ymin, zmin = (min(axis) for axis in by_axis)
    xmax, ymax, zmax = (max(axis) for axis in by_axis)
    return (xmin, ymin, zmin), (xmax, ymax, zmax)


def building_properties(design, extent, group, name_id, family, commercial, model_key=RKT0):
    wealth = 1 if commercial else design.wealth
    residents = design.residents
    workers = 6 + len(design.shops) * 6 + ceil(design.width / 4)
    if commercial:
        capacity = (0x3110, workers)
    elif wealth == 1:
        capacity = (0x1010, residents)
    else:
        capacity = (0x1010, ceil(residents * 1.65), 0x1020, residents)
    load = workers if commercial else residents
    cost = 18 + 7 * design.floors + ceil(design.width * design.depth / 16)
    name = ascii_name(design.name) + (" CS" if commercial else "")
    occupant = (0x1001, 0x13110, 0x21002) if commercial else (0x1000, 0x11000 + wealth * 0x10)
    return {
        0x00000010: (UINT32, 2),
        0x00000020: (STRING, "KP " + name),
        0x099AFACD: (SINT64, cost),
        0x27812810: (FLOAT32, extent),
        model_key: (UINT32, (S3D, group, MODEL_IID)),
        0x27812832: (UINT8, wealth),
        0x27812833: (UINT8, 2 if commercial else 1),
        0x27812834: (UINT32, capacity),
        0x27812851: (SINT32, (max(1, load // 40), max(1, load // 45), max(1, ceil(load / 12)), 0)),
        0x27812854: (UINT32, max(1, ceil(load / 25))),
        0x27812870: (UINT32, (family,)),
        0x29244DB5: (UINT8, 35),
        0x499AFA38: (UINT8, min(90, 6 + design.floors * 4)),
        0x68EE9764: (FLOAT32, (2, 2, 0, 0)),
        0x8A1C3E72: (SINT64, cost),
        0x8A416A99: (UINT32, (LTEXT, group, name_id)),
        0xAA1DD396: (UINT32, (*occupant, 0x2000, 0x2001, 0x2002, 0x2003)),
        0xC8ED2D84: (UINT32, max(1, ceil(load / 6))),
        0xE91A0B5F: (SINT64, 100 + cost * 3),
    }


def lot_properties(design, limits, family, commercial):
    width, depth = design.lot
    wealth = 1 if commercial else design.wealth
    zones = (5, 6) if commercial else (2, 3) if design.stage >= 5 else (2,)
    if not commercial and design.stage >= 6:
        zones = (3,)
    axis = lambda metres: round(metres / 16 * LOT_TILE)
    x, z = width * LOT_TILE // 2, depth * LOT_TILE // 2
    low, high = limits
    xmin, zmin, xmax, zmax = (x + axis(low[0]), z - axis(high[1]), x + axis(high[0]), z - axis(low[1]))
    if not (0 <= xmin < xmax <= width * LOT_TILE and 0 <= zmin < zmax <= depth * LOT_TILE):
        raise ValueError(f"{design.slug} exceeds its {width}x{depth} lot")
    layout = {
        0x00000010: (UINT32, 16),
        0x00000020: (STRING, f"KP {ascii_name(design.name)} {width}x{depth} " + ("CS" if commercial else "R")),
        0x27812837: (UINT8, min(design.stage, 4) if commercial else design.stage),
        0x4A4A88F0: (UINT8, 8 if wealth == 1 else 9),
        0x88EDC789: (UINT8, 2),
        0x88EDC790: (UINT8, design.lot),
        0x88EDC791: (UINT32, (family,)),
        0x88EDC793: (UINT8, zones),
        0x88EDC795: (UINT8, (wealth,)),
        0x88EDC796: (UINT8, (2 if commercial else 1,)),
        0x88EDC900: (UINT32, (0, 0, 0, x, 0, z, xmin, zmin, xmax, zmax, 0, 0xC45A0010, family)),
    }
    for row in range(depth):
        for col in range(width):
            n = row * width + col
            left, top = col * LOT_TILE, row * LOT_TILE
            yard = design.style == "Garden" or (not commercial and row == 0)
            terrain = TERRAIN_IID + (0x10 if yard else 0)
            if design.slug == YILDIZ and not commercial:
                terrain = 0x251C2000  # Maxis R$$ residential base; all five levels are in SimCity_2.dat.
            layout[0x88EDC901 + n] = (UINT32, (2, 0, 0, left + LOT_TILE//2, 0,
                top + LOT_TILE//2, left, top, left+LOT_TILE, top+LOT_TILE, 0, 0xC45A0020+n, terrain))
    if design.slug == YILDIZ and not commercial:
        # Native Maxis props referenced only by IID (all verified in SimCity_1.dat).
        # The building sprite itself contains zero baked yard/fence/car geometry.
        for n, (px, py, prop) in enumerate((
            (-11.20, -11.60, 0x29150000),  # Maxis cherry tree
            (11.60, 6.20, 0x2AC20000),     # Maxis small street tree
            (-6.20, -12.60, 0x1EE10000),   # Maxis sphere bush
            (-4.20, -12.60, 0x1EDE0000),   # Maxis halfbush
            (4.80, -12.60, 0x1EE10000),    # Maxis sphere bush
            (10.80, -12.80, 0x1DFC0000),   # Maxis residential lamppost
        )):
            cx, cz = x + axis(px), z - axis(py)
            r = axis(1)
            layout[0x88EDC901 + width*depth+n] = (UINT32, (
                1, 0, 0, cx, 0, cz, cx-r, cz-r, cx+r, cz+r, 0, 0xC45A0030+n, prop))
    return layout


def write_exemplars(output, design, limits, model_key):
    extent = (limits[1][0] - limits[0][0], limits[1][2] - limits[0][2], limits[1][1] - limits[0][1])
    name = design.slug
    for commercial in (False, True) if design.shops else (False,):
        group, building_id, lot_id, name_id = identities(design, commercial)
        building_group = CS_GROUP if commercial else RES_GROUP
        parent = (COHORT, building_group, 3 if commercial or design.wealth == 2 else 2)
        target = name + ("-ticari" if commercial else "")
        descriptor = building_properties(design, extent, group, name_id, building_id, commercial, model_key)
        visible_name = design.name + (" - Ticari" if commercial else "")
        write_package(output / (target + ".SC4Desc"), {
            (EXEMPLAR, building_group, building_id): encode(descriptor, parent),
            (LTEXT, group, name_id): text_resource(visible_name),
        })
        write_package(output / (target + ".SC4Lot"), {
            (EXEMPLAR, LOT_GROUP, lot_id): encode(lot_properties(design, limits, building_id, commercial), LOT_COHORT),
        })


def build_one(root, output, design, shared_atlas):
    mesh_file = root / "local" / (design.slug + ".mesh.json")
    data = json.loads(mesh_file.read_text(encoding="utf-8"))
    group, _, _, _ = identities(design)
    name = design.slug
    write_package(output / (name + ".SC4Model"), {
        (S3D, group, MODEL_IID): model(data, ATLAS_IID),
        (FSH, group, ATLAS_IID): shared_atlas,
    })
    design_preview(data, design, root / "assets/previews" / (name + ".png"))
    write_exemplars(output, design, dimensions(data), RKT0)
    print(f"{design.slug}: SC4Model, SC4Desc, SC4Lot · {len(data)} Blender triangles")
    return data


def package(root, output, designs, bat_frames=None):
    output.mkdir(parents=True, exist_ok=True)
    if any(design.slug == YILDIZ for design in designs):
        if bat_frames is None:
            raise ValueError("Yıldız needs completed day and night BAT renders (--bat-frames)")
        design = next(design for design in designs if design.slug == YILDIZ)
        group, _, _, _ = identities(design)
        with TemporaryDirectory(dir=output) as temporary:
            staging = Path(temporary)
            images = build_model(bat_frames, staging / (YILDIZ + ".SC4Model"), group)
            write_exemplars(staging, design, (LOD_MIN, LOD_MAX), RKT1)
            previews(bat_frames, root / "assets/previews", images)
            for asset in staging.iterdir():
                asset.replace(output / asset.name)
        print(f"{YILDIZ}: 20 BAT LODs with day and MaxisNite textures, SC4Desc, SC4Lot")
    designs = [design for design in designs if design.slug != YILDIZ]
    if not designs:
        return
    palette = atlas()
    palette.save(root / "assets/textures/apartment-material-atlas.png")
    shared = fsh(palette, directory=b"G354")
    lot_textures = {}
    for variant, label in enumerate(("courtyard-paving", "garden-lawn")):
        image = ground(variant)
        image.save(root / "assets/textures" / (label + ".png"))
        for suffix, dimension in enumerate((8,16,32,64,128)):
            lot_textures[FSH, TERRAIN_GROUP, TERRAIN_IID + variant*0x10 + suffix] = fsh(
                image.resize((dimension, dimension), Image.Resampling.LANCZOS)
            )
    write_package(output / "Turkish-Apartments-Ground.dat", lot_textures)
    for design in designs:
        triangles = build_one(root, output, design, shared)
        if design == DESIGNS[0]:
            contact = Image.new("RGB", (4*160, 5*118), "#e8e9df")
            for zoom in range(5):
                for direction in range(4):
                    view = render(triangles, direction, size=(160, 118), framing=0.44 + zoom*.14)
                    contact.paste(view, (direction*160, zoom*118))
            contact.save(root / "assets/previews/01-cinar-camera-grid.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bat-frames", type=Path)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--building", action="append")
    selection.add_argument("--all", action="store_true")
    args = parser.parse_args()
    catalog = {design.slug: design for design in DESIGNS}
    package(args.root, args.output, DESIGNS if args.all else [catalog[slug] for slug in args.building], args.bat_frames)
