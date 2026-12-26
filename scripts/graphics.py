"""SC4 S3D/FSH encoding and deterministic, CPU-only design previews."""
from io import BytesIO
from math import ceil, cos, floor, pi, sin, sqrt
from pathlib import Path
from random import Random
from struct import pack, unpack_from

from PIL import Image, ImageDraw, ImageFont
from catalog import COLORS

PALETTE = {name: index for index, name in enumerate(COLORS)}
LEVELS = (.60, .72, .85, 1.00, 1.11)
CELL = 16
ATLAS = (256, 128)


def color(name, shade):
    return tuple(min(255, round(value * shade)) for value in COLORS[name])


def atlas():
    image = Image.new("RGB", ATLAS, "#66665f")
    pixels = image.load()
    rng = Random(51382)
    for name, index in PALETTE.items():
        for level, shade in enumerate(LEVELS):
            cell = index * len(LEVELS) + level
            x0, y0 = cell % 16 * CELL, cell // 16 * CELL
            rgb = color(name, shade)
            for y in range(CELL):
                for x in range(CELL):
                    noise = rng.choice((-6, -3, -1, 0, 0, 2, 4, 6))
                    if name == "tile" and (y in (4, 10) or (x + (3 if y > 8 else 0)) % 8 == 0):
                        noise -= 12
                    pixels[x0 + x, y0 + y] = tuple(min(255, max(0, val + noise)) for val in rgb)
    return image


def ground(kind):
    image = Image.new("RGB", (128, 128))
    pixels = image.load()
    rng = Random(9527 + kind)
    for y in range(128):
        for x in range(128):
            if kind:
                base = (89, 117, 74)
                noise = rng.randrange(-15, 16)
            else:
                joint = y % 16 == 0 or (x + (8 if y // 16 % 2 else 0)) % 16 == 0
                base = (150, 148, 136) if not joint else (130, 129, 120)
                noise = rng.randrange(-6, 7)
            pixels[x, y] = tuple(value + noise for value in base)
    return image


def fsh(image, directory=b"G264", mips=0):
    """Wrap opaque DXT1 blocks in a network/lot or building SHPI texture."""
    width, height = image.size
    layers = []
    for level in range(mips + 1):
        w, h = width >> level, height >> level
        size = (w, h)
        if min(size) < 4:
            raise ValueError("DXT1 requires complete 4×4 blocks")
        bitmap = image if size == image.size else image.resize(size, Image.Resampling.LANCZOS)
        stream = BytesIO()
        bitmap.save(stream, format="DDS", pixel_format="DXT1")
        raw = stream.getvalue()
        if raw[84:88] != b"DXT1" or len(raw[128:]) != w * h // 2:
            raise ValueError("Unexpected Pillow DXT1 encoding")
        layers.append(raw[128:])
    data = b"".join(layers)
    bitmap_header = pack("<I6H", (len(data) + 16) << 8 | 0x60, width, height, 0, 0, 0, mips << 12)
    return pack("<4sII4s4sI", b"SHPI", 40 + len(data), 1, directory, b"0000", 24) + bitmap_header + data


def face_light(vertices):
    a, b, c = vertices
    u = [b[n] - a[n] for n in range(3)]
    v = [c[n] - a[n] for n in range(3)]
    nx, ny, nz = u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]
    norm = sqrt(nx*nx + ny*ny + nz*nz)
    if norm < 1e-8:
        return 0, (0, 0, 0)
    nx, ny, nz = nx/norm, ny/norm, nz/norm
    daylight = .69 + .43 * max(0, -.43 * nx - .38 * ny + .82 * nz)
    return min(range(len(LEVELS)), key=lambda index: abs(LEVELS[index] - daylight)), (nx, ny, nz)


def chunk(signature, data):
    return pack("<4sI", signature, len(data) + 8) + data


def model(triangles, texture_iid):
    """Encode a static S3D 1.5 True3D model in small indexed triangle groups."""
    vertex_groups, index_groups, primitives, material_groups, animation = [], [], [], [], []
    # 450 triangles per group leaves room under conservative game limits.
    for offset in range(0, len(triangles), 450):
        batch = triangles[offset:offset + 450]
        vertex_data = bytearray()
        indices = []
        seen = {}
        for name, face in batch:
            level, normal = face_light(face)
            if normal == (0, 0, 0):
                continue
            tile = PALETTE[name] * len(LEVELS) + level
            x0, y0 = tile % 16 * CELL, tile // 16 * CELL
            for x, y, z in face:
                # Project in the dominant plane, then inset UVs inside the swatch.
                coords = (x, y, z)
                normal_axis = max(range(3), key=lambda index: abs(normal[index]))
                s, t = [coords[index] for index in range(3) if index != normal_axis]
                u = (x0 + 3 + (s % 3.2) / 3.2 * 10) / ATLAS[0]
                v = 1 - (y0 + 3 + (t % 3.2) / 3.2 * 10) / ATLAS[1]
                vertex = (x, z, -y, u, v)
                if vertex not in seen:
                    seen[vertex] = len(seen)
                    vertex_data += pack("<5f", *vertex)
                indices.append(seen[vertex])
        if not indices:
            continue
        group = len(vertex_groups)
        vertex_groups.append(pack("<HHI", 0, len(seen), 0x80004001) + vertex_data)
        index_groups.append(pack("<HHH", 0, 2, len(indices)) + pack(f"<{len(indices)}H", *indices))
        primitives.append(pack("<HIII", 1, 0, 0, len(indices)))
        label = b"Kara apartment atlas\0"
        # Depth test/write, color writes, backface culling and texturing.
        material_groups.append(pack("<I4BHIBB", 0xEA, 7, 3, 1, 0, 0, 0, 0, 1)
                               + pack("<I4BHHB", texture_iid, 2, 2, 1, 1, 0, 0, len(label)) + label)
        animation.append(pack("<BB4H", 0, 0, group, group, group, group))
    if not vertex_groups:
        raise ValueError("No nondegenerate Blender mesh geometry")
    sections = [chunk(b"HEAD", pack("<2H", 1, 5))]
    for signature, groups in ((b"VERT", vertex_groups), (b"INDX", index_groups),
                              (b"PRIM", primitives), (b"MATS", material_groups)):
        sections.append(chunk(signature, pack("<I", len(groups)) + b"".join(groups)))
    sections.append(chunk(b"ANIM", pack("<HHHIfH", 1, 0, 0, 0, 0, len(animation)) + b"".join(animation)))
    sections.extend(chunk(tag, pack("<I", 0)) for tag in (b"PROP", b"REGP"))
    return chunk(b"3DMD", b"".join(sections))


def font(size):
    windows = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(str(windows), size) if windows.is_file() else ImageFont.load_default(size=size)


def paint_triangle(pixels, depth, size, verts, color):
    width, height = size
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = verts
    determinant = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(determinant) < 1e-8:
        return
    left, right = max(0, floor(min(ax, bx, cx))), min(width, ceil(max(ax, bx, cx)))
    top, bottom = max(0, floor(min(ay, by, cy))), min(height, ceil(max(ay, by, cy)))
    if left >= right or top >= bottom:
        return
    dax, day = (by - cy) / determinant, (cx - bx) / determinant
    dbx, dby = (cy - ay) / determinant, (ax - cx) / determinant
    for row in range(top, bottom):
        a = dax * (left + .5 - cx) + day * (row + .5 - cy)
        b = dbx * (left + .5 - cx) + dby * (row + .5 - cy)
        idx = row * width + left
        for column in range(left, right):
            c = 1 - a - b
            if min(a, b, c) >= -1e-7:
                value = a*az + b*bz + c*cz
                if value > depth[idx]:
                    depth[idx] = value
                    pixels[column, row] = color
            idx += 1
            a += dax
            b += dbx


def render(triangles, rotation, night=False, size=(380, 292), framing=1.0):
    """Illustrate the exported geometry without starting Blender's render engine or using a GPU."""
    width, height = size
    azimuth = -pi / 4 + rotation * pi / 2
    elevation = pi * .19
    ca, sa, ce, se = cos(azimuth), sin(azimuth), cos(elevation), sin(elevation)
    transformed = []
    for material, face in triangles:
        projected = [(x * -sa + y * ca, z * ce - (x * ca + y * sa) * se,
                      (x * ca + y * sa) * ce + z * se) for x, y, z in face]
        shade, _ = face_light(face)
        rgb = color(material, LEVELS[shade])
        if night:
            rgb = ((255, 193, 102) if material == "glow"
                   else tuple(min(255, round(val * mult + bias)) for val, mult, bias
                              in zip(rgb, (.42, .46, .56), (7, 9, 16))))
        transformed.append((projected, rgb))
    min_x = min(p[0] for face, _ in transformed for p in face)
    max_x = max(p[0] for face, _ in transformed for p in face)
    min_y = min(p[1] for face, _ in transformed for p in face)
    max_y = max(p[1] for face, _ in transformed for p in face)
    scale = min((width - 36)/(max_x-min_x), (height - 37)/(max_y-min_y)) * framing
    cx, cy = (min_x + max_x)/2, (min_y + max_y)/2
    image = Image.new("RGB", size, (23, 32, 51) if night else (232, 233, 223))
    draw = ImageDraw.Draw(image)
    draw.ellipse((width*.25,height*.80,width*.73,height*.94), fill=(19,26,42) if night else (205,208,192))
    pixels = image.load()
    depth = [float("-inf")] * (width * height)
    for points, rgb in transformed:
        screen = [(width/2+(x-cx)*scale, height/2-(y-cy)*scale, z) for x,y,z in points]
        paint_triangle(pixels, depth, size, screen, rgb)
    return image


def design_preview(triangles, design, target):
    day, night = render(triangles, 0), render(triangles, 0, True)
    panel = Image.new("RGB", (day.width * 2, day.height + 38), "#253a3c")
    panel.paste(day, (0, 38))
    panel.paste(night, (day.width, 38))
    text = ImageDraw.Draw(panel)
    text.text((12, 8), design.name, fill="#f5ecd6", font=font(17))
    text.text((day.width + 12, 9), "GECE ÖNİZLEMESİ / NIGHT STUDY", fill="#f5ecd6", font=font(13))
    panel.save(target)
