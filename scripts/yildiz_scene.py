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
            # Neutralized, lower-saturation palette calibrated to native Maxis SC4 apartments.
            "plaster": finish("Ivory sand-textured plaster", "bdb4a4", "e2dac9", 1.35, roughness=.86, weather=wear*.34),
            "bay": finish("Muted taupe aggregate on balcony piers", "937c68", "b09882", 2, roughness=.88, weather=wear*.42),
            "base": finish("Neutral stone ashlar", "56554e", "8d8b7d", 7, roughness=.86, bump=.14),
            "concrete": finish("Weathered cast concrete", "86857d", "b8b5a6", 6, roughness=.88, weather=wear*.40),
            "paving": finish("Entrance terrazzo", "6e6c66", "9a978c", 23, roughness=.84, bump=.12),
            "pavers": finish("Grey interlock", "949288", "b3b0a4", 14, roughness=.88, bump=.12),
            "metal": finish("Dark painted iron", "36383a", roughness=.55, metallic=.15),
            "pipe": finish("Patinated zinc", "686b6e", "949799", 5, roughness=.56, metallic=.20),
            "ivory": finish("Aged cream joinery", "d6d2c5", roughness=.62),
            "wood": finish("Varnished walnut doors", "4a3a2f", "73523d", 12, roughness=.66),
            "gravel": finish("Gravel parking", "70716c", "96938a", 13, roughness=.92, bump=.16),
            "soil": finish("Mulch and groundcover", "464334", "665d49", 11, roughness=.95, bump=.18),
            "ac": finish("Enamel condenser casing", "b0b3ab", "d2d3cb", 9, roughness=.68),
            "leaf": finish("Privet leaves", "3b492c", "6e7a44", 5, roughness=.82, bump=.11),
            "brick": finish("Chimney clay", "6c4e43", "946652", 8, roughness=.88, weather=wear*.38),
        }
        for i, (a, b) in enumerate((("7e4c3b","9c624d"), ("734435","915945"),
                                    ("85503e","a36752"), ("6d4133","8c5744"))):
            self.mats[f"clay{i}"] = finish(f"Terracotta batch {i+1}", a, b, 7, roughness=.86, weather=wear*.32)
        for i, (a, b) in enumerate((("1c232a","323e48"), ("2c3238","4c5258"),
                                    ("202830","3b464f"), ("343230","5a554e"))):
            self.mats[f"glass{i}"] = finish(f"Glazing with interior backing {i+1}", a, b, 1.1, .34 + .05*i, .0)
        for name, color in (("car","5c686b"), ("lights","cebf9c"), ("tail","8a3b30")):
            self.mats[name] = finish(name.title(), color, roughness=.46)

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
        if wall == "oriel":
            return x, -9.30+y, z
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
            if wall == "front" and floor and x < -2:
                self.window("oriel", x, z, w, h, depth=.29)
            else:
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
        self.box("Stone foundation", "base",0,-.1,0,17.62,16.91,.42)
        self.box("Raised entrance landing", "paving",.4,-9.74,0,2.85,2.14,.17)
        self.box("Deep stone water table", "base",0,-.10,.12,17.66,16.97,.48)
        for floor in range(5):
            z = floor*FLOOR
            front = [(-6.48,z+.93,1.48,1.53),(-3.55,z+.90,2.06,1.62 if floor else 1.44),
                     (.40,z+.38 if not floor else z+.75,1.32,2.25 if not floor else 1.86),
                     (4.75,z+.45 if floor else .95,2.23,2.0 if floor else 1.37),(7.37,z+1.04,1.03,1.32)]
            self.wall("front",floor,front)
            for wall, bays in (
                ("rear",((-6.0,1.58),(-2.95,1.74),(2.18,2.15),(6.0,1.52))),
                ("east",((-5.3,2.16),(-1.29,1.25),(3.78,2.32),(6.13,.82))),
                ("west",((-5.35,1.62),(-1.82,2.23),(2.48,1.04),(5.88,1.64))),
            ):
                self.wall(wall,floor,[(x,z+(.90 if w>1.40 else 1.24),w,1.58 if w>1.40 else 1.05)
                                      for x,w in bays])
            self.box("Reinforced concrete floor line", "concrete",0,-.10,z+.31,17.54,16.82,.125)
            # A recessed stair tower separates the projecting western rooms from the loggias.
            for side in (-1,1):
                self.box("Clinker stair tower piers", "brick",.40+side*.94,-8.49,z+.39,.48,.34,FLOOR-.04)
            self.box("Clinker stair tower sill band","brick",.40,-8.49,z+.46,1.39,.28,.26 if floor else .022)
            if floor:
                for x,w in ((-7.80,1.2),(-5.0,.69),(-2.11,.78)):
                    self.box("Projecting masonry window piers","plaster",x,-8.80,z+.43,w,1.0,2.70)
                for x,w in ((-6.48,1.48),(-3.55,2.06)):
                    self.box("Projecting bay sills and panels","bay",x,-8.85,z+.32,w+.08,.98,.57)
                    self.box("Projecting bay lintels","plaster",x,-8.86,z+2.52,w+.10,.96,.60)
                self.box("Honed band on bay","concrete",-5.04,-8.90,z+.30,6.68,1.03,.13)
                self.balcony(4.81,z+.25,closed=floor in (2,4),width=3.92)
                self.box("Rear service balcony slab","concrete",-2.20,8.54,z+.30,2.75,1.00,.19)
                self.box("Rear service balcony parapet","bay",-2.20,8.99,z+.49,2.70,.13,.64)
            for wall in ("west","east"):
                self.box("Side corner quoins","bay",-7.92,-.065,z+.44,.43,.18,2.65,wall)
                self.box("Side window apron band","plaster",-.22,-.052,z+.57,11.77,.18,.22,wall)
        self.box("Eave soffit", "concrete",0,-.10,EAVE-.17,18.22,17.40,.22)
        for i in range(3):
            self.box("Entrance terrazzo steps", "paving",.40,-9.10+i*.20,0,2.46,1.31-i*.2,.13+i*.13)
        self.box("Cantilever over entrance", "concrete",.4,-9.37,2.72,2.95,2.38,.22)
        for x in (-.91,1.72):
            self.box("Porch iron support", "metal",x,-10.30,.16,.12,.12,2.59)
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
        corners = [(-9.12,-8.80),(9.12,-8.80),(9.12,8.60),(-9.12,8.60)]
        ridges = [(-4.40,1.0),(4.05,1.0),(4.05,1.0),(-4.40,1.0)]
        rise = 1.79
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
                count = max(2,round((length*(1-v)+(8.45 if face%2==0 else 0)*v)/.39))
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
        # A transverse tiled gable marks the projecting rooms on the street side.
        left, center, right = -8.45, -5.08, -1.70
        front, back = -9.72, -.35
        gable_top = EAVE+1.46
        self.mesh("Plastered street gable","bay",[(left,front,EAVE),(right,front,EAVE),(center,front,gable_top)],[(0,1,2)])
        self.box("Gable cornice","concrete",center,front,EAVE-.10,right-left+.16,.31,.13)
        for edge in (left,right):
            for course in range(10):
                t = course/10
                t1 = min(1,(course+1.17)/10)
                for col in range(22):
                    y0 = front+(back-front)*col/22
                    y1 = front+(back-front)*(col+1.015)/22
                    coords = [(edge+(center-edge)*f,y,EAVE+(gable_top-EAVE)*f+lift)
                              for f,y,lift in ((t,y0,.018),(t,y1,.032),(t1,y1,.062),(t1,y0,.035))]
                    face = (0,1,2,3) if edge>center else (3,2,1,0)
                    self.mesh("Transverse gable terracotta courses",f"clay{self.rng.randrange(3)}",coords,[face])
            self.rod("Gable verge tile","clay3",(edge,front,EAVE),(center,front,gable_top),.095)
        for x,y,z in ((-3.2,1.25,16.02),(3.65,-2.1,15.75)):
            self.box("Brick chimney shaft","brick",x,y,z,.68,.74,1.30)
            for i in range(6):
                self.box("Chimney mortar beds","base",x,y,z+.18+i*.17,.685,.745,.016)
            self.box("Chimney counterflashing","pipe",x,y,z,.92,.99,.11)
            self.box("Chimney cap","concrete",x,y,z+1.29,.87,.92,.113)
            self.box("Dark pot socket","metal",x,y,z+1.40,.38,.45,.03)
        for x,y,z in ((-6,-3.5,15.92),(5.85,2.42,15.82)):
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
        box("Stone walk across the street frontage","pavers",-.18,-15.25,0,24.52,.39,.042)
        box("Path joining entrance and parking","pavers",5.14,-10.62,0,9.66,.60,.042)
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
        for x,y,w,d in ((-5.95,-13.95,8.7,.26),(4.9,-13.96,4.9,.24),(-8.95,-12.4,.23,3.25)):
            box("Planting edge stones","base",x,y,0,w,d,.20)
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


def build(condition, include_yard=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["Design"] = "Yıldız Apartmanı | 1990s | 2 × 2 tiles"
    scene["Vertical visual scale"] = Z_SCALE
    scene["Facade condition"] = condition
    model = Architecture(WEATHER[condition])
    model.facades()
    model.roof()
    if include_yard:
        model.yard()
    model.link()
    return model.emitters
