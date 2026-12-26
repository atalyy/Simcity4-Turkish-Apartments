"""Encode classic zoom/rotation BAT resources and the pilot comparison sheets."""
from itertools import product
import json
from struct import pack

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from dbpf import write_package
from graphics import chunk, font
from ids import BAT_NIGHT_OFFSET, FSH, MODEL_IID, S3D
from bat_lod import LOD_BOXES

DIRECTIONS = "SENW"
MAX_TEXTURE = 256


def dot(point, axis):
    return sum(x*a for x, a in zip(point, axis))


def view_iid(zoom, rotation):
    return MODEL_IID + zoom*0x100 + rotation*0x10


def exterior_faces():
    """Form the outward quads of the union of the simple BAT shadow hulls."""
    planes = [sorted({bound[a] for box in LOD_BOXES for bound in box}) for a in range(3)]
    sizes = [len(axis)-1 for axis in planes]
    filled = set()
    for cell in product(*(range(n) for n in sizes)):
        mid = [(planes[i][n]+planes[i][n+1])/2 for i,n in enumerate(cell)]
        if any(all(lo[i] < mid[i] < hi[i] for i in range(3)) for lo, hi in LOD_BOXES):
            filled.add(cell)
    for cell in sorted(filled):
        for axis, sign in product(range(3), (-1,1)):
            neighbour = list(cell)
            neighbour[axis] += sign
            if tuple(neighbour) in filled:
                continue
            u, v = (axis+1)%3,(axis+2)%3
            quad = []
            for j,k in ((0,0),(1,0),(1,1),(0,1)):
                p = [0,0,0]
                p[axis] = planes[axis][cell[axis]+(sign>0)]
                p[u], p[v] = planes[u][cell[u]+j],planes[v][cell[v]+k]
                quad.append(tuple(p))
            yield (axis, sign, quad if sign>0 else quad[::-1])


def clip(poly, axis, boundary, sign):
    result = []
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da, db = sign*(a[axis]-boundary),sign*(b[axis]-boundary)
        if da>=0:
            result.append(a)
        if (da>0 and db<0) or (da<0 and db>0):
            t = da/(da-db)
            result.append(tuple(x+(y-x)*t for x,y in zip(a,b)))
    return result


def pot(n):
    return 1 << max(3,(n-1).bit_length())


def uv(pixel, edge, size):
    return max(0.0,min(1.0,(pixel-edge)/size))


def model_groups(meta, day, night):
    right, up, direction = meta["axes"]
    cx,cy,ppm,width,height = meta["frame"]
    visible = []
    for axis,sign,face in exterior_faces():
        if sign*direction[axis] > 0:
            visible.append([((dot(p,right)-cx)*ppm+width/2,(cy-dot(p,up))*ppm+height/2,*p)
                            for p in face])
    published = Image.new("L",day.size)
    for top,left in product(range(0,height,MAX_TEXTURE),range(0,width,MAX_TEXTURE)):
        end_x,end_y = min(left+MAX_TEXTURE,width),min(top+MAX_TEXTURE,height)
        w,h = pot(end_x-left),pot(end_y-top)
        vertices, indices = [],[]
        for face in visible:
            for axis,limit,sign in ((0,left,1),(0,end_x,-1),(1,top,1),(1,end_y,-1)):
                face = clip(face,axis,limit,sign)
            if len(face)<3:
                continue
            base = len(vertices)
            for px,py,x,y,z in face:
                sx,sz = ((x,-y),(y,x),(-x,y),(-y,-x))[meta["rotation"]]
                vertices.append((sx,z,sz,uv(px,left,w),uv(py,top,h)))
            for i in range(1,len(face)-1):
                pa,pb,pc = face[0],face[i],face[i+1]
                area = (pb[0]-pa[0])*(pc[1]-pa[1])-(pb[1]-pa[1])*(pc[0]-pa[0])
                if abs(area)>1e-8:
                    indices.extend((base,base+i,base+i+1))
                    ImageDraw.Draw(published).polygon([pa[:2],pb[:2],pc[:2]],fill=255)
        region = (left,top,end_x,end_y)
        if not indices:
            if day.getchannel("A").crop(region).getextrema()[1] >= 128:
                raise ValueError(f"Visible pixels lack an LOD tile at {region}")
            continue
        tile_day, tile_night = (Image.new("RGBA",(w,h)) for _ in range(2))
        tile_day.paste(day.crop(region),(0,0))
        tile_night.paste(night.crop(region),(0,0))
        yield vertices,indices,tile_day,tile_night
    missed = ImageChops.subtract(day.getchannel("A"), published)
    # Integer rasterization of the projected hull can disagree by one edge pixel.
    if ImageChops.subtract(missed,published.filter(ImageFilter.MaxFilter(3))).getextrema()[1]>=128:
        raise ValueError("Opaque BAT pixels extend beyond the projected LOD")


def bat_fsh(image):
    # FSH A8R8G8B8 uses little-endian BGRA. Keep exact baked RGB and full alpha.
    pixels = image.tobytes("raw","BGRA")
    w,h = image.size
    bitmap = pack("<I6H", (len(pixels)+16)<<8 | 0x7D, w,h,0,0,0,0)
    return pack("<4sII4s4sI",b"SHPI",40+len(pixels),1,b"G354",b"0000",24)+bitmap+pixels


def bat_s3d(groups):
    blocks = {tag: [] for tag in (b"VERT",b"INDX",b"PRIM",b"MATS",b"ANIM")}
    for j,(vertices,indices,iid) in enumerate(groups):
        blocks[b"VERT"].append(pack("<HHI",0,len(vertices),0x80004001) +
                               b"".join(pack("<5f",*v) for v in vertices))
        blocks[b"INDX"].append(pack("<HHH",0,2,len(indices))+pack(f"<{len(indices)}H",*indices))
        blocks[b"PRIM"].append(pack("<HIII",1,0,0,len(indices)))
        # Alpha-test/cull/texturing with nearest filtering, matching conventional BAT LODs.
        blocks[b"MATS"].append(pack("<I4BHIBB",0xAB,4,3,1,0,0x7FFF,0,0,1) +
                               pack("<I4BHHB",iid,3,3,0,0,0,0,0))
        blocks[b"ANIM"].append(pack("<BB4H",0,0,j,j,j,j))
    sections = [chunk(b"HEAD",pack("<2H",1,5))]
    for tag, sequence in blocks.items():
        header = pack("<HHHIfH",1,0,0,0,0,len(groups)) if tag == b"ANIM" else pack("<I",len(sequence))
        sections.append(chunk(tag,header+b"".join(sequence)))
    sections.extend(chunk(tag,pack("<I",0)) for tag in (b"PROP",b"REGP"))
    return chunk(b"3DMD",b"".join(sections))


def defringe_alpha(rgba):
    """Bleed opaque RGB outward into semi-transparent edge pixels to eliminate dark halos."""
    w, h = rgba.size
    px = rgba.load()
    src = rgba.copy().load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = src[x, y]
            if a == 0 or a >= 250:
                continue
            sr = sg = sb = cnt = 0
            for dy in (-1, 0, 1):
                ny = y + dy
                if ny < 0 or ny >= h:
                    continue
                for dx in (-1, 0, 1):
                    nx = x + dx
                    if nx < 0 or nx >= w:
                        continue
                    nr, ng, nb, na = src[nx, ny]
                    if na >= 180:
                        sr += nr; sg += ng; sb += nb; cnt += 1
            if cnt:
                px[x, y] = (sr // cnt, sg // cnt, sb // cnt, a)
    return rgba


def sprite(path, size):
    with Image.open(path) as image:
        if image.mode != "RGBA" or image.width*size[1] != image.height*size[0]:
            raise ValueError(f"Wrong render format: {path}")
        rgba = image.resize(size,Image.Resampling.LANCZOS)
    if rgba.getchannel("A").getbbox() is None:
        raise ValueError(f"Empty BAT render: {path}")
    rgba = defringe_alpha(rgba)
    clean = Image.new("RGBA",size)
    clean.paste(rgba,mask=rgba.getchannel("A").point(lambda a: 255 if a >= 16 else 0))
    return clean


def build_model(folder, path, group):
    frames = json.loads((folder/"frames.json").read_text(encoding="utf-8"))
    expected = {f"Z{zoom+1}{direction}" for zoom,direction in product(range(5),DIRECTIONS)}
    if frames.keys() != expected:
        raise ValueError("BAT export requires four directions at all five native zooms")
    entries = {}
    images = {}
    for zoom,rotation in product(range(5),range(4)):
        label = f"Z{zoom+1}{DIRECTIONS[rotation]}"
        meta = frames[label]
        if (meta["zoom"],meta["rotation"]) != (zoom,rotation):
            raise ValueError(f"Unexpected zoom or rotation for {label}")
        size = tuple(meta["frame"][-2:])
        day, night = (sprite(folder/f"{label}-{mode}.png",size) for mode in ("Day","MN"))
        alpha = day.getchannel("A")
        night_alpha = night.getchannel("A")
        alpha_gap = ImageChops.difference(alpha,night_alpha)
        opaque_gap = ImageChops.difference(alpha.point(lambda a: 255 if a >= 128 else 0),
                                         night_alpha.point(lambda a: 255 if a >= 128 else 0))
        if opaque_gap.histogram()[255] > max(4,round(size[0]*size[1]*.005)) or alpha_gap.getextrema()[1] > 96:
            raise ValueError(f"Day and night silhouettes differ for {label}")
        night.putalpha(alpha)
        images[label] = day,night
        iid = view_iid(zoom,rotation)
        groups = []
        for tile,(vertices,indices,tile_day,tile_night) in enumerate(model_groups(meta,day,night)):
            if tile>=16:
                raise ValueError(f"BAT slice count exceeds available texture IIDs for {label}")
            tid = iid+tile
            entries[FSH,group,tid] = bat_fsh(tile_day)
            entries[FSH,group,tid+BAT_NIGHT_OFFSET] = bat_fsh(tile_night)
            groups.append((vertices,indices,tid))
        if not groups:
            raise ValueError(f"No LOD surfaces in {label}")
        entries[S3D,group,iid] = bat_s3d(groups)
    write_package(path,entries)
    return images


def paste_center(panel, image, x, y, w, h):
    panel.paste(image,(x+(w-image.width)//2,y+(h-image.height)//2),image)


def zoom_sheet(images, mode, background):
    w,h = max(a.width for a,_ in images.values())+12,4
    rows = [max(images[f"Z{z}{d}"][0].height for d in DIRECTIONS)+25 for z in range(1,6)]
    panel = Image.new("RGB",(4*w,sum(rows)+4),"#262c29")
    pen = ImageDraw.Draw(panel)
    for z,row_height in enumerate(rows,1):
        for rot,d in enumerate(DIRECTIONS):
            x = rot*w
            pen.rectangle((x+1,h+18,x+w-2,h+row_height-2),fill=background)
            pen.text((x+8,h),f"Z{z} · {d}",font=font(12),fill="#f4eedf")
            paste_center(panel,images[f"Z{z}{d}"][mode],x,h+18,w,row_height-18)
        h += row_height
    return panel


def previews(folder, output, images):
    output.mkdir(parents=True,exist_ok=True)
    day,night = images["Z5S"]
    old = sprite(folder/"before-Z5S-Day.png",day.size)
    columns = (("V0.1 • Day",old,"#a1a58c"),("V0.3.0 • Day",day,"#a1a58c"),("V0.3.0 • MaxisNite",night,"#53566c"))
    w,h = day.width+26,day.height+26
    panel = Image.new("RGB",(3*w,h+34),"#262c29")
    pen = ImageDraw.Draw(panel)
    for col,(label,image,background) in enumerate(columns):
        x = col*w
        pen.rectangle((x+1,34,x+w-2,h+32),fill=background)
        pen.text((x+12,8),label,font=font(15),fill="#f4eedf")
        paste_center(panel,image,x,34,w,h)
    panel.save(output/"04-yildiz-before-after.png",optimize=True)
    zoom_sheet(images,0,"#a1a58c").save(output/"04-yildiz-native-zooms.png",optimize=True)
    zoom_sheet(images,1,"#53566c").save(output/"04-yildiz-night-zooms.png",optimize=True)
