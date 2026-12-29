"""Build posable soldier models and render them as sprite source pictures.

The game's soldier sprites are rendered from these models (owner, 2026-12-29:
no supplied artwork in the game). The pictures are turned into sprites by
tools/figures.py.

Run headless only:
  blender --background --factory-startup --python-exit-code 1 --python soldiers.py -- --out DIR [--who trooper,gunner] [--test] [--letters AJCF]

Each soldier is a jointed figure (empties in a hierarchy, mesh pieces parented
to the joint they sit on). A pose gives the trunk angles, where the feet stand
and where the weapon is; arms and legs are then solved so hands meet the weapon
and boots meet the ground.
The figure turns in front of a fixed camera and light, so every rotation is
lit from the viewer's upper left like the rest of the game's art.
Figures face -Y; their right side is -X; Z is up; sizes in metres.
One sprite pixel is about 16 mm, so nothing smaller than 25 mm is worth building.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[ARGS.index("--out") + 1]
WHO = ARGS[ARGS.index("--who") + 1].split(",") if "--who" in ARGS else ["raider", "breacher", "marksman", "gunner", "trooper", "marine"]
TEST = "--test" in ARGS
LETTERS = ARGS[ARGS.index("--letters") + 1] if "--letters" in ARGS else ""
RES, SPAN, EYE = 320, 2.5, 1.0      # picture size, metres across, camera height

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


# ---- materials ---------------------------------------------------------------
def mat(name, rgb, rough=0.75, metal=0.0, glow=0.0, cloth=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = glow
    if cloth:                       # soft folds, big enough to survive at sprite size
        noise, bump = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
        coord, stretch = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
        stretch.inputs["Scale"].default_value = (9, 9, 16)
        noise.inputs["Scale"].default_value = 1.0
        noise.inputs["Detail"].default_value = 2.0
        bump.inputs["Strength"].default_value = cloth
        bump.inputs["Distance"].default_value = 0.05
        links.new(coord.outputs["Object"], stretch.inputs["Vector"])
        links.new(stretch.outputs["Vector"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


M = {
    "cloth_black": mat("cloth_black", (0.040, 0.041, 0.046), 0.9, cloth=0.7),
    "vest_black": mat("vest_black", (0.017, 0.018, 0.021), 0.7),
    "pouch_black": mat("pouch_black", (0.060, 0.059, 0.057), 0.75),
    "strap": mat("strap", (0.012, 0.012, 0.013), 0.6),
    "boot": mat("boot", (0.012, 0.012, 0.013), 0.4),
    "glove": mat("glove", (0.016, 0.016, 0.018), 0.55),
    "gun": mat("gun", (0.105, 0.112, 0.128), 0.35, 0.3),
    "gun_dark": mat("gun_dark", (0.022, 0.023, 0.027), 0.4),
    "steel": mat("steel", (0.20, 0.21, 0.23), 0.35, 0.6),
    "rubber": mat("rubber", (0.028, 0.028, 0.030), 0.45),
    "shield": mat("shield", (0.10, 0.045, 0.015), 0.08),
    "glass": mat("glass", (0.03, 0.05, 0.07), 0.08),
    "patch_red": mat("patch_red", (0.18, 0.012, 0.010), 0.5),
    "skin": mat("skin", (0.50, 0.30, 0.20), 0.6),
    "cape": mat("cape", (0.050, 0.056, 0.036), 0.95, cloth=1.0),
    "pack_grey": mat("pack_grey", (0.120, 0.120, 0.118), 0.8),
    "bedroll": mat("bedroll", (0.10, 0.11, 0.06), 0.95, cloth=1.0),
    "cape_dark": mat("cape_dark", (0.026, 0.030, 0.020), 0.95, cloth=1.0),
    "brass": mat("brass", (0.55, 0.34, 0.08), 0.35, 0.6),
    "wood": mat("wood", (0.13, 0.050, 0.020), 0.45),
    "an_red": mat("an_red", (0.36, 0.016, 0.018), 0.45),
    "an_dark": mat("an_dark", (0.17, 0.010, 0.012), 0.45),
    "an_grey": mat("an_grey", (0.20, 0.20, 0.22), 0.45),
    "an_trim": mat("an_trim", (0.10, 0.006, 0.008), 0.5),
    "an_pipe": mat("an_pipe", (0.025, 0.004, 0.005), 0.55),
    "teal_glow": mat("teal_glow", (0.05, 0.95, 0.80), 0.4, 0.0, 9.0),
    "pack_navy": mat("pack_navy", (0.012, 0.024, 0.060), 0.7),
    "pack_black": mat("pack_black", (0.008, 0.008, 0.010), 0.9),
    "pack_steel": mat("pack_steel", (0.040, 0.050, 0.055), 0.5, 0.4),
    "chrome": mat("chrome", (0.80, 0.82, 0.86), 0.2, 0.9),
    "suit": mat("suit", (0.024, 0.025, 0.030), 0.55, cloth=0.5),
    "armour": mat("armour", (0.050, 0.054, 0.066), 0.42, 0.2),
    "amber": mat("amber", (1.0, 0.27, 0.008), 0.3, 0, 1.7),
    "nvg": mat("nvg", (0.03, 1.0, 0.10), 0.2, 0, 1.6),
    "fire": mat("fire", (1.0, 0.50, 0.12), 0.5, 0, 4.5),
    "fire_edge": mat("fire_edge", (1.0, 0.20, 0.015), 0.5, 0, 2.0),
    "gold": mat("gold", (0.75, 0.55, 0.15), 0.4, 0.6),
}


def ancam(name):
    """The Marines' undersuit: a jumpsuit in ANCAM. The swatch is the ANCAM preset of the
    owner's AN Adamant V3 Camo generator, box-projected so it needs no unwrap."""
    m = mat(name, (0.10, 0.11, 0.07), 0.85)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    coord, scale, tex = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping"), nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex", "ancam.png"))
    tex.projection, tex.projection_blend = "BOX", 0.2
    scale.inputs["Scale"].default_value = (2.2, 2.2, 2.2)
    links.new(coord.outputs["Object"], scale.inputs["Vector"])
    links.new(scale.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], next(n for n in nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return m


def painted(name, kind):
    """Painted plate. tiger: green tiger stripes on Marine red. flames: yellow and orange
    flames rising from each plate's lower edge over a darker red."""
    m = mat(name, (0.36, 0.016, 0.018), 0.45)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    coord, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    e = ramp.color_ramp.elements
    if kind == "tiger":
        wave = nodes.new("ShaderNodeTexWave")
        wave.wave_type, wave.bands_direction = "BANDS", "DIAGONAL"
        wave.inputs["Scale"].default_value = 4.5       # three or four bold stripes to a plate
        wave.inputs["Distortion"].default_value = 3.0
        wave.inputs["Detail"].default_value = 0.0
        wave.inputs["Detail Scale"].default_value = 1.6
        links.new(coord.outputs["Object"], wave.inputs["Vector"])
        links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        e[0].color, e[1].color, e[1].position = (0.36, 0.016, 0.018, 1), (0.045, 0.115, 0.030, 1), 0.66
    else:
        split, noise, add = nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMath")
        noise.inputs["Scale"].default_value = 12.0
        noise.inputs["Detail"].default_value = 1.0
        add.operation = "MULTIPLY_ADD"                 # height in the plate, minus a wobble that makes the tongues
        add.inputs[1].default_value = -0.9
        lift = nodes.new("ShaderNodeMath")              # centre the wobble, so the flames stay in the lower third
        lift.inputs[1].default_value = 0.45
        links.new(coord.outputs["Generated"], split.inputs["Vector"])
        links.new(coord.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], add.inputs[0])
        links.new(split.outputs["Z"], add.inputs[2])
        links.new(add.outputs["Value"], lift.inputs[0])
        links.new(lift.outputs["Value"], ramp.inputs["Fac"])
        e[0].color, e[1].color, e[1].position = (1.0, 0.62, 0.03, 1), (0.95, 0.20, 0.012, 1), 0.16
        top = e.new(0.50)
        top.color = (0.150, 0.009, 0.010, 1)
    links.new(ramp.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    return m


M["pf_red"] = painted("pf_red", "tiger")
M["ancam"] = ancam("ancam")
M["hh_red"] = painted("hh_red", "flames")
M["hh_dark"] = mat("hh_dark", (0.090, 0.007, 0.008), 0.45)


# ---- pieces -------------------------------------------------------------------
def mesh(parent, verts, faces, material, at=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, crease=40):
    """One mesh piece: smooth, with sharp edges where faces meet at an angle."""
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > math.radians(30)]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, profile=0.6, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new("piece")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(crease))
    me.materials.append(M[material])
    o = bpy.data.objects.new("piece", me)
    bpy.context.scene.collection.objects.link(o)
    o.cycles.shadow_terminator_geometry_offset = 0.3      # no dotted shading on curved plates
    o.cycles.shadow_terminator_offset = 0.15
    o.parent, o.location = parent, at
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def smooth_rows(rows, steps):
    """Rows of numbers, filled in along a smooth curve."""
    if steps < 2 or len(rows) < 3:
        return rows
    out = []
    for i in range(len(rows) - 1):
        a, b, c, d = rows[max(i - 1, 0)], rows[i], rows[i + 1], rows[min(i + 2, len(rows) - 1)]
        for s in range(steps):
            t = s / steps
            out.append([0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - u) * t * t + (3 * q - p - 3 * r + u) * t ** 3)
                        for p, q, r, u in zip(a, b, c, d)])
    return out + [rows[-1]]


def rim(cx, cy, rx, ry, power, a):
    """Point on a rounded-square outline; angle 0 is the front, 90 the figure's left."""
    s, c, e = math.sin(math.radians(a)), math.cos(math.radians(a)), 2 / power
    return (cx + abs(rx) * math.copysign(abs(s) ** e, s), cy - abs(ry) * math.copysign(abs(c) ** e, c))


def loft(parent, sections, material, at=(0, 0, 0), rot=(0, 0, 0), power=2.0, n=28, steps=5, mirror=1):
    """A closed skin through outlines (z, centre x, centre y, half width, half depth)."""
    rows = smooth_rows([list(s) for s in sections], steps)
    verts = [(*rim(cx * mirror, cy, rx, ry, power, 360 * k / n), z) for z, cx, cy, rx, ry in rows for k in range(n)]
    faces = [(r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k)
             for r in range(len(rows) - 1) for k in range(n)]
    faces += [tuple(range(n)), tuple(range((len(rows) - 1) * n, len(rows) * n))]
    return mesh(parent, verts, faces, material, at, rot, crease=50)


def shell(parent, sections, a0, a1, thick, material, at=(0, 0, 0), rot=(0, 0, 0), power=2.0, n=20, steps=5, hem=None):
    """A curved plate of real thickness that wraps part of a body, from angle a0 to a1.
    hem(angle) moves the last outline up or down, for ragged cloth."""
    rows = smooth_rows([list(s) for s in sections], steps)
    wide, verts, faces = n + 1, [], []
    for grow in (0.0, thick):
        for r, (z, cx, cy, rx, ry) in enumerate(rows):
            for k in range(wide):
                a = a0 + (a1 - a0) * k / n
                dz = hem(a) * (r / (len(rows) - 1)) ** 3 if hem else 0
                verts.append((*rim(cx, cy, rx + grow, ry + grow, power, a), z + dz))
    size = len(rows) * wide
    quad = lambda r, k: (r * wide + k, r * wide + k + 1, (r + 1) * wide + k + 1, (r + 1) * wide + k)
    for r in range(len(rows) - 1):
        for k in range(n):
            faces += [quad(r, k), tuple(size + i for i in quad(r, k))]
    edge = [k for k in range(wide)] + [r * wide + n for r in range(1, len(rows))]
    edge += [(len(rows) - 1) * wide + k for k in range(n - 1, -1, -1)] + [r * wide for r in range(len(rows) - 2, 0, -1)]
    faces += [(a, b, size + b, size + a) for a, b in zip(edge, edge[1:] + edge[:1])]
    return mesh(parent, verts, faces, material, at, rot, bevel=min(0.004, thick / 4))


def block(parent, size, at, material, bevel=0.008, rot=(0, 0, 0), taper=(1, 1)):
    """A shaped block, narrower or wider at the bottom (taper), with rounded edges."""
    x, y, z = size[0] / 2, size[1] / 2, size[2] / 2
    v = [(sx * x * (taper[0] if s < 0 else 1), sy * y * (taper[1] if s < 0 else 1), s * z)
         for s in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(parent, v, f, material, at, rot, bevel=bevel)


def profile(parent, points, width, material, x=0.0, bevel=0.006):
    """A side-view outline (y, z) cut from a slab of the given width: weapon parts."""
    n = len(points)
    v = [(x + s * width / 2, y, z) for s in (-1, 1) for y, z in points]
    f = [tuple(range(n)), tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    return mesh(parent, v, f, material, bevel=bevel, crease=30)


def ball(parent, r, at, material, scale=(1, 1, 1)):
    rows = [(r * scale[2] * math.sin(math.radians(t)), 0, 0, r * scale[0] * math.cos(math.radians(t)) + 1e-4,
             r * scale[1] * math.cos(math.radians(t)) + 1e-4) for t in range(-90, 91, 15)]
    return loft(parent, rows, material, at, n=16, steps=1)


def tube(parent, r, length, at, material, rot=(90, 0, 0), n=14, r2=None):
    """A cylinder; by default its axis runs along Y (front to back)."""
    r2, e = r if r2 is None else r2, min(r * 0.18, length * 0.2)
    rows = [(-length / 2, 0, 0, r - e, r - e), (-length / 2 + e, 0, 0, r, r),
            (length / 2 - e, 0, 0, r2, r2), (length / 2, 0, 0, r2 - e, r2 - e)]
    return loft(parent, rows, material, at, rot, n=n, steps=1)


def pipe(parent, points, r, material):
    """A hose, cable or strap through the given points."""
    c = bpy.data.curves.new("pipe", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = "3D", r, 2, 6
    s = c.splines.new("NURBS")
    s.points.add(len(points) - 1)
    for p, q in zip(s.points, points):
        p.co = (*q, 1)
    s.use_endpoint_u, s.order_u = True, 3
    c.materials.append(M[material])
    o = bpy.data.objects.new("pipe", c)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def pouch(parent, size, at, material="pouch_black", rot=(0, 0, 0)):
    """A pouch: full body narrowing to the top, a lid that overhangs, a pull tab."""
    w, d, h = size
    holder = joint("pouch", parent, at)
    holder.rotation_euler = [math.radians(a) for a in rot]
    block(holder, (w * 0.94, d, h), (0, 0, 0), material, 0.010, taper=(1.06, 1.12))
    block(holder, (w * 1.08, d * 1.18, h * 0.34), (0, -d * 0.06, h * 0.36), "vest_black", 0.008, taper=(1.0, 1.08))
    block(holder, (w * 0.28, 0.014, h * 0.30), (0, -d * 0.66, h * 0.12), "strap", 0.003)


def joint(name, parent, at):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent
    e.location = at
    return e


# ---- the figure ----------------------------------------------------------------
UPPER, REACH = 0.29, 0.325          # shoulder to elbow; elbow to the middle of the fist
THIGH, SHIN = 0.44, 0.41
HIP = 0.96
CHEST = [(-0.12, 0, 0.005, 0.150, 0.104), (0.0, 0, 0.0, 0.166, 0.118), (0.10, 0, 0.0, 0.184, 0.128),
         (0.17, 0, 0.005, 0.190, 0.122), (0.22, 0, 0.012, 0.172, 0.104), (0.27, 0, 0.018, 0.110, 0.080),
         (0.32, 0, 0.018, 0.064, 0.064)]


def grown(sections, by, lo=-9, hi=9):
    """The same outlines, larger by a layer of kit, between two heights."""
    return [(z, cx, cy, rx + by, ry + by) for z, cx, cy, rx, ry in sections if lo <= z <= hi]


class Figure:
    def __init__(self, look):
        self.kind = look                                           # which Marine: pathfinder, marine or hellhawk
        if look in ("pathfinder", "hellhawk"):
            look = "marine"                                        # the same frame, carries and poses
        self.look = look
        j = self.j = {}
        j["turn"] = joint("turn", None, (0, 0, 0))                 # turned to face each rotation
        j["root"] = joint("root", j["turn"], (0, 0, HIP))          # pelvis
        j["spine"] = joint("spine", j["root"], (0, 0, 0.10))
        j["chest"] = joint("chest", j["spine"], (0, 0, 0.18))
        j["neck"] = joint("neck", j["chest"], (0, 0.012, 0.29))
        j["head"] = joint("head", j["neck"], (0, 0, 0.07))
        sw = 0.225 if look == "gunner" else 0.212
        self.sides = (("R", -1), ("L", 1))
        self.cap = {}
        for side, sx in self.sides:
            j["arm" + side] = joint("arm" + side, j["chest"], (sx * sw, 0.01, 0.21))
            j["fore" + side] = joint("fore" + side, j["arm" + side], (0, 0, -UPPER))
            j["hand" + side] = joint("hand" + side, j["fore" + side], (0, 0, -0.255))
            j["leg" + side] = joint("leg" + side, j["root"], (sx * 0.100, 0, -0.03))
            j["shin" + side] = joint("shin" + side, j["leg" + side], (0, 0, -THIGH))
            j["foot" + side] = joint("foot" + side, j["shin" + side], (0, 0, -SHIN))
            # shoulder armour rides between chest and arm, so it does not swing up with the arm
            self.cap[side] = joint("cap" + side, j["chest"], (sx * sw, 0.01, 0.21))
        j["gun"] = joint("gun", j["chest"], (0, 0, 0))             # weapon, placed per pose
        self.muzzle, self.fore = -0.70, (0, -0.30, 0.02)           # set by the weapon
        getattr(self, "build_" + (look if look in ("gunner", "marine") else "trooper"))()
        y, self.flash = self.muzzle, []
        self.flash.append(ball(j["gun"], 0.072, (0, y - 0.022, 0.05), "fire", (1.0, 1.5, 1.0)))
        for size in ((0.184, 0.035, 0.035), (0.035, 0.035, 0.184)):
            self.flash.append(ball(j["gun"], 1.0, (0, y - 0.02, 0.05), "fire_edge", size))

    # ---- the body under the kit --------------------------------------------------
    def body(self, cloth, legs, bulk=0.0, glove="glove", boot="boot"):
        j, b = self.j, bulk
        loft(j["root"], [(-0.13, 0, 0.0, 0.070, 0.075), (-0.07, 0, 0.005, 0.150, 0.112), (0.0, 0, 0.008, 0.170, 0.122),
                         (0.07, 0, 0.002, 0.156, 0.110), (0.15, 0, 0, 0.140, 0.100)], legs, power=2.3)
        loft(j["spine"], [(-0.08, 0, 0, 0.146, 0.104), (0.04, 0, 0, 0.140, 0.099), (0.13, 0, 0.002, 0.150, 0.104),
                          (0.22, 0, 0, 0.164, 0.114)], cloth, power=2.3)
        loft(j["chest"], CHEST, cloth, power=2.3)
        loft(j["neck"], [(-0.05, 0, 0.004, 0.070, 0.070), (0.02, 0, -0.002, 0.056, 0.058), (0.10, 0, -0.008, 0.052, 0.056)], cloth)
        for side, sx in self.sides:
            loft(j["arm" + side], [(-0.325, 0, 0.004, 0.030, 0.030), (-0.29, 0, 0.004, 0.047 + b, 0.049 + b), (-0.22, 0, 0, 0.050 + b, 0.054 + b),
                                   (-0.13, 0, -0.004, 0.056 + b, 0.062 + b), (-0.05, 0.004, 0, 0.064 + b, 0.070 + b),
                                   (0.02, 0, 0, 0.058 + b, 0.064 + b), (0.065, -0.012, 0, 0.026, 0.030)], cloth, mirror=sx)
            loft(j["fore" + side], [(-0.262, 0, 0, 0.029, 0.031), (-0.21, 0, 0, 0.034 + b, 0.036 + b), (-0.10, 0, -0.002, 0.047 + b, 0.049 + b),
                                    (-0.03, 0, 0.002, 0.048 + b, 0.050 + b), (0.03, 0, 0, 0.030, 0.030)], cloth)
            hand = j["hand" + side]
            loft(hand, [(0.035, 0, 0, 0.040, 0.042), (0.0, 0, 0, 0.040, 0.042), (-0.015, 0, 0, 0.034, 0.038)], glove, steps=2)      # cuff
            loft(hand, [(-0.125, 0, -0.012, 0.024, 0.026), (-0.105, 0, -0.010, 0.040, 0.044), (-0.06, 0, -0.004, 0.044, 0.048),
                        (-0.02, 0, 0, 0.034, 0.036), (0.0, 0, 0, 0.028, 0.030)], glove, power=2.6)                       # closed fist
            loft(hand, [(-0.03, 0, 0, 0.014, 0.014), (0.0, 0, 0, 0.018, 0.018), (0.04, 0, 0, 0.013, 0.013)], glove,
                 at=(-sx * 0.034, -0.026, -0.055), rot=(50, 0, 0), n=10)                                                 # thumb
            loft(j["leg" + side], [(-0.485, 0, 0, 0.040, 0.042), (-0.44, 0, 0, 0.058, 0.063), (-0.36, 0, 0, 0.062, 0.067),
                                   (-0.22, 0.002, 0, 0.076, 0.083), (-0.09, 0.004, 0.004, 0.086, 0.097),
                                   (0.0, 0, 0.004, 0.084, 0.098), (0.06, 0, 0.004, 0.056, 0.070)], legs, mirror=sx)
            loft(j["shin" + side], [(-0.31, 0, 0.004, 0.042, 0.046), (-0.27, 0, 0.006, 0.060, 0.064), (-0.21, 0, 0.012, 0.055, 0.061),
                                    (-0.12, 0, 0.016, 0.059, 0.066), (-0.04, 0, 0.004, 0.056, 0.061), (0.04, 0, 0, 0.040, 0.042)], legs)
            loft(j["shin" + side], [(-0.42, 0, 0.004, 0.042, 0.048), (-0.36, 0, 0.004, 0.041, 0.046), (-0.26, 0, 0.008, 0.052, 0.056),
                                    (-0.235, 0, 0.008, 0.046, 0.050)], boot)                                             # boot shaft
            loft(j["foot" + side], [(-0.095, 0, -0.030, 0.026, 0.030), (-0.075, 0, -0.022, 0.042, 0.050), (-0.01, 0, -0.012, 0.045, 0.060),
                                    (0.05, 0, -0.024, 0.047, 0.048), (0.12, 0, -0.038, 0.053, 0.034), (0.18, 0, -0.044, 0.046, 0.028),
                                    (0.205, 0, -0.050, 0.026, 0.018)], boot, rot=(90, 0, 0), power=2.5)
            loft(j["foot" + side], [(-0.098, 0, -0.070, 0.036, 0.013), (-0.05, 0, -0.070, 0.048, 0.013), (0.04, 0, -0.070, 0.048, 0.013),
                                    (0.13, 0, -0.070, 0.057, 0.013), (0.20, 0, -0.068, 0.042, 0.012)], "rubber", rot=(90, 0, 0), power=3)

    def skull(self, material):
        loft(self.j["head"], [(-0.035, 0, -0.040, 0.026, 0.030), (-0.015, 0, -0.028, 0.050, 0.058), (0.03, 0, -0.010, 0.066, 0.080),
                              (0.08, 0, 0.0, 0.074, 0.093), (0.13, 0, 0.004, 0.076, 0.098), (0.17, 0, 0.006, 0.066, 0.086),
                              (0.20, 0, 0.006, 0.042, 0.056), (0.215, 0, 0.006, 0.012, 0.016)], material)

    def helmet(self, material, low=0.05, size=1.0):
        """Shell with ear and neck cover, a rolled edge and a short peak."""
        h, s = self.j["head"], size
        dome = [(0.105, 0, 0.008, 0.103 * s, 0.124 * s), (0.15, 0, 0.008, 0.103 * s, 0.124 * s), (0.19, 0, 0.008, 0.092 * s, 0.112 * s),
                (0.222, 0, 0.008, 0.068 * s, 0.085 * s), (0.240, 0, 0.008, 0.036 * s, 0.046 * s), (0.246, 0, 0.008, 0.004, 0.005)]
        loft(h, dome, material, n=24)
        shell(h, [(0.125, 0, 0.008, 0.100 * s, 0.121 * s), (low, 0, 0.012, 0.102 * s, 0.126 * s)], 62, 298, 0.012, material, n=18, steps=1)
        shell(h, [(0.128, 0, 0.008, 0.102 * s, 0.123 * s), (0.108, 0, 0.004, 0.106 * s, 0.140 * s)], -66, 66, 0.012, material, steps=1)

    def mask(self, eyes):
        """Gas mask: moulded face piece, two round lenses, two canted filters."""
        h = self.j["head"]
        shell(h, [(0.118, 0, 0, 0.074, 0.092), (0.07, 0, -0.002, 0.076, 0.098), (0.02, 0, -0.012, 0.066, 0.090), (-0.025, 0, -0.024, 0.044, 0.066)],
              -78, 78, 0.014, "rubber")
        for sx in (-1, 1):
            tube(h, 0.036, 0.026, (sx * 0.040, -0.100, 0.082), "gun_dark", rot=(90, 0, sx * 22))
            tube(h, 0.029, 0.012, (sx * 0.044, -0.113, 0.082), eyes, rot=(90, 0, sx * 22))
            tube(h, 0.034, 0.055, (sx * 0.062, -0.108, 0.008), "steel", rot=(78, 0, sx * 42))
            tube(h, 0.026, 0.012, (sx * 0.084, -0.132, 0.002), "gun_dark", rot=(78, 0, sx * 42))
        tube(h, 0.026, 0.035, (0, -0.115, 0.018), "gun_dark", r2=0.020)

    def carrier(self, plate="pouch_black", side="vest_black"):
        """Plate carrier: soft vest, front and back plates, shoulder straps, side wrap."""
        c, s = self.j["chest"], self.j["spine"]
        loft(c, grown(CHEST, 0.018, -0.12, 0.17) + [(0.205, 0, 0.012, 0.150, 0.108)], side, power=2.5)
        shell(s, [(0.02, 0, 0, 0.150, 0.110), (0.12, 0, 0, 0.160, 0.115), (0.2, 0, 0, 0.170, 0.122)], 0, 360, 0.014, side, n=24, power=2.4)
        front = [(0.19, 0, 0.010, 0.176, 0.128), (0.14, 0, 0.0, 0.198, 0.146), (0.04, 0, 0.0, 0.194, 0.144), (-0.07, 0, 0.0, 0.178, 0.132)]
        shell(c, front, -46, 46, 0.026, plate, power=2.8)
        shell(c, front, 136, 224, 0.026, plate, power=2.8)
        for sx in (-1, 1):
            pipe(c, [(sx * 0.095, -0.135, 0.17), (sx * 0.105, -0.07, 0.262), (sx * 0.105, 0.06, 0.268), (sx * 0.095, 0.135, 0.18)], 0.021, "strap")

    def knees(self, material):
        for side, sx in self.sides:
            shell(self.j["shin" + side], [(0.075, 0, 0.0, 0.054, 0.062), (0.03, 0, -0.006, 0.062, 0.076), (-0.03, 0, -0.004, 0.060, 0.074),
                                          (-0.09, 0, 0.0, 0.050, 0.060)], -72, 72, 0.016, material, n=10)

    def belt(self, material, pouches=(-52, -26, 26, 52, 118, 242)):
        r = self.j["root"]
        shell(r, [(0.115, 0, 0.002, 0.154, 0.112), (0.065, 0, 0.004, 0.164, 0.120)], 0, 360, 0.014, "strap", n=24, steps=1, power=2.3)
        for a in pouches:
            x, y = rim(0, 0.004, 0.186, 0.142, 2.3, a)
            pouch(r, (0.075, 0.050, 0.105), (x, y, 0.055), material, rot=(0, 0, a))

    def bandolier(self, colour="brass", pitch=7, out=0.052):
        """A belt of rounds from the left shoulder to the right hip, front and back."""
        c = self.j["chest"]
        ring = smooth_rows([list(s) for s in grown(CHEST, out)], 6)
        def on(a):
            z = 0.075 + 0.150 * math.sin(math.radians(a))
            _, cx, cy, rx, ry = min(ring, key=lambda r: abs(r[0] - z))
            return (*rim(cx, cy, rx, ry, 2.5, a), z)
        around = [on(a) for a in range(0, 360, 15)]
        pipe(c, around + around[:1], 0.016, "strap")
        for a in range(0, 360, pitch):
            if 60 < a < 120:
                continue                                          # hidden under the shoulder
            x, y, z = on(a)
            lean = 38 * math.cos(math.radians(a))
            tube(c, 0.013, 0.075, (x * 1.05, y * 1.06, z), colour, rot=(0, -lean, 0), n=8)

    # ---- weapons: origin at the pistol grip, barrel along -Y, bore at z 0.05 ---------
    def grip(self, material="gun_dark"):
        profile(self.j["gun"], [(-0.022, 0.02), (0.024, 0.02), (0.050, -0.095), (0.006, -0.100)], 0.036, material)

    def rifle(self):
        """The Merczateers' service rifle: solid stock, curved magazine, optic."""
        g = self.j["gun"]
        self.grip()
        profile(g, [(0.05, 0.088), (0.05, 0.012), (-0.06, 0.004), (-0.20, 0.010), (-0.22, 0.03), (-0.22, 0.088)], 0.050, "gun")
        profile(g, [(0.04, 0.080), (0.04, 0.028), (0.10, 0.022), (0.26, -0.050), (0.275, -0.045), (0.275, 0.074), (0.14, 0.080)], 0.042, "gun_dark")
        profile(g, [(-0.095, 0.012), (-0.160, 0.012), (-0.185, -0.070), (-0.225, -0.140), (-0.160, -0.165), (-0.120, -0.085)], 0.034, "gun_dark")
        profile(g, [(-0.21, 0.080), (-0.21, 0.014), (-0.42, 0.022), (-0.44, 0.040), (-0.44, 0.076)], 0.052, "gun_dark")
        profile(g, [(-0.02, 0.086), (-0.02, 0.102), (-0.42, 0.102), (-0.42, 0.074)], 0.022, "gun")
        tube(g, 0.013, 0.20, (0, -0.53, 0.05), "gun")
        tube(g, 0.020, 0.055, (0, -0.63, 0.05), "gun_dark")
        profile(g, [(-0.45, 0.05), (-0.475, 0.05), (-0.468, 0.115), (-0.458, 0.115)], 0.016, "gun")
        tube(g, 0.024, 0.095, (0, -0.075, 0.130), "gun_dark")
        tube(g, 0.019, 0.008, (0, -0.124, 0.130), "glass")
        self.muzzle, self.fore = -0.66, (0, -0.30, 0.010)

    def carbine(self):
        """Short, skeleton stock, fat suppressor."""
        g = self.j["gun"]
        self.grip()
        profile(g, [(0.04, 0.086), (0.04, 0.012), (-0.18, 0.006), (-0.19, 0.030), (-0.19, 0.086)], 0.048, "gun")
        pipe(g, [(0, 0.03, 0.068), (0, 0.13, 0.072), (0, 0.235, 0.070)], 0.011, "gun_dark")
        profile(g, [(0.215, 0.085), (0.215, -0.040), (0.24, -0.045), (0.245, 0.085)], 0.034, "gun_dark")
        profile(g, [(-0.085, 0.01), (-0.145, 0.01), (-0.170, -0.150), (-0.112, -0.158)], 0.032, "gun_dark")
        profile(g, [(-0.18, 0.080), (-0.18, 0.014), (-0.32, 0.020), (-0.32, 0.080)], 0.050, "gun_dark")
        profile(g, [(-0.225, 0.018), (-0.260, 0.018), (-0.262, -0.072), (-0.232, -0.072)], 0.030, "gun_dark")
        tube(g, 0.030, 0.25, (0, -0.445, 0.05), "gun")
        tube(g, 0.032, 0.022, (0, -0.335, 0.05), "gun_dark")
        profile(g, [(-0.03, 0.084), (-0.03, 0.135), (-0.075, 0.135), (-0.095, 0.084)], 0.036, "gun_dark")
        self.muzzle, self.fore = -0.575, (0, -0.245, -0.015)

    def shotgun(self):
        """Pump gun: two heavy tubes, wooden slide and stock."""
        g = self.j["gun"]
        profile(g, [(0.03, 0.082), (0.05, 0.010), (-0.04, 0.0), (-0.21, 0.0), (-0.22, 0.082)], 0.054, "gun")
        profile(g, [(0.02, 0.070), (0.02, 0.004), (0.06, -0.022), (0.27, -0.075), (0.285, 0.050), (0.12, 0.056)], 0.044, "wood")
        profile(g, [(0.27, 0.052), (0.262, -0.078), (0.290, -0.076), (0.298, 0.050)], 0.046, "rubber")
        tube(g, 0.021, 0.50, (0, -0.45, 0.062), "gun")
        tube(g, 0.021, 0.40, (0, -0.40, 0.016), "gun_dark")
        for k in range(4):
            tube(g, 0.036, 0.050, (0, -0.265 - k * 0.046, 0.016), "wood", r2=0.034)
        tube(g, 0.028, 0.022, (0, -0.605, 0.040), "gun_dark")
        for k in range(4):
            tube(g, 0.012, 0.06, (0.034, 0.0 - k * 0.032, 0.045), "patch_red", rot=(0, 0, 0), n=8)
        self.muzzle, self.fore = -0.70, (0, -0.33, 0.008)

    def long_rifle(self):
        """Long barrel, big scope, bipod folded forward, wrapped in scrim."""
        g = self.j["gun"]
        self.grip("gun")
        profile(g, [(0.05, 0.082), (0.05, 0.006), (-0.10, 0.000), (-0.24, 0.010), (-0.24, 0.082)], 0.050, "gun")
        profile(g, [(0.04, 0.074), (0.04, 0.020), (0.12, 0.012), (0.20, -0.055), (0.275, -0.060), (0.285, 0.085), (0.13, 0.098)], 0.044, "gun_dark")
        profile(g, [(-0.095, 0.01), (-0.17, 0.01), (-0.178, -0.075), (-0.105, -0.080)], 0.036, "gun_dark")
        profile(g, [(-0.23, 0.074), (-0.23, 0.010), (-0.50, 0.024), (-0.50, 0.070)], 0.048, "cape")
        tube(g, 0.0145, 0.40, (0, -0.68, 0.05), "gun")
        tube(g, 0.025, 0.080, (0, -0.86, 0.05), "gun_dark")
        for y in (-0.555, -0.66):
            tube(g, 0.021, 0.055, (0, y, 0.05), "cape")
        for sx in (-1, 1):
            pipe(g, [(sx * 0.02, -0.46, 0.012), (sx * 0.035, -0.60, -0.004), (sx * 0.045, -0.70, -0.012)], 0.009, "gun_dark")
        tube(g, 0.021, 0.22, (0, -0.08, 0.142), "gun_dark")
        tube(g, 0.024, 0.10, (0, -0.235, 0.142), "gun_dark", r2=0.035)
        tube(g, 0.029, 0.010, (0, -0.287, 0.142), "glass")
        tube(g, 0.029, 0.060, (0, 0.045, 0.142), "gun_dark")
        for y in (-0.03, -0.15):
            block(g, (0.024, 0.030, 0.050), (0, y, 0.105), "gun", 0.004)
        self.muzzle, self.fore = -0.90, (0, -0.31, 0.012)

    def machine_gun(self):
        """Belt gun: cooling jacket, box of rounds, carry handle, bipod."""
        g = self.j["gun"]
        self.grip()
        profile(g, [(0.06, 0.110), (0.06, 0.006), (-0.08, -0.008), (-0.27, -0.004), (-0.28, 0.085), (-0.22, 0.120), (0.0, 0.120)], 0.070, "gun")
        profile(g, [(0.05, 0.095), (0.05, 0.020), (0.20, -0.045), (0.225, -0.045), (0.225, 0.090)], 0.050, "gun_dark")
        tube(g, 0.038, 0.30, (0, -0.415, 0.05), "gun_dark")
        for k in range(4):
            tube(g, 0.043, 0.024, (0, -0.31 - k * 0.075, 0.05), "gun")
        tube(g, 0.018, 0.22, (0, -0.64, 0.05), "gun")
        tube(g, 0.029, 0.070, (0, -0.745, 0.05), "gun_dark", r2=0.034)
        pipe(g, [(0, -0.16, 0.12), (0, -0.17, 0.185), (0, -0.30, 0.185), (0, -0.31, 0.09)], 0.012, "gun_dark")
        block(g, (0.115, 0.175, 0.150), (0.045, -0.160, -0.085), "pouch_black", 0.016, taper=(0.90, 0.94))
        block(g, (0.124, 0.184, 0.034), (0.045, -0.160, -0.016), "gun_dark", 0.008)
        for k in range(5):
            tube(g, 0.014, 0.085, (0.044 + k * 0.007, -0.15, 0.080 - k * 0.022), "brass", n=8)
        for sx in (-1, 1):
            pipe(g, [(sx * 0.02, -0.56, 0.02), (sx * 0.04, -0.46, -0.025), (sx * 0.05, -0.32, -0.045)], 0.010, "gun_dark")
        self.muzzle, self.fore = -0.78, (0, -0.37, 0.018)

    def battle_rifle(self):
        """The Marine's rifle: deep black slab, magazine behind the grip, short barrel."""
        g = self.j["gun"]
        self.grip("gun")
        profile(g, [(0.27, 0.105), (0.275, -0.050), (0.18, -0.058), (0.05, -0.010), (-0.05, 0.0), (-0.20, -0.012), (-0.33, 0.0),
                    (-0.36, 0.030), (-0.36, 0.080), (-0.30, 0.108)], 0.066, "gun_dark", bevel=0.010)
        profile(g, [(0.27, 0.040), (0.27, 0.010), (-0.34, 0.034), (-0.34, 0.058)], 0.074, "gun")
        profile(g, [(0.085, -0.02), (0.160, -0.03), (0.175, -0.165), (0.100, -0.160)], 0.042, "gun")
        profile(g, [(0.10, 0.100), (0.07, 0.160), (-0.18, 0.160), (-0.22, 0.100), (-0.17, 0.100), (-0.15, 0.132), (0.05, 0.132), (0.06, 0.100)], 0.034, "gun_dark")
        profile(g, [(-0.225, 0.0), (-0.285, 0.0), (-0.275, -0.085), (-0.238, -0.085)], 0.038, "gun")
        tube(g, 0.022, 0.13, (0, -0.42, 0.05), "gun")
        tube(g, 0.031, 0.060, (0, -0.505, 0.05), "gun_dark")
        self.muzzle, self.fore = -0.54, (0, -0.262, -0.020)

    # ---- the six looks ---------------------------------------------------------------
    def build_trooper(self):
        """Trooper, Raider, Breacher and Marksman: one body, four outfits."""
        j, look = self.j, self.look
        j["turn"].scale = (0.985, 0.985, 0.965)                    # helmet top at 1.8 m: the converter crops above 1.84
        j["head"].scale = (1.06, 1.06, 1.04)
        self.body("cloth_black", "cloth_black", bulk={"raider": -0.003, "breacher": 0.010}.get(look, 0.002))
        self.skull("vest_black")
        getattr(self, "kit_" + look)()

    def kit_trooper(self):
        """The line soldier: helmet, mask with amber lenses, plate carrier, square pack."""
        j = self.j
        self.helmet("armour")
        self.mask("amber")
        self.carrier()
        self.knees("armour")
        self.belt("pouch_black")
        for x in (-0.098, 0.0, 0.098):
            pouch(j["spine"], (0.082, 0.052, 0.150), (x, -0.158 + abs(x) * 0.18, 0.115), rot=(0, 0, x * 170))
        c = j["chest"]
        block(c, (0.27, 0.105, 0.30), (0, 0.222, 0.055), "pack_grey", 0.022, taper=(1.06, 1.15))       # pack
        block(c, (0.285, 0.125, 0.075), (0, 0.220, 0.190), "pack_grey", 0.022)                          # its lid
        block(c, (0.17, 0.045, 0.13), (0, 0.300, 0.000), "vest_black", 0.014, taper=(1.05, 1.1))
        tube(c, 0.052, 0.36, (0, 0.215, -0.150), "bedroll", rot=(0, 90, 0))                            # bedroll
        for side, sx in self.sides:
            shell(self.cap[side], [(0.080, 0, 0, 0.040, 0.045), (0.045, sx * 0.004, 0, 0.074, 0.080), (-0.03, sx * 0.006, 0, 0.080, 0.086),
                                   (-0.10, sx * 0.004, 0, 0.074, 0.080)], 90 * sx - 88, 90 * sx + 88, 0.014, "vest_black")
        self.thigh_kit()
        self.rifle()

    def thigh_kit(self):
        """Holster on the right thigh, flat pouch on the left."""
        r, l = self.j["legR"], self.j["legL"]
        block(r, (0.045, 0.085, 0.17), (-0.108, -0.01, -0.17), "strap", 0.012, taper=(0.85, 0.75))
        block(r, (0.036, 0.040, 0.085), (-0.112, 0.022, -0.065), "gun", 0.008, rot=(-18, 0, 0))
        shell(r, [(-0.13, 0, 0, 0.086, 0.094), (-0.165, 0, 0, 0.084, 0.092)], 0, 360, 0.008, "strap", steps=1, n=18)
        pouch(l, (0.050, 0.105, 0.130), (0.112, 0, -0.17))

    def kit_raider(self):
        """Fast and light: hood, four-tube night sight, headset, slim rig, scarf, whip aerial."""
        j = self.j
        h, c = j["head"], j["chest"]
        loft(h, [(-0.05, 0, 0.012, 0.060, 0.064), (0.0, 0, 0.004, 0.072, 0.086), (0.07, 0, 0.006, 0.081, 0.099), (0.13, 0, 0.010, 0.083, 0.104),
                 (0.175, 0, 0.014, 0.070, 0.090), (0.208, 0, 0.016, 0.040, 0.054), (0.218, 0, 0.018, 0.008, 0.010)], "cloth_black")
        shell(h, [(0.055, 0, 0, 0.076, 0.100), (0.015, 0, -0.010, 0.066, 0.094), (-0.03, 0, -0.024, 0.044, 0.070)], -64, 64, 0.012, "rubber")
        block(h, (0.150, 0.040, 0.050), (0, -0.108, 0.108), "gun_dark", 0.010)                           # sight mount
        for x, toe in ((-0.074, 24), (-0.027, 0), (0.027, 0), (0.074, -24)):
            holder = joint("eye", h, (x, -0.130, 0.098))
            holder.rotation_euler = (0, 0, math.radians(-toe))
            tube(holder, 0.026, 0.085, (0, -0.022, 0), "gun", r2=0.022)
            tube(holder, 0.022, 0.012, (0, -0.068, 0), "nvg")
        shell(h, [(0.150, 0, 0.008, 0.084, 0.106), (0.118, 0, 0.008, 0.086, 0.108)], 40, 320, 0.010, "strap", steps=1, n=20)
        shell(h, [(0.152, 0, 0.008, 0.092, 0.115), (0.112, 0, 0.008, 0.094, 0.117)], 152, 208, 0.010, "nvg", steps=1)      # marker on the back of the headset
        for sx in (-1, 1):
            tube(h, 0.042, 0.040, (sx * 0.094, 0.012, 0.062), "gun", rot=(0, 90, 0), r2=0.040)            # ear cups
        # scarf bunched at the throat, one tail over the back
        loft(j["neck"], [(-0.045, 0, 0.0, 0.092, 0.092), (-0.01, 0, -0.012, 0.106, 0.110), (0.03, 0, -0.010, 0.096, 0.102), (0.062, 0, 0.0, 0.070, 0.076)], "cape_dark")
        block(c, (0.11, 0.022, 0.26), (0.05, 0.150, 0.13), "cape_dark", 0.008, rot=(-5, -8, 0), taper=(0.75, 1))
        # low-slung chest rig rather than plates
        loft(c, grown(CHEST, 0.010, -0.12, 0.10), "vest_black", power=2.4)
        shell(j["spine"], [(0.04, 0, 0, 0.146, 0.104), (0.12, 0, 0, 0.156, 0.110), (0.2, 0, 0, 0.168, 0.120)], 0, 360, 0.012, "vest_black", n=24, power=2.4)
        for sx in (-1, 1):
            pipe(c, [(sx * 0.105, -0.130, 0.06), (sx * 0.110, -0.095, 0.21), (sx * 0.095, 0.02, 0.265), (-sx * 0.03, 0.125, 0.14), (-sx * 0.13, 0.12, 0.0)], 0.016, "strap")
        for x in (-0.115, -0.040, 0.040, 0.115):
            pouch(c, (0.066, 0.044, 0.125), (x, -0.150 + abs(x) * 0.30, -0.035), rot=(0, 0, x * 260))
        block(c, (0.080, 0.055, 0.170), (0.125, 0.140, 0.040), "gun", 0.012)                             # radio
        tube(c, 0.0085, 0.26, (0.150, 0.145, 0.250), "gun", rot=(0, 0, 0), n=8)
        self.belt("pouch_black", pouches=(70, 122, 238))
        self.thigh_kit()
        for side, sx in self.sides:
            shell(j["fore" + side], [(-0.06, 0, 0, 0.049, 0.051), (-0.19, 0, 0, 0.038, 0.040)], 0, 360, 0.009, "strap", steps=1, n=16)
        self.carbine()

    def kit_breacher(self):
        """The door kicker: riot shield visor, red shoulders, heavy collar, padded legs."""
        j = self.j
        h, c = j["head"], j["chest"]
        self.helmet("armour", low=0.02, size=1.06)
        shell(h, [(0.135, 0, -0.012, 0.106, 0.138), (0.06, 0, -0.014, 0.106, 0.142), (-0.05, 0, -0.012, 0.094, 0.126)], -80, 80, 0.010, "shield")
        shell(h, [(0.150, 0, -0.010, 0.110, 0.140), (0.122, 0, -0.012, 0.112, 0.144)], -84, 84, 0.012, "gun", steps=1)
        shell(h, [(-0.040, 0, -0.012, 0.096, 0.130), (-0.062, 0, -0.012, 0.092, 0.124)], -80, 80, 0.012, "gun", steps=1)
        for sx in (-1, 1):
            ball(h, 0.026, (sx * 0.036, -0.150, 0.068), "amber", (1.3, 0.5, 0.9))
        loft(j["neck"], [(-0.05, 0, 0.0, 0.135, 0.125), (0.0, 0, 0.0, 0.128, 0.124), (0.045, 0, 0.004, 0.112, 0.112), (0.055, 0, 0.004, 0.095, 0.095)], "vest_black")
        self.carrier("vest_black")
        self.bandolier("brass")
        for side, sx in self.sides:
            cap, a = self.cap[side], 90 * sx
            shell(cap, [(0.110, sx * -0.01, 0, 0.036, 0.050), (0.082, sx * 0.004, 0, 0.086, 0.098), (0.02, sx * 0.012, 0, 0.102, 0.112),
                        (-0.05, sx * 0.012, 0, 0.102, 0.110)], a - 98, a + 98, 0.018, "patch_red")
            shell(cap, [(-0.03, sx * 0.008, 0, 0.092, 0.100), (-0.12, sx * 0.008, 0, 0.090, 0.096)], a - 85, a + 85, 0.016, "armour", steps=1)
            shell(j["fore" + side], [(-0.02, 0, 0, 0.062, 0.064), (-0.12, 0, 0, 0.060, 0.062), (-0.21, 0, 0, 0.048, 0.050)], 0, 360, 0.012, "armour", n=16)
            shell(j["leg" + side], [(-0.06, 0, 0, 0.094, 0.106), (-0.20, 0, 0, 0.086, 0.096), (-0.34, 0, 0, 0.070, 0.080)], -84, 84, 0.018, "vest_black")
            shell(j["shin" + side], [(-0.11, 0, 0.0, 0.062, 0.068), (-0.22, 0, 0.0, 0.060, 0.066), (-0.33, 0, 0, 0.050, 0.058)], -78, 78, 0.016, "armour")
        self.knees("armour")
        self.belt("pouch_black", pouches=(-62, 62, 112, 248))
        shell(j["root"], [(0.05, 0, 0, 0.105, 0.138), (-0.06, 0, 0, 0.092, 0.134), (-0.16, 0, -0.004, 0.050, 0.110)], -58, 58, 0.018, "armour")
        block(c, (0.19, 0.080, 0.20), (0, 0.200, 0.030), "pouch_black", 0.018, taper=(1.05, 1.1))
        tube(c, 0.034, 0.27, (0.125, 0.215, 0.030), "gun", rot=(0, 0, 0))                                 # breaching charge tube
        self.shotgun()

    def kit_marksman(self):
        """The hunter: wide drooping hat, ragged cape, one amber eyepiece, long rifle."""
        j = self.j
        h, c = j["head"], j["chest"]
        loft(h, [(0.105, 0, 0.008, 0.086, 0.106), (0.15, 0, 0.008, 0.085, 0.104), (0.195, 0, 0.006, 0.078, 0.095), (0.215, 0, 0.006, 0.055, 0.070), (0.217, 0, 0.006, 0.01, 0.01)], "cape")
        brim = [(0.136, 0, 0.004, 0.080, 0.100), (0.136, 0, 0.006, 0.130, 0.144), (0.118, 0, 0.016, 0.180, 0.182)]
        shell(h, brim, 0, 360, 0.012, "cape", n=32)
        shell(h, [(0.150, 0, 0.008, 0.086, 0.106), (0.124, 0, 0.008, 0.088, 0.108)], 0, 360, 0.008, "cape_dark", steps=1, n=24)
        shell(h, [(0.07, 0, 0, 0.076, 0.096), (0.02, 0, -0.012, 0.068, 0.094), (-0.03, 0, -0.024, 0.046, 0.072)], -80, 80, 0.012, "cape_dark")
        tube(h, 0.034, 0.050, (-0.036, -0.112, 0.082), "gun", rot=(90, 0, 0))
        tube(h, 0.028, 0.012, (-0.036, -0.140, 0.082), "amber", rot=(90, 0, 0))
        tube(h, 0.022, 0.012, (0.040, -0.100, 0.082), "glass", rot=(90, 0, 15))
        loft(j["neck"], [(-0.06, 0, 0.0, 0.140, 0.120), (-0.015, 0, -0.008, 0.134, 0.128), (0.035, 0, -0.006, 0.108, 0.112), (0.065, 0, 0.0, 0.074, 0.080)], "cape")
        hem = lambda a: 0.055 * math.sin(math.radians(a * 7)) + 0.035 * math.sin(math.radians(a * 13 + 40))
        shell(c, [(0.262, 0, 0.02, 0.120, 0.085), (0.225, 0, 0.02, 0.215, 0.115), (0.16, 0, 0.022, 0.282, 0.138), (0.0, 0, 0.040, 0.286, 0.160),
                  (-0.25, 0, 0.060, 0.262, 0.178), (-0.58, 0, 0.080, 0.285, 0.205)], 74, 286, 0.012, "cape", n=48, power=2.3, hem=hem)
        shell(c, [(0.265, 0, 0.02, 0.130, 0.095), (0.225, 0, 0.016, 0.226, 0.130), (0.13, 0, 0.018, 0.292, 0.158)], 40, 320, 0.012, "cape_dark", n=44,
              power=2.3, hem=lambda a: hem(a * 1.4) * 0.7)
        loft(c, grown(CHEST, 0.010, -0.12, 0.17), "vest_black", power=2.4)
        for x in (-0.075, 0.075):
            pouch(j["spine"], (0.095, 0.048, 0.120), (x, -0.142, 0.120), rot=(0, 0, x * 170))
        pipe(c, [(-0.150, -0.11, 0.20), (-0.02, -0.158, 0.08), (0.140, -0.130, -0.08)], 0.018, "strap")
        self.belt("pouch_black", pouches=(-50, 50, 90))
        self.knees("cape_dark")
        self.thigh_kit()
        self.long_rifle()

    def build_gunner(self):
        """The heavy: sealed helmet with an amber slit, full plate, drum pack, belt gun."""
        j = self.j
        j["turn"].scale = (1.13, 1.13, 0.985)                      # wider, not taller: the converter crops above 1.84 m
        j["head"].scale = (0.98, 0.98, 1.0)
        self.body("cloth_black", "cloth_black", bulk=0.014)
        h, c = j["head"], j["chest"]
        loft(h, [(-0.045, 0, -0.030, 0.052, 0.070), (-0.02, 0, -0.018, 0.082, 0.104), (0.04, 0, -0.004, 0.106, 0.132), (0.11, 0, 0.004, 0.112, 0.138),
                 (0.17, 0, 0.008, 0.100, 0.124), (0.21, 0, 0.010, 0.070, 0.090), (0.230, 0, 0.010, 0.020, 0.026)], "armour", n=24, power=2.3)
        shell(h, [(0.120, 0, -0.002, 0.108, 0.134), (0.070, 0, -0.004, 0.107, 0.134)], -66, 66, 0.012, "amber", steps=1, power=2.3)
        shell(h, [(0.150, 0, 0.0, 0.108, 0.134), (0.118, 0, -0.004, 0.112, 0.142)], -80, 80, 0.018, "gun", steps=1, power=2.3)      # brow
        shell(h, [(0.072, 0, -0.004, 0.106, 0.136), (0.0, 0, -0.022, 0.082, 0.120), (-0.045, 0, -0.034, 0.052, 0.082)], -58, 58, 0.020, "gun_dark", power=2.3)
        for sx in (-1, 1):
            tube(h, 0.034, 0.040, (sx * 0.055, -0.140, 0.008), "gun", rot=(80, 0, sx * 30))
            tube(h, 0.038, 0.030, (sx * 0.112, 0.010, 0.080), "gun_dark", rot=(0, 90, 0))
        loft(j["neck"], [(-0.06, 0, 0.004, 0.185, 0.150), (-0.01, 0, 0.002, 0.172, 0.150), (0.04, 0, 0.002, 0.140, 0.142), (0.05, 0, 0.004, 0.115, 0.115)], "gun_dark", power=2.3)
        loft(c, grown(CHEST, 0.026, -0.12, 0.17) + [(0.205, 0, 0.012, 0.165, 0.118)], "vest_black", power=2.5)
        # breastplate in two courses with a raised centre, back plate, belly bands
        shell(c, [(0.225, 0, 0.0, 0.165, 0.120), (0.17, 0, -0.004, 0.212, 0.160), (0.07, 0, -0.008, 0.216, 0.176), (0.0, 0, -0.004, 0.196, 0.156)], -78, 78, 0.024, "armour", power=2.6, n=18)
        shell(c, [(0.15, 0, -0.010, 0.050, 0.186), (0.08, 0, -0.014, 0.060, 0.194), (0.01, 0, -0.008, 0.040, 0.176)], -70, 70, 0.012, "gun_dark", power=3)
        for z, r in ((-0.005, 0.196), (-0.060, 0.186), (-0.115, 0.176)):
            shell(c, [(z, 0, 0.0, r, r - 0.044), (z - 0.052, 0, 0.0, r - 0.004, r - 0.046)], -74, 74, 0.018, "armour", steps=1, power=2.6, n=16)
        shell(c, [(0.22, 0, 0.0, 0.165, 0.120), (0.15, 0, 0.0, 0.212, 0.160), (0.0, 0, 0.0, 0.200, 0.156), (-0.12, 0, 0, 0.176, 0.140)], 108, 252, 0.022, "armour", power=2.6, n=16)
        for x in (-0.095, 0.095):                                                                     # twin round drums
            tube(c, 0.088, 0.30, (x, 0.262, 0.050), "pouch_black", rot=(0, 0, 0), n=20)
            tube(c, 0.092, 0.040, (x, 0.262, 0.190), "gun", rot=(0, 0, 0), n=20)
            tube(c, 0.092, 0.030, (x, 0.262, -0.080), "gun", rot=(0, 0, 0), n=20)
        block(c, (0.075, 0.060, 0.34), (0, 0.330, 0.050), "gun_dark", 0.014)
        for side, sx in self.sides:
            cap, a = self.cap[side], 90 * sx
            for z, r, m in ((0.030, 0.122, "armour"), (-0.045, 0.112, "gun_dark")):                       # layered shoulder
                shell(cap, [(z + 0.095, 0, 0, 0.040, 0.050), (z + 0.066, sx * 0.012, 0, r - 0.022, r - 0.008), (z, sx * 0.018, 0, r, r + 0.010),
                            (z - 0.055, sx * 0.018, 0, r, r + 0.008)], a - 100, a + 100, 0.020, m)
            shell(cap, [(-0.022, sx * 0.018, 0, 0.126, 0.136), (-0.040, sx * 0.018, 0, 0.126, 0.136)], a - 100, a + 100, 0.020, "gun", steps=1)
            shell(j["fore" + side], [(0.0, 0, 0, 0.068, 0.070), (-0.10, 0, 0, 0.074, 0.076), (-0.22, 0, 0, 0.058, 0.060)], 0, 360, 0.016, "armour", n=16)
            shell(j["leg" + side], [(-0.05, 0, -0.004, 0.106, 0.116), (-0.18, 0, -0.006, 0.100, 0.112), (-0.33, 0, 0, 0.080, 0.090)], -98, 98, 0.022, "armour")
            shell(j["shin" + side], [(-0.09, 0, 0.0, 0.074, 0.082), (-0.20, 0, 0.0, 0.076, 0.084), (-0.36, 0, 0, 0.062, 0.074)], -120, 120, 0.020, "armour")
            shell(j["shin" + side], [(0.085, 0, -0.002, 0.060, 0.070), (0.03, 0, -0.010, 0.074, 0.092), (-0.04, 0, -0.008, 0.074, 0.092), (-0.10, 0, 0.0, 0.056, 0.070)],
                  -80, 80, 0.020, "gun", n=10)
            shell(j["foot" + side], [(0.02, 0, -0.030, 0.056, 0.070), (0.10, 0, -0.040, 0.060, 0.048), (0.19, 0, -0.048, 0.052, 0.036)], 60, 300, 0.012, "armour", rot=(90, 0, 0))
        self.bandolier("brass", out=0.080)
        self.belt("pouch_black", pouches=(-60, 60, 90, 270, 130, 230))
        shell(j["root"], [(0.05, 0, 0, 0.115, 0.150), (-0.06, 0, 0, 0.104, 0.148), (-0.18, 0, -0.004, 0.060, 0.120)], -60, 60, 0.022, "armour")
        self.machine_gun()

    def build_marine(self):
        """Alliance Navy Marine: red plate over a black suit, open face. Three kinds:
        the Pathfinder (light, tiger-striped, booster), the standard Marine (grav pack)
        and the Hellhawk (heavy plate with painted flames, closed helmet, jetpack)."""
        j, kind = self.j, self.kind
        red = {"pathfinder": "pf_red", "hellhawk": "hh_red"}.get(kind, "an_red")
        dark = "hh_dark" if kind == "hellhawk" else "an_dark"
        j["turn"].scale = {"pathfinder": (0.97, 0.97, 0.965), "hellhawk": (1.12, 1.14, 0.985)}.get(kind, (1.02, 1.02, 0.965))
        j["head"].scale = (1.0, 1.0, 1.0) if kind == "hellhawk" else (1.06, 1.06, 1.04)
        self.body("ancam", "ancam", bulk=0.004)
        self.skull("skin")
        h, c = j["head"], j["chest"]
        self.helmet(dark if kind == "hellhawk" else red, low=0.045, size=1.02)       # plain, so the visor reads
        block(h, (0.110, 0.030, 0.046), (0, 0.118, 0.095), "an_grey", 0.008)                                         # Field helmet: rear band block
        for sx in (-1, 1):
            block(h, (0.014, 0.110, 0.020), (sx * 0.112, 0.050, 0.100), "an_grey", 0.004)                           # and its side frames
        shell(h, [(0.232, 0, 0.008, 0.016, 0.082), (0.20, 0, 0.008, 0.018, 0.116), (0.14, 0, 0.008, 0.018, 0.134)], -180, 180, 0.008, "an_grey", power=4)
        shell(h, [(0.122, 0, 0, 0.080, 0.104), (0.106, 0, 0, 0.080, 0.104)], -100, 100, 0.014, "an_trim", steps=1)        # dark rim of the open face
        block(h, (0.026, 0.026, 0.040), (0, -0.096, 0.050), "skin", 0.008, taper=(1.4, 1.3))                          # nose
        shell(h, [(0.018, 0, -0.012, 0.064, 0.082), (-0.035, 0, -0.034, 0.034, 0.044)], -88, 88, 0.008, "suit", steps=1)  # chin guard
        for sx in (-1, 1):
            block(h, (0.036, 0.074, 0.110), (sx * 0.104, 0.006, 0.060), dark, 0.014)             # ear cup
        pipe(h, [(0.110, -0.01, 0.05), (0.090, -0.085, 0.020), (0.030, -0.118, 0.012)], 0.009, "gun")
        loft(j["neck"], [(-0.05, 0, 0.0, 0.112, 0.104), (0.0, 0, 0.0, 0.098, 0.098), (0.045, 0, 0.002, 0.080, 0.084)], "suit")
        loft(c, grown(CHEST, 0.010, -0.12, 0.17), "suit", power=2.4)
        for sx in (-1, 1):                                                                            # chest plate in two halves
            shell(c, [(0.215, 0, 0.004, 0.160, 0.118), (0.16, 0, -0.004, 0.198, 0.148), (0.07, 0, -0.006, 0.196, 0.156), (-0.01, 0, 0.0, 0.176, 0.134)],
                  4 if sx > 0 else -72, 72 if sx > 0 else -4, 0.022, red, power=2.6)
            pipe(c, [(sx * 0.105, -0.115, 0.205), (sx * 0.108, -0.04, 0.268), (sx * 0.108, 0.06, 0.268), (sx * 0.095, 0.130, 0.19)], 0.022, "an_grey")
        if kind != "hellhawk":                                                                        # tall padded collar, open at the throat
            shell(c, [(0.360, 0, 0.004, 0.146, 0.134), (0.280, 0, 0.004, 0.168, 0.142), (0.200, 0, 0.0, 0.160, 0.126)], 13, 347, 0.032, red, power=2.4)
        block(c, (0.200, 0.018, 0.150), (0, -0.182, 0.105), dark, 0.006)                                 # raised breast panel
        block(c, (0.038, 0.024, 0.300), (0.046, -0.190, 0.060), "an_pipe", 0.003)                       # the stripe down the left breast
        block(j["root"], (0.034, 0.020, 0.150), (0.030, -0.146, -0.030), "an_pipe", 0.003)              # and on over the groin plate
        block(c, (0.030, 0.014, 0.030), (0, -0.176, -0.060), "gold", 0.004)
        for z, r in ((-0.025, 0.172), (-0.078, 0.164), (-0.131, 0.158)):
            shell(c, [(z, 0, 0.0, r, r - 0.040), (z - 0.046, 0, 0.0, r - 0.004, r - 0.042)], -50, 50, 0.016, dark, steps=1, power=2.6)
        shell(c, [(0.21, 0, 0.0, 0.160, 0.118), (0.14, 0, 0.0, 0.198, 0.146), (0.0, 0, 0.0, 0.182, 0.138), (-0.10, 0, 0, 0.162, 0.124)], 118, 242, 0.020, red, power=2.6)
        if kind == "pathfinder":                                                                      # the booster: small and low
            block(c, (0.170, 0.080, 0.16), (0, 0.190, -0.010), "an_grey", 0.022, taper=(0.86, 0.9))
            block(c, (0.090, 0.040, 0.09), (0, 0.236, 0.000), red, 0.012, taper=(0.8, 0.8))
            for sx in (-1, 1):
                tube(c, 0.034, 0.13, (sx * 0.095, 0.195, -0.020), "an_grey", rot=(0, 0, 0), n=16)
                tube(c, 0.024, 0.050, (sx * 0.095, 0.195, -0.105), "gun_dark", rot=(0, 0, 0), n=16, r2=0.034)
            block(c, (0.10, 0.03, 0.05), (0, 0.176, 0.150), "bedroll", 0.012)                         # rolled scrim
            pipe(h, [(-0.100, 0.02, 0.17), (-0.116, 0.03, 0.25)], 0.006, "gun_dark")                 # whip aerial
        elif kind == "hellhawk":                                # the Super Mk 9 "Legacy" jetpack, from the owner's pictures
            steel = red                                         # the pack wears the trooper's own paint
            block(c, (0.200, 0.130, 0.220), (0, 0.235, 0.170), steel, 0.018)                                     # core
            block(c, (0.090, 0.012, 0.130), (0, 0.302, 0.170), "gun_dark", 0.004)                                # badge plate
            block(c, (0.050, 0.012, 0.050), (0, 0.308, 0.175), "an_grey", 0.003, rot=(0, 45, 0))
            for mx, top in ((0.040, 0.600), (-0.030, 0.500)):                                                    # two masts
                pipe(c, [(mx, 0.240, 0.28), (mx, 0.244, top)], 0.007, "gun_dark")
                block(c, (0.020, 0.020, 0.050), (mx, 0.244, top), "gun_dark", 0.003)
            for sx in (-1, 1):
                block(c, (0.040, 0.050, 0.040), (sx * 0.050, 0.235, 0.295), steel, 0.006)                        # top lugs
                block(c, (0.108, 0.135, 0.210), (sx * 0.064, 0.242, -0.045), steel, 0.016, taper=(0.9, 0.9))     # thruster housings
                block(c, (0.110, 0.012, 0.040), (sx * 0.064, 0.312, 0.020), "gold", 0.003)                       # hazard bands
                tube(c, 0.015, 0.240, (sx * 0.022, 0.262, -0.110), "an_grey", rot=(0, 0, 0), n=12)               # thin thruster tubes
                tube(c, 0.024, 0.075, (sx * 0.022, 0.262, -0.235), "gun_dark", rot=(0, 0, 0), n=12)
                block(c, (0.080, 0.055, 0.055), (sx * 0.135, 0.242, 0.225), "gun_dark", 0.008)                   # pod arm
                out = [(-0.085, 0.140), (-0.030, 0.195), (0.060, 0.195), (0.098, 0.120), (0.098, -0.100), (0.020, -0.205), (-0.085, -0.120)]
                n = len(out)
                v = [(sx * u, y, w) for y in (-0.062, 0.062) for u, w in out]
                f = [tuple(range(n)), tuple(range(n, 2 * n))] + [(a, (a + 1) % n, (a + 1) % n + n, a + n) for a in range(n)]
                mesh(c, v, f, steel, at=(sx * 0.275, 0.250, 0.135), rot=(0, sx * -32, 0), bevel=0.012)           # big six-sided wing pod, drooping outward
                block(c, (0.060, 0.012, 0.030), (sx * 0.345, 0.316, 0.020), "gold", 0.003, rot=(0, sx * -32, 0)) # pod hazard strip
                block(c, (0.085, 0.024, 0.280), (sx * 0.400, 0.285, 0.030), "gun_dark", 0.004, rot=(0, sx * -58, 0), taper=(0.3, 0.6))  # blade fin
        else:                                                   # the original grav pack, from the owner's pictures
            navy = red                                          # the pack wears the trooper's own paint
            block(c, (0.230, 0.190, 0.360), (0, 0.270, 0.090), navy, 0.016, taper=(0.72, 0.68))                   # tall core
            block(c, (0.300, 0.190, 0.085), (0, 0.270, 0.270), navy, 0.014)                                      # shoulders
            block(c, (0.130, 0.110, 0.280), (0, 0.250, -0.215), navy, 0.010, taper=(0.2, 0.45))                  # runs to a point below
            block(c, (0.070, 0.012, 0.030), (0, 0.368, 0.275), "an_grey", 0.002)                                 # wings badge
            tube(c, 0.030, 0.340, (0, 0.345, -0.070), "chrome", rot=(0, 90, 0), n=14)                            # bright bar
            pipe(c, [(0.120, 0.300, 0.30), (0.120, 0.315, 0.78)], 0.006, "gun_dark")                             # whip aerial
            for sx in (-1, 1):
                ball(c, 0.042, (sx * 0.182, 0.345, -0.070), "gun_dark")
                block(c, (0.165, 0.150, 0.320), (sx * 0.262, 0.280, 0.300), navy, 0.010, rot=(0, sx * 22, 0))    # vents, standing over the shoulders
                block(c, (0.135, 0.160, 0.280), (sx * 0.262, 0.280, 0.300), "pack_black", 0.006, rot=(0, sx * 22, 0))
        if kind == "hellhawk":                                                                        # closed helmet, gorget, extra plate
            shell(h, [(0.120, 0, -0.004, 0.084, 0.106), (0.050, 0, -0.012, 0.082, 0.108), (-0.040, 0, -0.030, 0.050, 0.066)], -96, 96, 0.016, dark, steps=2)
            for dx, dy, dz in ((0.066, -0.092, 0.104), (-0.066, -0.092, 0.104), (0.042, -0.106, 0.040), (-0.042, -0.106, 0.040)):
                ball(h, 0.017, (dx, dy, dz), "teal_glow")                                                          # four teal lights on a blank faceplate, as on the Marauder helm
            shell(j["neck"], [(0.050, 0, 0.0, 0.118, 0.116), (-0.030, 0, 0.0, 0.150, 0.132)], -180, 180, 0.020, dark, power=2.6)
            shell(c, [(0.060, 0, -0.012, 0.212, 0.172), (-0.030, 0, -0.006, 0.196, 0.152)], -80, 80, 0.020, red, power=2.6)
            for side, sx in self.sides:
                self.cap[side].scale = (1.12, 1.12, 1.12)
                shell(j["arm" + side], [(-0.10, 0, 0, 0.066, 0.068), (-0.24, 0, 0, 0.060, 0.062)], 0, 360, 0.014, red, n=16)
        for side, sx in self.sides:
            cap = self.cap[side]
            # The Marines' own shoulder plate, from the owner's pictures of the old armour: a flat wedge lying on top of
            # the shoulder, widest at the neck, its point standing out sideways past the arm and flicked level at the
            # tip, with a dark piped edge. Not a rounded pauldron.
            def wedge(grow, thick, lift):
                out = [(-0.040, -0.098), (0.062, -0.078), (0.148, -0.024), (0.148, 0.024), (0.062, 0.078), (-0.040, 0.098), (-0.040, 0.0)]
                rise = lambda x: 0.094 - 0.58 * min(x, 0.11) - 0.30 * max(x - 0.11, 0)
                pts = [(sx * (0.07 + (x - 0.07) * grow), y * grow, rise(x) + lift - 0.026 * abs(y) / 0.098) for x, y in out]   # front and rear edges hang down
                v = [(x, y, z + dz) for dz in (0, thick) for x, y, z in pts]
                n = len(pts)
                return v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(a, (a + 1) % n, (a + 1) % n + n, a + n) for a in range(n)]
            v, f = wedge(0.94, 0.026, 0.0)
            mesh(cap, v, f, red, bevel=0.004)
            v, f = wedge(1.12, 0.014, 0.006)
            mesh(cap, v, f, "an_pipe", bevel=0.003)
            block(j["arm" + side], (0.024, 0.108, 0.130), (sx * 0.064, 0.0, -0.150), red, 0.006)               # upper-arm plate
            block(j["arm" + side], (0.026, 0.050, 0.060), (sx * 0.068, 0.0, -0.150), "an_trim", 0.004)
            shell(j["fore" + side], [(-0.03, 0, 0, 0.056, 0.058), (-0.11, 0, 0, 0.056, 0.058), (-0.22, 0, 0, 0.043, 0.045)], 0, 360, 0.012, red, n=16)
            if kind != "pathfinder":
              shell(j["leg" + side], [(-0.07, 0, 0, 0.090, 0.102), (-0.18, 0, 0, 0.084, 0.096), (-0.33, 0, 0, 0.068, 0.078)], -100, 100, 0.020, red, n=20)
            shell(j["shin" + side], [(-0.085, 0, 0.0, 0.060, 0.066), (-0.20, 0, 0.0, 0.060, 0.066), (-0.35, 0, 0, 0.050, 0.060)], -115, 115, 0.018, red, n=22)
            if sx > 0:
                block(j["shin" + side], (0.030, 0.016, 0.24), (0.014, -0.084, -0.215), "an_pipe", 0.003)       # stripe down the shin
        self.knees("an_grey")
        self.belt("pouch_black", pouches=(-66, 66, 120, 240))
        shell(j["root"], [(0.05, 0, 0, 0.090, 0.136), (-0.06, 0, 0, 0.080, 0.130), (-0.14, 0, -0.004, 0.046, 0.106)], -58, 58, 0.016, red)
        self.battle_rifle()

    # ---- posing -------------------------------------------------------------
    def bend(self, start, target, upper, lower, pole):
        """Two-bone reach: turns of the upper and lower piece so the end meets the target."""
        to = Vector(target) - Vector(start)
        d = min(max(to.length, abs(upper - lower) + 0.01), upper + lower - 0.003)
        line = to.normalized()
        side = Vector(pole) - line * line.dot(Vector(pole))
        side.normalize()
        along = (upper ** 2 - lower ** 2 + d * d) / (2 * d)
        middle = line * along + side * math.sqrt(max(upper ** 2 - along ** 2, 0))
        first, second = middle.normalized(), (line * d - middle).normalized()
        return first, second

    @staticmethod
    def hang(direction, across):
        """Turn for a piece that hangs along -Z so it points in the direction, its side along `across`."""
        z = -direction
        x = (across - z * across.dot(z)).normalized()
        return Matrix((x, z.cross(x), z)).transposed()

    def pose(self, p):
        j = self.j
        turn = lambda v: Euler([math.radians(a) for a in v]).to_matrix()
        for name in ("root", "spine", "chest", "neck", "head"):
            j[name].rotation_euler = turn(p.get(name, (0, 0, 0))).to_euler()
        x, y, z = p["at"]
        root = turn(p["root"])
        if "prop" in p:                                            # lying on a pack: hips up, trunk propped by its depth
            tilt, lift = p["prop"].get(self.kind, p["prop"].get(self.look, (0, 0)))
            root, z = turn((p["root"][0] + tilt, *p["root"][1:])), z + lift
            j["root"].rotation_euler = root.to_euler()
        j["root"].location = (x, y, z)
        trunk = root @ turn(p.get("spine", (0, 0, 0)))
        chest = trunk @ turn(p.get("chest", (0, 0, 0)))
        spine_at = Vector((x, y, z)) + root @ Vector((0, 0, 0.10))
        chest_at = spine_at + trunk @ Vector((0, 0, 0.18))
        if "look" in p:                                            # where the face points, whatever the trunk does
            j["head"].rotation_euler = ((chest @ turn(p.get("neck", (0, 0, 0)))).inverted() @ turn(p["look"])).to_euler()
        # weapon: a carry shared by all looks, or this look's own
        carry = p["gun"]
        if isinstance(carry, str):
            carry = CARRY[carry].get(self.look, CARRY[carry]["all"])
        at, rot = carry
        gun_at = Vector(at) if p.get("floor") else chest_at + Vector(at)
        gun = turn(rot)
        j["gun"].location = chest.inverted() @ (gun_at - chest_at)
        j["gun"].rotation_euler = (chest.inverted() @ gun).to_euler()
        # arms: hands on the weapon where the pose holds it, free otherwise
        for side, sx in self.sides:
            shoulder = j["arm" + side].location
            if side in p.get("hold", "RL"):
                spot = Vector((0, 0.022, -0.045)) if side == "R" else Vector(self.fore)
                goal = chest.inverted() @ (gun_at + gun @ spot - chest_at)
                pole = p.get("elbow" + side, (sx * (0.75 if side == "R" else 0.45), 0.35, -1.0))
                first, second = self.bend(shoulder, goal, UPPER, REACH, pole)
                across = -first.cross(second)
                across = across if across.length > 0.05 else Vector((1, 0, 0))
                arm, fore = self.hang(first, across), self.hang(second, across)
            else:
                arm = turn(p["arm" + side])
                fore = arm @ turn(p["fore" + side])
            j["arm" + side].rotation_euler = arm.to_euler()
            j["fore" + side].rotation_euler = (arm.inverted() @ fore).to_euler()
            self.cap[side].rotation_euler = Quaternion().slerp(arm.to_quaternion(), 0.35).to_euler()
        # legs: ankles stand where the pose puts them
        for side, sx in self.sides:
            fx, fy, fz, pitch, yaw = p["foot" + side]
            hip = Vector((x, y, z)) + root @ j["leg" + side].location
            first, second = self.bend(hip, (fx, fy, fz), THIGH, SHIN, p.get("knee" + side, (sx * 0.18, -1, 0)))
            across = first.cross(second)
            across = across if across.length > 0.02 else root @ Vector((1, 0, 0))
            leg, shin = self.hang(first, across), self.hang(second, across)
            j["leg" + side].rotation_euler = (root.inverted() @ leg).to_euler()
            j["shin" + side].rotation_euler = (leg.inverted() @ shin).to_euler()
            j["foot" + side].rotation_euler = (shin.inverted() @ turn((pitch, 0, yaw))).to_euler()


# ---- poses -----------------------------------------------------------------------
# Trunk angles in degrees (x + leans forward, z + turns to the figure's left).
# foot: ankle x, y, z, toe-down angle, turn. An ankle stands 0.083 above the ground.
# Weapon carries: where the pistol grip is from the chest joint, and how the barrel points
# (x + muzzle down, z + muzzle to the figure's left), in the figure's own directions.
G = 0.083
CARRY = {
    "ready": {"all": ((-0.125, -0.235, -0.030), (24, 0, 58)), "gunner": ((-0.190, -0.170, -0.150), (14, 0, 40)),
              "marksman": ((-0.130, -0.235, -0.050), (30, 0, 62)), "breacher": ((-0.140, -0.250, -0.050), (22, 0, 60)),
              "marine": ((-0.100, -0.275, -0.020), (22, 0, 56))},
    "aim": {"all": ((-0.105, -0.270, 0.245), (0, 0, 0)), "gunner": ((-0.200, -0.110, -0.020), (0, 0, 4)),
            "marksman": ((-0.105, -0.250, 0.235), (0, 0, 0)), "marine": ((-0.105, -0.290, 0.225), (0, 0, 0))},
    "low": {"all": ((-0.110, -0.250, 0.040), (-6, 0, 42)), "gunner": ((-0.190, -0.160, -0.020), (0, 0, 34)),
            "marksman": ((-0.120, -0.245, 0.030), (-8, 0, 50))},
    "dropped": {"all": ((-0.360, 0.160, 0.070), (0, 82, -14)), "gunner": ((-0.330, 0.140, 0.120), (0, 82, -14))},
    "slack": {"all": ((-0.260, -0.200, -0.180), (36, 20, 20))},
}
READY = {   # weapon low across the body, muzzle down to the figure's left
    "at": (0, 0.01, 0.935), "root": (0, 0, -6), "spine": (3, 0, -2), "chest": (3, 0, -6), "look": (3, 0, 0), "gun": "ready",
    "footR": (-0.135, 0.075, G, 0, -16), "footL": (0.130, -0.075, G, 0, 10),
}
AIM = {     # side-on, stock in the shoulder, cheek down, straight ahead
    "at": (0, 0.05, 0.915), "root": (0, 0, -16), "spine": (6, 0, -8), "chest": (4, 0, -10), "neck": (10, 0, 14), "look": (7, -7, 0), "gun": "aim",
    "footR": (-0.150, 0.210, G, 0, -34), "footL": (0.125, -0.170, G, 0, 4),
}
KNEEL_LOW = {   # behind cover: right knee down, hunched over the weapon
    "at": (0, 0.0, 0.535), "root": (4, 0, -6), "spine": (13, 0, -4), "chest": (10, 0, -4), "neck": (4, 0, 0), "look": (12, 0, 0), "gun": "low",
    "footR": (-0.120, 0.330, 0.150, 58, 0), "footL": (0.135, -0.330, G, 0, 6),
}


def walk(phase):
    """Four steps of an advance with the weapon at the ready: contact, pass, contact, pass."""
    lead, rear = (0.31, 0.33)
    sway = (5, 0, -5, 0)[phase]
    front, back = (-lead, G + 0.030, -20), (rear, G + 0.105, 42)       # heel strike; toe push
    stand, swing = (0.015, G, 0), (0.200, G + 0.200, 50)                # planted; foot carried through
    right, left = ((front, back), (stand, swing), (back, front), (swing, stand))[phase]
    return dict(READY, **{
        "at": (0, 0, 0.905 if phase in (0, 2) else 0.945), "root": (3, 0, -sway * 1.6), "spine": (6, 0, sway), "chest": (4, 0, sway),
        "look": (4, 0, 0), "footR": (-0.090, *right, -6), "footL": (0.090, *left, 6),
    })


HIT = {     # struck in the left shoulder: thrown back and round, off hand flung out
    "at": (0.01, 0.06, 0.90), "root": (-6, 0, 8), "spine": (-12, 4, 12), "chest": (-12, 4, 16), "neck": (-10, 0, 0), "head": (-12, 10, -10),
    "gun": "slack", "hold": "R", "armL": (-28, -62, 0), "foreL": (-58, 0, 0),
    "footR": (-0.150, -0.110, G, 0, -10), "footL": (0.140, 0.230, G + 0.03, 14, 14),
}
FALL1 = {   # knees go, trunk falls back
    "at": (0, 0.16, 0.62), "root": (-22, 0, 4), "spine": (-14, 0, 4), "chest": (-10, 0, 6), "neck": (-8, 0, 0), "head": (-14, 0, 0),
    "gun": ((-0.330, -0.220, -0.020), (20, 0, -20)), "hold": "R", "armL": (-50, -50, 0), "foreL": (-40, 0, 0),
    "footR": (-0.150, -0.160, G, 0, -14), "footL": (0.150, 0.000, G, 0, 14),
}
FALL2 = {   # sitting down hard, arms thrown up
    "at": (0, 0.14, 0.27), "root": (-52, 0, 4), "spine": (-8, 0, 0), "chest": (-6, 0, 4), "neck": (8, 0, 0), "head": (10, 0, 0),
    "gun": ((-0.360, -0.300, 0.100), (-20, 0, -30)), "hold": "R", "armL": (-95, -30, 0), "foreL": (-30, 0, 0),
    "footR": (-0.170, -0.560, G + 0.02, -16, -16), "footL": (0.160, -0.400, G, 0, 14),
}
DOWN = {    # on the back, one knee up, weapon fallen beside the hand
    "at": (0, 0.05, 0.190), "root": (-87, 0, 0), "spine": (-4, 0, 0), "chest": (4, 0, 0), "neck": (6, 0, 0), "head": (0, 0, 28),
    "gun": "dropped", "floor": True, "prop": {"trooper": (11, 0.02), "gunner": (15, 0.05), "marine": (8, 0.09), "hellhawk": (12, 0.09), "marksman": (6, 0.03)}, "hold": "",
    "armR": (12, 66, 0), "foreR": (-6, -30, 0), "armL": (12, -60, 0), "foreL": (-6, -55, 0),
    "footR": (-0.200, -0.740, 0.090, -72, -24), "footL": (0.150, -0.440, G, 0, 10), "kneeR": (-0.5, -0.2, 1), "kneeL": (0.25, -0.2, 1),
}
# frame letter -> (pose, rotations): eight views, or one for the death frames
FRAMES = {
    "A": (READY, 8), "B": (KNEEL_LOW, 8), "C": (AIM, 8), "D": (HIT, 8),
    "F": (walk(0), 8), "G": (walk(1), 8), "H": (walk(2), 8), "I": (walk(3), 8),
    "J": (AIM, 8), "K": (FALL1, 1), "L": (FALL2, 1), "E": (DOWN, 1),
}

# ---- stage ----------------------------------------------------------------------
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 40
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"
scene.view_settings.exposure = -0.7
world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.52, 0.56, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.24
scene.world = world

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = SPAN
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (0, -8, EYE + 8 * math.tan(math.radians(8)))     # a little above, looking slightly down
cam.rotation_euler = Euler((math.radians(90 - 8), 0, 0))
scene.camera = cam


def sun(name, strength, rot):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = strength
    d.angle = math.radians(12)
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    o.rotation_euler = Euler([math.radians(a) for a in rot])


sun("key", 6.0, (52, 0, -42))        # from the viewer's upper left
sun("rim", 4.0, (-60, 0, 150))       # from behind, to lift the outline off the dark
sun("fill", 0.9, (70, 0, 60))

made = 0
for who in WHO:
    for o in [o for o in bpy.data.objects if o.name not in ("cam", "key", "rim", "fill")]:
        bpy.data.objects.remove(o)
    fig = Figure(who)
    frames = {k: FRAMES[k] for k in (LETTERS or "ACFGBDLE")} if TEST or LETTERS else FRAMES
    for letter, (pose, views) in frames.items():
        fig.pose(pose)
        for k in ([7] if views == 1 else [1, 2, 3] if TEST and not LETTERS else range(1, 9)):
            # rotation 1 faces the viewer; each step turns the figure 45 degrees to the viewer's left
            fig.j["turn"].rotation_euler = Euler((0, 0, -math.radians(45 * (k - 1))))
            for f in fig.flash:     # from straight behind, a flash at eye height looks like part of the head
                f.hide_render = letter != "C" or (k == 5 and who != "gunner")
            scene.render.filepath = f"{OUT}/{who}_{letter}{k if views == 8 else 0}.png"
            bpy.ops.render.render(write_still=True)
            made += 1
print(f"RESULT rendered {made} pictures to {OUT}")
