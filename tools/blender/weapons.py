"""First-person weapon pictures from the owner's armory models.

Headless: blender --background --factory-startup --python weapons.py -- --out DIR [--who mbr,msp]
Reads the armory component files (never writes them), frames each weapon dead
centre as the marine sees it, and renders its frames on a 640 by 400 picture
of the screen. The game turns them into sprites.

Frames: A rest, B firing, E recoil peak, F settling, G reload start (canted),
H reload (magazine out, support hand away), I reload end, D strike, and for
the pump gun J (fore-end and hand pulled back).
"""
import bpy, sys, math
from mathutils import Vector, Matrix

ARMORY = "C:/Users/Valki/constructs/armory/components/"
BLACK = (0.012, 0.012, 0.013, 1)

# file, collections, eye, look-at, lens, materials forced to black, flash colour
WEAPONS = {
    "msp": ("MSP", ["MSP"], (0, -0.25, 0.085), (0, 1.0, 0.0), 22, [], (1.0, 0.5, 0.1)),
    "mbr": ("MBR", ["MBR_rifle", "MBR_bayonet_BAK"], (0, -0.11, 0.135), (0, 1.2, 0.10), 18,
            ["MBR_polymer_olive", "MBR_polymer", "MBR_wood_walnut"], (1.0, 0.5, 0.1)),
    "sg": ("M870", ["M870_17in", "M870_stock_1"], (0, -0.12, 0.115), (0, 1.2, 0.10), 18, [], (1.0, 0.5, 0.1)),
    # Stand-in for the classic HMAW, which is not in the armory: the 84 mm MMAW, tube forced black.
    "maw": ("MMAW01", ["MMAW01"], (0, -0.36, 0.17), (0, 1.3, 0.06), 18,
            ["MMAW01_mmaw_tube", "MMAW01_anodised", "MMAW01_mmaw_olive"], (1.0, 0.6, 0.2)),
    "mgl": ("MGL03", ["MGL03"], (0, -0.38, 0.15), (0, 1.2, 0.05), 18, [], (1.0, 0.6, 0.2)),
    "amr": ("AMR_2", ["AMR_2"], (0, -0.24, 0.18), (0, 1.5, 0.09), 18, [], (0.3, 0.6, 1.0)),
    "ppc": ("PPC02", ["PPC02"], (0, -0.22, 0.16), (0, 1.2, 0.06), 18, [], (0.2, 1.0, 1.0)),
    "mg": ("SARGE", ["SARGE_long", "SARGE_box_400", "SARGE_stock_solid"], (0, -0.13, 0.15), (0, 1.3, 0.10), 18, [], (0.25, 0.6, 1.0)),
}


def args():
    a = sys.argv[sys.argv.index("--") + 1:]
    out = a[a.index("--out") + 1]
    who = a[a.index("--who") + 1].split(",") if "--who" in a else list(WEAPONS)
    return out, who


def mat(name, colour, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = colour
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = colour
        b.inputs["Emission Strength"].default_value = emit
    return m


def bounds(objs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                lo[i], hi[i] = min(lo[i], w[i]), max(hi[i], w[i])
    return lo, hi


def limb(a, b, radius, material):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius, depth=(b - a).length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o


def fist(at, material, side=1, size=None):
    """A gloved hand wrapped round the weapon: a palm and four finger capsules along its side."""
    at = Vector(at)
    parts = []
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1, location=at + Vector((side * 0.012, -0.012, -0.022)))
    palm = bpy.context.object
    palm.scale = (0.022, 0.042, 0.03)
    palm.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    parts.append(palm)
    for k in range(4):
        y = at.y - 0.03 + k * 0.020
        parts.append(limb((at.x + side * 0.030, y, at.z - 0.028), (at.x + side * 0.016, y, at.z + 0.022), 0.010, material))
        parts.append(limb((at.x + side * 0.016, y, at.z + 0.022), (at.x - side * 0.012, y, at.z + 0.026), 0.010, material))
    return parts


def build(key):
    file, cols, eye, look, lens, blacken, flash_colour = WEAPONS[key]
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    with bpy.data.libraries.load(ARMORY + file + ".blend") as (src, dst):
        dst.collections = cols
    gun, mag = [], []
    for col in dst.collections:
        scene.collection.children.link(col)
        for o in col.all_objects:
            if o.type != "MESH":
                continue
            gun.append(o)
            n = o.name
            if key == "mg":
                if col.name == "SARGE_box_400":
                    mag.append(o)
            elif key == "maw":
                if n.split("MMAW01_")[-1] in ("case", "case_blowout_disc", "primer", "propellant", "driving_band",
                                              "projectile", "he_fill", "liner", "fuze"):
                    mag.append(o)
            elif key == "mgl":                         # one 28 mm round is what the hand loads
                if "Round_M876" in n:
                    mag.append(o)
            elif key == "amr":
                if "Mag" in n or "ollower" in n:
                    mag.append(o)
            elif key == "ppc":
                if "Gas_cartridge" in n or "Cell" in n:
                    mag.append(o)
            elif key != "sg" and "atch" not in n and ("Magazine" in n or "Mag_" in n
                                                     or (n.startswith("MSP_Round_") and "chambered" not in n) or "Round_col" in n):
                mag.append(o)
    bpy.context.view_layer.update()
    for name in blacken:
        m = bpy.data.materials.get(name)
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Base Color"].default_value = BLACK
    if key == "mbr":
        # The BAK is stored 140 mm straight below its mounted place. Lifted by that, its guard
        # ring (bore centre z -0.140, 19.4 mm across) sits round the barrel behind the flash
        # hider and its pommel meets the lug collar. Measured from the armory file, 2026-12-29.
        bak = [o for o in gun if "BayonetBAK" in o.name]
        shift = Vector((0, 0, 0.140))
        for o in bak:
            if o.parent is None or o.parent not in bak:
                o.matrix_world = Matrix.Translation(shift) @ o.matrix_world
    bpy.context.view_layer.update()
    lo, hi = bounds(gun)

    # One empty carries the weapon, so the firing frame can kick it.
    root = bpy.data.objects.new("root", None)
    scene.collection.objects.link(root)
    for o in gun:
        if o.parent is None:
            o.parent = root

    sleeve = mat("sleeve", (0.02, 0.02, 0.022, 1), 0.8)
    glove = mat("glove", (0.05, 0.05, 0.055, 1), 0.55)
    plate = mat("plate", (0.45, 0.03, 0.03, 1), 0.45)
    grip = next((o for o in gun if "istol_grip" in o.name or o.name == "MMAW01_trigger_grip" or "Grip_panel_R" in o.name or o.name == "M870_stock"
                 or o.name.endswith(("_Grip", "_Pistol_grip", "_Handle"))), None)
    glo, ghi = bounds([grip]) if grip else (lo, hi)
    gx = Vector((0, (glo.y + ghi.y) / 2, (glo.z + ghi.z) / 2))
    if key == "sg":
        gx = Vector((0, lo.y + 0.33, -0.03))
    hands, left = [], []
    if key == "msp":
        for side in (-1, 1):
            if side == 1:
                left = list(hands)
            hands += fist(gx + Vector((side * 0.028, -0.005, 0.0)), glove, side)
            hands.append(limb(gx + Vector((side * 0.03, -0.03, -0.03)), (side * 0.20, eye[1] - 0.1, gx.z - 0.22), 0.04, sleeve))
            hands.append(limb(gx + Vector((side * 0.06, -0.10, -0.07)), (side * 0.13, eye[1] + 0.12, gx.z - 0.13), 0.046, plate))
    else:
        hands += fist(gx + Vector((0.016, -0.005, 0.0)), glove, 1)
        hands.append(limb(gx + Vector((0.03, -0.03, -0.02)), (0.24, eye[1] - 0.1, gx.z - 0.20), 0.042, sleeve))
        hands.append(limb(gx + Vector((0.07, -0.10, -0.05)), (0.15, eye[1] + 0.12, gx.z - 0.11), 0.048, plate))
        right_count = len(hands)
        fy = min(hi.y - 0.22, gx.y + 0.30)
        if key == "mbr":                              # on the handguard, not out on the barrel by the bayonet
            fy = 0.24
        fore = Vector((0, fy, -0.045 if key != "mg" else -0.03))
        hands += fist(fore + Vector((-0.055 if key == "mg" else -0.08 if key == "maw" else -0.09 if key == "mgl" else -0.11 if key == "ppc" else -0.03, 0, -0.005)), glove, -1)
        hands.append(limb(fore + Vector((-0.03, -0.02, -0.03)), (-0.26, eye[1] - 0.1, fore.z - 0.24), 0.042, sleeve))
        hands.append(limb(fore + Vector((-0.07, -0.12, -0.065)), (-0.19, eye[1] + 0.05, fore.z - 0.17), 0.048, plate))
    if key != "msp":
        left = hands[right_count:]
    for o in hands:
        o.parent = root
    shell = []
    if key == "sg":                                    # the shell the hand feeds in frame K
        sh = limb(fore + Vector((-0.03, -0.03, 0.03)), fore + Vector((-0.03, 0.03, 0.03)), 0.011, mat("shell", (0.55, 0.05, 0.04, 1), 0.5))
        sh.parent = root
        shell = [sh]
    slide = [o for o in gun if (key == "msp" and o.name.startswith(("MSP_Slide", "MSP_Rear_sight", "MSP_Front_sight", "MSP_Extractor"))
                                and "Slide_stop" not in o.name)
             or (key == "sg" and o.name in ("M870_slide", "M870_action_bars"))]

    # Muzzle flash: a small star of glowing blades and a light.
    muzzle = Vector((0, hi.y + 0.02, 0.0))
    if key == "mbr":
        muzzle = Vector((0, 0.56, 0.0))
    fs = 1.0
    if key == "maw":                                   # the tube hides a small flash: bigger, and above the bore
        muzzle, fs = Vector((0, hi.y + 0.02, 0.08)), 3.0
    if key in ("mgl", "amr", "ppc"):                   # sights and housings hide a bore-line flash: bigger and above
        muzzle, fs = Vector((0, hi.y + 0.02, {"mgl": 0.07, "amr": 0.07, "ppc": 0.04}[key])), {"mgl": 3.0, "amr": 4.0, "ppc": 2.3}[key]
    glow = mat("flash", flash_colour + (1,), 0.5, 1.5)
    flash = []
    for k in range(6):
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.016 * fs, depth=0.16 * fs, location=muzzle)
        o = bpy.context.object
        o.rotation_euler = (math.radians(90), 0, 0)
        o.rotation_euler.rotate_axis("X", 0)
        o.matrix_world = Matrix.Translation(muzzle) @ Matrix.Rotation(k * math.pi / 3, 4, "Y") @ Matrix.Rotation(math.radians(-75), 4, "X") @ Matrix.Translation((0, 0, 0.08 * fs))
        o.data.materials.append(glow)
        flash.append(o)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.02 * fs, location=muzzle)
    bpy.context.object.data.materials.append(glow)
    flash.append(bpy.context.object)
    bpy.ops.object.light_add(type="POINT", location=muzzle + Vector((0, 0.05, 0.03)))
    lamp = bpy.context.object
    lamp.data.energy = 1
    lamp.data.color = flash_colour
    flash.append(lamp)
    for o in flash:
        o.parent = root

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = lens
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    suns = []
    for rot, energy in (((50, 0, -40), 4.0), ((60, 0, 140), 4.0), ((10, 0, 0), 1.0)):
        bpy.ops.object.light_add(type="SUN", rotation=[math.radians(v) for v in rot])
        if key == "maw":                               # a black tube, not a grey one
            energy *= 0.5
        energy *= {"mgl": 0.5, "ppc": 0.55, "amr": 0.8}.get(key, 1.0)
        bpy.context.object.data.energy = energy
        suns.append((bpy.context.object, energy))
        bpy.context.object.parent = root         # the light turns with the weapon, so a canted top does not flare
    return root, flash, gx, left, mag + shell, slide, suns


def main():
    out, who = args()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.render.resolution_x, scene.render.resolution_y = 640, 400
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    scene.world = world
    only = sys.argv[sys.argv.index("--frames") + 1] if "--frames" in sys.argv else None
    for key in who:
        root, flash, pivot, left, mag, slide, suns = build(key)
        bpy.context.view_layer.update()
        moving = left + slide + mag
        rest = {o: o.matrix_world.copy() for o in moving}

        def pose(move=(0, 0, 0), pitch=0.0, roll=0.0, yaw=0.0):
            return (Matrix.Translation(move) @ Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
                    @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(pitch), 4, "X")
                    @ Matrix.Translation(-pivot))

        kick = dict(move=(0, -0.018, 0.004), pitch=2.5)
        cant = dict(move=(0, -0.02, -0.03), pitch=9, roll=18)
        out_ = dict(move=(0, -0.03, -0.06), pitch=16, roll=32)
        peak = dict(move=(0, -0.042, 0.010), pitch=5.5)
        if key == "msp":                               # keep the pistol and its hands in shot
            cant = dict(move=(0, 0.06, 0.02), pitch=6, roll=18)
            out_ = dict(move=(0, 0.08, 0.02), pitch=12, roll=32)
        if key in ("mg", "mgl"):
            peak = dict(move=(0, -0.02, 0.004), pitch=3)
        if key == "amr":                               # keep the screen sight in shot during the reload
            out_ = dict(move=(0, -0.03, -0.06), pitch=14, roll=20)
        if key == "maw":                               # tube pushed forward and laid over so the breech is in shot
            out_ = dict(move=(0, 0.18, 0.0), pitch=0, roll=20)
        fetch = Vector((-0.10, 0.15, 0.05) if key == "mg" else (-0.06, 0.0, -0.10))   # the support hand away, holding
        carry = fetch                                  # the magazine, box or shell, which goes to that hand
        if mag and left and key != "sg":
            (llo, lhi), (mlo, mhi) = bounds(left[:9]), bounds(mag)
            carry = (llo + lhi) / 2 + fetch - (mlo + mhi) / 2 + Vector((0.03, 0, 0.0))
        frames = [("A", {}, {}), ("B", kick, dict(flash=True, slide=0.02)), ("E", peak, dict(slide=0.036)),
                  ("F", dict(move=(0, -0.018, 0.004), pitch=2.5, roll=-1.5), {}), ("G", cant, {}),
                  ("H", out_, dict(no_left=True, no_mag=True)), ("K", out_, dict(left=fetch, mag=carry)), ("I", cant, {})]
        if key == "sg":
            frames.append(("J", dict(move=(0, -0.012, 0.002), pitch=1.5), dict(slide=0.055, left=(0, -0.055, 0))))
        if key != "mbr":
            frames.append(("D", dict(move=(-0.10, 0.18, 0.04), yaw=27, roll=45) if key == "maw" else dict(move=(0, 0.10, 0.02), yaw=5, pitch=3, roll=24), {}))
        for letter, how, extra in frames:
            if only and letter not in only:
                continue
            root.matrix_world = Matrix.Identity(4)
            bpy.context.view_layer.update()
            for o in moving:
                o.matrix_world = rest[o]
            back = extra.get("slide", 0.0) if key in ("msp", "sg") else 0.0
            for o in slide:
                if o.parent not in slide:
                    o.matrix_world = Matrix.Translation((0, -back, 0)) @ rest[o]
            for o in left:
                o.matrix_world = Matrix.Translation(extra.get("left", (0, 0, 0))) @ rest[o]
                o.hide_render = bool(extra.get("no_left")) or (key == "mg" and letter != "K")
            for o in mag:
                if o.parent not in mag:
                    o.matrix_world = Matrix.Translation(extra.get("mag", (0, 0, 0))) @ rest[o]
                o.hide_render = bool(extra.get("no_mag")) or (key == "sg" and letter != "K")
            for o in flash:
                o.hide_render = not extra.get("flash")
            for sun, energy in suns:                   # the machine gun's broad top flares when laid over
                sun.data.energy = energy * (0.5 if key == "mg" and letter in "HK" else 1.0)
            bpy.context.view_layer.update()
            root.matrix_world = pose(**how)
            scene.render.filepath = f"{out}/{key}_{letter}.png"
            bpy.ops.render.render(write_still=True)
            print("WEAPON", key, letter, flush=True)
        if key == "mbr" and (not only or "D" in only):   # the thrust: rifle canted and driven forward so the BAK shows
            for o in flash + left + mag:
                o.hide_render = o in flash
            root.matrix_world = Matrix.Identity(4)
            bpy.context.view_layer.update()
            for o in moving:
                o.matrix_world = rest[o]
            for o in left:                             # the support hand slides back, clear of the blade
                o.matrix_world = rest[o]
            bpy.context.view_layer.update()
            root.matrix_world = pose(move=(0.46, 0.15, 0.0), yaw=55, roll=-80, pitch=0)   # laid over and driven across, so the blade shows its flat
            for o in bpy.data.objects:             # the arms balloon this close to the eye: fists only
                if o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name.split(".")[0] in ("sleeve", "plate"):
                    o.hide_render = True
            for o in bpy.data.objects:
                if "BayonetBAK_blade" in o.name:
                    bright = mat("blade", (0.35, 0.36, 0.38, 1), 0.3)
                    bright.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
                    o.data.materials.clear()
                    o.data.materials.append(bright)
            scene.render.filepath = f"{out}/{key}_D.png"
            bpy.ops.render.render(write_still=True)
            print("WEAPON", key, "D", flush=True)

main()
