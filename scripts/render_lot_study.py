"""Render the BAT with its 2×2 lot context for the README."""
import argparse
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_bat import lighting, position, render, setup
from yildiz_scene import build, finish


def add_lot():
    rng = Random(417)
    grass = finish("Study lawn", "4e6041", "879962", 2.4, bump=.14)
    wood = finish("Study trunk", "564737", "756653", 5)
    leaves = [finish("Study leaves "+str(i), c[0], c[1], 7, bump=.1)
              for i,c in enumerate((("36442e","66774b"),("465738","829263"),("5f7241","9ca777")))]
    bpy.ops.mesh.primitive_plane_add(size=32, location=(0, 0, -.016))
    bpy.context.object.name = "2×2 tile ground for the visual study"
    bpy.context.object.data.materials.append(grass)
    for x,y,height,radius in ((-10.8,-11.76,5.35,2.25),(11.52,5.88,4.65,1.82)):
        bpy.ops.mesh.primitive_cone_add(vertices=9, radius1=.21, radius2=.09,
                                      depth=height*.82, location=(x,y,height*.41))
        bpy.context.object.data.materials.append(wood)
        for _ in range(19):
            px = rng.uniform(-.91,.91)
            py = rng.uniform(-.91,.91)
            if px*px+py*py > 1:
                continue
            size = rng.uniform(.48,.83)*radius
            bpy.ops.mesh.primitive_ico_sphere_add(
                subdivisions=2, radius=size,
                location=(x+px*radius*.80,y+py*radius*.80,height*rng.uniform(.70,.98)),
            )
            crown = bpy.context.object
            crown.scale = (rng.uniform(.78,1.04),rng.uniform(.78,1.04),rng.uniform(.59,.91))
            crown.data.materials.append(rng.choice(leaves))


def study(target):
    emitters = build("normal")
    scene,camera,sun,sky,fixtures = setup()
    add_lot()
    # Frame the complete lot. Production BAT projection and alpha remain independent.
    from render_bat import frame
    axes, metadata = frame(4,0)
    _, _, ppm, _, _ = metadata
    right,up,_ = axes
    center = Vector((0,0,6.2))
    position(scene,camera,axes,(center.dot(right),center.dot(up),ppm,368,370),1)
    lighting(0,False,sun,sky,fixtures,emitters)
    render(scene,target)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    study(cli.parse_args(sys.argv[sys.argv.index("--")+1:]).output.resolve())
