"""Build the editable 1990s Yıldız Apartmanı pilot scene in metres."""
from math import cos, pi, sin
from random import Random

import bpy
from mathutils import Vector

FLOOR = 2.84
EAVE = 5 * FLOOR + .32
Z_SCALE = 1.33

# Coordinates are building-relative. The street is along the negative Y edge.
WEATHER = {"maintained": .28, "normal": .62, "weathered": 1.0}


def rgb(hex_color):
    channels = (int(hex_color[i:i+2], 16) / 255 for i in (0, 2, 4))
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in channels) + (1,)


def finish(name, dark, light=None, scale=5, roughness=.75, bump=.05, weather=0, metallic=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgb(dark)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = rgb(dark)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if light is None:
        return mat
    coords = nodes.new("ShaderNodeTexCoord")
    mottling = nodes.new("ShaderNodeTexNoise")
    mottling.inputs["Scale"].default_value = scale
    mottling.inputs["Detail"].default_value = 3
    links.new(coords.outputs["Object"], mottling.inputs["Vector"])
    variation = nodes.new("ShaderNodeValToRGB")
    for stop, position, color in zip(variation.color_ramp.elements, (.18, .83), (dark, light)):
        stop.position, stop.color = position, rgb(color)
    links.new(mottling.outputs["Fac"], variation.inputs[0])
    links.new(variation.outputs[0], shader.inputs["Base Color"])
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 59
    links.new(coords.outputs["Object"], grain.inputs["Vector"])
    normals = nodes.new("ShaderNodeBump")
    normals.inputs["Strength"].default_value = bump
    normals.inputs["Distance"].default_value = .023
    links.new(grain.outputs["Fac"], normals.inputs["Height"])
    links.new(normals.outputs[0], shader.inputs["Normal"])
    if weather:
        streaks = nodes.new("ShaderNodeVectorMath")
        streaks.operation = "MULTIPLY"
        streaks.inputs[1].default_value = (9, 9, .56)
        links.new(coords.outputs["Object"], streaks.inputs[0])
        grime = nodes.new("ShaderNodeTexNoise")
        grime.inputs["Scale"].default_value = 1.9
        links.new(streaks.outputs[0], grime.inputs["Vector"])
        mask = nodes.new("ShaderNodeMapRange")
        mask.inputs["From Min"].default_value = .50
        mask.inputs["From Max"].default_value = .83
        mask.inputs["To Max"].default_value = weather
        links.new(grime.outputs["Fac"], mask.inputs[0])
        mix = nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[2].default_value = (.58, .53, .43, 1)
        links.new(mask.outputs[0], mix.inputs[0])
        links.new(variation.outputs[0], mix.inputs[1])
        links.new(mix.outputs[0], shader.inputs["Base Color"])
    return mat


class Architecture:
    def __init__(self, wear):
        self.rng = Random(48322)
        self.groups = {}
        self.emitters = []
        self.mats = {
            "plaster": finish("Ivory sand-textured plaster", "c4b598", "e2d1b3", 1.35, weather=wear*.57),
            "bay": finish("Muted ochre aggregate on balcony piers", "aa8869", "c3a585", 2, weather=wear*.68),
            "base": finish("Ochre-grey stone ashlar", "625f55", "a39d88", 7, bump=.18),
            "concrete": finish("Weathered cast concrete", "929085", "c9c5b0", 6, weather=wear*.65),
            "paving": finish("Entrance terrazzo", "78756c", "a5a292", 23, bump=.16),
            "pavers": finish("Grey interlock", "a3a08f", "c1bdab", 14, bump=.14),
            "metal": finish("Dark painted iron", "434443", roughness=.48, metallic=.25),
            "pipe": finish("Patinated zinc", "747571", "a5a298", 5, roughness=.46, metallic=.35),
            "ivory": finish("Aged cream joinery", "dcd5bc", roughness=.42),
            "wood": finish("Varnished walnut doors", "544033", "885e40", 12, roughness=.52),
            "gravel": finish("Gravel parking", "777871", "a49f90", 13, bump=.19),
            "soil": finish("Mulch and groundcover", "4e4a34", "73674c", 11, bump=.22),
            "ac": finish("Enamel condenser casing", "b7b9ad", "deddd2", 9),
            "leaf": finish("Privet leaves", "3e4b2d", "7e8849", 5, bump=.13),
            "brick": finish("Chimney clay", "78574a", "aa755a", 8, weather=wear*.55),
        }
        for i, (a, b) in enumerate((("92523f","af674f"), ("884a38","a6624a"),
                                    ("9b5842","b87357"), ("824c39","a66349"))):
            self.mats[f"clay{i}"] = finish(f"Terracotta batch {i+1}", a, b, 7, weather=wear*.45)
        for i, (a, b) in enumerate((("343d41","58625b"), ("666862","94918a"),
                                    ("41464b","727c78"), ("756a59","aba394"))):
            self.mats[f"glass{i}"] = finish(f"Glazing with interior backing {i+1}", a, b, 1.1, .24 + .07*i, .0)
        for name, color in (("car","667273"), ("lights","cebf9c"), ("tail","903f33")):
            self.mats[name] = finish(name.title(), color, roughness=.36)

    def mesh(self, name, mat, vertices, faces, collection="Building"):
        verts, polygons = self.groups.setdefault((collection, name, mat), ([], []))
        index = len(verts)
        verts.extend(tuple(v) for v in vertices)
        polygons.extend(tuple(i + index for i in face) for face in faces)

    def box(self, name, mat, x, y, z, w, d, h, wall=None, collection="Building"):
        verts = [(x+i*w/2, y+j*d/2, z+k*h) for k in (0,1)
                 for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        if wall:
            verts = [self.wall_point(wall, *v) for v in verts]
        self.mesh(name, mat, verts, ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                                    (2,3,7,6),(3,0,4,7)), collection)

    @staticmethod
    def wall_point(wall, x, y, z):
        if wall == "front":
            return x, -8.45+y, z
        if wall == "balcony":
            return x, -10.08+y, z
        if wall == "rear":
            return -x, 8.25-y, z
        if wall == "east":
            return 8.7-y, x, z
        return -8.7+y, -x, z

    def rod(self, name, mat, a, b, radius, sides=8, collection="Building"):
        a, b = Vector(a), Vector(b)
        up = (b-a).normalized()
        u = up.cross(Vector((0, 0, 1) if abs(up.z) < .95 else (0, 1, 0))).normalized()
        v = up.cross(u)
        verts = [c+radius*(cos(2*pi*i/sides)*u+sin(2*pi*i/sides)*v)
                 for c in (a,b) for i in range(sides)]
        faces = [(i, (i+1)%sides, (i+1)%sides+sides, i+sides) for i in range(sides)]
        self.mesh(name, mat, verts, faces+[tuple(reversed(range(sides))), tuple(range(sides,2*sides))],
                  collection)

    def window(self, wall, x, bottom, width, height, depth=.22, entry=False):
        jamb = .095 if not entry else .125
        self.box("Window reveals and interior backing", "base", x, depth+.105, bottom, width, .13, height, wall)
        glass = self.rng.randrange(4)
        lit = self.rng.random() < (.34 if glass % 2 == 0 else .22)
        glazing = f"glass{glass}"
        if lit or entry:
            glazing = f"lit{len(self.emitters)}"
            mat = self.mats[glazing] = self.mats[f"glass{glass}"].copy()
            mat.name = f"Interior {len(self.emitters)+1:02d} | night circuit"
            shader = mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Emission Color"].default_value = rgb(self.rng.choice(("ffc689","ffd9ab","e9c491")))
            self.emitters.append((shader, self.rng.uniform(.85, 1.85)))
        self.box("Recessed glazing", glazing, x, depth+.018, bottom+.055, width-.10, .055, height-.12, wall)
        if not entry and glass in (1, 3):
            curtain = glazing if lit else "ivory"
            count = 5 if glass == 1 else 11
            for fold in range(count):
                offset = .10+(fold+.5)*(width-.22)/12
                self.box("Pleated curtains", curtain, x-width/2+offset, depth-.023+(fold%2)*.012,
                         bottom+.095, (width-.22)/12, .025, height-.19, wall)
        frame = "wood" if entry else "ivory"
        for sign in (-1, 1):
            self.box("Joinery jambs", frame, x+sign*(width-jamb)/2, depth-.045, bottom,
                     jamb, depth+.10, height, wall)
        for z in (bottom, bottom+height-jamb, bottom+height*.72):
            self.box("Joinery rails", frame, x, depth-.051, z, width, .19, jamb, wall)
        self.box("Window mullions", frame, x + width*.13, depth-.064, bottom, jamb*.72, .135, height, wall)
        if not entry:
            self.box("Sloped-profile cast sills", "concrete", x, .026, bottom-.068, width+.23, .45, .09, wall)
        else:
            self.box("Walnut lower panels", "wood", x, depth-.085, bottom, width-.10, .12, .59, wall)
            self.box("Brass pulls", "pipe", x+.19, depth-.17, bottom+.78, .034, .06, .24, wall)
        return glass

    def wall(self, wall, floor, openings):
        start, end = (-8.7, 8.7) if wall in ("front","rear") else (-8.35, 8.35)
        low = .38 + floor*FLOOR
        top = low+FLOOR
        for x, z, w, h in openings:
            left, right = x-w/2, x+w/2
            self.box("Structural plaster piers", "plaster", (start+left)/2, .21, low, left-start, .42, FLOOR, wall)
            if z > low+.001:
                self.box("Spandrel below opening", "plaster", x, .21, low, w, .42, z-low, wall)
            self.box("Lintel over opening", "plaster", x, .21, z+h, w, .42, top-z-h, wall)
            self.window(wall, x, z, w, h, entry=(wall=="front" and floor==0 and abs(x)<1))
            start = right
        self.box("Structural plaster piers", "plaster", (start+end)/2, .21, low, end-start, .42, FLOOR, wall)

    def balcony(self, x, z, closed, width=3.18):
        y = -9.18
        self.box("Balcony slab", "concrete", x,y,z,width,1.63,.24)
        self.box("Terrazzo balcony floor", "paving", x,y,z+.24,width-.13,1.54,.06)
        for sign in (-1,1):
            self.box("Ochre cheek wall", "bay", x+sign*(width/2-.09), y,z+.29,.18,1.63,.79)
        self.box("Balcony render fascia", "bay", x,-10,z+.25,width,.16,.32)
        self.box("Balcony parapet cap", "concrete", x,-10,z+.57,width+.05,.23,.086)
        if closed:
            for i in range(3):
                self.window("balcony", x+(i-1)*width/3, z+.66, width/3+.018, 1.72, depth=.13)
            self.box("Enclosed balcony lintel", "ivory",x,-10.01,z+2.38,width,.17,.13)
        else:
            for i in range(11):
                bx = x + (i-5)*(width-.25)/10
                self.box("Separate iron balusters", "metal",bx,-10.03,z+.63,.035,.044,.55)
            self.box("Iron handrail", "metal",x,-10.03,z+1.16,width,.085,.053)
            if int(z/FLOOR)%2 == 0:
                for i, mat in enumerate(("ivory", "bay", "concrete")):
                    self.box("Laundry on balcony", mat,x+(i-1)*.36,-9.84,z+.54,.27,.038,.50+i*.10)
            else:
                self.box("Balcony planter", "brick",x+.69,-9.87,z+.65,.42,.26,.21)
                self.box("Geranium leaves", "leaf",x+.69,-9.87,z+.84,.48,.30,.16)

    def facades(self):
        self.box("Stone foundation", "base",0,-.1,0,17.62,16.91,.39)
        for floor in range(5):
            z = floor*FLOOR
            front = [(-6.7,z+1.02,1.35,1.42),(-3.65,z+.44 if floor else .90,1.84,2.02 if floor else 1.44),
                     (.40,z+.38 if not floor else z+1.03,1.66,2.34 if not floor else 1.37),
                     (4.65,z+.45 if floor else .95,1.84,2.0 if floor else 1.37),(7.14,z+1.04,1.10,1.32)]
            self.wall("front",floor,front)
            for wall, xs in (("rear",(-6.16,-2.9,2.0,6.1)), ("east",(-5.4,-1.4,3.65)),
                             ("west",(-5.35,.6,5.5))):
                self.wall(wall,floor,[(x,z+(.93 if j%2==0 else 1.28),1.60 if j%2==0 else 1.15,1.35 if j%2==0 else .92)
                                      for j,x in enumerate(xs)])
            self.box("Reinforced concrete floor line", "concrete",0,-.10,z+.31,17.54,16.82,.125)
            for x in (-5.52,-1.93,2.60,6.22):
                self.box("Front projecting frame", "bay",x,-8.49,z+.43,.23,.29,FLOOR-.12)
            if floor:
                self.balcony(-3.65,z+.25,closed=floor in (2,4))
                self.balcony(4.50,z+.25,closed=floor==3,width=3.46)
        self.box("Eave soffit", "concrete",0,-.10,EAVE-.17,18.62,17.95,.24)
        for i in range(3):
            self.box("Entrance terrazzo steps", "paving",.40,-9.10+i*.20,0,2.46,1.31-i*.2,.13+i*.13)
        self.box("Cantilever over entrance", "concrete",.4,-9.11,2.72,2.64,1.72,.20)
        self.box("Bronze address plaque", "wood",.43,-9.92,2.77,1.08,.045,.14)
        self.box("Service cabinet", "pipe",1.58,-8.55,.82,.37,.23,.53)
        self.box("Door intercom", "metal",- .79,-8.55,1.38,.16,.16,.23)
        for x, y in ((-8.58,-8.56),(8.64,-8.56),(8.66,8.31),(-8.57,8.32)):
            self.rod("Zinc rainwater downpipes","pipe",(x,y,.22),(x,y,14.47),.052)
            for f in range(5):
                self.box("Pipe collars","metal",x,y,.62+f*2.84,.15,.15,.055)
        for wall,x,f in (("front",-6.87,3),("east",-3.28,2),("east",4.48,4),("rear",4.81,2),("west",2.41,3)):
            z = f*FLOOR+.55
            self.box("AC condenser chassis","ac",x,-.22,z,.76,.32,.51,wall)
            self.box("AC condenser fan","metal",x,-.387,z+.105,.42,.023,.29,wall)
            for i in range(6):
                self.box("AC horizontal grille","pipe",x,-.403,z+.13+i*.046,.46,.024,.018,wall)

    def roof(self):
        # Tile courses taper into each hip. Curved exposed ends keep their own silhouettes.
        corners = [(-9.31,-9.08),(9.31,-9.08),(9.31,8.88),(-9.31,8.88)]
        ridges = [(-3.0,-.10),(3.0,-.10),(3.0,-.10),(-3.0,-.10)]
        rise = 2.78
        for face, a in enumerate(corners):
            b, c, d = corners[(face+1)%4], ridges[face], ridges[(face+1)%4]
            def point(u, v, lift=0):
                return (*((a[i]*(1-u)+b[i]*u)*(1-v)+(c[i]*(1-u)+d[i]*u)*v for i in (0,1)),
                        EAVE+rise*v+lift)
            self.mesh("Underlay under hip roof", "clay3", [point(0,0),point(1,0),point(1,1),point(0,1)], [(0,1,2,3)])
            length = (Vector(b)-Vector(a)).length
            courses = 22 if face%2==0 else 16
            for course in range(courses):
                v = course/courses
                last = min(1,(course+1.26)/courses)
                count = max(2,round((length*(1-v)+(6 if face%2==0 else 0)*v)/.39))
                for tile in range(count):
                    start, end = tile/count,(tile+1.01)/count
                    verts = [point(start+(end-start)*i/4, v2, lift+(.024,.071,.080,.047,.027)[i])
                             for v2,lift in ((v,.014),(last,.004)) for i in range(5)]
                    mat = self.rng.choices(("clay0","clay1","clay2","clay3"), (59,20,16,5))[0]
                    self.mesh("Overlapping curved terracotta tiles",mat,verts,
                              [(i,i+1,i+6,i+5) for i in range(4)])
            self.rod("Half-round eave gutters","pipe",(*a,EAVE-.07),(*b,EAVE-.07),.092)
        for a,b in [(corners[i],ridges[i]) for i in range(4)]+[(ridges[0],ridges[1])]:
            start = Vector((*a,EAVE+.10 if a in corners else EAVE+rise+.10))
            end = Vector((*b,EAVE+rise+.10))
            count = round((end-start).length/.44)
            for i in range(count):
                self.rod("Overlapping clay hip caps",f"clay{i%3}",start.lerp(end,i/count),
                         start.lerp(end,(i+.93)/count),.112)
        for x,y,z in ((-3.2,1.25,16.45),(3.65,-2.1,16.25)):
            self.box("Brick chimney shaft","brick",x,y,z,.68,.74,1.30)
            for i in range(6):
                self.box("Chimney mortar beds","base",x,y,z+.18+i*.17,.685,.745,.016)
            self.box("Chimney counterflashing","pipe",x,y,z,.92,.99,.11)
            self.box("Chimney cap","concrete",x,y,z+1.29,.87,.92,.113)
            self.box("Dark pot socket","metal",x,y,z+1.40,.38,.45,.03)
        for x,y,z in ((-6,-3.5,16.10),(5.85,2.42,16.20)):
            self.rod("Satellite mast","pipe",(x,y,z-.58),(x,y,z+.18),.045)
            verts = [(x,y+.075,z+.13)] + [(x+.40*cos(i*pi/8),y-.035+.075*sin(i*pi/8),z+.15+.33*sin(i*pi/8))
                                          for i in range(16)]
            self.mesh("Pressed satellite reflector","ac",verts,[(0,1+i,1+(i+1)%16) for i in range(16)])
            self.rod("Satellite receiver arm","pipe",(x,y,z+.04),(x+.08,y-.35,z+.16),.022)

    def yard(self):
        def box(*args):
            self.box(*args,collection="Courtyard")
        box("Driveway interlock","pavers",10.84,-10.12,0,3.69,10.35,.035)
        box("Gravel parking pocket","gravel",10.78,-3.4,0,3.60,4.0,.035)
        for n in range(10):
            for col in range(5):
                x = .40+(col-2)*.419 + (.035 if n%2 else 0)
                box("Walkway pavers","pavers",x,-15.06+n*.519,0,.409,.505,.055)
        for x,w in ((-7.17,10.80),(4.95,5.22)):
            box("Low garden boundary","base",x,-14.61,0,w,.30,.51)
            box("Wall coping","concrete",x,-14.61,.51,w+.05,.38,.082)
            for k in range(round(w/.28)):
                bx = x-w/2+.14+k*.28
                box("Garden fence ironwork","metal",bx,-14.62,.59,.034,.045,.45)
            box("Fence rail","metal",x,-14.62,1.01,w,.076,.06)
        for x in (-1.67,1.83,7.63,12.78):
            box("Gate piers","bay",x,-14.64,0,.36,.42,1.13)
            box("Gate pier caps","concrete",x,-14.64,1.128,.49,.53,.09)
        for i in range(9):
            box("Pedestrian gate pickets","metal",-.65+i*.252,-14.62,.08,.036,.044,.91)
        box("Pedestrian gate top rail","metal",.36,-14.62,.96,2.12,.087,.068)
        box("Raised planting bed","base",-5.83,-12.36,0,6.25,2.25,.19)
        box("Mulched boxwood border","soil",-5.83,-12.36,.188,6.05,2.05,.06)
        for i in range(15):
            x = -8.65+i*.4
            self.shrub(x,-12.6+self.rng.uniform(-.55,.55),.23,self.rng.uniform(.20,.42))
        for i in range(9):
            self.shrub(3.2+i*.43,-13.8,.04,self.rng.uniform(.19,.32))
        # A compact parked hatchback with distinct beltline, glazing and wheels.
        x,y = 10.74,-4.75
        for z,w,d,h,mat in ((.24,1.63,3.66,.42,"car"),(.63,1.39,2.15,.55,"glass2"),
                            (1.17,1.31,1.85,.09,"car")):
            box("Parked hatchback",mat,x,y,z,w,d,h)
        for side in (-1,1):
            for end in (-1,1):
                self.rod("Rubber tyres","metal",(x+side*.67,y+end*1.14,.29),
                         (x+side*.83,y+end*1.14,.29),.28,12,"Courtyard")
            box("Hatchback lamps","lights",x+side*.54,y-1.838,.46,.34,.035,.16)
            box("Hatchback tail lights","tail",x+side*.56,y+1.838,.44,.25,.035,.17)
            box("Door pillars","car",x+side*.699,y+.06,.66,.035,.105,.52)
        for x,y in ((11.8,-12.45),(12.49,-12.45)):
            box("Wheelie bin","metal",x,y,0,.51,.63,.81)
            box("Wheelie bin lid","pipe",x,y,.79,.57,.69,.068)

    def shrub(self,x,y,z,r):
        for i in range(4):
            cx, cy = x+self.rng.uniform(-.25,.25),y+self.rng.uniform(-.21,.21)
            verts = [(cx,cy,z+r*1.85),(cx,cy,z)]
            verts += [(cx+cos(j*pi/3)*r,cy+sin(j*pi/3)*r,z+r) for j in range(6)]
            self.mesh("Clipped privet","leaf",verts,[(0,2+j,2+(j+1)%6) for j in range(6)]
                      +[(1,2+(j+1)%6,2+j) for j in range(6)],"Courtyard")

    def link(self):
        scene = bpy.context.scene
        collections = {}
        for (category,name,mat), (verts,faces) in self.groups.items():
            if category not in collections:
                collections[category] = bpy.data.collections.new(category)
                scene.collection.children.link(collections[category])
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(verts,[],faces)
            mesh.update()
            obj = bpy.data.objects.new(name,mesh)
            mesh.materials.append(self.mats[mat])
            collections[category].objects.link(obj)
            obj.scale.z = Z_SCALE


def build(condition):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["Design"] = "Yıldız Apartmanı | 1990s | 2 × 2 tiles"
    scene["Vertical visual scale"] = Z_SCALE
    scene["Facade condition"] = condition
    model = Architecture(WEATHER[condition])
    model.facades()
    model.roof()
    model.yard()
    model.link()
    return model.emitters
