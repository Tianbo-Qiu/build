"""Build the homepage N-704 from the Blender rig and the supplied front artwork.

From the Hugo root, with Blender 5.2 and the original 1254px reference at
../blender/assets/n704-front.png:
blender -b ../blender/robot_web.blend -P scripts/robot.py -- static/robot/robot.glb

Construction coordinates are millimetres, registered to the front elevation.
X runs right, Y runs down, and depth increases toward the camera. Keep these
coordinates through UV layout and convert to Blender axes only on export.
"""
from collections import defaultdict
from math import cos, exp, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import numpy as np

source = Path(bpy.data.filepath).parent / 'assets/n704-front.png'
art = bpy.data.images.load(str(source))
W = 1254
assert art.size[:] == (W, W)
rig = bpy.data.objects["RobotRig"]
bpy.context.scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = rig
rig.select_set(True)


def world(x, y, depth, joint=None):
    # Model space is separate from the pixel coordinates used on the CRT.
    # Align the case centre with the neck, and shorten the antenna stack.
    if joint == 'Head':
        x = 627 + .90*(x-642)
        y = 161 + (.72 if y < 213 else .90)*(y-213)
        depth *= .90
    elif joint in ('Neck', 'Bundle'):
        x = 627 + .55*(x-631)
        y = 525 + .89*(y-620)
        depth *= .73
    elif joint == 'Body':
        x = 627 + .84*(x-627)
        y = 721 + .915*(y-810)
        depth *= .84
    return Vector(((x-627)*.001, -depth*.001, (1575-y)*.001))


# Keep the original three joints but move their pivots to the new dimensions.
bpy.ops.object.mode_set(mode='EDIT')
for name, row in [('Body', 1100), ('Neck', 606), ('Head', 454)]:
    joint = rig.data.edit_bones[name]
    joint.head = world(627, row, 0)
    joint.tail = joint.head + Vector((0, 0, .08))
bpy.ops.object.mode_set(mode='OBJECT')


def finish(label, roughness, metallic=0, color=None):
    mat = bpy.data.materials.new(label)
    nodes = mat.node_tree.nodes
    bsdf = nodes['Principled BSDF']
    if color is None:
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = art
        mat.node_tree.links.new(tex.outputs[0], bsdf.inputs['Base Color'])
    else:
        bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    return mat


# The garment uses dyed cloth, thread and metal. Only the monitor uses art.
shell = finish('Ripstop', .72, 0, (.77, .747, .69))
stitch = finish('Piping', .84, 0, (.48, .44, .37))
cobalt = finish('Yoke', .76, 0, (.023, .099, .33))
trim = finish('Ochre', .65, 0, (.98, .485, .038))
webbing = finish('Harness cloth', .92, 0, (.018, .017, .023))
hardware = finish('Buckles', .31, .79, (.48, .43, .38))
thread = finish('Thread', .9, 0, (.14, .127, .113))
tape = finish('Seam tape', .84, 0, (.01, .009, .013))
frame = finish('Bezel', .42, .62)
display = finish('Phosphor', .12)
rubber = finish('Rubber', .48, .04, (.018, .017, .021))
black = finish('Graphite', .43, .62, (.035, .034, .039))
titanium = finish('Titanium', .38, .73, (.26, .23, .21))
gold = finish('Brass ferrules', .32, .66, (.65, .31, .044))
yellow = finish('Yellow insulation', .43, .05, (.72, .315, .012))
red = finish('Red insulation', .39, .06, (.26, .024, .016))
blue = finish('Locator LEDs', .25, 0, (.32, .77, 1))
liner = finish('Fleece', .92, 0, (.027, .024, .03))
sleeved = (rubber, yellow, red, black)


# Batch pieces by joint and finish. The neck bundle has continuous weights
# along each conductor, including its crimp sleeves.
class Part:
    def __init__(self):
        self.xyz, self.uv, self.tex, self.faces = [], [], [], []

    def vertex(self, p, uv=None, tex=(-1, -1)):
        # tex is a cable's own coordinates: turns around it and millimetres
        # along it. Everything else carries (-1, -1).
        self.xyz.append(tuple(p))
        x, y = uv if uv is not None else p[:2]
        self.uv.append((x/W, 1-y/W))
        self.tex.append(tex)
        return len(self.xyz)-1

    def join(self, a, b, loop=True, reverse=False):
        for i in range(0 if loop else 1, len(a)):
            f = (a[i-1], a[i], b[i], b[i-1])
            self.faces.append(f[::-1] if reverse else f)

    def write(self, joint, mat):
        mesh = bpy.data.meshes.new(joint + ' ' + mat.name)
        mesh.from_pydata([world(*p, joint) for p in self.xyz], [], self.faces)
        mesh.materials.append(mat)
        if mat in (shell, stitch, cobalt, trim, thread, webbing, display, rubber, yellow, red, liner):
            for p in mesh.polygons:
                p.use_smooth = True
        if mat in (display, frame):
            uv = mesh.uv_layers.new()
            for loop in mesh.loops:
                uv.data[loop.index].uv = self.uv[loop.vertex_index]
        if mat in sleeved:
            # Coordinates are per corner, so the faces that close each ring
            # read the turn as 1 rather than 0 and the pattern has no seam.
            uv = mesh.uv_layers.new()
            for poly in mesh.polygons:
                turns = [self.tex[mesh.loops[i].vertex_index][0] for i in poly.loop_indices]
                wrap = max(turns) - min(turns) > .5
                for i in poly.loop_indices:
                    u, v = self.tex[mesh.loops[i].vertex_index]
                    uv.data[i].uv = (u + (wrap and 0 <= u < .5), v)
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = rig
        obj.modifiers.new('Rig', 'ARMATURE').object = rig
        if joint == "Bundle":
            groups = [obj.vertex_groups.new(name=n) for n in ('Body','Neck','Head')]
            for i, (_, y, _) in enumerate(self.xyz):
                t = min(1, max(0, (835-y)/217))
                for g, w in zip(groups, ((1-t)**2, 2*t*(1-t), t*t)):
                    if w > 0:
                        g.add([i], w, 'REPLACE')
        else:
            obj.vertex_groups.new(name=joint).add(list(range(len(self.xyz))), 1, 'REPLACE')
        obj.select_set(True)
        return mesh


parts = defaultdict(Part)


def centreline(points, steps=6):
    """Points on a Catmull-Rom curve through every control point."""
    controls = [Vector(p) for p in points]
    pts = [controls[0], *controls, controls[-1]]
    path = []
    for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:]):
        for i in range(steps):
            t = i/steps
            path.append(b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a))))
    path.append(controls[-1])
    return path


def tube(mat, points, radius, joint='Head', sides=12, steps=6, sleeve=False):
    """Sweep circular cross sections along a Catmull-Rom centreline.

    Only cables laid by Wiring wear a sleeve pattern; other tubes, such as
    antennas, pins, and the neck bundle, stay plain.
    """
    piece = parts[joint, mat]
    path = centreline(points, steps)
    normal = None
    length = 0
    for i, p in enumerate(path):
        if i:
            length += (p-path[i-1]).length
        axis = (path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        if normal is None:
            normal = axis.orthogonal().normalized()
        up = axis.cross(normal).normalized()
        normal = up.cross(axis)
        row = [piece.vertex(p+radius*(cos(tau*j/sides)*normal + sin(tau*j/sides)*up),
                            tex=(j/sides, length) if sleeve else (-1, -1))
               for j in range(sides)]
        # Conversion from the construction frame to Blender reverses winding.
        if i:
            piece.join(last, row, reverse=True)
        else:
            piece.faces.append(row)
        last = row
    piece.faces.append(row[::-1])


def pin(mat, start, end, radius, joint='Head', sides=16):
    tube(mat, [start, end], radius, joint, sides, 1)


def corners(x, y, w, h, cut):
    r, b = x+w, y+h
    return [(x+cut,y),(r-cut,y),(r,y+cut),(r,b-cut),
            (r-cut,b),(x+cut,b),(x,b-cut),(x,y+cut)]


def rim(mat, sections, joint='Head'):
    """A stepped chamfered extrusion, specified from opening to rear."""
    piece = parts[joint, mat]
    for i, (x,y,w,h,cut,z) in enumerate(sections):
        row = [piece.vertex((u,v,z)) for u,v in corners(x,y,w,h,cut)]
        if i:
            piece.join(last, row)
        last = row
    return row


def box(mat, x, y, w, h, z, depth, cut=3, joint='Head'):
    piece = parts[joint, mat]
    edge = min(cut*.55, depth*.25)
    inset = corners(x+edge, y+edge, w-2*edge, h-2*edge, cut*.6)
    front = [piece.vertex((u,v,z)) for u,v in inset]
    mid = [piece.vertex((u,v,z-edge)) for u,v in corners(x,y,w,h,cut)]
    piece.faces.append(front[::-1])
    piece.join(front, mid)
    # Use dark metal returns on the smaller cases.
    side = parts[joint, black if mat == frame else mat]
    outline = corners(x,y,w,h,cut)
    a = [side.vertex((u,v,z-edge)) for u,v in outline]
    b = [side.vertex((u,v,z-depth)) for u,v in outline]
    side.join(a,b)
    side.faces.append(b)


CLIPS = range(292, 540, 50)


def monitor():
    # Nested rubber gasket, worn alloy, rear casting, and heat sink.
    rim(frame, [(426,267,432,293,12,145), (421,260,442,306,12,155),
                (409,249,466,330,17,167), (398,239,488,350,24,170),
                (381,218,523,389,33,170), (368,213,548,401,41,158)])
    rim(black, [(368,213,548,401,41,158), (365,213,554,405,42,146),
                (365,213,554,405,42,55), (377,220,530,391,38,43)])
    box(black,380,226,515,385,50,218,45)
    box(rubber,411,244,444,342,-160,53,40)
    returns()
    for x in (361, 905):
        for y in (281, 498):
            box(frame,x,y,17,65,164,128,4)
        for y in range(270,555,24):
            box(black,x-2,y,21,9,28,138,3)
    for x in (434,817):
        for y in (224,584):
            box(frame,x,y,32,21,177,12,3)
            pin(rubber,(x+17,y+10,176),(x+17,y+10,180),4)
    # Bow both axes of the glass, with a rim inset behind the bezel.
    glass = parts['Head',display]
    for j in range(29):
        v = j/28
        row = []
        for i in range(41):
            u = i/40
            d = 144+19*16*u*(1-u)*v*(1-v)
            row.append(glass.vertex((425+434*u,266+295*v,d)))
        if j:
            glass.join(last,row,False,True)
        last = row
    # Accessory enclosures. Each face uses its matching region in the atlas.
    box(frame,263,284,94,159,103,149,11)
    box(black,298,306,83,114,60,137,9)
    box(frame,351,319,36,75,180,43,5)
    box(frame,677,103,240,107,98,161,18)
    box(frame,484,143,75,75,56,98,8)
    box(frame,551,196,134,24,117,125,4)
    box(black,411,175,87,47,70,142,7)
    for x in (432,456,481):
        pin(black,(x,156,6),(x,193,6),11)
        pin(titanium,(x,166,6),(x,171,6),12)
    for x in (701,749,849,884):
        pin(black,(x,204,38),(x,228,38),13)
    for x in (670,915):
        box(rubber,x,138,14,46,51,74,4)
        pin(titanium,(x,158,9),(x+15,158,9),14)
    for x,y,w,h in [(368,332,7,41),(650,611,24,6),(685,611,24,6),
                    *[(758+i*11,136,9,10) for i in range(4)]]:
        box(blue,x,y,w,h,182 if x<400 else 103 if y<200 else 163,9,2)
    for x in (383,900):
        for y in (254,406,572):
            pin(black,(x,y,155),(x,y,175),7)
            pin(rubber,(x,y,174),(x,y,177),3,sides=6)
    # Antenna with separate sleeve, brass collars, and recessed light.
    for x,top,bottom,r in [(338,14,291,17),(587,66,211,11),(655,78,207,15)]:
        pin(black,(x,top,0),(x,bottom,0),r)
        for y in range(bottom-12,top,-37):
            pin(rubber,(x,y,0),(x,y+5,0),r+2)
        for y in (bottom-33, bottom-17):
            pin(gold if x==338 else titanium,(x,y,0),(x,y+8,0),r+3)
        pin(black,(x,top-2,0),(x,top+5,0),r-2)
    pin(gold,(338,112,0),(338,131,0),20)
    box(blue,335,28,6,31,18,4,1)
    wiring()


def wiring():
    # The right side of the case, as drawn: a column of clips down the
    # bezel with a yellow plug among them. harness() runs one cable from
    # each clip back into the side wall.
    for i, y in enumerate(CLIPS):
        plug = i == 2
        box(yellow if plug else black, 925, y, 30 if plug else 24, 38, 152, 60, 5)
        pin(titanium, (937, y+19, 152), (937, y+19, 155), 4.5, sides=6)
    # A port bar on the ribs at the back takes the other end of each
    # cable in its front face.
    box(black, 922, 296, 26, 250, -26, 56, 6)


def returns():
    # Recessed matte side panels. No thin floating decals that flash at
    # grazing angles, and no sampling the monitor texture across a bevel.
    for y in (213,607):
        for z in (12, -22, -56, -90):
            box(rubber,477,y,315,14,z,16,2)
    for sign, x in [(-1,365),(1,919)]:
        for y in (284,377,483,560):
            pin(black,(x,y,111),(x+8*sign,y,111),11)
            pin(titanium,(x+7*sign,y,111),(x+11*sign,y,111),6, sides=6)
        rear = 380 if sign < 0 else 895
        box(rubber,rear-5,271,10,292,32,176,4)
        for y in range(285,553,18):
            box(black,rear-10,y,20,9,25,153,3)
        for d, radius, mat in [(15,40,black),(20,34,titanium),(24,30,rubber)]:
            pin(mat,(rear,401,-47),(rear+sign*d,401,-47),radius,sides=24)
        for dz in (-10,10):
            pin(gold,(rear,401,-47+dz),(rear+sign*27,401,-47+dz),4)


class Wiring:
    """Cables that start and end on a housing, checked as they are laid.

    Each end moves to the nearest surface of the head as it stands before
    any cable, leaves that surface square, and gets a boot with a metal
    collar. Every cable is then sampled every 2 mm. A sample that sinks
    more than 1 mm into a housing, or into another cable, is a fault, and
    the build stops.
    """
    REACH = 40  # how far an end may sit from a surface, in mm

    def __init__(self):
        verts, faces = [], []
        for (joint, _), piece in parts.items():
            if joint == 'Head':
                start = len(verts)
                verts += [Vector(p) for p in piece.xyz]
                faces += [tuple(i+start for i in f) for f in piece.faces]
        self.tree = BVHTree.FromPolygons(verts, faces)
        self.laid = []
        self.faults = []

    def port(self, end, toward, name):
        at, normal, _, distance = self.tree.find_nearest(Vector(end))
        if distance > self.REACH:
            self.faults.append(f'{name} ends {distance:.0f} mm from any housing at {end}')
        # Leave on the side with open space in front of the surface. Only
        # when both sides are open does the next point decide.
        open_sides = [n for n in (normal, -normal)
                      if self.tree.ray_cast(at+n*.3, n, 30)[0] is None]
        if len(open_sides) == 1:
            normal = open_sides[0]
        elif normal.dot(Vector(toward)-at) < 0:
            normal = -normal
        return at, normal

    def cable(self, mat, points, radius, name):
        a, na = self.port(points[0], points[1], name)
        b, nb = self.port(points[-1], points[-2], name)
        boot = 1.6*radius + 5
        lead = boot + 2.5*radius
        path = [a-na*2, a+na*boot, a+na*lead, *points[1:-1], b+nb*lead, b+nb*boot, b-nb*2]
        tube(mat, path, radius, sides=14, steps=8, sleeve=True)
        for at, n in ((a, na), (b, nb)):
            pin(black, at-n*2, at+n*boot, radius*1.45, sides=14)
            pin(titanium, at+n*(boot-2.5), at+n*boot, radius*1.6, sides=14)
        samples = []
        line = centreline(path, 40)
        for p, q in zip(line, line[1:]):
            for k in range(max(1, int((q-p).length/2))):
                samples.append(p.lerp(q, k/max(1, int((q-p).length/2))))
        free = [p for p in samples if (p-a).length > lead and (p-b).length > lead]
        for p in free:
            _, _, _, d = self.tree.find_nearest(p)
            if d < radius - 1:
                self.faults.append(f'{name} passes {d:.1f} mm from a housing at {tuple(round(c) for c in p)}')
                break
        for other, kd, r in self.laid:
            for p in free:
                _, _, d = kd.find(p)
                if d < radius + r - 1:
                    self.faults.append(f'{name} touches {other} at {tuple(round(c) for c in p)}')
                    break
        kd = KDTree(len(samples))
        for i, p in enumerate(samples):
            kd.insert(p, i)
        kd.balance()
        self.laid.append((name, kd, radius))


def harness():
    # Cable glands under the left housing and on top of the case.
    for x,y in [(294,435),(316,437),(338,437),(654,170),(531,136)]:
        for k in range(5):
            pin(gold if k==3 else black,(x,y+k*10,57),(x,y+k*10+10,57),14-k*.7)
    wires = Wiring()
    # Three conduits from the glands land side by side on the cut corner
    # of the bezel. The outer one takes the lowest socket, so none cross.
    for i in range(3):
        x = 294 + 22*i
        wires.cable(black,[(x,487,57),(x-4,528,78),(318+14*i,590-16*i,74+11*i),
                           (404-13*i,606-13*i,82+11*i)],5,f'conduit {i+1}')
    # Each run lists its two ends and the points it passes on the way.
    runs = {
        'top arch': (rubber,6,[(649,151,-62),(674,66,-76),(731,31,-78),(793,34,-111),(846,85,-104),(862,150,-70)]),
        'yellow riser': (yellow,4,[(345,286,40),(345,250,40),(372,196,12),(405,160,-15),(489,133,-18),(548,131,-24),(578,170,-35),(594,218,-47)]),
        'rear riser': (rubber,4.5,[(343,245,-43),(396,149,-65),(441,121,-74),(494,119,-90),(512,134,-78),(521,165,-48)]),
        'red hook': (red,4,[(602,209,-56),(618,117,-44),(635,73,-44),(652,85,-33),(657,118,-26)]),
        'right hook': (rubber,4,[(916,190,-30),(937,128,-52),(919,90,-82),(837,85,-75),(790,164,-55)]),
        'left loop': (rubber,5.5,[(375,198,-70),(309,212,-80),(254,270,-62),(236,340,-25),(266,392,27)]),
        'yellow loop': (yellow,4,[(342,222,-22),(286,250,-38),(246,316,-8),(271,376,29)]),
        'red drop': (red,4,[(336,443,20),(338,514,45),(355,591,15),(398,578,10)]),
        'yellow drop': (yellow,5,[(276,443,92),(268,524,100),(255,570,40),(280,607,10),(350,623,-46),(433,579,-90)]),
        'bezel arch': (rubber,4.5,[(470,178,40),(439,150,32),(407,146,95),(372,196,128),(350,240,122),(363,300,110)]),
    }
    # One cable from each clip turns and runs straight back along the side
    # into the port bar, all the same shape, so the side reads as a set.
    for i, (y, mat) in enumerate(zip(CLIPS, (rubber, rubber, yellow, red, rubber))):
        c = y + 19
        face = 955 if mat == yellow else 949
        runs[f'clip {i+1}'] = (mat, 4.5, [(face,c,122),(962,c,84),(940,c,40),(935,c,-28)])
    for name, (mat, r, path) in runs.items():
        wires.cable(mat, path, r, name)
    if wires.faults:
        raise ValueError('cable faults:\n' + '\n'.join(wires.faults))


def neck():
    box(black,518,586,227,270,-29,116,25,'Neck')
    # Two banks of sprung conduit surround the central piston.
    for sign in (-1,1):
        for i,mat in enumerate([rubber,red,rubber,yellow,rubber,black,rubber]):
            x = 634+sign*(52+i*19)
            foot = 631+sign*(27+i*12+9*sin(i+sign))
            z = 45 + (i%3)*13
            tube(mat,[(x,585,z),(x,638,z),(x-sign*15,691,z+17),
                      (foot,790,z+25),(foot,880,51)], 8+i%3,'Bundle')
            for j in (0,1,2):
                y = 616+(i*29%43)+j*8
                u = x-sign*max(y-638,0)*.26
                depth = z+max(y-638,0)*.32
                pin(titanium if j==1 else black,(u,y,depth),
                    (u-sign*2,y+7,depth+2),11.8,'Bundle')
        for i in range(3):
            x = 631+sign*(85+i*52)
            foot = 627+sign*(52+i*36)
            tube(rubber,[(x,596,87),(x+sign*10,666,100),
                         (foot,757,125),(foot,850,92)],7,'Bundle')
    for x in (598,664):
        pin(titanium,(x,600,65),(x,836,65),11,'Neck')
        pin(black,(x,652,65),(x,719,65),16,'Neck')
        for y in (657,683,714):
            pin(gold,(x,y,65),(x,y+6,65),17,'Neck')
    box(black,610,625,46,193,103,60,8,'Neck')
    box(titanium,613,692,38,74,110,16,4,'Neck')
    for y in (643,660,677,775,788):
        box(black,614,y,39,8,108,15,2,'Neck')
    for x in (620,644):
        for y in (699,759):
            pin(rubber,(x,y,109),(x,y,113),3,'Neck')


def curve(knots, x):
    for (a, u), (b, v) in zip(knots, knots[1:]):
        if x <= b:
            return u+(v-u)*max(0, (x-a)/(b-a))
    return knots[-1][1]


# Sew cross sections together. A periodic row wraps the full circumference
# of the garment. Open rows are used for flaps, trims and shielded openings.
def panel(mat, at, across, along, reverse=True, closed=False):
    piece = parts['Body', mat]
    for j in range(along+1):
        row = [piece.vertex(at(i/across, j/along))
               for i in range(across if closed else across+1)]
        if j:
            piece.join(last, row, closed, reverse)
        last = row


def seam(points, radius=1.8, mat=stitch):
    tube(mat, points, radius, 'Body', 7, 2)


def fitting(mat, x, y, w, h, z, thickness, bevel=3):
    box(mat, x-w/2, y-h/2, w, h, z, thickness, bevel, 'Body')


def stud(mat, x, y, z, r, h=5):
    pin(mat, (x,y,z-h), (x,y,z), r, 'Body', 20)


def ridge(t):
    return exp(-t*t)


def cowl():
    # Fleece bunches in nested arcs at the throat. The inside folds back
    # down behind the lip so the top edge has thickness even in profile.
    def roll(u, v):
        a = tau*u
        front = max(0,cos(a))
        top = 669 + 93*front**3 + 10*sin(4*a) + 6*cos(7*a)
        t = (v-.1)*320
        y = top + t + 13*sin(3*a-t*.025) + 5*sin(6*a+t*.04)
        r = (20*ridge((t-9)/18) + 24*ridge((t-61+15*sin(a*3))/25)
             + 19*ridge((t-114-22*sin(a*2))/27) + 6*sin(7*a+t*.036)
             - 61*min(1,max(0,(t-135)/65)))
        if t < 0:
            # Return the fleece inside the rim.
            r -= 42*(1-cos(t*pi/64))
            y += 56*(t/32)**2
        return (627+(208+r)*sin(a),y,(153+r)*cos(a))
    panel(liner, roll, 88, 60, closed=True)

    # A continuous hood runs from one zipper around the back to the other.
    # The profile turns underneath the roll at the shoulder.
    profile = [(0, 183, 887), (.16, 213, 786), (.29, 246, 736),
               (.38, 268, 711), (.44, 285, 713), (.52, 302, 758),
               (.64, 330, 791), (.70, 314, 812), (.78, 344, 829),
               (.88, 341, 851), (1, 278, 906)]

    def hood(u, v):
        angle = .41 + (tau-.82)*u
        length = min(u,1-u)
        front = max(0,cos(angle))
        radius = curve([(t,r) for t,r,_ in profile],v)
        y = curve([(t,h) for t,_,h in profile],v)
        y += 68*front**6 - 67*(1-front)*sin(pi*v)
        y += 10*sin(5*angle+v*5) + 5*cos(9*angle-v*6)
        fold = sin(pi*v)*(13*sin(8*angle+v*6) + 6*cos(12*angle+v*4)
                         + 5*sin(21*angle-v*9) + 3*cos(35*angle))
        radius += fold + 13*ridge((v-.69+.035*sin(7*angle))/.03)
        y -= 30*ridge((length-.08)/.045)*v
        return (627+radius*sin(angle), y,
                (radius*.83+13)*cos(angle) - 25*(1-front) + 22*front**4)
    panel(shell, hood, 148, 40)
    seam([hood(i/120,.412) for i in range(121)], 3, shell)
    for end in [0, 1]:
        def facing(u,v):
            outer, inner = hood(end, .41+.59*v), hood(end, .41*(1-v))
            x,y,z = (p*(1-u)+q*u for p,q in zip(outer,inner))
            return x+(2*end-1)*9*sin(pi*u)*v,y,z
        panel(shell,facing,10,30,end==1)
        seam([hood(end,j/40) for j in range(41)], 3, stitch)
        seam([facing(.13,j/30) for j in range(31)], 3.2, tape)
        for i in range(3,18):
            x,y,z = facing(.13,i/18)
            fitting(hardware,x,y,8,5,z+4,8,1)


def opening(y):
    return curve([(780,144),(871,136),(932,111),(995,80),
                  (1065,59),(1167,51),(1390,59)],y)


def chest(u, y, sign):
    # u is distance from the centre zip. The creases converge on the
    # harness under tension. Waves that cross dent the cloth like an egg
    # crate, so between the stitched edges it drapes one way only.
    d = 235 * sqrt(max(0,1-(u/420)**2))
    fold = (6*sin(.027*y+.017*u+sign)
            + 5*sin(.057*y-.044*u)*ridge((u-266)/85)
            - 11*ridge((y-1037+.19*u)/12))
    # Let the sleeve cap cover the outer edge of the chest.
    inset = 78*ridge((y-917)/89)*min(1,max(0,(u-298)/60))
    return d + fold - max(0, 944-y)**2*.0039 - inset


def coat(sign):
    def front(u, v):
        y = 800+590*v
        x = opening(y)+(420-opening(y))*u
        y += max(0,x-254)*.91*(1-v)**4
        return 627+sign*x, y, chest(x,y,sign)
    panel(shell,front,68,82,sign>0)
    # Turn the lapel over the insulated lining. The rolled edge carries
    # the zipper tape, individual teeth, and a recessed seam.
    def lapel(u, v):
        y = 810+574*v
        x = opening(y)+u*(40+77*ridge((y-941)/94))
        d = chest(x,y,sign)+7+17*sin(pi*u)+15*(1-u)+6*sin(y*.075+u*4)
        return 627+sign*x, y, d
    panel(trim,lapel,18,71,sign>0)
    seam([lapel(.99,i/54) for i in range(55)], 2.3, stitch)
    tape_path = [lapel(0,i/52) for i in range(53)]
    seam(tape_path,8,tape)
    seam([lapel(.1,i/52) for i in range(53)],4,shell)
    for y in range(838, 1390, 9):
        x, _, z = lapel(0,(y-810)/574)
        fitting(hardware,x-sign*4,y,11,5,z+10,8,1)
    # Reinforced folded pocket, flap and two rows of stitching.
    def pocket(u,v):
        x = 107+159*u
        y = 1026 + 193*v - .045*x + 4*sin(5*u+sign)
        d = chest(x,y,sign)+8+10*sin(pi*u)*sin(pi*v)+8*ridge((v-.24)/.065)
        return 627+sign*x,y,d
    panel(shell,pocket,26,30,sign>0)
    for t in (.025,.25,.95):
        seam([pocket(i/24,t) for i in range(25)],1.5)
    x,y,z = pocket(.69,.32)
    fitting(webbing,x,y,31,37,z+10,18)
    stud(hardware,x,y+7,z+13,4)
    if sign < 0:
        for i in range(22):
            x,y,z = pocket(.18+i*.017,.12)
            fitting(thread,x,y,1+(i*7%3)*.55,19,z+2,3,.3)


def sleeve(sign):
    # Revolve the arm through the shoulder cap, underarm and upper sleeve.
    # The yoke follows the same pattern as the sleeve, with a sewn edge.
    def point(a,t,offset=0):
        y = 826+565*t
        centre = 297 + 131*(1-exp(-3.5*t))
        r = 128*sqrt(max(.001,1-max(0,1-t/.34)**2))
        # One slow twist down the arm and the bunching above the cuff.
        bend = 8*sin(a*3+y*.031+sign)
        fold = (10*ridge((y-1168+26*sin(3*a)) / 14)
                - 12*ridge((y-1184+23*sin(3*a)) / 9))
        r += (bend+fold)*min(1,4*t) + offset
        return 627+sign*(centre+r*sin(a)), y, (r*1.28)*cos(a)-25
    def boundary(a):
        return .44+.04*sin(2*a+sign)+.015*cos(5*a)
    def yoke(u,v):
        a = tau*u
        return point(a,v*boundary(a),1)
    def lower(u,v):
        a = tau*u
        return point(a,boundary(a)+v*(1-boundary(a)))
    panel(cobalt,yoke,60,34,sign>0,True)
    panel(shell,lower,60,43,sign>0,True)
    for v, mat in [(1,stitch),(.97,cobalt),(.35,cobalt)]:
        seam([yoke(i/60,v) for i in range(61)], 2.1, mat)
    # The three pieces of the mark lie flush with the curved upper arm.
    def badge(x,y):
        a = .29+x*.0067
        t = .277+y*.00157
        return point(a,t,3.7)
    for a,b,c,d in [((0,-39),(0,-39),(-20,-8),(20,-8)),
                    ((-25,-1),(5,-1),(-43,26),(-13,26)),
                    ((12,-1),(24,-1),(-6,26),(43,26))]:
        def mark(u,v):
            return badge(*[(1-v)*(aa*(1-u)+bb*u)+v*(cc*(1-u)+dd*u)
                           for aa,bb,cc,dd in zip(a,b,c,d)])
        if sign < 0:
            panel(shell,mark,8,6,reverse=False)
    if sign > 0:
        for i in range(2):
            def stripe(u,v):
                return point(-.04+.76*u, .256+.038*i+.018*v+.038*u, 3)
            panel(trim,stripe,20,3)
    def flap(u,v):
        return point(-.38+1.37*u,.535+.16*v+.024*sin(3*u),9+9*sin(pi*v))
    panel(shell,flap,24,12,sign>0)
    seam([flap(i/26,.94) for i in range(27)],2)
    seam([flap(.64,i/10) for i in range(11)],9,webbing)


def straps(sign):
    # The webbing crosses the shoulder and returns behind it. Solid buckles
    # straddle the strap and protrude beyond its outside face.
    path = [(0,824,-200),(.1,773,-76),(.21,785,66),(.29,847,168),
            (.36,925,198),(.57,1078,212),(.72,1160,204),(1,1400,202)]
    def strap(u,v):
        y = curve([(t,h) for t,h,_ in path],v)
        x = 287+15*sin(v*6+sign*.5)+68*(u-.5)
        d = curve([(t,r) for t,_,r in path],v)+7*sin(pi*u)+3*sin(v*32)
        return 627+sign*x, y, d
    panel(webbing,strap,12,76,sign>0)
    for row in (.055,.945):
        seam([strap(row,i/64) for i in range(65)],1.45,thread)
    for v in (.41,.71):
        x,y,z = strap(.5,v)
        fitting(webbing,x,y,78,67,z+6,26,5)
        for dy in (-24,24):
            pin(hardware,(x-40,y+dy,z+12),(x+40,y+dy,z+12),6,'Body')
        for dx in (-40,40):
            pin(hardware,(x+dx,y-24,z+12),(x+dx,y+24,z+12),6,'Body')
        fitting(tape,x,y,64,24,z+13,11)
        pin(hardware,(x-33,y,z+13),(x+33,y,z+13),6,'Body')
    x,y,z = strap(.5,.56)
    fitting(tape,x,y,78,29,z+8,16)
    # Hood grommet, hanging braided cord and its crimped end.
    x = 627 + sign*204
    start = (x,809,257)
    stud(black,x,809,270,21,35)
    stud(hardware,x,809,274,17)
    stud(tape,x,809,277,13)
    points = [start,(x,810,285),(x+sign*4,854,305),(x+sign*7,920,292),
              (x+sign*4,991,275),(x+sign*12+8,1053+sign*31,267)]
    seam(points,10,shell)
    x,y,z = points[-1]
    fitting(black,x,y,26,35,z+12,24)
    fitting(hardware,x,y-8,26,6,z+14,25,1)


def jacket():
    cowl()
    # A full torso underneath the two front panels.
    def inner(u,v):
        a = tau*u
        width = 286+110*min(1,5*v)
        return (627+width*sin(a),818+600*v,164*cos(a)-10+6*cos(5*a+v*16))
    panel(liner,inner,74,40,closed=True)
    for sign in (-1,1):
        coat(sign)
        sleeve(sign)
        straps(sign)
    for y in (1084,1207):
        fitting(webbing,627,y,148,27,207,39)
        fitting(black,627,y,53,33,219,22,5)
        for dx in (-17,13):
            fitting(hardware,627+dx,y,6,30,222,9)


def contacts(meshes):
    # Bake only short-range contact on the fixed clothing. The moving head
    # and conduit cast their own shadows at runtime.
    geo = [m for m in meshes if m.name.startswith('Body ')]
    verts, faces = [], []
    for mesh in geo:
        start = len(verts)
        verts.extend(v.co.copy() for v in mesh.vertices)
        faces.extend(tuple(i+start for i in p.vertices) for p in mesh.polygons)
    tree = BVHTree.FromPolygons(verts, faces)
    rays = []
    for i in range(24):
        r = sqrt((i+.5)/24)
        a = i*pi*(3-sqrt(5))
        rays.append(Vector((r*cos(a), r*sin(a), sqrt(1-r*r))))
    up = Vector((0,0,1))
    for mesh in geo:
        if mesh.materials[0] not in (shell, cobalt, liner, trim, webbing):
            continue
        data = mesh.color_attributes.new(name='Contact', type='BYTE_COLOR', domain='POINT')
        colors = np.ones((len(mesh.vertices),4), dtype=np.float32)
        for v in mesh.vertices:
            if v.normal.length < .5:
                continue
            basis = up.rotation_difference(v.normal)
            start = v.co + v.normal*.001
            shade = 1
            for ray in rays:
                hit = tree.ray_cast(start,basis@ray,.064)[3]
                if hit is not None:
                    shade -= .96*(1-hit/.064)/len(rays)
            colors[v.index,:3] = shade
        data.data.foreach_set('color',colors.ravel())
        mesh.color_attributes.active_color = data


monitor()
harness()
neck()
jacket()
contacts([piece.write(joint,mat) for (joint,mat),piece in parts.items()])

bpy.ops.export_scene.gltf(
    filepath=str(Path(sys.argv[sys.argv.index('--')+1]).resolve()),
    use_selection=True, export_format='GLB', export_animations=False,
    export_image_format='WEBP', export_image_quality=93, export_vertex_color='ACTIVE',
    export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
    export_draco_position_quantization=14, export_draco_texcoord_quantization=14,
    export_draco_normal_quantization=10)
