"""Verify emitted binary structures, references and collisions without running SimCity 4."""
import argparse
from collections import Counter
from math import isfinite
from pathlib import Path
from struct import iter_unpack, unpack_from

from dbpf import open_package
from exemplar import EXEMPLAR, decode
from ids import (
    BAT_NIGHT_OFFSET, LOT_GROUP, LOT_TILE, LTEXT, MODEL_IID, PROP_GROUP,
    RKT0, RKT1, TERRAIN_GROUP, FSH, S3D,
)

EXTENSIONS = {".sc4model", ".sc4desc", ".sc4lot", ".dat"}


def fail(condition, message):
    if not condition:
        raise ValueError(message)


def paths(directory):
    return sorted(p for p in directory.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS)


def check_fsh(data):
    magic, length, count, category, _, bitmap = unpack_from("<4sII4s4sI", data)
    fail((magic, length, count, bitmap) == (b"SHPI", len(data), 1, 24), "Invalid FSH container")
    code, width, height, _, _, _, flags = unpack_from("<I6H", data, bitmap)
    fmt = code & 0xFF
    fail(category in {b"G264", b"G354"} and fmt in {0x60,0x7D}, "Invalid FSH texture format")
    fail(width in {8,16,32,64,128,256} and height in {8,16,32,64,128,256}, "Invalid FSH dimensions")
    if fmt == 0x7D:
        fail(category == b"G354" and flags == 0, "BAT textures must be single-level BGRA")
        total = width*height*4
    else:
        total = sum((width >> n) * (height >> n) // 2 for n in range(1 + (flags >> 12)))
    fail(len(data) == 40 + total and code >> 8 == total + 16, "Invalid FSH bitmap length")
    return fmt, width, height


def sections(data):
    fail(data[:4] == b"3DMD" and unpack_from("<I", data, 4)[0] == len(data), "Invalid S3D header")
    output = {}
    pointer = 8
    while pointer < len(data):
        tag, size = unpack_from("<4sI", data, pointer)
        fail(tag not in output and size >= 8 and pointer + size <= len(data), "Invalid S3D section")
        output[tag] = data[pointer + 8:pointer + size]
        pointer += size
    fail(list(output) == [b"HEAD",b"VERT",b"INDX",b"PRIM",b"MATS",b"ANIM",b"PROP",b"REGP"], "Incomplete S3D")
    return output


def check_s3d(data, bat=False):
    parts = sections(data)
    fail(parts[b"HEAD"] == b"\x01\x00\x05\x00", "Invalid S3D version")
    groups = unpack_from("<I", parts[b"VERT"])[0]
    fail(1 <= groups < 64, "Unsupported number of geometry batches")
    vertices = parts[b"VERT"]
    indices = parts[b"INDX"]
    primitives = parts[b"PRIM"]
    materials = parts[b"MATS"]
    animation = parts[b"ANIM"]
    fail(all(unpack_from("<I", section)[0] == groups for section in (indices, primitives, materials)),
         "S3D block counts disagree")
    fail(unpack_from("<H", animation)[0] == 1 and unpack_from("<H",animation,14)[0] == groups,
         "Expect a single native static animation frame")
    v_pos = i_pos = p_pos = m_pos = 4
    a_pos = 16
    textures = []
    triangles = 0
    xyz = []
    for group in range(groups):
        flag, count, layout = unpack_from("<HHI", vertices, v_pos)
        fail(flag == 0 and layout == 0x80004001 and 3 <= count <= 1350, "Invalid S3D vertices")
        v_pos += 8
        block = list(iter_unpack("<5f", vertices[v_pos:v_pos + count*20]))
        fail(len(block) == count and all(all(map(isfinite,v)) and 0 <= v[3] <= 1 and 0 <= v[4] <= 1 for v in block),
             "Out-of-range S3D vertex/UV")
        xyz.extend(v[:3] for v in block)
        v_pos += count * 20
        flag, stride, count_i = unpack_from("<HHH", indices, i_pos)
        ints = unpack_from(f"<{count_i}H", indices, i_pos+6)
        fail(flag == 0 and stride == 2 and 3 <= count_i <= 1350 and not count_i % 3
             and all(index < count for index in ints), "S3D triangles reference invalid vertices")
        i_pos += 6 + count_i * 2
        fail(unpack_from("<HIII", primitives, p_pos) == (1, 0, 0, count_i), "Invalid S3D primitive")
        p_pos += 14
        fail(materials[m_pos + 15] == 1, "Expected one S3D atlas per material group")
        if bat:
            fail(unpack_from("<I4BH", materials, m_pos) == (0xAB,4,3,1,0,0x7FFF),
                 "Incorrect alpha/depth flags for a BAT LOD")
        textures.append(unpack_from("<I", materials, m_pos + 16)[0])
        label_len = materials[m_pos + 28]
        m_pos += 29 + label_len
        label_len = animation[a_pos]
        a_pos += 2 + label_len
        fail(unpack_from("<4H", animation, a_pos) == (group,) * 4, "Incorrect S3D frame assignment")
        a_pos += 8
        triangles += count_i // 3
    fail((v_pos,i_pos,p_pos,m_pos,a_pos) == tuple(map(len, (vertices,indices,primitives,materials,animation))),
         "Unexpected S3D section trailing data")
    fail(min(v[1] for v in xyz) >= -.01 and max(v[1] for v in xyz) >= 8,
         "S3D vertical axis or building scale does not match expected apartments")
    bounds = tuple(max(v[n] for v in xyz) - min(v[n] for v in xyz) for n in range(3))
    return textures, triangles, bounds


def scan_game(game):
    return [*sorted(game.glob("*.dat")), *paths(game / "Plugins")]


def check_set(directory, game, active=None):
    resources = {}
    by_output = {}
    for archive in paths(directory):
        with open_package(archive) as db:
            kinds = Counter(key[0] for key in db.entries)
            fail(bool(kinds), f"Empty package {archive.name}")
            suffix = archive.suffix.lower()
            if suffix == ".sc4model":
                fail(set(kinds) == {S3D, FSH} and (kinds == {S3D: 1, FSH: 1} or
                     kinds[S3D] == 20 and 40 <= kinds[FSH] <= 640),
                     f"Invalid SC4Model resources: {archive.name}")
            elif suffix == ".sc4desc":
                fail(kinds == {EXEMPLAR: 1, LTEXT: 1}, f"Invalid SC4Desc: {archive.name}")
            elif suffix == ".sc4lot":
                fail(kinds == {EXEMPLAR: 1}, f"Invalid SC4Lot: {archive.name}")
            else:
                fail(set(kinds) == {FSH}, f"Unexpected DAT content: {archive.name}")
            for key in db.entries:
                fail(key not in resources, f"Overlapping bundled TGI {key}")
                resources[key] = db.read(key)
                by_output[key] = archive
    fail(resources, "Build output has no SC4 files")
    models = {}
    building = {}
    families = {}
    lots = []
    cohorts = set()
    textures = {}
    referenced_models = set()
    referenced_textures = set()
    native_textures = set()
    native_props = set()
    for key, data in resources.items():
        if key[0] == FSH:
            textures[key] = check_fsh(data)
    for key, data in resources.items():
        kind, group, iid = key
        if kind == FSH:
            continue
        elif kind == S3D:
            bat = (FSH, group, iid+BAT_NIGHT_OFFSET) in textures
            texture_ids, triangles, bounds = check_s3d(data, bat)
            for tex in texture_ids:
                day = (FSH,group,tex)
                fail(day in textures and by_output[day] == by_output[key], "Unresolved S3D map")
                referenced_textures.add(day)
                if bat:
                    night = (FSH,group,tex+BAT_NIGHT_OFFSET)
                    fail(night in textures and by_output[night] == by_output[key] and
                         textures[day] == textures[night] and textures[day][0] == 0x7D,
                         "Missing or mismatched MaxisNite texture")
                    fail(resources[day][43::4] == resources[night][43::4],
                         "Different day and night alpha silhouettes")
                    referenced_textures.add(night)
                else:
                    fail(textures[day][0] == 0x60, "True3D must reference the legacy atlas")
            if bat:
                fail(texture_ids == list(range(iid,iid+len(texture_ids))), "Invalid BAT slice numbering")
            models[key] = bounds, bat
            if not bat:
                print(f"{by_output[key].name}: {triangles} indexed triangles; FSH map resolved")
        elif kind == LTEXT:
            n, encoding = unpack_from("<HH", data)
            fail(encoding == 0x1000 and len(data) == 4 + n*2 and bool(data[4:].decode("utf-16-le")), "Invalid LTEXT")
        else:
            parent, props = decode(data)
            val = {k:v for k,(_,v) in props.items()}
            cohorts.add(parent)
            if val[0x10] == 2:
                family, = val[0x27812870]
                fail(family not in families, f"Two different buildings use family {family:08X}")
                families[family] = val
                building[key] = val
            else:
                fail(val[0x10] == 16 and group == LOT_GROUP, "Invalid exemplar type or group")
                lots.append(val)
    for entry in building.values():
        fail((RKT0 in entry) != (RKT1 in entry), "Expected one building resource key")
        key = entry[RKT1] if RKT1 in entry else entry[RKT0]
        fail(key in models and key[2] == MODEL_IID, "Missing native building S3D")
        extent = entry[0x27812810]
        if RKT1 in entry:
            for zoom in range(5):
                for rot in range(4):
                    view = (*key[:2],key[2]+zoom*0x100+rot*0x10)
                    fail(view in models and models[view][1] and by_output[view] == by_output[key],
                         "Missing or invalid BAT zoom/rotation")
                    bounds = models[view][0][::-1] if rot%2 else models[view][0]
                    fail(all(abs(a-b)<.02 for a,b in zip(extent,bounds)), "BAT LOD envelope mismatch")
                    referenced_models.add(view)
            print(f"{by_output[key].name}: 20 BAT LODs with linked day and MaxisNite textures")
        else:
            fail(not models[key][1] and all(abs(a-b)<.01 for a,b in zip(extent,models[key][0])),
                 "True3D occupant bounding box mismatch")
            referenced_models.add(key)
        fail(entry[0x8A416A99] in resources, "Missing UTF-16 building name")
        fail(entry[0x27812854] > 0 and entry[0xC8ED2D84] > 0 and entry[0x27812851][2] > 0,
             "Missing utility or waste stats")
        developer = 0x3110 if entry[0x27812833] == 2 else 0x1000 + 0x10 * entry[0x27812832]
        caps = dict(zip(entry[0x27812834][::2],entry[0x27812834][1::2]))
        fail(caps.get(developer,0) > 0, "Missing expected developer capacity")
    used_families = set()
    for lot in lots:
        w, d = lot[0x88EDC790]
        family, = lot[0x88EDC791]
        used_families.add(family)
        fail(family in families and 1 <= lot[0x27812837] <= 8, "Invalid growable lot family or stage")
        house = families[family]
        fail(lot[0x88EDC795] == (house[0x27812832],) and lot[0x88EDC796] == (house[0x27812833],),
             "Lot zoning/wealth conflicts with building")
        objects = [v for k,v in lot.items() if 0x88EDC900 <= k < 0x88EDCE00]
        anchors = [part for part in objects if part[0] == 0]
        fail(len(anchors) == 1 and len(anchors[0])==13 and anchors[0][-1] == family, "Wrong growable anchor")
        _,_,_,_,_,_,left,top,right,bottom,_,_,_ = anchors[0]
        fail(0 <= left < right <= w * LOT_TILE and 0 <= top < bottom <= d * LOT_TILE, "Anchor lies outside lot")
        tiles = set()
        for part in objects:
            fail(len(part)==13 and part[0] in (0,1,2), "Unsupported lot object")
            if part[0] == 2:
                tile = part[3] // LOT_TILE, part[5] // LOT_TILE
                fail(tile not in tiles, "Duplicated ground tile")
                tiles.add(tile)
                ground = {(FSH,TERRAIN_GROUP,part[-1]+z) for z in range(5)}
                if ground <= textures.keys():
                    referenced_textures.update(ground)
                else:
                    native_textures.update(ground)
            elif part[0] == 1:
                fail(0 <= part[6] <= part[3] <= part[8] <= w*LOT_TILE and
                     0 <= part[7] <= part[5] <= part[9] <= d*LOT_TILE, "Prop lies outside lot")
                native_props.add((EXEMPLAR,PROP_GROUP,part[-1]))
        fail(tiles == {(x,z) for x in range(w) for z in range(d)}, "Lot ground coverage gap")
    fail(lots and used_families == families.keys() and len(lots) == len(building), "Dangling or duplicate growable family")
    fail(referenced_models == models.keys(), "Unreferenced S3D view")
    fail(all(key in referenced_textures or key[1] == TERRAIN_GROUP for key in textures),
         "Unreferenced model FSH texture")

    current = None if active is None else (active / "KaraProduction/TurkishApartments").resolve()
    installed = [] if active is None else [p for p in paths(active) if current not in p.resolve().parents]
    catalogue = {}
    overlaps = []
    native_archives = scan_game(game)
    required = cohorts | native_textures | native_props
    for archive in [*native_archives, *installed]:
        with open_package(archive, read_directory=False) as db:
            overlaps.extend((archive.name,k) for k in resources.keys() & db.entries.keys())
            if archive in native_archives:
                for key in required & db.entries.keys():
                    catalogue[key] = archive.name
    fail(not overlaps, f"External resource collisions: {overlaps[:12]}")
    fail(required <= catalogue.keys(), f"Missing built-in references: {required - catalogue.keys()}")
    print(f"Verified {len(set(by_output[k] for k in models))} models ({len(models)} S3D views), "
          f"{len(building)} growable buildings, {len(lots)} lots, {len(resources)} resources; "
          "built-in references resolved and zero TGI collisions")
    return len(set(by_output[k] for k in models)), len(lots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--plugins", type=Path)
    args = parser.parse_args()
    check_set(args.package, args.game, args.plugins)
