"""
Low-poly 3D bouwdoos voor TikTok-verhaaltjes.

Draait BINNEN Blender (headless):
    blender -b --factory-startup -P blender_kit.py -- shots.json uitmap/

shots.json = lijst van renders: {"out": "naam.png", "spec": {...}}
Elke spec beschrijft een decor (set), personages (chars), props, camera en licht.
Alles wordt per render opnieuw opgebouwd uit primitieven: geen externe 3D-modellen nodig.
"""
import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(HERE, "..", "assets", "fonts", "Anton-Regular.ttf")

# ---------------------------------------------------------------- basis

def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def col(h):
    if isinstance(h, (list, tuple)):
        return tuple(h) + ((1.0,) if len(h) == 3 else ())
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), 1.0)

MATS = {}

def mat(color, rough=0.55, emit=0.0, spec=0.3, metal=0.0):
    key = (str(color), rough, emit, spec, metal)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new("m%d" % len(MATS))
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    c = col(color)
    p.inputs["Base Color"].default_value = c
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    for n in ("Specular IOR Level", "Specular"):
        if n in p.inputs:
            p.inputs[n].default_value = spec
            break
    if emit > 0:
        for n in ("Emission Color", "Emission"):
            if n in p.inputs:
                p.inputs[n].default_value = c
                break
        p.inputs["Emission Strength"].default_value = emit
        # lampjes, vonken en vuurwerk niet als lichtbron samplen: veel sneller renderen, ziet er hetzelfde uit
        try:
            m.cycles.emission_sampling = "NONE" if emit > 4 or emit < 1 else "AUTO"
        except Exception:
            pass
    MATS[key] = m
    return m

def _obj(name, me, material, loc, rot, parent, scale=None):
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if material is not None and me is not None:
        me.materials.append(material)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    if scale is not None:
        ob.scale = scale if isinstance(scale, (list, tuple)) else (scale, scale, scale)
    return ob

def empty(name="e", loc=(0, 0, 0), rot=(0, 0, 0), parent=None, scale=None):
    return _obj(name, None, None, loc, rot, parent, scale)

def box(size, loc=(0, 0, 0), color="#cccccc", bevel=0.25, parent=None, rot=(0, 0, 0), rough=0.55, emit=0.0, name="box", spec=0.3):
    """Afgeschuinde kubus. bevel = fractie van de kleinste zijde."""
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    if bevel > 0:
        off = min(sx, sy, sz) * bevel * 0.5
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=off, segments=1, affect="EDGES", clamp_overlap=True, profile=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return _obj(name, me, mat(color, rough, emit, spec), loc, rot, parent)

def sphere(radius, loc=(0, 0, 0), color="#ffffff", parent=None, scale=None, seg=(8, 6), rot=(0, 0, 0), rough=0.5, emit=0.0, name="sph", spec=0.3):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=radius)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return _obj(name, me, mat(color, rough, emit, spec), loc, rot, parent, scale)

def cyl(r1, depth, loc=(0, 0, 0), color="#ffffff", parent=None, r2=None, seg=10, rot=(0, 0, 0), rough=0.5, emit=0.0, name="cyl", scale=None, spec=0.3):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r1 if r2 is None else r2, depth=depth)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return _obj(name, me, mat(color, rough, emit, spec), loc, rot, parent, scale)

def curved_bar(width, thick, depth, curve, loc, color, parent, segs=6, rot=(0, 0, 0), name="bar"):
    """Gebogen balkje (glimlach/frons). curve>0 = mondhoeken omhoog."""
    bm = bmesh.new()
    prev = None
    for i in range(segs + 1):
        t = i / segs * 2 - 1
        x = t * width / 2
        z = curve * (t * t)
        ring = [bm.verts.new((x, y, z + dz)) for (y, dz) in ((-depth / 2, -thick / 2), (depth / 2, -thick / 2), (depth / 2, thick / 2), (-depth / 2, thick / 2))]
        if prev:
            for k in range(4):
                bm.faces.new((prev[k], prev[(k + 1) % 4], ring[(k + 1) % 4], ring[k]))
        else:
            bm.faces.new(list(reversed(ring)))
        prev = ring
    bm.faces.new(prev)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return _obj(name, me, mat(color, 0.4), loc, rot, parent)

def plaatje(w, h, bestand, loc=(0, 0, 0), parent=None, rot=(90, 0, 0), emit=0.12, name="plaatje"):
    """Vlak met een afbeelding uit afleveringen/beelden/. rot (90,0,0) = rechtop, voorkant naar -y; (0,0,0) = plat."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("uv")
    vs = [bm.verts.new((x * w / 2, y * h / 2, 0)) for (x, y) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = c
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    key = ("img", bestand, emit)
    if key not in MATS:
        m = bpy.data.materials.new("img%d" % len(MATS))
        m.use_nodes = True
        bs = m.node_tree.nodes.get("Principled BSDF")
        tx = m.node_tree.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(os.path.abspath(os.path.join(HERE, "..", "afleveringen", "beelden", bestand)), check_existing=True)
        m.node_tree.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value = 0.6
        for n in ("Emission Color", "Emission"):
            if n in bs.inputs:
                m.node_tree.links.new(tx.outputs["Color"], bs.inputs[n])
                break
        bs.inputs["Emission Strength"].default_value = emit
        MATS[key] = m
    return _obj(name, me, MATS[key], loc, rot, parent)

def text3d(body, size, loc, color, parent=None, rot=(90, 0, 0), extrude=0.01, emit=0.0, align="CENTER", name="txt"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    try:
        cu.font = bpy.data.fonts.load(FONT_PATH, check_existing=True)
    except Exception:
        pass
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    return _obj(name, cu, mat(color, 0.4, emit), loc, rot, parent)

# ---------------------------------------------------------------- personages

PRESETS = {
    # Eigen cast. Hoofdpersoon = "jij": oranje hoodie is het herkenningspunt van het kanaal.
    "jij": dict(skin="#F2C29B", hair="#3B2A20", hair_style="messy", top="#F26A1B", top_style="hoodie",
                pants="#2C3E66", shoes="#F4F4F4", scale=1.0),
    "vriendin": dict(skin="#F6D0B1", hair="#A8432A", hair_style="ponytail", top="#2F6B55", top_style="sweater",
                     pants="#2B2B38", shoes="#E8E1D6", scale=0.95, lashes=True),
    "vader": dict(skin="#E9B48C", hair="#9C9C9C", hair_style="bald", mustache="#8E8E8E", top="#B8282E", top_style="xmas",
                  pants="#3A3A44", shoes="#3B2A20", scale=1.12, wide=1.15),
    "moeder": dict(skin="#F1C4A3", hair="#D8C08A", hair_style="bob", top="#6E4C8A", top_style="cardigan",
                   pants="#2E2E3A", shoes="#5A3A2A", scale=0.97, glasses="#3A2A2A", lashes=True),
    "oma": dict(skin="#EFC9AE", hair="#E9E9EE", hair_style="bun", top="#B48CCB", top_style="cardigan",
                pants="#5B5B6E", shoes="#4A3A30", scale=0.88, glasses="#B8962E", hearing_aid=True, lashes=True),
    "vriend": dict(skin="#C68B63", hair="#151515", hair_style="short", top="#2D5BA8", top_style="tee",
                   pants="#3B3B3B", shoes="#D9D9D9", scale=1.02),
    "buurman": dict(skin="#E8B08A", hair="#BDBDBD", hair_style="bald", mustache=None, top="#7FA7C9", top_style="robe",
                    pants="#7FA7C9", shoes="#5A4A3A", scale=1.08, wide=1.2, glasses="#1E1E1E"),
    "broertje": dict(skin="#F2C29B", hair="#3B2A20", hair_style="short", top="#4F6D8A", top_style="hoodie",
                     pants="#2C2C34", shoes="#E8E8E8", scale=0.8, hat="cap", hat_color="#C8202A"),
    "tante": dict(skin="#EDBB98", hair="#6B3A2A", hair_style="bob", top="#2E8C83", top_style="cardigan",
                  pants="#33333F", shoes="#4A3A30", scale=0.96, lashes=True, glasses="#8A2A4A"),
    "vriend2": dict(skin="#F3CFB3", hair="#D9B25A", hair_style="side", top="#7A3FA0", top_style="tee",
                    pants="#2E3646", shoes="#F4F4F4", scale=1.0),
    "karin": dict(skin="#F3CDB0", hair="#E3C46A", hair_style="bob", top="#D9467A", top_style="tee",
                  pants="#2B2B38", shoes="#F4F4F4", scale=0.95, lashes=True),
    "baas": dict(skin="#F0BE98", hair="#5A4636", hair_style="side", top="#3C4A5E", top_style="suit",
                 pants="#2E3646", shoes="#1E1E1E", scale=1.05, glasses="#1E1E1E"),
}

EXPR = {
    "neutral": dict(eyes="open", brows="neutral", mouth="line"),
    "smile": dict(eyes="open", brows="neutral", mouth="smile"),
    "happy": dict(eyes="happy", brows="raised", mouth="grin"),
    "angry": dict(eyes="squint", brows="angry", mouth="frown"),
    "furious": dict(eyes="open", brows="angry", mouth="shout", vein=True),
    "shocked": dict(eyes="wide", brows="raised", mouth="o"),
    "scared": dict(eyes="wide", brows="worried", mouth="grimace", sweat=True),
    "nervous": dict(eyes="open", brows="worried", mouth="grimace", sweat=True),
    "awkward": dict(eyes="side", brows="worried", mouth="line", sweat=True),
    "smug": dict(eyes="squint", brows="smug", mouth="smirk"),
    "pain": dict(eyes="squeeze", brows="worried", mouth="shout"),
    "sleep": dict(eyes="closed", brows="neutral", mouth="line"),
    "shout": dict(eyes="open", brows="angry", mouth="shout"),
    "determined": dict(eyes="squint", brows="angry", mouth="line"),
    "deadpan": dict(eyes="half", brows="flat", mouth="line"),
    "side_eye": dict(eyes="side", brows="flat", mouth="line"),
    "sad": dict(eyes="open", brows="worried", mouth="frown"),
    "talk": dict(eyes="open", brows="neutral", mouth="o"),
    "drunk": dict(eyes="half", brows="raised", mouth="smirk", blush=True),
    "blush": dict(eyes="side", brows="worried", mouth="smile", blush=True),
    "wink": dict(eyes="wink", brows="smug", mouth="smirk"),
    "sick": dict(eyes="half", brows="worried", mouth="wavy", green=True, sweat=True),
    "hungover": dict(eyes="half", brows="worried", mouth="line", bags=True),
    "love": dict(eyes="happy", brows="raised", mouth="smile", blush=True),
}

POSES = {
    # per arm: (voorwaarts, zijwaarts, elleboog) in graden; benen: (heup, knie)
    "idle": dict(L=(0, 8, 8), R=(0, 8, 8)),
    "hold": dict(L=(0, 8, 8), R=(55, 5, 35)),           # iets vasthouden met rechterhand voor de borst
    "hold_up": dict(L=(0, 8, 8), R=(95, 10, 60)),       # ding omhoog houden / laten zien
    "wave": dict(L=(0, 8, 8), R=(0, 150, 25)),
    "arms_up": dict(L=(10, 150, 15), R=(10, 150, 15)),
    "shrug": dict(L=(20, 35, 95), R=(20, 35, 95)),
    "point": dict(L=(0, 8, 8), R=(85, 0, 0)),
    "facepalm": dict(L=(0, 8, 8), R=(88, 0, 62, 38)),
    "cross": dict(L=(20, 0, 92, 72), R=(25, 0, 84, 70)),
    "handshake": dict(L=(0, 8, 8), R=(45, 0, 25)),
    "push": dict(L=(80, 5, 15), R=(80, 5, 15)),
    "table": dict(L=(55, 5, 35), R=(55, 5, 35)),
    "hips": dict(L=(-10, 30, 100), R=(-10, 30, 100)),
    "panic": dict(L=(40, 70, 70), R=(40, 70, 70)),
    "tpose": dict(L=(0, 88, 0), R=(0, 88, 0)),
    "cheers": dict(L=(0, 8, 8), R=(70, 20, 90)),
    "phone": dict(L=(0, 8, 8), R=(40, 25, 140, 0)),
    "thinking": dict(L=(25, 0, 90, 70), R=(70, 0, 95, 45)),
    "fists": dict(L=(30, 15, 110, 20), R=(30, 15, 110, 20)),
    "reach": dict(L=(0, 8, 8), R=(70, 10, 10)),
    "text": dict(L=(0, 8, 8), R=(38, -8, 95, 20)),       # telefoon voor je borst, naar het scherm kijken
}

def character(name, spec, parent=None, loc=(0, 0, 0), rot=0.0):
    p = dict(PRESETS.get(spec.get("preset", name), PRESETS["jij"]))
    p.update({k: v for k, v in spec.items() if k not in ("preset",)})
    s = p.get("scale", 1.0)
    wide = p.get("wide", 1.0)
    ex0 = p.get("expr", "neutral")
    ex0 = EXPR.get(ex0, {}) if isinstance(ex0, str) else ex0
    if ex0.get("green") or (p.get("expr_mod") or {}).get("green") or p.get("green"):
        p["skin"] = _mix(p["skin"], "#9CCB7A", 0.55)
    root = empty("char_" + name, loc, (0, 0, rot), parent, scale=s)
    root["head_center"] = (0.0, 0.0, 1.26)

    pose = POSES.get(p.get("pose", "idle"), POSES["idle"]) if isinstance(p.get("pose", "idle"), str) else p["pose"]
    sitting = p.get("sit", False)
    lying = p.get("lie", False)
    if lying:
        root.rotation_euler = (math.radians(-90), 0, math.radians(rot))
        root.location = (loc[0], loc[1], loc[2] + 0.18 * s)

    skin, top = p["skin"], p["top"]
    tstyle = p.get("top_style", "tee")

    # benen
    for side, x in (("L", 0.11), ("R", -0.11)):
        hip = empty("hip" + side, (x, 0, 0.45), parent=root)
        if sitting:
            hip.rotation_euler = (math.radians(90), 0, 0)
        upper = box((0.19, 0.22, 0.25), (0, 0, -0.12), p["pants"], 0.2, hip, name="thigh")
        knee = empty("knee" + side, (0, 0, -0.24), parent=hip)
        if sitting:
            knee.rotation_euler = (math.radians(-90), 0, 0)
        if p.get("korte_broek"):  # blote kuiten met witte sokken
            box((0.15, 0.17, 0.2), (0, 0, -0.1), skin, 0.2, knee, name="shin")
            box((0.16, 0.18, 0.07), (0, 0, -0.16), "#F4F4F4", 0.2, knee, name="sok")
        else:
            box((0.18, 0.21, 0.2), (0, 0, -0.1), p["pants"], 0.2, knee, name="shin")
        if p.get("enkelband") and side == "R":  # enkelband met kastje en groen lampje
            box((0.2, 0.23, 0.05), (0, 0, -0.13), "#1A1A1E", 0.2, knee, name="enkelband")
            box((0.07, 0.08, 0.09), (-0.115, 0, -0.13), "#26262B", 0.2, knee, name="kastje")
            sphere(0.014, (-0.152, 0, -0.11), "#5BFF6A", knee, emit=14, seg=(6, 4))
        if p.get("ski_aan"):  # ski's onder de schoenen (punt wijst naar voren, -y)
            sc_ = p.get("ski_kleur", "#D8202A")
            box((0.11, 1.45, 0.03), (0, -0.2, -0.255), sc_, 0.2, knee, name="ski")
            box((0.11, 0.16, 0.03), (0, -0.98, -0.22), sc_, 0.2, knee, rot=(-35, 0, 0), name="skipunt")
            box((0.13, 0.22, 0.06), (0, -0.04, -0.23), "#1A1A1E", 0.3, knee, name="binding")
        if p.get("snowboard_aan") and side == "L":  # snowboard dwars onder beide schoenen (langs x)
            bc_ = p.get("board_kleur", "#7A4FB8")
            box((1.35, 0.3, 0.035), (-0.11, -0.04, -0.262), bc_, 0.3, knee, name="snowboard")
            for sx in (1, -1):
                box((0.24, 0.29, 0.035), (-0.11 + sx * 0.75, -0.04, -0.225), bc_, 0.4, knee, rot=(0, -sx * 22, 0), name="boardpunt")
                box((0.17, 0.302, 0.037), (-0.11 + sx * 0.5, -0.04, -0.261), "#F2C230", 0, knee, name="boardstreep")
        if p.get("shoe_off") == side:  # één schoen kwijt: alleen een sok
            box((0.19, 0.27, 0.07), (0, -0.03, -0.2), p.get("sock", "#D9342B"), 0.35, knee, name="sock")
        else:
            box((0.2, 0.3, 0.08), (0, -0.04, -0.2), p["shoes"], 0.3, knee, name="shoe")

    # romp
    torso = empty("torso", (0, 0, 0.45), (p.get("lean", 0), 0, 0), root)
    tw = 0.52 * wide
    box((tw, 0.32 * wide, 0.52), (0, 0, 0.26), top, 0.18, torso, name="body")
    if tstyle == "hoodie":
        box((0.4, 0.14, 0.2), (0, 0.17, 0.46), top, 0.4, torso, name="hood")
        box((0.02, 0.012, 0.13), (0.06, -0.165, 0.38), "#FFFFFF", 0, torso, name="string")
        box((0.02, 0.012, 0.13), (-0.06, -0.165, 0.38), "#FFFFFF", 0, torso, name="string")
        box((0.3, 0.02, 0.11), (0, -0.162, 0.12), _shade(top, 0.85), 0.2, torso, name="pocket")
    elif tstyle == "xmas":
        box((tw + 0.01, 0.33 * wide, 0.07), (0, 0, 0.33), "#F2F2F2", 0.2, torso, name="band")
        for i in range(5):
            x = (i - 2) * tw / 5.5
            box((0.045, 0.02, 0.045), (x, -0.165 * wide, 0.33), "#2E7D4F", 0, torso, rot=(0, 45, 0), name="dot")
        box((tw + 0.01, 0.33 * wide, 0.05), (0, 0, 0.04), "#F2F2F2", 0.2, torso, name="hem")
    elif tstyle == "cardigan":
        box((0.12, 0.02, 0.5), (0, -0.162, 0.26), _shade(top, 1.25), 0, torso, name="placket")
        for z in (0.12, 0.24, 0.36):
            sphere(0.018, (0, -0.175, z), "#EEE6D2", torso)
    elif tstyle == "suit":  # tie = kleur van de das, tie_len = lengte (0.3 normaal, 0.6 = tot over je broek)
        tl = p.get("tie_len", 0.3)
        tc = p.get("tie", "#A02A2A")
        box((0.12, 0.02, 0.46), (0, -0.162 * wide, 0.25), "#F2F2F2", 0, torso, name="shirt")
        box((0.05 if tl <= 0.3 else 0.085, 0.025, tl), (0, -0.172 * wide, 0.45 - tl / 2), tc, 0, torso, name="tie")
        if tl > 0.3:
            box((0.08, 0.035, 0.065), (0, -0.178 * wide, 0.455), _shade(tc, 0.85), 0.2, torso, name="knoop")
    elif tstyle == "robe":
        box((tw + 0.02, 0.34 * wide, 0.07), (0, 0, 0.2), _shade(top, 0.8), 0.3, torso, name="belt")
        for sx in (1, -1):
            box((0.1, 0.03, 0.34), (sx * 0.08, -0.165 * wide, 0.36), _shade(top, 1.15), 0.2, torso, rot=(0, sx * 18, 0), name="lapel")
        box((0.1, 0.02, 0.14), (0, -0.162 * wide, 0.44), skin, 0.2, torso, name="chest")
    elif tstyle == "sweater":
        box((tw + 0.01, 0.33, 0.06), (0, 0, 0.03), _shade(top, 0.8), 0.2, torso, name="hem")
    elif tstyle == "overhemd":  # overhemd met kraag en knoopjes
        box((0.06, 0.02, 0.48), (0, -0.162 * wide, 0.25), _shade(top, 0.92), 0, torso, name="knoopsluiting")
        for z in (0.1, 0.22, 0.34, 0.45):
            sphere(0.014, (0, -0.173 * wide, z), "#D8D8D8", torso, seg=(6, 4))
        for sx in (1, -1):
            box((0.15, 0.03, 0.09), (sx * 0.075, -0.13 * wide, 0.52), _shade(top, 1.04), 0.2, torso, rot=(20, 0, sx * 28), name="kraag")
    elif tstyle == "kok":  # witte koksbuis: overslag, dubbele rij zwarte knopen en een staande kraag
        box((0.2, 0.02, 0.44), (-0.05, -0.164 * wide, 0.26), _shade(top, 0.96), 0, torso, name="overslag")
        for sx in (1, -1):
            for z in (0.12, 0.24, 0.36):
                sphere(0.022, (sx * 0.075, -0.176 * wide, z), "#2A2A30", torso, seg=(6, 4))
        box((0.42, 0.36 * wide, 0.08), (0, 0, 0.53), _shade(top, 0.94), 0.3, torso, name="kraag")
    elif tstyle == "jas":  # gewatteerde winterjas met rits en hoge kraag
        for z in (0.08, 0.2, 0.32, 0.44):
            box((tw + 0.05, 0.32 * wide + 0.05, 0.08), (0, 0, z), _shade(top, 0.86), 0.5, torso, name="ribbel")
        box((0.02, 0.02, 0.5), (0, -0.19 * wide, 0.26), "#C9CDD2", 0, torso, name="rits")
        box((0.44, 0.38 * wide, 0.13), (0, 0, 0.55), top, 0.4, torso, name="kraag")

    if p.get("powder"):
        rnd = random.Random(12)
        for i in range(26):
            box((0.03, 0.012, 0.03), (rnd.uniform(-0.2, 0.2), -0.165 * wide, rnd.uniform(0.08, 0.5)), "#FFFFFF", 0.2, torso, rot=(0, rnd.uniform(0, 90), 0))

    if p.get("beschermers"):  # drie rugbeschermers over elkaar: rug, buik en achterwerk (ep 25)
        bk = p.get("bescherm_kleur", "#26262B")
        for (yy, zz, h_, d_) in ((-0.3, 0.27, 0.56, 0.24), (0.3, 0.27, 0.56, 0.24), (0.34, -0.1, 0.32, 0.3)):
            box((tw + 0.12, d_, h_), (0, yy, zz), bk, 0.35, torso, name="beschermer")
            n_ = 4 if h_ > 0.4 else 2
            for i in range(n_):  # schildpadplaten
                z_ = zz - h_ / 2 + (i + 0.5) * h_ / n_
                box((tw - 0.04, 0.09, h_ / n_ * 0.78), (0, yy + (d_ / 2 if yy > 0 else -d_ / 2), z_), "#4C4F58", 0.4, torso, name="plaat")
        for z_ in (0.1, 0.4):  # gele riemen
            box((tw + 0.15, 0.7, 0.05), (0, 0, z_), "#F2C230", 0.1, torso, name="riem")

    if p.get("vuurpijl"):  # verkleed als vuurpijl: rode koker, gele banden, lont en stok op de rug (ep 27)
        cyl(0.37, 0.62, (0, 0, 0.2), "#C8202A", torso, seg=14, rough=0.4, name="koker")
        for z_ in (-0.06, 0.4):
            cyl(0.378, 0.07, (0, 0, z_), "#F2C230", torso, seg=14, name="band")
        box((0.07, 0.07, 1.35), (0, 0.42, 0.15), "#D9B88A", 0.1, torso, name="stok")
        cyl(0.018, 0.3, (0.3, 0.3, -0.18), "#EDE6D6", torso, seg=6, rot=(20, 30, 0), name="lont")

    # armen
    if p.get("trui_tekst"):  # tekst op de borst (bv. de naam van de ex op een kersttrui)
        text3d(p["trui_tekst"], p.get("tekst_grootte", 0.16), (0, -0.165 * wide - 0.008, p.get("tekst_z", 0.28)),
               p.get("tekst_kleur", "#FFD34D"), torso, extrude=0.008, emit=p.get("tekst_glow", 0.6), name="truitekst")
    if p.get("glitter"):  # glitters op de trui
        rnd = random.Random(31)
        for i in range(44):
            sphere(0.007, (rnd.uniform(-tw / 2 + 0.03, tw / 2 - 0.03), -0.165 * wide - 0.005, rnd.uniform(0.06, 0.5)),
                   rnd.choice(["#FFD34D", "#FFFFFF", "#C0C6CE"]), torso, emit=4, seg=(5, 3))
    if p.get("ketting"):  # gouden ketting
        for i in range(9):
            a = (i - 4) / 4.0
            sphere(0.02, (a * 0.12, -0.168 * wide, 0.47 - 0.12 * (1 - a * a)), "#E8B92E", torso, seg=(6, 4), rough=0.2, spec=1.0, emit=0.3)

    sleeve_long = tstyle in ("hoodie", "xmas", "cardigan", "suit", "sweater", "overhemd", "jas", "kok")
    hands = {}
    for side, sx in (("L", 1), ("R", -1)):
        fwd, sid, elb = pose[side][:3]
        twist = pose[side][3] if len(pose[side]) > 3 else 0
        sh = empty("shoulder" + side, (sx * (tw / 2 + 0.07), 0, 0.46), parent=torso)
        sh.rotation_mode = "ZYX"
        sh.rotation_euler = (math.radians(-fwd), math.radians(-sx * sid), math.radians(-sx * twist))
        box((0.15, 0.16, 0.27), (0, 0, -0.11), top, 0.25, sh, name="upperarm")
        el = empty("elbow" + side, (0, 0, -0.24), (-elb, 0, 0), sh)
        el.rotation_euler = (math.radians(-elb), 0, 0)
        box((0.14, 0.15, 0.22), (0, 0, -0.1), top if sleeve_long else skin, 0.25, el, name="forearm")
        hand = box((0.15, 0.15, 0.14), (0, 0, -0.25), skin, 0.35, el, name="hand" + side)
        hands[side] = hand
        if p.get("vlekken"):  # viltstiftvlekken op de vingers (ep 30)
            for (vx, vy, vz, vc) in ((0.0, 0.078, -0.03, "#E93C8C"), (0.045, 0.078, 0.03, "#2F7FD0"), (-0.045, 0.078, 0.02, "#F2C230"),
                                     (0.0, -0.078, -0.03, "#E93C8C"), (0.045, -0.078, 0.03, "#3FA66A"), (-0.045, -0.078, 0.02, "#7A4FB8")):
                sphere(0.03, (vx, vy, vz), vc, hand, scale=(1, 0.25, 1), seg=(8, 5), name="vlek")
        if p.get("stokken"):  # skistok in elke hand, langs de onderarm naar beneden
            cyl(0.014, 1.15, (0, 0, -0.5), "#C0C6CE", hand, seg=6, name="skistok")
            cyl(0.06, 0.012, (0, 0, -0.98), "#1A1A1E", hand, seg=8, name="pluim")
    root["hands"] = [hands["L"].name, hands["R"].name]

    # hoofd
    neck = empty("neck", (0, 0, 0.52), parent=torso)
    hr = p.get("head", (0, 0, 0))
    neck.rotation_euler = tuple(math.radians(a) for a in hr)
    head = box((0.64, 0.58, 0.6), (0, 0, 0.3), skin, 0.2, neck, name="head")
    if p.get("nekkraag"):  # witte nekkraag (na een ongeluk)
        cyl(0.27, 0.12, (0, 0, 0.0), "#F4F1EA", neck, seg=12, rough=0.6, name="nekkraag")
    if p.get("pleister"):  # pleister in een kruisje op het voorhoofd
        for a in (35, -35):
            box((0.2, 0.02, 0.06), (0.12, -0.3, 0.5), "#E8C9A0", 0.3, neck, rot=(0, a, 0), name="pleister")
    head_grp = empty("headgrp", (0, 0, 0.3), parent=neck)
    root["head_obj"] = head_grp.name
    face(head_grp, p)
    hair(head_grp, p)
    if p.get("adem"):  # wolkjes adem in de kou
        for (dx, dy, dz, r) in ((0.1, -0.36, -0.16, 0.026), (0.18, -0.43, -0.13, 0.04), (0.28, -0.5, -0.1, 0.055)):
            sphere(r, (dx, dy, dz), "#EEF4FA", head_grp, seg=(8, 6), rough=0.9, emit=0.3)
    return root, hands

def _mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join("%02X" % int(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))

def _shade(h, f):
    h = h.lstrip("#")
    r, g, b = (min(255, int(int(h[i:i + 2], 16) * f)) for i in (0, 2, 4))
    return "#%02X%02X%02X" % (r, g, b)

def face(g, p):
    ex = p.get("expr", "neutral")
    e = dict(EXPR.get(ex, EXPR["neutral"])) if isinstance(ex, str) else dict(ex)
    if isinstance(p.get("expr_mod"), dict):
        e.update(p["expr_mod"])
    fy = -0.292  # voorkant gezicht
    ez = 0.04
    black = "#1A1A22"
    eyes = e.get("eyes", "open")
    look = e.get("look", 0.0)
    if eyes == "side":
        look = look or 0.045
    for side, sx in (("L", 1), ("R", -1)):
        x = sx * 0.135 + look
        kind = eyes
        if eyes == "wink" and side == "L":
            kind = "closed"
        elif eyes == "wink":
            kind = "open"
        if kind in ("open", "side", "wink"):
            sphere(0.055, (x, fy, ez), black, g, scale=(1.0, 0.35, 1.4), seg=(10, 8), rough=0.15, spec=0.8)
            sphere(0.014, (x + 0.018, fy - 0.02, ez + 0.035), "#FFFFFF", g, seg=(6, 4), emit=0.5)
        elif kind == "wide":
            sphere(0.07, (x, fy, ez + 0.01), black, g, scale=(1.0, 0.35, 1.45), seg=(10, 8), rough=0.15, spec=0.8)
            sphere(0.018, (x + 0.022, fy - 0.025, ez + 0.05), "#FFFFFF", g, seg=(6, 4), emit=0.5)
        elif kind == "squint":
            sphere(0.055, (x, fy, ez - 0.01), black, g, scale=(1.05, 0.35, 0.6), seg=(10, 8), rough=0.2)
        elif kind == "half":
            sphere(0.055, (x, fy, ez - 0.012), black, g, scale=(1.0, 0.35, 0.85), seg=(10, 8), rough=0.15)
            box((0.13, 0.03, 0.05), (x, fy - 0.012, ez + 0.035), p["skin"], 0.2, g, name="lid")
        elif kind == "closed":
            curved_bar(0.11, 0.018, 0.02, -0.012, (x, fy - 0.005, ez - 0.01), black, g)
        elif kind == "happy":
            curved_bar(0.11, 0.022, 0.02, -0.035, (x, fy - 0.005, ez + 0.01), black, g)
        elif kind == "squeeze":
            box((0.1, 0.02, 0.02), (x, fy - 0.005, ez + 0.015), black, 0, g, rot=(0, sx * 20, 0))
            box((0.1, 0.02, 0.02), (x, fy - 0.005, ez - 0.015), black, 0, g, rot=(0, -sx * 20, 0))
        if p.get("lashes") and kind in ("open", "side", "wide", "half"):
            box((0.03, 0.015, 0.012), (x + sx * 0.06, fy - 0.004, ez + 0.06), black, 0, g, rot=(0, -sx * 30, 0))

    brows = e.get("brows", "neutral")
    bz = ez + 0.13 + (0.025 if brows == "raised" else 0) - (0.02 if brows in ("flat", "angry") else 0)
    bcol = _shade(p["hair"], 0.6) if p.get("hair_style") != "bald" else _shade(p.get("mustache") or p["hair"], 0.8)
    for side, sx in (("L", 1), ("R", -1)):
        ang = 0
        if brows == "angry":
            ang = -sx * 22
        elif brows == "worried":
            ang = sx * 18
        elif brows == "smug":
            ang = sx * 12 if side == "L" else 0
        z = bz + (0.03 if (brows == "smug" and side == "L") else 0)
        box((0.15, 0.03, 0.035), (sx * 0.135, fy - 0.002, z), bcol, 0.2, g, rot=(0, ang, 0), name="brow")

    # neus
    box((0.085, 0.07, 0.1), (0, fy - 0.03, ez - 0.075), _shade(p["skin"], 0.93), 0.35, g, name="nose")
    if p.get("mustache"):
        box((0.26, 0.06, 0.07), (0, fy - 0.03, ez - 0.15), p["mustache"], 0.4, g, name="mustache")
        box((0.07, 0.05, 0.09), (0.13, fy - 0.02, ez - 0.18), p["mustache"], 0.4, g, rot=(0, -20, 0))
        box((0.07, 0.05, 0.09), (-0.13, fy - 0.02, ez - 0.18), p["mustache"], 0.4, g, rot=(0, 20, 0))

    mz = ez - 0.19 - (0.02 if p.get("mustache") else 0)
    mouth = e.get("mouth", "line")
    dark = "#3A1F24"
    if mouth == "line":
        box((0.12, 0.02, 0.022), (0, fy, mz), dark, 0, g)
    elif mouth == "smile":
        curved_bar(0.16, 0.024, 0.02, 0.03, (0, fy, mz - 0.01), dark, g)
    elif mouth == "smirk":
        curved_bar(0.12, 0.022, 0.02, 0.02, (0.03, fy, mz), dark, g, rot=(0, -12, 0))
    elif mouth == "frown":
        curved_bar(0.14, 0.024, 0.02, -0.03, (0, fy, mz + 0.01), dark, g)
    elif mouth == "o":
        sphere(0.04, (0, fy + 0.005, mz - 0.01), dark, g, scale=(0.9, 0.35, 1.15), seg=(10, 8))
    elif mouth == "shout":
        sphere(0.075, (0, fy + 0.01, mz - 0.02), dark, g, scale=(1.0, 0.35, 0.85), seg=(10, 8))
        sphere(0.04, (0, fy - 0.006, mz - 0.05), "#D2555E", g, scale=(1.0, 0.3, 0.5), seg=(8, 6))
        box((0.1, 0.02, 0.022), (0, fy - 0.008, mz + 0.03), "#FAFAFA", 0, g)
    elif mouth == "grin":
        sphere(0.07, (0, fy + 0.008, mz), dark, g, scale=(1.0, 0.33, 0.55), seg=(10, 8))
        box((0.11, 0.02, 0.022), (0, fy - 0.01, mz + 0.012), "#FAFAFA", 0, g)
    elif mouth == "wavy":
        for i in range(4):
            box((0.055, 0.02, 0.022), (-0.075 + i * 0.05, fy, mz + (0.008 if i % 2 else -0.008)), dark, 0, g,
                rot=(0, 32 if i % 2 else -32, 0))
        # bolle wangen
        for sx in (1, -1):
            sphere(0.06, (sx * 0.17, fy + 0.03, mz + 0.03), p["skin"], g, scale=(1, 0.6, 0.9), seg=(8, 6))
    elif mouth == "grimace":
        box((0.18, 0.03, 0.06), (0, fy, mz), dark, 0.2, g)
        box((0.16, 0.03, 0.042), (0, fy - 0.008, mz), "#FAFAFA", 0.1, g)
        for x in (-0.04, 0.0, 0.04):
            box((0.006, 0.034, 0.042), (x, fy - 0.01, mz), "#BDBDBD", 0, g)

    if p.get("powder"):
        rnd = random.Random(13)
        for i in range(14):
            box((0.025, 0.01, 0.025), (rnd.uniform(-0.15, 0.15), fy - 0.004, mz + rnd.uniform(-0.07, 0.05)), "#FFFFFF", 0.2, g, rot=(0, rnd.uniform(0, 90), 0))
    if e.get("bags"):
        for sx in (1, -1):
            box((0.1, 0.012, 0.025), (sx * 0.135, fy - 0.002, ez - 0.085), "#8E6E8A", 0, g, name="bag")
    if e.get("sweat"):
        sphere(0.03, (0.27, fy + 0.04, ez + 0.14), "#7FD3FF", g, scale=(0.8, 0.6, 1.4), seg=(8, 6), rough=0.05, spec=1.0)
    if e.get("tranen"):  # huilen: een straaltje onder elk oog
        for sx in (1, -1):
            box((0.035, 0.012, 0.16), (sx * 0.14, fy - 0.004, ez - 0.13), "#7FD3FF", 0.3, g, rough=0.05, spec=1.0, name="traan")
            sphere(0.026, (sx * 0.14, fy - 0.01, ez - 0.22), "#7FD3FF", g, seg=(6, 4), rough=0.05, spec=1.0)
    if e.get("blush"):
        for sx in (1, -1):
            cyl(0.045, 0.01, (sx * 0.2, fy - 0.001, ez - 0.07), "#F28A8A", g, rot=(90, 0, 0), seg=10)
    if e.get("vein"):
        for a in (0, 90):
            box((0.07, 0.02, 0.018), (0.2, fy - 0.003, ez + 0.2), "#D83A3A", 0, g, rot=(0, a + 45, 0))

    if p.get("glasses"):
        gc = p["glasses"]
        for sx in (1, -1):
            for (w, h, dx, dz) in ((0.2, 0.02, 0, 0.075), (0.2, 0.02, 0, -0.065), (0.02, 0.15, 0.09, 0), (0.02, 0.15, -0.09, 0)):
                box((w, 0.02, h), (sx * 0.135 + dx, fy - 0.035, ez + dz), gc, 0, g, name="glasses")
        box((0.08, 0.02, 0.02), (0, fy - 0.035, ez + 0.05), gc, 0, g)
        if p.get("shades"):  # zonnebril: donkere glazen in het montuur
            for sx in (1, -1):
                box((0.17, 0.012, 0.12), (sx * 0.135, fy - 0.032, ez + 0.005), p.get("shades") if isinstance(p.get("shades"), str) else "#121418",
                    0, g, name="shades", rough=0.12)
    if p.get("slimme_bril"):  # dikke zwarte camerabril; lampje: wit, of rood met slimme_bril: live (ep 29)
        live = p["slimme_bril"] == "live"
        for sx in (1, -1):
            box((0.25, 0.03, 0.19), (sx * 0.145, fy - 0.05, ez + 0.005), "#0E0E12", 0.25, g, name="montuur")
            box((0.19, 0.012, 0.13), (sx * 0.145, fy - 0.068, ez + 0.005), "#2E6F9E", 0.2, g, name="glas", rough=0.1, emit=0.5)
            box((0.03, 0.4, 0.05), (sx * 0.335, fy + 0.15, ez + 0.05), "#0E0E12", 0, g, name="poot")
            sphere(0.036 if live and sx > 0 else 0.018, (sx * 0.25, fy - 0.072, ez + 0.075),
                   "#FF0808" if live else "#E8F4FF", g, emit=2.5 if live else 6, seg=(8, 6))
        box((0.07, 0.03, 0.035), (0, fy - 0.05, ez + 0.05), "#0E0E12", 0, g, name="brug")
    if p.get("hearing_aid"):
        cyl(0.03, 0.03, (0.33, 0.02, -0.02), "#E8B9A0", g, rot=(0, 90, 0), seg=8)

def hair(g, p):
    style = p.get("hair_style", "short")
    c = p["hair"]
    top = 0.3
    if style in ("short", "messy", "side", "ponytail", "bun", "bob", "kuif", "stekels"):
        box((0.68, 0.62, 0.14), (0, 0.0, top + 0.02), c, 0.3, g, name="hairtop")
        box((0.68, 0.14, 0.42), (0, 0.25, 0.1), c, 0.3, g, name="hairback")
        box((0.08, 0.5, 0.2), (0.32, 0.04, 0.17), c, 0.3, g, name="hairside")
        box((0.08, 0.5, 0.2), (-0.32, 0.04, 0.17), c, 0.3, g, name="hairside")
    if style in ("short", "messy", "side"):
        box((0.68, 0.12, 0.12), (0, -0.26, top - 0.03), c, 0.3, g, name="fringe")
    if style == "messy":
        for (x, z, r) in ((-0.18, 0.4, 25), (0.05, 0.42, -15), (0.22, 0.38, 35)):
            box((0.18, 0.2, 0.12), (x, -0.08, z), c, 0.3, g, rot=(0, r, 10))
        box((0.22, 0.1, 0.1), (0.2, -0.29, top - 0.06), c, 0.3, g, rot=(0, -20, 0))
    if style == "side":
        box((0.4, 0.14, 0.1), (0.12, -0.27, top - 0.02), c, 0.3, g, rot=(0, -10, 0))
    if style == "ponytail":
        box((0.68, 0.1, 0.1), (0, -0.27, top - 0.02), c, 0.3, g, name="fringe")
        box((0.12, 0.1, 0.3), (0.29, -0.25, 0.12), c, 0.3, g)
        box((0.12, 0.1, 0.3), (-0.29, -0.25, 0.12), c, 0.3, g)
        box((0.16, 0.16, 0.42), (0, 0.38, 0.05), c, 0.3, g, rot=(-20, 0, 0))
        cyl(0.06, 0.05, (0, 0.33, 0.27), "#2E2E2E", g, rot=(70, 0, 0), seg=8)
    if style == "bob":
        box((0.7, 0.12, 0.12), (0, -0.27, top - 0.02), c, 0.3, g, rot=(0, 3, 0))
        for sx in (1, -1):
            box((0.12, 0.6, 0.55), (sx * 0.35, 0.02, 0.0), c, 0.3, g)
    if style == "bun":
        box((0.66, 0.1, 0.1), (0, -0.27, top - 0.02), c, 0.3, g)
        sphere(0.15, (0, 0.12, top + 0.15), c, g, seg=(8, 6))
    if style == "kuif":  # hoge, geföhnde kuif die over het voorhoofd zwiept (karikatuur)
        box((0.72, 0.66, 0.2), (0, 0.02, top + 0.06), c, 0.4, g, name="kuif")
        box((0.74, 0.24, 0.2), (0.03, -0.27, top + 0.07), c, 0.45, g, rot=(-14, 0, -6), name="kuifvoor")
        box((0.52, 0.2, 0.12), (0.12, -0.37, top - 0.01), c, 0.45, g, rot=(-32, 0, -10), name="krul")
        box((0.3, 0.6, 0.16), (-0.24, 0.0, top + 0.17), _shade(c, 1.06), 0.45, g, rot=(0, 14, 0), name="zwiep")
    if style == "stekels":  # kort stekelhaar met gel (karikatuur van de boze chef)
        rnd = random.Random(7)
        for i in range(9):
            x, y = -0.24 + (i % 3) * 0.24, -0.2 + (i // 3) * 0.2
            box((0.15, 0.15, 0.2), (x, y, top + 0.1), c, 0.15, g, rot=(rnd.uniform(-18, 18), rnd.uniform(-18, 18), 45), name="stekel")
    if style == "bald":
        for sx in (1, -1):
            box((0.08, 0.42, 0.2), (sx * 0.33, 0.1, 0.05), c, 0.3, g)
        box((0.68, 0.1, 0.2), (0, 0.29, 0.05), c, 0.3, g)
    hat = p.get("hat")
    if hat == "santa":
        cyl(0.36, 0.1, (0, 0, top + 0.08), "#F5F5F5", g, seg=10)
        cyl(0.33, 0.42, (0, 0.04, top + 0.33), "#C8202A", g, r2=0.03, rot=(-18, 0, 0), seg=10)
        sphere(0.07, (0, 0.13, top + 0.54), "#F5F5F5", g, seg=(8, 6))
    elif hat == "cap":
        hc = p.get("hat_color", "#C8202A")
        cyl(0.35, 0.18, (0, 0.02, top + 0.1), hc, g, seg=12)
        sphere(0.35, (0, 0.02, top + 0.18), hc, g, scale=(1, 1, 0.35), seg=(12, 6))
        box((0.44, 0.3, 0.035), (0, -0.4, top + 0.05), _shade(hc, 0.8), 0.3, g, rot=(-8, 0, 0))
    elif hat == "party":
        cyl(0.17, 0.36, (0.1, 0, top + 0.26), "#E8459A", g, r2=0.0, rot=(0, -15, 0), seg=10)
    elif hat == "muts":  # wintermuts met omslag en pompon
        hc = p.get("hat_color", "#2F7FD0")
        box((0.74, 0.68, 0.28), (0, 0.01, top + 0.04), hc, 0.35, g, name="muts")
        box((0.76, 0.7, 0.1), (0, 0.01, top - 0.08), _shade(hc, 0.82), 0.3, g, name="omslag")
        sphere(0.11, (0, 0.01, top + 0.22), p.get("pompon", "#F4F4F4"), g, seg=(8, 6))
    elif hat == "helm":  # ski-/snowboardhelm
        hc = p.get("hat_color", "#2A2A30")
        box((0.78, 0.74, 0.34), (0, 0.02, top + 0.08), hc, 0.55, g, name="helm")
        for sx in (1, -1):
            box((0.1, 0.4, 0.36), (sx * 0.36, 0.04, 0.06), hc, 0.4, g, name="oorstuk")
            box((0.07, 0.3, 0.03), (sx * 0.15, 0.02, top + 0.255), _shade(hc, 0.6), 0.2, g, name="gleuf")
    elif hat == "raket":  # gele punt van een vuurpijl (ep 27)
        cyl(0.4, 0.1, (0, 0.01, top + 0.02), "#C8202A", g, seg=12)
        cyl(0.38, 0.62, (0, 0.01, top + 0.36), "#F2C230", g, r2=0.0, seg=12)
    elif hat == "politie":  # donkerblauwe pet met klep en embleem
        cyl(0.35, 0.14, (0, 0.02, top + 0.06), "#16233F", g, seg=14)
        cyl(0.37, 0.1, (0, 0.02, top + 0.18), "#1D2F55", g, r2=0.43, seg=14)
        box((0.46, 0.24, 0.035), (0, -0.38, top + 0.0), "#0C0F18", 0.3, g, rot=(-10, 0, 0))
        sphere(0.055, (0, -0.34, top + 0.12), "#E8C24A", g, scale=(1, 0.5, 1.2), seg=(8, 6))
    elif hat == "bivak":  # bivakmuts: alleen het gezicht is vrij (gebruik hair_style: geen)
        z_ = "#1B1B20"
        box((0.72, 0.66, 0.2), (0, 0, 0.33), z_, 0.35, g, name="bivak")
        box((0.72, 0.12, 0.64), (0, 0.27, 0.02), z_, 0.2, g, name="bivak")
        for sx in (1, -1):
            box((0.09, 0.64, 0.64), (sx * 0.325, 0, 0.02), z_, 0.2, g, name="bivak")
            box((0.1, 0.06, 0.5), (sx * 0.29, -0.3, 0.02), z_, 0.2, g, name="bivak")
        box((0.7, 0.07, 0.1), (0, -0.3, -0.27), z_, 0.2, g, name="bivak")
    if p.get("hoofdlamp"):  # hoofdlamp met band, felle lamp op het voorhoofd (ep 31)
        box((0.72, 0.67, 0.07), (0, 0.0, 0.2), "#E8792B", 0.2, g, name="lampband")
        cyl(0.1, 0.1, (0, -0.37, 0.2), "#26262B", g, rot=(90, 0, 0), seg=12)
        cyl(0.08, 0.02, (0, -0.425, 0.2), "#FFF6D8", g, rot=(90, 0, 0), seg=12, emit=9)
    if p.get("skibril"):  # skibril op het voorhoofd
        box((0.77, 0.71, 0.06), (0, 0.01, top + 0.0), "#1A1A1E", 0.2, g, name="bandje")
        box((0.56, 0.05, 0.2), (0, -0.36, top + 0.01), "#F4F4F4", 0.3, g, name="brilrand")
        box((0.48, 0.05, 0.14), (0, -0.375, top + 0.01), p.get("skibril") if isinstance(p.get("skibril"), str) else "#F28C28",
            0.2, g, name="glas", rough=0.08, emit=0.4)

def dog(spec, loc=(0, 0, 0), rot=0.0):
    c = spec.get("color", "#B07A45")
    root = empty("dog", loc, (0, 0, rot), scale=spec.get("scale", 1.0))
    root["head_center"] = (0, -0.42, 0.66)
    box((0.34, 0.62, 0.3), (0, 0, 0.42), c, 0.3, root, name="body")
    for x in (0.11, -0.11):
        for y in (0.2, -0.2):
            box((0.1, 0.1, 0.3), (x, y, 0.15), c, 0.3, root)
            box((0.11, 0.13, 0.05), (x, y - 0.02, 0.02), "#F2EDE4", 0.3, root)
    box((0.08, 0.08, 0.28), (0, 0.33, 0.62), c, 0.3, root, rot=(-35, 0, 0))
    h = empty("dhead", (0, -0.38, 0.68), (spec.get("tilt", 0), 0, 0), root)
    box((0.34, 0.32, 0.3), (0, 0, 0), c, 0.25, h, name="dhead")
    box((0.2, 0.16, 0.14), (0, -0.21, -0.07), "#F2EDE4", 0.3, h, name="snout")
    box((0.08, 0.05, 0.06), (0, -0.295, -0.03), "#1A1A1A", 0.3, h)
    for sx in (1, -1):
        box((0.08, 0.12, 0.22), (sx * 0.2, 0.0, 0.02), _shade(c, 0.7), 0.3, h, rot=(0, -sx * 15, 0))
        ek = spec.get("eyes", "open")
        if ek == "squint":
            sphere(0.035, (sx * 0.08, -0.163, 0.05), "#1A1A22", h, scale=(1.2, 0.4, 0.5), rough=0.2)
            box((0.09, 0.02, 0.02), (sx * 0.08, -0.165, 0.1 + (0.02 if sx > 0 else 0)), "#5A3A20", 0, h, rot=(0, -sx * 10, 0))
        else:
            sphere(0.035, (sx * 0.08, -0.163, 0.05), "#1A1A22", h, scale=(1, 0.4, 1.2), rough=0.15, spec=0.8)
            sphere(0.01, (sx * 0.08 + 0.012, -0.178, 0.07), "#FFFFFF", h, emit=0.5)
    if spec.get("mouth") == "tongue":
        box((0.07, 0.05, 0.1), (0.02, -0.27, -0.16), "#E0606A", 0.3, h)
    if spec.get("trui"):  # kersttruitje (kleur), met witte band en glitters
        tc = spec["trui"]
        box((0.38, 0.5, 0.33), (0, -0.02, 0.43), tc, 0.3, root, name="truitje")
        box((0.39, 0.12, 0.34), (0, -0.04, 0.43), "#F2F2F2", 0.3, root, name="truiband")
        rnd = random.Random(8)
        for i in range(18):
            sphere(0.008, (rnd.choice((-1, 1)) * 0.195, rnd.uniform(-0.25, 0.2), rnd.uniform(0.3, 0.58)),
                   rnd.choice(["#FFD34D", "#FFFFFF"]), root, emit=4, seg=(5, 3))
    return root

# ---------------------------------------------------------------- props

def _poot(parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Kalkoenpoot: bout met een wit botje dat naar +x wijst."""
    e = empty("poot", loc, rot, parent)
    sphere(0.1, (0, 0, 0), "#A65A24", e, scale=(1.35, 0.85, 0.85), seg=(10, 8), rough=0.3, spec=0.8)
    cyl(0.024, 0.16, (0.18, 0, 0), "#F2EBDD", e, seg=8, rot=(0, 90, 0))
    for dy in (0.022, -0.022):
        sphere(0.03, (0.27, dy, 0), "#F2EBDD", e, seg=(6, 4))
    return e

def _hart(parent, loc, r, rot=(0, 0, 0), color="#E0283A"):
    """Hartje in het lokale xy-vlak (rot (90, 0, 0) = kijkt naar -y)."""
    e = empty("hart", loc, rot, parent)
    for sx in (1, -1):
        sphere(r * 0.55, (sx * r * 0.42, r * 0.3, 0), color, e, scale=(1, 1, 0.35), seg=(10, 6), rough=0.3, emit=0.3)
    box((r * 1.05, r * 1.05, r * 0.38), (0, -r * 0.22, 0), color, 0.2, e, rot=(0, 0, 45), rough=0.3, emit=0.3)
    return e

def _blik(parent, loc, c):
    """Conservenblik van 0.24 hoog met etiket."""
    x, y, z = loc
    cyl(0.095, 0.24, (x, y, z + 0.12), "#C4C8CE", parent, seg=14, rough=0.25, spec=0.8)
    cyl(0.0975, 0.17, (x, y, z + 0.12), c, parent, seg=14, rough=0.5)
    cyl(0.099, 0.045, (x, y, z + 0.12), "#FFF6E0", parent, seg=14, rough=0.5)


def prop(kind, q, parent=None):
    """Bouw een prop; geeft root-object terug. q = parameters uit het script."""
    root = empty("prop_" + kind, parent=parent)
    k = kind
    if k == "wine":
        cyl(0.08, 0.36, (0, 0, 0.18), q.get("color", "#1F4D2B"), root, seg=12, rough=0.15, spec=0.9)
        cyl(0.08, 0.08, (0, 0, 0.4), q.get("color", "#1F4D2B"), root, r2=0.03, seg=12, rough=0.15, spec=0.9)
        cyl(0.03, 0.16, (0, 0, 0.51), q.get("color", "#1F4D2B"), root, seg=10, rough=0.15, spec=0.9)
        cyl(0.034, 0.06, (0, 0, 0.6), "#7A1E2A", root, seg=10)
        box((0.15, 0.03, 0.16), (0, -0.07, 0.2), "#EFE6CF", 0.1, root, name="label")
        text3d(q.get("label", "VINO"), 0.06, (0, -0.088, 0.22), "#7A1E2A", root)
        if q.get("price"):
            box((0.17, 0.03, 0.08), (0.0, -0.082, 0.075), "#FFD21F", 0.2, root, name="sticker")
            text3d(q["price"], 0.065, (0, -0.1, 0.075), "#C21818", root)
    elif k == "beer":
        cyl(0.055, 0.24, (0, 0, 0.12), "#5A2E0E", root, seg=10, rough=0.15, spec=0.9)
        cyl(0.055, 0.06, (0, 0, 0.27), "#5A2E0E", root, r2=0.025, seg=10, rough=0.15)
        cyl(0.025, 0.08, (0, 0, 0.33), "#5A2E0E", root, seg=8, rough=0.15)
        box((0.09, 0.02, 0.09), (0, -0.052, 0.12), "#E8D8A0", 0.1, root)
    elif k == "table":
        w, d, th = q.get("w", 2.2), q.get("d", 1.0), q.get("h", 0.75)  # h: hoogte (salontafel ~0.42)
        box((w, d, 0.06), (0, 0, th), q.get("color", "#7A4B2C"), 0.2, root, name="tabletop")
        if q.get("cloth", True):
            box((w + 0.06, d + 0.06, 0.03), (0, 0, th + 0.04), q.get("cloth_color", "#F4F1EA"), 0.1, root)
            box((w * 0.9, 0.3, 0.032), (0, 0, th + 0.045), "#B7262E", 0.1, root, name="runner")
        for x in (w / 2 - 0.1, -w / 2 + 0.1):
            for y in (d / 2 - 0.1, -d / 2 + 0.1):
                box((0.08, 0.08, th - 0.03), (x, y, (th - 0.03) / 2), q.get("color", "#7A4B2C"), 0.2, root)
    elif k == "plate":
        cyl(0.17, 0.02, (0, 0, 0.01), "#FAFAFA", root, seg=14, rough=0.2)
        cyl(0.12, 0.022, (0, 0, 0.012), "#EDEDED", root, seg=14, rough=0.2)
    elif k == "candle":
        cyl(0.035, 0.22, (0, 0, 0.11), q.get("color", "#E8E0C8"), root, seg=8)
        sphere(0.025, (0, 0, 0.25), "#FFB347", root, scale=(0.8, 0.8, 1.5), emit=12, seg=(6, 4))
    elif k == "gourmet":
        # rechthoekig gourmetstel: grillplaat op poten, pannetjes eronder, eten erop
        box((1.0, 0.5, 0.07), (0, 0, 0.035), "#26262B", 0.2, root)
        for x in (0.45, -0.45):
            for y in (0.2, -0.2):
                box((0.04, 0.04, 0.16), (x, y, 0.14), "#1C1C1F", 0.2, root)
        box((0.98, 0.48, 0.035), (0, 0, 0.235), "#55555C", 0.2, root, rough=0.35)
        handle_cols = ["#D6262E", "#F2C230", "#3C7DD9", "#2E9E5B", "#E8792B", "#9B59B6"]
        for i in range(q.get("pans", 6)):
            side = 1 if i % 2 == 0 else -1
            x = (i // 2 - 1) * 0.3
            pr = empty("pan", (x, side * 0.12, 0.1), (0, 0, 90 * side), root)
            box((0.2, 0.16, 0.035), (0, 0, 0), "#1E1E1E", 0.2, pr)
            box((0.26, 0.04, 0.03), (0.2, 0, 0.0), handle_cols[i % len(handle_cols)], 0.3, pr)
        rnd = random.Random(9)
        for i in range(q.get("food", 9)):
            x, y = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.17, 0.17)
            kind = rnd.choice(["meat", "meat", "mush", "onion"])
            if kind == "meat":
                box((0.09, 0.07, 0.03), (x, y, 0.268), rnd.choice(["#8A2E22", "#A0462F", "#B86A5A"]), 0.5, root, rot=(0, 0, rnd.uniform(0, 90)))
            elif kind == "mush":
                sphere(0.035, (x, y, 0.27), "#E8DCC8", root, scale=(1, 1, 0.6))
            else:
                box((0.05, 0.05, 0.02), (x, y, 0.263), "#F2EFD8", 0.5, root)
    elif k == "pan":
        box((0.13, 0.1, 0.025), (0, 0, 0.0125), "#1E1E1E", 0.2, root)
        box((0.2, 0.03, 0.02), (0.16, 0, 0.012), "#1E1E1E", 0.2, root)
    elif k == "steak":
        box((0.32, 0.22, 0.06), (0, 0, 0.03), q.get("color", "#8A2E22"), 0.5, root, rot=(0, 0, 8))
        box((0.06, 0.22, 0.065), (0.12, 0, 0.032), "#E9D6C4", 0.5, root, rot=(0, 0, 8))
        if q.get("eyes"):
            for x in (-0.07, 0.02):
                sphere(0.04, (x, -0.03, 0.07), "#FFFFFF", root, scale=(1, 1, 0.8), seg=(10, 8), rough=0.2)
                sphere(0.018, (x + 0.004, -0.06, 0.08), "#111111", root, seg=(8, 6), rough=0.1, spec=0.8)
    elif k == "smoke_alarm":
        cyl(0.18, 0.06, (0, 0, 0), "#F2F2F2", root, seg=14, rot=(90, 0, 0))
        cyl(0.13, 0.03, (0, -0.04, 0), "#E2E2E2", root, seg=14, rot=(90, 0, 0))
        sphere(0.025, (0.08, -0.06, 0.06), "#FF2020", root, emit=25 if q.get("on", True) else 0)
    elif k == "smoke":
        rnd = random.Random(q.get("seed", 3))
        for i in range(q.get("n", 9)):
            r = rnd.uniform(0.12, 0.3) * q.get("size", 1)
            sphere(r, (rnd.uniform(-0.5, 0.5) * q.get("size", 1), rnd.uniform(-0.2, 0.2), rnd.uniform(0, 0.6) * q.get("size", 1)),
                   q.get("color", "#9EA0A6"), root, seg=(8, 6), rough=0.9)
    elif k == "gift":
        c = q.get("color", "#2F7D4F")
        box((0.4, 0.4, 0.3), (0, 0, 0.15), c, 0.1, root)
        box((0.42, 0.08, 0.31), (0, 0, 0.15), q.get("ribbon", "#D9B23A"), 0.1, root)
        box((0.08, 0.42, 0.31), (0, 0, 0.15), q.get("ribbon", "#D9B23A"), 0.1, root)
        for a in (35, -35):
            box((0.16, 0.06, 0.08), (0, 0, 0.33), q.get("ribbon", "#D9B23A"), 0.3, root, rot=(0, a, 0))
    elif k == "sock":
        c1, c2 = q.get("color", "#C8202A"), q.get("stripe", "#F5F5F5")
        box((0.14, 0.1, 0.34), (0, 0, 0.17), c1, 0.3, root)
        box((0.14, 0.1, 0.05), (0, 0, 0.32), c2, 0.3, root)
        box((0.145, 0.105, 0.04), (0, 0, 0.2), c2, 0.3, root)
        box((0.145, 0.105, 0.04), (0, 0, 0.12), c2, 0.3, root)
        box((0.14, 0.24, 0.1), (0, -0.08, 0.0), c1, 0.3, root)
        box((0.145, 0.07, 0.105), (0, -0.17, 0.0), q.get("toe", "#2E7D4F"), 0.3, root)
    elif k == "drawer":
        c = q.get("color", "#D6B48C")
        box((1.0, 0.7, 0.06), (0, 0, 0.0), c, 0.1, root)
        for (sx, sy, lx, ly) in ((1.0, 0.06, 0, -0.35), (1.0, 0.06, 0, 0.35), (0.06, 0.7, -0.5, 0), (0.06, 0.7, 0.5, 0)):
            box((sx, sy, 0.3), (lx, ly, 0.15), c, 0.1, root)
        box((1.06, 0.08, 0.36), (0, -0.4, 0.15), _shade(c, 0.9), 0.1, root)
        box((0.2, 0.05, 0.05), (0, -0.46, 0.17), "#7A5A3A", 0.3, root)
        rnd = random.Random(7)
        for i in range(q.get("n", 14)):
            s = empty("s", (rnd.uniform(-0.38, 0.38), rnd.uniform(-0.25, 0.25), 0.06 + 0.05 * (i % 3)), (90, rnd.uniform(-15, 15), rnd.uniform(0, 360)), root, scale=0.85)
            prop("sock", {}, s)
    elif k == "clock":
        box((0.9, 0.35, 0.42), (0, 0, 0.21), "#2A2422", 0.15, root)
        box((0.8, 0.02, 0.3), (0, -0.17, 0.22), "#120A0A", 0.05, root)
        text3d(q.get("time", "19:30"), 0.26, (0, -0.185, 0.22), "#FF3B30", root, emit=6)
    elif k == "tree":  # kerstboom; versiering: false = kale boom (verkoop), color, glans: true = plastic
        s = q.get("size", 1.0)
        cyl(0.06 * s, 0.25 * s, (0, 0, 0.12 * s), "#5A3A22", root, seg=8)
        gl = q.get("glans", False)
        br = q.get("breed", 1.0)  # < 1 = smaller (ingepakt in een net)
        for i, (r, z) in enumerate(((0.55, 0.45), (0.45, 0.85), (0.33, 1.2), (0.2, 1.5))):
            cyl(r * s * br, 0.55 * s, (0, 0, z * s), q.get("color", "#1F6B3A"), root, r2=0.02, seg=9,
                rough=0.12 if gl else 0.5, spec=0.9 if gl else 0.3)
        if q.get("net"):  # verkoopnet: witte banden om de boom
            for z in (0.5, 0.9, 1.25):
                cyl((0.5 - (z - 0.5) * 0.35) * s * br, 0.025 * s, (0, 0, z * s), "#E8E8E8", root, seg=9)
        if q.get("versiering", True):
            rnd = random.Random(2)
            for i in range(18):
                z = rnd.uniform(0.3, 1.5)
                r = (0.55 - (z - 0.3) * 0.33) * s
                a = rnd.uniform(0, math.tau)
                sphere(0.045 * s, (math.cos(a) * r * 0.8, math.sin(a) * r * 0.8, z * s), rnd.choice(["#D6262E", "#F2C230", "#3C7DD9", "#F5F5F5"]), root, rough=0.15, spec=0.9, emit=1.5 if i % 3 == 0 else 0)
            sphere(0.09 * s, (0, 0, 1.82 * s), "#FFD34D", root, emit=8, seg=(6, 4))
    elif k == "lights":
        n = q.get("n", 14); w = q.get("w", 3.0)
        rnd = random.Random(5)
        for i in range(n):
            x = -w / 2 + w * i / (n - 1)
            z = -0.12 * math.sin(math.pi * (i % 5) / 4)
            sphere(0.035, (x, 0, z), rnd.choice(["#FFB347", "#FF5A5A", "#5AD1FF", "#9BFF7A", "#FFE066"]), root, emit=18, seg=(6, 4))
    elif k == "chair":
        c = q.get("color", "#6B4228")
        box((0.48, 0.46, 0.06), (0, 0, 0.45), c, 0.2, root)
        box((0.48, 0.06, 0.55), (0, 0.22, 0.75), c, 0.2, root)
        for x in (0.2, -0.2):
            for y in (0.19, -0.19):
                box((0.05, 0.05, 0.45), (x, y, 0.22), c, 0.2, root)
    elif k == "can":  # blikje energiedrank (eigen ontwerp, geen merk)
        cyl(0.034, 0.125, (0, 0, 0.0625), q.get("color", "#1E1E2A"), root, seg=16, rough=0.25, spec=0.8)
        cyl(0.0345, 0.045, (0, 0, 0.07), q.get("band", "#7CFC3A"), root, seg=16, rough=0.3, emit=q.get("glow", 0.6))
        cyl(0.031, 0.006, (0, 0, 0.128), "#C0C4CC", root, seg=16, rough=0.2, spec=0.9)
        if q.get("crushed"):
            root.scale = (1.15, 0.7, 0.75)
    elif k == "book":
        c = q.get("color", "#2F6BB0")
        w, d, t = q.get("size", (0.22, 0.3, 0.05))
        if q.get("open"):
            for sx in (-1, 1):
                box((w, d, 0.012), (sx * w / 2, 0, 0.006), c, 0.05, root)
                box((w * 0.94, d * 0.94, 0.022), (sx * w * 0.49, 0, 0.022), "#F4F1E8", 0.1, root)
                for i in range(7):
                    box((w * 0.7, 0.007, 0.002), (sx * w * 0.49, -d * 0.36 + i * d * 0.12, 0.034), "#9A9A9A", 0, root)
        else:
            box((w, d, t), (0, 0, t / 2), c, 0.1, root)
            box((0.012, d * 0.94, t * 0.8), (w / 2 + 0.002, 0, t / 2), "#F4F1E8", 0, root)
            if q.get("title"):
                text3d(q["title"], q.get("title_size", 0.035), (0, 0, t + 0.002), q.get("ink", "#FFFFFF"), root, rot=(0, 0, 0))
    elif k == "phone":
        box((0.12, 0.02, 0.24), (0, 0, 0), "#1C1C20", 0.2, root)
        box((0.105, 0.005, 0.215), (0, -0.011, 0), q.get("screen", "#58C8FF"), 0.1, root, emit=q.get("glow", 3))
    elif k == "door":
        c = q.get("color", "#2D4F7A")
        box((1.1, 0.12, 2.3), (0, 0, 1.15), "#F0EDE6", 0.05, root, name="frame")
        dp = empty("doorpivot", (-0.48, -0.06, 0), (0, 0, -q.get("open", 0)), root)
        box((0.96, 0.08, 2.15), (0.48, -0.02, 1.09), c, 0.05, dp, name="door")
        sphere(0.04, (0.85, -0.09, 1.05), "#D8B54A", dp, rough=0.2, spec=1, seg=(8, 6))
        if q.get("letterbox"):
            box((0.36, 0.04, 0.1), (0.48, -0.075, 0.95), "#C9A24A", 0.3, dp, rough=0.25)
            box((0.3, 0.05, 0.03), (0.48, -0.08, 0.95), "#1A1A1A", 0, dp)
        if q.get("number"):
            text3d(str(q["number"]), 0.14, (0.48, -0.075, 1.45), "#D8B54A", dp)
        if q.get("wreath", False):
            ring = empty("wreath", (0.48, -0.08, 1.6), (90, 0, 0), dp)
            for i in range(14):
                a = i / 14 * math.tau
                sphere(0.07, (math.cos(a) * 0.2, math.sin(a) * 0.2, 0), "#1F6B3A", ring, seg=(6, 4))
            box((0.12, 0.06, 0.08), (0.48, -0.14, 1.42), "#C8202A", 0.3, dp)
        if q.get("glow_inside", True) and q.get("open", 0) > 0:  # glow_color: bv. donkerblauw = buiten, nacht
            box((1.0, 0.02, 2.2), (0, 0.08, 1.1), q.get("glow_color", "#FFD9A0"), 0, root, emit=q.get("glow_emit", 3.5))
    elif k == "hand":
        big_hand(root, q)
    elif k == "couch":
        c = q.get("color", "#4E6E8E")
        box((2.0, 0.9, 0.45), (0, 0, 0.225), c, 0.2, root)
        box((2.0, 0.25, 0.6), (0, 0.33, 0.6), c, 0.25, root)
        for x in (0.92, -0.92):
            box((0.25, 0.9, 0.35), (x, 0, 0.55), c, 0.3, root)
    elif k == "bed":
        c = q.get("color", "#6B4A32")
        box((1.6, 2.1, 0.35), (0, 0, 0.18), c, 0.1, root)
        box((1.55, 2.0, 0.18), (0, 0, 0.44), "#F4F4F4", 0.3, root)
        box((1.6, 0.12, 1.0), (0, 1.02, 0.5), c, 0.1, root)
        box((1.5, 1.3, 0.12), (0, -0.3, 0.56), q.get("blanket", "#3E6FB0"), 0.4, root)
        for x in (0.38, -0.38):
            box((0.6, 0.35, 0.16), (x, 0.75, 0.6), "#FFFFFF", 0.5, root)
    elif k == "ziekenhuisbed":  # hoofd aan +y, rugleuning omhoog; patiënt sit: true op [x, y + 0.2, 0.24]
        wit, grijs = "#F4F6F8", "#B8C0C8"
        for x in (0.5, -0.5):
            for y in (0.7, -1.2):
                cyl(0.07, 0.06, (x, y, 0.07), "#2A2A30", root, rot=(0, 90, 0), seg=10, name="wiel")
                box((0.05, 0.05, 0.3), (x, y, 0.23), grijs, 0.2, root)
            box((0.04, 1.0, 0.05), (x * 1.16, -0.55, 0.8), grijs, 0.3, root, name="bedhek")
            for y in (-0.95, -0.15):
                box((0.04, 0.05, 0.36), (x * 1.16, y, 0.62), grijs, 0.2, root)
        box((1.08, 2.2, 0.12), (0, -0.3, 0.42), grijs, 0.1, root, name="frame")
        box((1.0, 2.1, 0.18), (0, -0.3, 0.55), wit, 0.3, root, name="matras")
        box((1.0, 0.16, 1.0), (0, 0.6, 1.0), wit, 0.3, root, rot=(-14, 0, 0), name="rugleuning")
        box((0.84, 0.14, 0.5), (0, 0.55, 1.3), "#FFFFFF", 0.6, root, rot=(-14, 0, 0), name="kussen")
        box((1.06, 1.25, 0.34), (0, -0.72, 0.72), q.get("blanket", "#8FC7D9"), 0.35, root, name="deken")
        box((1.07, 0.18, 0.345), (0, -0.16, 0.725), "#FFFFFF", 0.35, root, name="omslag")
        box((1.1, 0.07, 0.55), (0, -1.42, 0.62), "#DCE3E8", 0.3, root, name="voeteneind")
    elif k == "infuus":  # infuuspaal met zakje en slang
        cyl(0.02, 1.9, (0, 0, 0.95), "#B8C0C8", root, seg=8)
        for a in range(3):
            box((0.5, 0.04, 0.04), (0, 0, 0.05), "#B8C0C8", 0.2, root, rot=(0, 0, a * 60))
        box((0.34, 0.03, 0.03), (0, 0, 1.88), "#B8C0C8", 0.2, root)
        box((0.18, 0.08, 0.3), (0.13, -0.01, 1.68), "#CDEBFA", 0.4, root, name="zakje")
        box((0.13, 0.085, 0.12), (0.13, -0.012, 1.62), "#7FD3FF", 0.3, root)
        cyl(0.01, 0.6, (0.13, 0, 1.24), "#E8F4FA", root, seg=5)
    elif k == "monitor":  # hartbewaking aan de muur / op een paal
        box((0.7, 0.1, 0.5), (0, 0, 0), "#DCE3E8", 0.2, root)
        box((0.6, 0.02, 0.4), (0, -0.055, 0), "#0E1A1E", 0, root)
        pts = [(-0.28, 0), (-0.12, 0), (-0.06, 0.13), (0.02, -0.12), (0.08, 0.04), (0.12, 0), (0.28, 0)]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            L_ = math.hypot(x1 - x0, z1 - z0)
            box((L_ + 0.012, 0.012, 0.018), ((x0 + x1) / 2, -0.072, (z0 + z1) / 2), "#5BFF6A", 0, root,
                rot=(0, -math.degrees(math.atan2(z1 - z0, x1 - x0)), 0), emit=3)
    elif k == "snowboard":  # los board, plat langs x
        box((1.35, 0.3, 0.04), (0, 0, 0.03), q.get("color", "#7A4FB8"), 0.3, root)
        for sx in (1, -1):
            box((0.24, 0.29, 0.04), (sx * 0.75, 0, 0.07), q.get("color", "#7A4FB8"), 0.4, root, rot=(0, -sx * 22, 0))
            box((0.17, 0.302, 0.042), (sx * 0.5, 0, 0.031), "#F2C230", 0, root)
            box((0.14, 0.2, 0.12), (sx * 0.22, 0, 0.1), "#1A1A1E", 0.3, root, name="binding")
    elif k == "stuifsneeuw":  # wolk opspattende sneeuw
        rnd = random.Random(q.get("seed", 4))
        for i in range(q.get("n", 26)):
            a, r = rnd.uniform(0, math.tau), rnd.uniform(0.25, 1.0) * q.get("w", 0.9)
            sphere(rnd.uniform(0.05, 0.17), (math.cos(a) * r, math.sin(a) * r * 0.7, rnd.uniform(0.02, 0.75)), "#FFFFFF", root,
                   seg=(7, 5), rough=0.9)
    elif k == "fridge":
        box((0.8, 0.7, 1.9), (0, 0, 0.95), "#E9EEF2", 0.05, root)
        if q.get("open", False):
            box((0.7, 0.02, 1.75), (0, -0.33, 0.95), "#FFFFFF", 0, root, emit=6)
        box((0.04, 0.05, 0.4), (0.33, -0.37, 1.2), "#B8C0C8", 0.3, root)
    elif k == "sign":
        box((q.get("w", 0.8), 0.03, q.get("h", 0.45)), (0, 0, 0), q.get("color", "#FFF4B0"), 0.05, root, emit=q.get("glow", 0))
        text3d(q.get("text", "!"), q.get("size", 0.12), (0, -0.02, 0), q.get("ink", "#2A2A2A"), root, emit=q.get("ink_glow", 0))
    elif k == "snow":
        rnd = random.Random(q.get("seed", 11))
        for i in range(q.get("n", 60)):
            sphere(rnd.uniform(0.015, 0.035), (rnd.uniform(-3, 3), rnd.uniform(-3, 1.5), rnd.uniform(0.2, 3.5)), "#FFFFFF", root, emit=0.6, seg=(5, 3))
    elif k == "box":
        box(q.get("size", (0.5, 0.5, 0.5)), (0, 0, q.get("size", (0.5, 0.5, 0.5))[2] / 2), q.get("color", "#cccccc"), q.get("bevel", 0.2), root)
    elif k == "kroket":
        box((0.09, 0.09, 0.22), (0, 0, 0.045), "#B5651D", 0.6, root, rot=(0, 90, 0))
    elif k == "picture":
        box((0.7, 0.05, 0.55), (0, 0, 0), "#C9A15A", 0.1, root)
        box((0.6, 0.06, 0.45), (0, -0.005, 0), q.get("color", "#7FB3D5"), 0.05, root)
    elif k == "rocket":
        c = q.get("color", "#C8202A")
        cyl(0.012, 1.0, (0, 0, 0.5), "#D9B88A", root, seg=6)
        cyl(0.07, 0.42, (0, 0, 1.12), c, root, seg=10)
        box((0.145, 0.145, 0.06), (0, 0, 1.05), "#F2C230", 0.3, root)
        cyl(0.075, 0.2, (0, 0, 1.43), "#F2C230", root, r2=0.0, seg=10)
        cyl(0.008, 0.12, (0.05, 0, 0.88), "#3A3A3A", root, seg=5, rot=(0, 30, 0))
        if q.get("lit"):
            sphere(0.03, (0.08, 0, 0.83), "#FFB347", root, emit=40, seg=(6, 4))
        if q.get("flame"):
            for i in range(10):
                sphere(0.05 + 0.02 * i, (0, 0, 0.88 - 0.12 * i), "#FFC04D" if i < 3 else "#B0B0B8", root,
                       emit=30 if i < 3 else 0, seg=(6, 4), rough=0.9)
    elif k == "firework_box":
        c = q.get("color", "#2B3FB8")
        sz = q.get("size", (0.5, 0.5, 0.4))
        box(sz, (0, 0, sz[2] / 2), c, 0.08, root)
        box((sz[0] * 0.8, 0.02, sz[2] * 0.35), (0, -sz[1] / 2 - 0.005, sz[2] * 0.55), q.get("print", "#F2C230"), 0.1, root)
        for i in range(3):
            sphere(0.035, ((i - 1) * sz[0] * 0.25, -sz[1] / 2 - 0.01, sz[2] * 0.25), ["#FF4D6D", "#4DFFB8", "#FFE14D"][i], root, emit=2)
        cyl(0.008, 0.15, (sz[0] / 2 - 0.05, 0, sz[2] + 0.06), "#3A3A3A", root, seg=5, rot=(20, 0, 0))
    elif k == "sterretje":  # brandend sterretje; r = grootte van de vonkenbol
        cyl(0.008, 0.42, (0, 0, 0.16), "#6A6E76", root, seg=5)
        sphere(0.035, (0, 0, 0.38), "#FFF3C0", root, emit=40, seg=(6, 4))
        rnd = random.Random(q.get("seed", 6))
        for i in range(q.get("n", 34)):
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized() * rnd.uniform(0.25, 1) * q.get("r", 0.2)
            sphere(rnd.uniform(0.006, 0.013), (d.x, d.y, 0.38 + d.z), rnd.choice(["#FFD34D", "#FFB347", "#FFFFFF"]), root, emit=35, seg=(5, 3))
    elif k == "geldzak":  # jute zak met een euroteken en losse briefjes
        sphere(0.24, (0, 0, 0.22), "#C9A66B", root, scale=(1, 0.8, 0.95), seg=(10, 8), rough=0.9)
        cyl(0.07, 0.1, (0, 0, 0.47), "#C9A66B", root, r2=0.13, seg=9, rough=0.9)
        cyl(0.085, 0.03, (0, 0, 0.43), "#7A4B2C", root, seg=9)
        text3d("€", 0.27, (0, -0.2, 0.2), "#1F6B3A", root, extrude=0.02)
        for (x, a) in ((-0.07, -25), (0.05, 18)):
            box((0.1, 0.012, 0.18), (x, 0, 0.55), "#7FC08A", 0, root, rot=(0, a, 0), name="briefje")
    elif k == "stoplicht":  # paal met drie lampen; aan: rood | groen
        cyl(0.05, 2.4, (0, 0, 1.2), "#3A3D44", root, seg=8)
        box((0.32, 0.24, 0.86), (0, 0, 2.6), "#1A1A1E", 0.15, root)
        for i, (nm, c_) in enumerate((("rood", "#FF2A2A"), ("oranje", "#FFB020"), ("groen", "#3BE068"))):
            on = q.get("aan", "rood") == nm
            sphere(0.1, (0, -0.12, 2.87 - i * 0.27), c_ if on else _shade(c_, 0.25), root, scale=(1, 0.35, 1), emit=9 if on else 0, seg=(10, 8))
    elif k == "hoorn":  # telefoonhoorn van een ouderwetse telefoon, langs z
        c_ = q.get("color", "#D8202A")
        box((0.07, 0.07, 0.36), (0, 0, 0), c_, 0.3, root, rough=0.25)
        for z_ in (0.17, -0.17):
            cyl(0.075, 0.1, (0, -0.05, z_), c_, root, rot=(90, 0, 0), seg=12, rough=0.25)
    elif k == "telefoon":  # ouderwetse telefoon met draaischijf (hoorn: false = opgenomen)
        c_ = q.get("color", "#D8202A")
        box((0.36, 0.3, 0.1), (0, 0, 0.05), c_, 0.25, root, rough=0.25)
        cyl(0.17, 0.12, (0, 0.02, 0.15), c_, root, r2=0.1, seg=12, rough=0.25)
        cyl(0.085, 0.03, (0, -0.12, 0.15), "#F4F1EA", root, rot=(55, 0, 0), seg=14)
        if q.get("hoorn", True):
            box((0.4, 0.07, 0.07), (0, 0.04, 0.26), c_, 0.3, root, rough=0.25)
            for sx in (1, -1):
                cyl(0.07, 0.09, (sx * 0.19, 0.04, 0.23), c_, root, seg=12, rough=0.25)
    elif k == "warmtepomp":  # buitenunit met ventilator en tekst
        box((1.25, 0.5, 1.05), (0, 0, 0.525), "#AEB4BC", 0.06, root)
        cyl(0.33, 0.04, (0.2, -0.25, 0.6), "#2A2D34", root, rot=(90, 0, 0), seg=24)
        for a in (0, 45, 90, 135):
            box((0.62, 0.02, 0.07), (0.2, -0.28, 0.6), "#7C838C", 0.1, root, rot=(0, a, 0), name="blad")
        for i in range(5):
            box((0.24, 0.02, 0.025), (-0.42, -0.255, 0.45 + i * 0.09), "#5A6068", 0, root)
        text3d("WARMTEPOMP", 0.13, (0, -0.255, 0.13), "#1E3F96", root, extrude=0.004)
    elif k == "krant":  # voorpagina, kijkt naar -y; tekst en nummer
        box((0.9, 0.03, 1.15), (0, 0, 0), "#C9BFA6", 0.02, root, rough=0.9)
        text3d("KRANT 1955", 0.13, (0, -0.02, 0.47), "#2A2620", root, extrude=0.004)
        box((0.8, 0.01, 0.015), (0, -0.02, 0.38), "#2A2620", 0, root)
        text3d("BEL DE\nKERSTMAN", 0.17, (0, -0.02, 0.2), "#B3202A", root, extrude=0.004)
        text3d(q.get("nummer", "VERKEERD NUMMER"), 0.105, (0, -0.02, -0.09), "#2A2620", root, extrude=0.004)
        if q.get("rondje"):  # rode omlijning om het nummer
            for (w_, h_, x_, z_) in ((0.8, 0.02, 0, -0.01), (0.8, 0.02, 0, -0.17), (0.02, 0.18, 0.4, -0.09), (0.02, 0.18, -0.4, -0.09)):
                box((w_, 0.015, h_), (x_, -0.025, z_), "#D8202A", 0, root, name="rondje")
        for i in range(5):
            box((0.76 if i < 4 else 0.45, 0.01, 0.022), (0 if i < 4 else -0.155, -0.02, -0.22 - i * 0.065), "#9A927F", 0, root)
    elif k == "frituurpan":  # grote pan met vet en drijvende oliebollen
        cyl(0.36, 0.3, (0, 0, 0.15), "#8E959E", root, seg=16, rough=0.25, spec=0.8)
        cyl(0.33, 0.02, (0, 0, 0.3), "#E0A030", root, seg=16, rough=0.1, emit=0.3)
        for sx in (1, -1):
            box((0.12, 0.16, 0.035), (sx * 0.4, 0, 0.24), "#1E1E22", 0.3, root)
        for i in range(5):
            a = i / 5 * math.tau
            sphere(0.1, (math.cos(a) * 0.19, math.sin(a) * 0.19, 0.33), "#9C5A22", root, seg=(9, 7), rough=0.8)
    elif k == "robot":  # explosievenrobot op rupsbanden, kijkt naar -y, grijper naar voren; bol: true = oliebol vast
        for sx in (1, -1):
            box((0.2, 1.0, 0.28), (sx * 0.34, 0, 0.16), "#1E1F24", 0.45, root, name="rups")
            for y_ in (-0.32, 0, 0.32):
                cyl(0.09, 0.22, (sx * 0.34, y_, 0.16), "#6A6E76", root, rot=(0, 90, 0), seg=10)
        box((0.5, 0.8, 0.26), (0, 0, 0.36), "#F2C230", 0.15, root, name="romp")
        box((0.12, 0.12, 0.6), (0, 0.15, 0.75), "#3A3D44", 0.1, root, name="mast")
        box((0.34, 0.24, 0.22), (0, 0.1, 1.12), "#F2C230", 0.2, root, name="kop")
        for sx in (1, -1):
            sphere(0.06, (sx * 0.085, -0.03, 1.13), "#FF3B30", root, emit=7, seg=(8, 6))
        box((0.1, 0.75, 0.1), (0, -0.4, 0.68), "#3A3D44", 0.1, root, rot=(-8, 0, 0), name="arm")
        for sx in (1, -1):
            box((0.05, 0.24, 0.07), (sx * 0.11, -0.86, 0.72), "#6A6E76", 0.1, root, rot=(0, 0, sx * 14), name="grijper")
        if q.get("bol"):
            sphere(0.13, (0, -0.95, 0.74), "#9C5A22", root, seg=(10, 8), rough=0.8)
            sphere(0.1, (0, -0.95, 0.83), "#FFFFFF", root, scale=(1, 1, 0.35), seg=(9, 5), rough=0.95)
    elif k == "schuur":  # houten schuurtje; kapot: true = alleen nog rokende planken
        if q.get("kapot"):
            rnd = random.Random(5)
            for i in range(16):
                box((0.16, 0.05, rnd.uniform(0.6, 1.3)), (rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.5), rnd.uniform(0.08, 0.35)), rnd.choice(["#4A3424", "#6B4A32", "#2A211B"]),
                    0.1, root, rot=(rnd.uniform(50, 100), rnd.uniform(-40, 40), rnd.uniform(0, 180)))
            box((0.1, 0.1, 1.4), (-0.9, 0.4, 0.7), "#3A2A20", 0.1, root, rot=(0, 10, 0))
            box((0.62, 0.06, 1.35), (0.2, 0.4, 0.68), "#2F6B55", 0.05, root, name="deur")
        else:
            box((1.9, 1.4, 1.6), (0, 0, 0.8), "#8A5A3B", 0.02, root)
            for sx in (1, -1):
                box((1.25, 1.6, 0.08), (sx * 0.5, 0, 1.85), "#4A3424", 0.05, root, rot=(0, sx * 28, 0))
            box((0.62, 0.06, 1.35), (0, -0.71, 0.68), "#2F6B55", 0.05, root, name="deur")
    elif k == "oliebol":
        sphere(0.11, (0, 0, 0.09), "#9C5A22", root, seg=(9, 7), rough=0.8)
        for i in range(5):
            a = i / 5 * math.tau
            sphere(0.022, (math.cos(a) * 0.08, math.sin(a) * 0.08, 0.13), "#3A1E10", root, seg=(5, 3))
        sphere(0.085, (0, 0, 0.17), "#FFFFFF", root, scale=(1, 1, 0.35), seg=(9, 5), rough=0.95)
    elif k == "bowl":
        cyl(0.36, 0.14, (0, 0, 0.07), q.get("color", "#E9EEF2"), root, r2=0.26, seg=14, rough=0.2)
        if q.get("soep"):  # soep: kleur = een kom soep in plaats van oliebollen
            cyl(0.31, 0.02, (0, 0, 0.135), q["soep"], root, seg=14, rough=0.55, spec=0.3)
        rnd = random.Random(3)
        for i in range(0 if q.get("soep") else q.get("n", 7)):
            a, r = rnd.uniform(0, math.tau), rnd.uniform(0, 0.2)
            o = empty("ob", (math.cos(a) * r, math.sin(a) * r, 0.1 + 0.05 * (i % 2)), (0, 0, rnd.uniform(0, 360)), root)
            prop("oliebol", {}, o)
    elif k == "burst":
        c = q.get("color", "#FF4D6D")
        rnd = random.Random(q.get("seed", 1))
        n = q.get("n", 26)
        R = q.get("radius", 1.0)
        for i in range(n):
            # gelijkmatig over een bol verdeeld
            zz = 1 - 2 * (i + 0.5) / n
            rr = math.sqrt(1 - zz * zz)
            a = i * 2.39996
            d = Vector((math.cos(a) * rr, math.sin(a) * rr * 0.4, zz))
            for kk, f in enumerate((1.0, 0.82, 0.66)):
                sphere(0.045 * R * (1 - 0.25 * kk), tuple(d * R * f), c, root, emit=(40 - kk * 12) if "glow" not in q else q["glow"], seg=(5, 3))  # glow ~2: kleur blijft zichtbaar
        sphere(0.12 * R, (0, 0, 0), "#FFF4D0", root, emit=25, seg=(6, 4))
    elif k == "sparks":
        rnd = random.Random(q.get("seed", 4))
        R = q.get("radius", 0.5)
        for i in range(q.get("n", 40)):
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 0.2), rnd.uniform(-0.6, 1))).normalized() * rnd.uniform(0.1, 1) * R
            sphere(rnd.uniform(0.008, 0.02), tuple(d), rnd.choice(["#FFD34D", "#FFB347", "#FFFFFF"]), root, emit=35, seg=(5, 3))
    elif k == "lighter":
        box((0.05, 0.025, 0.12), (0, 0, 0.06), q.get("color", "#2E9E5B"), 0.3, root)
        box((0.05, 0.026, 0.025), (0, 0, 0.13), "#B8C0C8", 0.2, root)
        sphere(0.02, (0, 0, 0.17), "#FFB347", root, scale=(0.8, 0.8, 1.8), emit=30, seg=(6, 4))
    elif k == "sale_sign":
        box((0.06, 0.06, 1.6), (0, 0, 0.8), "#F0EDE6", 0.2, root)
        box((0.9, 0.05, 0.55), (0.0, -0.05, 1.35), q.get("color", "#E8792B"), 0.05, root)
        text3d(q.get("text", "TE KOOP"), 0.2, (0, -0.08, 1.35), "#FFFFFF", root)
    elif k == "champagne":
        cyl(0.075, 0.34, (0, 0, 0.17), "#1E3A22", root, seg=12, rough=0.15, spec=0.9)
        cyl(0.075, 0.1, (0, 0, 0.39), "#1E3A22", root, r2=0.03, seg=12, rough=0.15)
        cyl(0.034, 0.14, (0, 0, 0.5), "#D9B23A", root, seg=10, rough=0.2, spec=1)
        box((0.13, 0.02, 0.12), (0, -0.075, 0.17), "#F2EAD0", 0.1, root)
    elif k == "kapsalon":
        # aluminium bakje met friet, shoarma, gesmolten kaas, sla en knoflooksaus
        box((0.5, 0.36, 0.1), (0, 0, 0.05), "#C9CDD2", 0.08, root, rough=0.25)
        box((0.54, 0.4, 0.015), (0, 0, 0.1), "#D8DCE0", 0.1, root, rough=0.25)
        rnd = random.Random(q.get("seed", 4))
        for i in range(26):
            box((0.025, 0.025, 0.11), (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.14, 0.14), 0.11), "#F2C14E", 0.3, root,
                rot=(rnd.uniform(60, 120), 0, rnd.uniform(0, 180)))
        for i in range(14):
            box((0.07, 0.05, 0.02), (rnd.uniform(-0.18, 0.18), rnd.uniform(-0.12, 0.12), 0.14), rnd.choice(["#8A4A22", "#A0582A", "#6E3A1A"]), 0.4, root,
                rot=(rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(0, 90)))
        box((0.42, 0.28, 0.025), (0, 0, 0.16), "#F0B43A", 0.5, root, rot=(0, 2, 3), name="cheese")
        for i in range(12):
            box((0.06, 0.05, 0.012), (rnd.uniform(-0.16, 0.16), rnd.uniform(-0.11, 0.11), 0.18), rnd.choice(["#7CC243", "#5EA834"]), 0.5, root,
                rot=(0, 0, rnd.uniform(0, 90)))
        for i in range(7):
            sphere(0.035, (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.1, 0.1), 0.19), "#F7F3E8", root, scale=(1.4, 1, 0.45), seg=(8, 5), rough=0.3)
        for i in range(4):
            sphere(0.02, (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.1, 0.1), 0.195), "#D8342A", root, scale=(1.3, 1, 0.4), seg=(6, 4), rough=0.3)
    elif k == "confetti":
        rnd = random.Random(q.get("seed", 21))
        R = q.get("size", 2.0)
        for i in range(q.get("n", 90)):
            box((0.05, 0.005, 0.03), (rnd.uniform(-R, R), rnd.uniform(-R * 0.4, R * 0.4), rnd.uniform(0, q.get("height", 2.6))),
                rnd.choice(["#FF4D6D", "#FFD34D", "#4DD2FF", "#7CFF7A", "#C77DFF", "#FFFFFF"]), 0, root,
                rot=(rnd.uniform(0, 180), rnd.uniform(0, 180), rnd.uniform(0, 180)), emit=q.get("emit", 0.4))
    elif k == "balloon":
        c = q.get("color", "#E8459A")
        sphere(0.24, (0, 0, 0.3), c, root, scale=(1, 1, 1.18), seg=(12, 10), rough=0.15, spec=0.9)
        cyl(0.03, 0.05, (0, 0, 0.0), c, root, r2=0.0, seg=6, rot=(180, 0, 0))
        cyl(0.004, q.get("string", 1.2), (0, 0, -q.get("string", 1.2) / 2), "#EEEEEE", root, seg=4)
    elif k == "disco_ball":
        sphere(0.3, (0, 0, 0), "#D8DCE6", root, seg=(14, 10), rough=0.05, spec=1.0)
        rnd = random.Random(2)
        for i in range(16):
            a, z = rnd.uniform(0, math.tau), rnd.uniform(-0.25, 0.25)
            r = math.sqrt(max(0.0, 0.3 ** 2 - z * z)) + 0.005
            box((0.05, 0.01, 0.05), (math.cos(a) * r, math.sin(a) * r, z), rnd.choice(["#FFFFFF", "#9FD8FF", "#FFB3E6"]), 0, root,
                rot=(0, 0, math.degrees(a) + 90), emit=6)
        cyl(0.008, 1.5, (0, 0, 1.05), "#BBBBBB", root, seg=4)
    elif k == "toilet":
        cyl(0.2, 0.38, (0, 0, 0.19), "#F7F7F7", root, r2=0.15, seg=14, rough=0.15, spec=0.6)
        cyl(0.25, 0.06, (0, -0.04, 0.41), "#FFFFFF", root, seg=14, rough=0.15, scale=(1, 1.2, 1))
        cyl(0.17, 0.065, (0, -0.04, 0.415), "#9FC8E0", root, seg=14, rough=0.05, scale=(1, 1.2, 1))
        box((0.46, 0.2, 0.42), (0, 0.3, 0.62), "#F7F7F7", 0.15, root)
        box((0.08, 0.04, 0.04), (0.14, 0.19, 0.78), "#C9CDD2", 0.3, root)
        if q.get("lid_up", True):
            box((0.48, 0.05, 0.55), (0, 0.2, 0.7), "#FFFFFF", 0.4, root, rot=(-8, 0, 0))
    elif k == "shot_glass":
        # gestileerd: dikke glazen bodem, drank tot bijna de rand, glazen rand-ring
        cyl(0.056, 0.03, (0, 0, 0.015), "#CFE6EE", root, seg=12, rough=0.05, spec=1.0)
        cyl(0.05, 0.075, (0, 0, 0.0675), q.get("drink", "#F2A93B"), root, r2=0.058, seg=12, rough=0.08, spec=0.9)
        cyl(0.062, 0.014, (0, 0, 0.112), "#EAF4F8", root, seg=12, rough=0.05, spec=1.0)
        cyl(0.052, 0.004, (0, 0, 0.106), _shade(q.get("drink", "#F2A93B"), 1.15), root, seg=12, rough=0.05)
        if q.get("lime"):
            sphere(0.035, (0.05, 0, 0.125), "#8BC34A", root, scale=(1, 0.45, 0.7), seg=(8, 6))
    elif k == "stink":
        c = q.get("color", "#9CCB4A")
        n = q.get("n", 3)
        for j in range(n):
            x0 = (j - (n - 1) / 2) * 0.13
            for i in range(5):
                box((0.03, 0.03, 0.085), (x0 + (0.022 if i % 2 else -0.022), 0, i * 0.072 + (0.04 if j % 2 else 0)), c, 0.3, root,
                    rot=(0, 32 if i % 2 else -32, 0), emit=q.get("glow", 0.6))
    elif k == "tv":  # tv op een laag kastje; screen = kleur van het beeld
        cab = q.get("color", "#2A2A30")
        box((1.5, 0.45, 0.45), (0, 0, 0.225), cab, 0.15, root, name="tvkast")
        box((0.3, 0.12, 0.08), (0, 0, 0.49), "#1A1A1E", 0.2, root)
        box((0.05, 0.05, 0.2), (0, 0.02, 0.6), "#1A1A1E", 0.2, root)
        box((1.35, 0.06, 0.8), (0, 0, 1.05), "#111114", 0.08, root, name="tvframe")
        box((1.27, 0.01, 0.72), (0, -0.032, 1.05), q.get("screen", "#6FA8FF"), 0, root, emit=q.get("glow", 4), name="tvscreen")
        if q.get("tekst"):  # tekst op het scherm (lijst met regels), bijv. een nieuwsbalk
            box((1.27, 0.012, 0.2), (0, -0.04, 0.8), q.get("balk", "#C8202A"), 0, root, emit=1.5)
            regels = q["tekst"] if isinstance(q["tekst"], list) else [q["tekst"]]
            for i, r in enumerate(regels):
                text3d(r, q.get("size", 0.11), (0, -0.05, 0.84 - i * 0.12 + (0.06 if len(regels) > 1 else 0) - 0.03), q.get("ink", "#FFFFFF"), root, emit=2)
    elif k == "popcorn":  # bak popcorn
        cyl(0.2, 0.16, (0, 0, 0.08), q.get("color", "#C8202A"), root, r2=0.16, seg=12, rough=0.3)
        rnd = random.Random(5)
        for i in range(q.get("n", 26)):
            a, r = rnd.uniform(0, math.tau), rnd.uniform(0, 0.17)
            sphere(0.035, (math.cos(a) * r, math.sin(a) * r, 0.16 + rnd.uniform(0, 0.07)), rnd.choice(("#FFF6D8", "#F8E8B0", "#FFFFFF")), root, seg=(6, 4))
    elif k == "fiets":  # fiets langs de x-as (voorwiel op +x); zijwieltjes/mandje/linten voor het kinderfietsje
        c = q.get("color", "#2A4F7A")
        r = q.get("wheel", 0.3)
        for x in (-0.42, 0.42):
            cyl(r, 0.06, (x, 0, r), "#1A1A1E", root, rot=(90, 0, 0), seg=16, name="band")
            cyl(r * 0.72, 0.065, (x, 0, r), q.get("rim", "#E9EDF2"), root, rot=(90, 0, 0), seg=16, spec=0.8, name="velg")
            cyl(0.04, 0.09, (x, 0, r), "#8A8E96", root, rot=(90, 0, 0), seg=8)
        box((0.62, 0.05, 0.05), (-0.02, 0, r + 0.33), c, 0.3, root, name="stang")
        box((0.7, 0.05, 0.05), (0.04, 0, r + 0.15), c, 0.3, root, rot=(0, -26, 0), name="stang2")
        box((0.44, 0.04, 0.04), (-0.21, 0, r + 0.02), c, 0.3, root)
        box((0.05, 0.05, 0.48), (-0.2, 0, r + 0.2), c, 0.3, root, rot=(0, -8, 0))
        box((0.05, 0.05, 0.52), (0.36, 0, r + 0.22), c, 0.3, root, rot=(0, -14, 0))
        box((0.26, 0.12, 0.06), (-0.24, 0, r + 0.47), "#1A1A1E", 0.4, root, name="zadel")
        box((0.05, 0.5, 0.04), (0.42, 0, r + 0.5), "#1A1A1E", 0.3, root, name="stuur")
        if q.get("basket"):
            box((0.3, 0.32, 0.2), (0.62, 0, r + 0.4), q.get("basket_color", "#F4F4F4"), 0.15, root, name="mandje")
            box((0.24, 0.26, 0.02), (0.62, 0, r + 0.51), "#2A2A30", 0, root)
        if q.get("streamers"):
            for y, col in ((0.25, "#F2C230"), (-0.25, "#3CC8F0")):
                for i in range(3):
                    box((0.02, 0.02, 0.22), (0.44 + 0.03 * i, y, r + 0.38), col, 0.2, root, rot=(0, 25 + 10 * i, 0))
        if q.get("zijwieltjes"):
            for y in (0.27, -0.27):
                cyl(0.1, 0.04, (-0.52, y, 0.1), "#F4F4F4", root, rot=(90, 0, 0), seg=12)
                box((0.04, 0.27, 0.03), (-0.5, y / 2, 0.14), "#C8CCD2", 0.2, root)
    elif k == "wieltje":  # los zijwieltje (in je hand)
        cyl(0.1, 0.04, (0, 0, 0), "#F4F4F4", root, rot=(90, 0, 0), seg=12)
        box((0.03, 0.03, 0.2), (0, 0.03, 0.1), "#C8CCD2", 0.2, root)
    elif k == "slot":  # beugelslot (zonder fiets)
        c = q.get("color", "#E8C020")
        box((0.2, 0.07, 0.06), (0, 0, 0), "#2A2A30", 0.3, root)
        for x in (0.08, -0.08):
            box((0.03, 0.03, 0.22), (x, 0, 0.12), c, 0.3, root)
        box((0.19, 0.03, 0.03), (0, 0, 0.23), c, 0.3, root)
    elif k == "scootmobiel":  # rijrichting +x
        c = q.get("color", "#C8202A")
        for x in (-0.38, 0.4):
            for y in (-0.3, 0.3):
                cyl(0.13, 0.09, (x, y, 0.13), "#1A1A1E", root, rot=(90, 0, 0), seg=12)
        box((1.2, 0.62, 0.13), (0, 0, 0.27), c, 0.25, root, name="bodem")
        box((0.32, 0.62, 0.05), (-0.72, 0, 0.3), "#3A3A40", 0.2, root, name="treeplank")
        box((0.5, 0.56, 0.13), (-0.12, 0, 0.5), "#2A2A30", 0.35, root, name="zitting")
        box((0.12, 0.56, 0.5), (-0.38, 0, 0.78), "#2A2A30", 0.35, root, name="rugleuning")
        box((0.07, 0.07, 0.6), (0.42, 0, 0.58), "#3A3A40", 0.2, root, rot=(0, -18, 0))
        box((0.08, 0.52, 0.06), (0.5, 0, 0.86), "#3A3A40", 0.3, root, name="stuur")
        box((0.3, 0.42, 0.22), (0.66, 0, 0.47), "#B8C0C8", 0.2, root, name="mandje")
        box((0.12, 0.6, 0.18), (0.6, 0, 0.31), c, 0.3, root)
        sphere(0.05, (0.7, 0, 0.36), "#FFF4C8", root, emit=8)
        cyl(0.012, 1.3, (-0.5, 0.26, 0.95), "#C8CCD2", root, seg=6)
        box((0.24, 0.01, 0.15), (-0.38, 0.26, 1.5), "#FF7A1A", 0.1, root, name="vlaggetje")
    elif k == "shelf":  # supermarktschap met pakken
        w = q.get("w", 2.4)
        sc = q.get("color", "#E9EDF2")
        box((w, 0.05, 1.9), (0, 0.27, 0.95), "#C9CED6", 0, root)
        for x in (-w / 2, w / 2):
            box((0.05, 0.55, 1.9), (x, 0, 0.95), sc, 0.1, root)
        rnd = random.Random(q.get("seed", 2))
        cols = ["#C8202A", "#2F6BB0", "#F2C230", "#2E8C4F", "#F26A1B", "#8E5CE6", "#F4F1EA"]
        for z in (0.08, 0.58, 1.08, 1.58):
            box((w, 0.5, 0.04), (0, 0, z), sc, 0.1, root)
            x = -w / 2 + 0.12
            while x < w / 2 - 0.12:
                bw, bh = rnd.uniform(0.12, 0.2), rnd.uniform(0.2, 0.36)
                box((bw, 0.3, bh), (x + bw / 2, -0.05, z + 0.02 + bh / 2), rnd.choice(cols), 0.2, root)
                x += bw + 0.03
    elif k == "pak":  # los pak (vliegt door de lucht)
        box(q.get("size", (0.16, 0.12, 0.3)), (0, 0, 0), q.get("color", "#2F6BB0"), 0.2, root)
    elif k == "taart":  # bruidstaart
        z = 0
        for r, h in ((0.36, 0.26), (0.27, 0.22), (0.18, 0.2)):
            cyl(r, h, (0, 0, z + h / 2), "#FFF6EC", root, seg=16, rough=0.4)
            cyl(r + 0.01, 0.04, (0, 0, z + 0.03), q.get("band", "#E8A0C0"), root, seg=16)
            z += h
        for i in range(6):
            a = i / 6 * math.tau
            sphere(0.035, (math.cos(a) * 0.13, math.sin(a) * 0.13, z + 0.02), "#D8202A", root, seg=(6, 4))
    elif k == "tumbleweed":  # rollende bol takjes (lege-kroeg-grap)
        rnd = random.Random(9)
        c = q.get("color", "#9A7A4A")
        for i in range(40):
            a, b = rnd.uniform(0, math.tau), rnd.uniform(-1, 1)
            rr = 0.22
            pos = (math.cos(a) * math.sqrt(1 - b * b) * rr, math.sin(a) * math.sqrt(1 - b * b) * rr, b * rr + 0.25)
            box((0.26, 0.02, 0.02), pos, c, 0.2, root, rot=(rnd.uniform(0, 180), rnd.uniform(0, 180), rnd.uniform(0, 180)))
    elif k == "speedlines":  # witte snelheidsstrepen langs de x-as
        rnd = random.Random(q.get("seed", 4))
        for i in range(q.get("n", 12)):
            L = rnd.uniform(0.6, 1.6)
            box((L, 0.02, 0.02), (rnd.uniform(-1.2, 0.2) - L / 2, rnd.uniform(-0.3, 0.3), rnd.uniform(0.2, 1.8)),
                "#FFFFFF", 0, root, emit=q.get("glow", 3))
    elif k == "auto":  # (les)auto, rijrichting +x. Bestuurder links (+y): pos [x-0.15, y+0.32, 0], sit, rot 90
        c = q.get("color", "#EEF1F4")
        sport = q.get("sport", False)
        L, W = (2.6, 1.36) if sport else (2.7, 1.4)
        hb = 0.32 if sport else 0.45
        z0 = 0.22
        top = z0 + hb
        for x in (-0.9, 0.92):
            for y in (-W / 2 + 0.04, W / 2 - 0.04):
                cyl(0.27, 0.22, (x, y, 0.27), "#1A1A1E", root, rot=(90, 0, 0), seg=14, rough=0.8)
                cyl(0.13, 0.23, (x, y, 0.27), "#C0C6CE", root, rot=(90, 0, 0), seg=10, rough=0.3)
        box((L, W, hb), (0, 0, z0 + hb / 2), c, 0.18, root, name="carrosserie", rough=0.25)
        for sx in (1, -1):
            box((0.14, W + 0.02, 0.14), (sx * L / 2, 0, z0 + 0.07), "#3A3A40", 0.3, root, name="bumper")
            box((0.03, 0.42, 0.11), (sx * (L / 2 + 0.07), 0, z0 + 0.1), "#F2C230", 0.1, root, name="kenteken")
        box((0.03, 0.62, 0.12), (L / 2 + 0.005, 0, z0 + hb * 0.55), "#2A2A30", 0.1, root, name="grille")
        broken = q.get("deuk")
        for y in (0.45, -0.45):
            sphere(0.09, (L / 2 - 0.02, y, z0 + hb * 0.62), "#FFF6D8" if not broken else "#5A5A60", root, emit=0 if broken else 5)
            box((0.04, 0.22, 0.1), (-L / 2 - 0.01, y * 1.1, z0 + hb * 0.7), "#D8202A", 0.2, root, emit=1.5)
        if broken:  # gekreukte motorkap + losse bumper
            box((0.7, W * 0.92, 0.07), (L / 2 - 0.42, 0.05, top + 0.18), c, 0.2, root, rot=(8, -28, 6), name="kreuk")
            box((0.14, W * 0.7, 0.14), (L / 2 + 0.15, -0.3, 0.12), "#3A3A40", 0.3, root, rot=(0, 0, 25))
        if sport:  # laag en lang: kleine cabine achterin
            box((1.0, W - 0.16, 0.06), (-0.35, 0, top + 0.42), c, 0.3, root, name="dak")
            box((0.95, W - 0.14, 0.36), (-0.35, 0, top + 0.2), "#1E2633", 0.2, root, name="ramen", rough=0.1)
            box((0.3, W - 0.1, 0.04), (-L / 2 + 0.12, 0, top + 0.16), "#1A1A1E", 0.2, root, name="spoiler")
        else:
            box((1.38, W - 0.08, 0.1), (-0.18, 0, 1.82), c, 0.25, root, name="dak")
            for y in (W / 2 - 0.05, -W / 2 + 0.05):
                box((0.07, 0.07, 1.2), (0.52, y, 1.24), c, 0.2, root, rot=(0, -20, 0), name="a-stijl")
                box((0.08, 0.07, 1.16), (-0.9, y, 1.24), c, 0.2, root, rot=(0, 14, 0), name="c-stijl")
                box((0.1, 0.12, 0.08), (0.46, y * 1.12, 0.86), c, 0.3, root, name="spiegel")
            box((0.08, W - 0.1, 0.06), (0.67, 0, top + 0.02), "#1A1A1E", 0.2, root, name="ruitrand")
            for y in (W / 2 - 0.05, -W / 2 + 0.05):
                box((1.75, 0.08, 0.36), (-0.28, y, top + 0.17), c, 0.2, root, name="deur")
                box((0.02, 0.09, 0.5), (-0.42, y * 1.005, top - 0.03), _shade(c, 0.75), 0, root, name="deurnaad")
                box((0.12, 0.03, 0.04), (-0.1, y * 1.04, top + 0.1), _shade(c, 0.6), 0.3, root, name="handvat")
                box((0.9, 0.03, 0.72), (-0.1, y, 1.4), "#2A3442", 0.1, root, name="zijruit", rough=0.08)
                box((0.08, 0.08, 0.95), (-0.6, y, 1.32), c, 0.2, root, name="b-stijl")
                box((0.36, 0.03, 0.62), (-0.82, y, 1.38), "#1E2633", 0.1, root, name="achterruit", rough=0.1)
            box((0.03, W - 0.2, 0.62), (-1.12, 0, 1.38), "#1E2633", 0.1, root, name="achterraam", rough=0.1)
            box((0.42, W - 0.02, 0.12), (-1.15, 0, top + 0.06), c, 0.2, root, name="kofferbak")
            # interieur
            box((0.3, W - 0.12, 0.24), (0.48, 0, 0.8), "#2A2A30", 0.25, root, name="dashboard")
            cyl(0.15, 0.04, (0.3, 0.32, 0.86), "#1E1E22", root, rot=(0, 58, 0), seg=14, name="stuur")
            cyl(0.03, 0.26, (0.4, 0.32, 0.8), "#1E1E22", root, rot=(0, 58, 0), seg=6)
            for y in (0.32, -0.32):
                box((0.5, 0.5, 0.12), (-0.15, y, 0.4), q.get("seat", "#3A3F4A"), 0.3, root, name="zitting")
                box((0.12, 0.5, 0.7), (-0.46, y, 0.8), q.get("seat", "#3A3F4A"), 0.3, root, rot=(0, -10, 0), name="rugleuning")
                box((0.1, 0.3, 0.18), (-0.54, y, 1.24), q.get("seat", "#3A3F4A"), 0.35, root)
            box((0.5, W - 0.12, 0.6), (-1.05, 0, 0.75), q.get("seat", "#3A3F4A"), 0.3, root, name="achterbank")
            wa = q.get("wissers")  # 0 = in rust (plat), 90 = rechtop
            if wa is not None:
                for y in (-0.05, -0.62):
                    pv = empty("wisser", (0.66, y, top + 0.06), (wa - 90, -24, 0), root)
                    box((0.06, 0.06, 0.6), (0, 0, 0.3), "#111114", 0.2, pv, name="wisser")
            if q.get("les", False):
                box((0.56, 0.16, 0.28), (-0.18, 0, 2.0), "#1E5BB8", 0.2, root, name="lesbord")
                text3d("LES", 0.17, (-0.18, -0.085, 1.93), "#FFFFFF", root, emit=0.5)
                text3d("LES", 0.17, (-0.18, 0.085, 1.93), "#FFFFFF", root, rot=(90, 0, 180), emit=0.5)
    elif k == "gezinsauto":  # stationwagen, rijrichting +x. Voorin [x-0.15, y+-0.32, 0]; achterin [x-1.2, y+0.45/0/-0.45, 0]; sit, rot 90
        c = q.get("color", "#2F5D8C")
        seat = q.get("seat", "#3A3F4A")
        W, hb, z0 = 1.44, 0.45, 0.22
        top = z0 + hb
        xf, xr = 1.35, -2.35
        L, xc = xf - xr, (xf + xr) / 2
        for x in (-1.72, 0.92):
            for y in (-W / 2 + 0.04, W / 2 - 0.04):
                cyl(0.27, 0.22, (x, y, 0.27), "#1A1A1E", root, rot=(90, 0, 0), seg=14, rough=0.8)
                cyl(0.13, 0.23, (x, y, 0.27), "#C0C6CE", root, rot=(90, 0, 0), seg=10, rough=0.3)
        box((L, W, hb), (xc, 0, z0 + hb / 2), c, 0.18, root, name="carrosserie", rough=0.25)
        for x, sx in ((xf, 1), (xr, -1)):
            box((0.14, W + 0.02, 0.14), (x, 0, z0 + 0.07), "#3A3A40", 0.3, root, name="bumper")
            box((0.03, 0.42, 0.11), (x + sx * 0.07, 0, z0 + 0.1), "#F2C230", 0.1, root, name="kenteken")
        box((0.03, 0.62, 0.12), (xf + 0.005, 0, z0 + hb * 0.55), "#2A2A30", 0.1, root, name="grille")
        for y in (0.47, -0.47):
            sphere(0.09, (xf - 0.02, y, z0 + hb * 0.62), "#FFF6D8", root, emit=5 if q.get("lampen", True) else 0)
            box((0.04, 0.24, 0.12), (xr - 0.01, y * 1.1, z0 + hb * 0.7), "#D8202A", 0.2, root, emit=q.get("achterlicht", 1.5))
            if q.get("knipper"):  # alarmlichten
                for x in (xf - 0.04, xr + 0.02):
                    sphere(0.07, (x, y * 1.32, z0 + hb * 0.62), "#FF9A1F", root, emit=8)
        # cabine
        box((2.86, W - 0.08, 0.1), (-0.92, 0, 1.82), c, 0.25, root, name="dak")
        box((0.08, W - 0.1, 0.06), (0.67, 0, top + 0.02), "#1A1A1E", 0.2, root, name="ruitrand")
        for y in (W / 2 - 0.05, -W / 2 + 0.05):
            box((0.07, 0.07, 1.2), (0.52, y, 1.24), c, 0.2, root, rot=(0, -20, 0), name="a-stijl")
            box((0.1, 0.12, 0.08), (0.46, y * 1.12, 0.86), c, 0.3, root, name="spiegel")
            box((3.0, 0.08, 0.36), (-0.85, y, top + 0.17), c, 0.2, root, name="flank")
            for xs in (-0.6, -1.62):
                box((0.02, 0.09, 0.5), (xs, y * 1.005, top - 0.03), _shade(c, 0.75), 0, root, name="deurnaad")
            for xh in (-0.1, -1.15):
                box((0.12, 0.03, 0.04), (xh, y * 1.04, top + 0.1), _shade(c, 0.6), 0.3, root, name="handvat")
            if q.get("ramen", True):
                for (xw, lw) in ((-0.1, 0.9), (-1.11, 0.9), (-1.98, 0.62)):
                    box((lw, 0.03, 0.72), (xw, y, 1.4), "#2A3442", 0.1, root, name="zijruit", rough=0.08)
            for (xs, rr) in ((-0.6, 0), (-1.62, 0), (-2.3, 8)):
                box((0.08, 0.08, 0.95), (xs, y, 1.32), c, 0.2, root, rot=(0, rr, 0), name="stijl")
        box((0.03, W - 0.2, 0.62), (-2.33, 0, 1.38), "#1E2633", 0.1, root, name="achterraam", rough=0.1)
        # interieur
        box((0.3, W - 0.12, 0.24), (0.48, 0, 0.8), "#2A2A30", 0.25, root, name="dashboard")
        cyl(0.15, 0.04, (0.3, 0.32, 0.86), "#1E1E22", root, rot=(0, 58, 0), seg=14, name="stuur")
        cyl(0.03, 0.26, (0.4, 0.32, 0.8), "#1E1E22", root, rot=(0, 58, 0), seg=6)
        if q.get("voorstoelen", True):
            for y in (0.32, -0.32):
                box((0.5, 0.5, 0.12), (-0.15, y, 0.4), seat, 0.3, root, name="zitting")
                box((0.12, 0.5, 0.7), (-0.46, y, 0.8), seat, 0.3, root, rot=(0, -10, 0), name="rugleuning")
                box((0.1, 0.3, 0.18), (-0.54, y, 1.24), seat, 0.35, root)
        box((0.5, W - 0.16, 0.12), (-1.2, 0, 0.4), seat, 0.3, root, name="achterbank")
        box((0.12, W - 0.16, 0.7), (-1.51, 0, 0.8), seat, 0.3, root, rot=(0, -10, 0), name="achterleuning")
        for y in (0.45, 0, -0.45):
            box((0.1, 0.28, 0.18), (-1.59, y, 1.24), seat, 0.35, root)
        if q.get("bagage", True):  # koffers en tassen in de kofferbak
            for (x, y, z, sx, sy, sz, cc) in ((-1.95, 0.3, 0.85, 0.5, 0.6, 0.36, "#C8202A"), (-1.95, -0.3, 0.85, 0.5, 0.55, 0.4, "#2E8C4F"),
                                              (-2.0, 0.05, 1.25, 0.45, 0.9, 0.36, "#F2C230"), (-1.95, -0.35, 1.6, 0.4, 0.5, 0.3, "#7A4FB8")):
                box((sx, sy, sz), (x, y, z), cc, 0.25, root, name="koffer")
        for x in (-0.35, -1.6):  # dakdragers
            box((0.06, W - 0.1, 0.05), (x, 0, 1.9), "#2A2A30", 0.2, root, name="dakdrager")
        if q.get("les"):  # lesbord op het dak (ep 26: lesauto met achterbank)
            box((0.62, 0.62, 0.32), (0.1, 0, 2.06), "#1E5BB8", 0.12, root, name="lesbord")
            text3d("LES", 0.22, (0.1, -0.32, 1.99), "#FFFFFF", root, emit=0.5)
            text3d("LES", 0.22, (0.42, 0, 1.99), "#FFFFFF", root, rot=(90, 0, 90), emit=0.5)
        if q.get("richting"):  # richtingaanwijzer aan (kant van -y): voor en achter, met oranje gloed (ep 26)
            for x_ in (xf, xr):
                sphere(0.17, (x_, -W / 2, top - 0.02), "#FF7A00", root, emit=1.1, seg=(10, 8), name="knipperlicht")
                lt = point((x_, -W / 2 - 0.35, top), 45, "#FF8A00", 0.2)
                lt.parent = root
        if q.get("deuk"):  # gekreukte motorkap
            box((0.62, W * 0.92, 0.07), (xf - 0.38, 0.05, top + 0.17), c, 0.2, root, rot=(8, -28, 6), name="kreuk")
        if q.get("politie"):  # blauw-rode strepen, tekst en zwaailicht (ep 27)
            for y in (W / 2, -W / 2):
                for i in range(9):
                    box((0.4, 0.03, 0.1), (xr + 0.3 + i * 0.4, y, top - 0.12), "#1E4FB8" if i % 2 else "#D8202A", 0, root, name="streep")
            text3d("POLITIE", 0.2, (-0.95, -W / 2 - 0.015, top + 0.08), "#1E3F96", root, name="politietekst")
            box((0.3, 1.0, 0.07), (-0.4, 0, 1.92), "#1A1A1E", 0.2, root, name="lichtbalk")
            for y in (0.32, -0.32):
                box((0.24, 0.32, 0.13), (-0.4, y, 2.0), "#2F7BFF", 0.3, root, emit=14, name="zwaailicht")
            lt = point((-0.4, -0.9, 2.3), 90, "#3F7BFF", 0.3)
            lt.parent = root
        if q.get("binnenlicht"):  # lampje in het dak + blauw schijnsel van het dashboard
            lt = point((-0.6, 0, 1.68), q["binnenlicht"], "#FFE2B0", 0.3)
            lt.parent = root
            lt = point((0.45, 0, 1.05), q["binnenlicht"] * 0.5, "#A8C4FF", 0.3)
            lt.parent = root
        sb = q.get("skibox")
        if sb:
            box((2.1, 0.82, 0.14), (-0.98, 0, 2.0), "#1C1F24", 0.4, root, name="skibox", rough=0.3)
            box((1.96, 0.7, 0.02), (-0.98, 0, 2.075), "#0B0C0E", 0, root, name="skibox_binnen")
            pv = empty("deksel", (-0.98, 0.41, 2.07), (-75 if sb == "open" else 0, 0, 0), root)
            box((2.1, 0.82, 0.2), (0, -0.41, 0.1), "#24282E", 0.45, pv, name="skibox_deksel", rough=0.25)
            if q.get("ski_in"):
                for y in (-0.2, 0, 0.2):
                    box((1.8, 0.09, 0.025), (-0.98, y, 2.09), "#D8202A", 0.2, root)
    elif k == "koelbox":  # gordel: true = met de autogordel om; open: true = zonder deksel, ijs en melk erin
        box((0.42, 0.36, 0.34), (0, 0, 0.17), q.get("color", "#2F7FD0"), 0.2, root, name="koelbox")
        if not q.get("open"):
            box((0.44, 0.38, 0.08), (0, 0, 0.38), "#F4F4F4", 0.3, root)
            box((0.3, 0.05, 0.04), (0, 0, 0.45), "#F4F4F4", 0.3, root)
        else:
            box((0.38, 0.32, 0.02), (0, 0, 0.3), "#BFE6F5", 0, root, rough=0.1, spec=0.8)
            rnd = random.Random(3)
            for i in range(9):
                box((0.06, 0.06, 0.06), (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.12, 0.12), 0.33), "#DDF3FB", 0.2, root,
                    rot=(rnd.uniform(0, 40), rnd.uniform(0, 40), rnd.uniform(0, 90)), rough=0.05, spec=1.0)
            mp = prop("melkpak", {}, root)
            mp.location = (0.1, 0.06, 0.28)
        if q.get("gordel"):  # schuine riem over de voorkant, met gesp
            box((0.07, 0.012, 0.62), (0, -0.19, 0.2), "#2A2A30", 0, root, rot=(0, 38, 0))
            box((0.07, 0.38, 0.012), (0.17, 0, 0.415), "#2A2A30", 0, root, rot=(0, 0, 0))
            box((0.07, 0.025, 0.05), (-0.12, -0.2, 0.05), "#C9CDD2", 0.2, root, rough=0.2, spec=1.0)
    elif k == "zaag":  # handzaag, blad langs +x, handvat bij x = 0
        box((0.12, 0.035, 0.11), (0, 0, 0.0), q.get("color", "#C8202A"), 0.3, root)
        box((0.62, 0.006, 0.12), (0.38, 0, 0.0), "#C9CDD2", 0.02, root, rough=0.2, spec=0.9)
        for i in range(14):
            box((0.025, 0.007, 0.025), (0.1 + i * 0.042, 0, -0.065), "#8E949C", 0.0, root, rot=(0, 45, 0))
    elif k == "paal":  # paaltje op een parkeerplaats, rood-wit; scheef = graden schuin (na een botsing)
        sch = empty("paal", (0, 0, 0), (0, q.get("scheef", 0), 0), root)
        h = q.get("h", 0.9)
        cyl(0.08, h, (0, 0, h / 2), "#E9E9E9", sch, seg=12)
        for z in (0.25, 0.55):
            cyl(0.083, 0.1, (0, 0, z * h / 0.9), "#D8202A", sch, seg=12)
        cyl(0.085, 0.03, (0, 0, h), "#3A3A3A", sch, seg=12)
    elif k == "kruk":  # houten krukje
        c = q.get("color", "#8A5A3B")
        h = q.get("h", 0.5)
        cyl(0.2, 0.05, (0, 0, h), c, root, seg=12)
        for a in (45, 135, 225, 315):
            cyl(0.025, h, (math.cos(math.radians(a)) * 0.13, math.sin(math.radians(a)) * 0.13, h / 2), c, root, seg=6)
    elif k == "kerstbal":  # glimmende kerstbal met dopje; r = straal
        r = q.get("r", 0.08)
        sphere(r, (0, 0, r), q.get("color", "#D8202A"), root, seg=(14, 10), rough=0.15, spec=1.0)
        cyl(r * 0.25, r * 0.25, (0, 0, r * 2.05), "#D9B23A", root, seg=8, rough=0.2, spec=0.9)
    elif k == "boeken":  # stapel boeken (n), om een fototoestel op te zetten
        rnd = random.Random(q.get("seed", 3))
        z = 0.0
        for i in range(q.get("n", 4)):
            th = rnd.uniform(0.04, 0.07)
            w, d = rnd.uniform(0.26, 0.34), rnd.uniform(0.19, 0.24)
            c = rnd.choice(["#7A2E2E", "#2E4F7A", "#3F6B3A", "#B8862E", "#5A3A6E", "#2B2B30"])
            box((w, d, th), (rnd.uniform(-0.02, 0.02), 0, z + th / 2), c, 0.1, root, rot=(0, 0, rnd.uniform(-8, 8)))
            box((w - 0.02, d + 0.004, th * 0.7), (0.012, 0, z + th / 2), "#F2EBDD", 0.05, root, rot=(0, 0, 0))
            z += th
        root["top"] = z
    elif k == "theedoek":  # geruite theedoek die naar beneden hangt (vasthouden met hold)
        c = q.get("color", "#C8202A")
        w, h = q.get("w", 0.42), q.get("h", 0.55)
        box((w, 0.012, h), (0, 0, -h / 2), "#F4F1EA", 0.05, root, name="doek")
        for i in range(3):
            zz = -h * (0.2 + 0.3 * i)
            box((w + 0.004, 0.016, 0.045), (0, 0, zz), c, 0, root)
        for xx in (-w * 0.3, 0, w * 0.3):
            box((0.045, 0.016, h + 0.004), (xx, 0, -h / 2), c, 0, root)
    elif k == "garnaal":  # garnaal in een boogje; rauw = grijs (standaard), gaar = roze (color)
        c = q.get("color", "#A9B4BC")
        for i in range(7):
            a = math.radians(-20 + i * 32)
            rr = 0.055 * (1 - i * 0.09)
            sphere(rr, (math.cos(a) * 0.075, 0, math.sin(a) * 0.075 + 0.06), c, root, scale=(1, 0.85, 1),
                   seg=(8, 6), rough=0.25, spec=0.7)
        for sx in (-0.02, 0.02):  # staartvin
            box((0.05, 0.012, 0.03), (0.07 + sx, 0, -0.005), _shade(c, 0.85), 0.1, root, rot=(0, -12 if sx > 0 else -48, 0))
        sphere(0.012, (-0.02, -0.04, 0.16), "#1A1A1A", root, seg=(6, 4))
    elif k == "pizzadoos":  # platte doos met PIZZA erop; open: true = deksel omhoog met pizza erin
        w = q.get("w", 0.42)
        box((w, w, 0.05), (0, 0, 0.025), "#E7D3A8", 0.05, root)
        if q.get("open"):
            cyl(w * 0.45, 0.02, (0, 0, 0.055), "#E8B04A", root, seg=20)
            cyl(w * 0.4, 0.021, (0, 0, 0.058), "#C8382A", root, seg=20)
            rnd = random.Random(2)
            for i in range(7):
                a, d = rnd.uniform(0, math.tau), rnd.uniform(0.02, w * 0.33)
                cyl(0.025, 0.01, (math.cos(a) * d, math.sin(a) * d, 0.07), "#8E2A22", root, seg=8)
            box((w, 0.01, w), (0, w / 2, w / 2 + 0.05), "#E7D3A8", 0.05, root, name="deksel")
        else:
            text3d(q.get("text", "PIZZA"), 0.085, (0, 0, 0.052), q.get("ink", "#C8202A"), root, rot=(0, 0, 0), extrude=0.003)
    elif k == "vlammen":  # vlammetjes (oranje/geel, gloeiend); n, size
        rnd = random.Random(q.get("seed", 6))
        s = q.get("size", 0.3)
        for i in range(q.get("n", 7)):
            x, y = rnd.uniform(-1, 1) * s, rnd.uniform(-0.4, 0.4) * s
            hh = rnd.uniform(0.6, 1.4) * s
            cyl(0.32 * s, hh, (x, y, hh / 2), "#FF6A1A", root, r2=0.0, seg=7, emit=14)
            cyl(0.18 * s, hh * 0.65, (x, y - 0.02, hh * 0.33), "#FFD34D", root, r2=0.0, seg=7, emit=20)
    elif k == "kaaswiel":  # heel wiel kaas (korst + lichte bovenkant met gaatjes)
        r = q.get("r", 0.22)
        cyl(r, 0.13, (0, 0, 0.065), q.get("korst", "#C98E1E"), root, seg=18, rough=0.45)
        cyl(r * 0.93, 0.132, (0, 0, 0.066), q.get("color", "#F2C94C"), root, seg=18, rough=0.5)
        rnd = random.Random(q.get("seed", 5))
        for i in range(5):
            a, d = rnd.uniform(0, math.tau), rnd.uniform(0.03, r * 0.7)
            cyl(0.022, 0.01, (math.cos(a) * d, math.sin(a) * d, 0.132), "#D9A830", root, seg=8)
    elif k == "koekoeksklok":  # houten huisje met wijzerplaat (voorkant -y); vogel: true = koekoek komt eruit
        wood, dark = q.get("color", "#6B4226"), "#3E2614"
        box((0.3, 0.14, 0.3), (0, 0, 0.15), wood, 0.15, root, name="klok")
        box((0.2, 0.17, 0.03), (-0.09, 0, 0.33), dark, 0.1, root, rot=(0, -38, 0))
        box((0.2, 0.17, 0.03), (0.09, 0, 0.33), dark, 0.1, root, rot=(0, 38, 0))
        cyl(0.085, 0.02, (0, -0.075, 0.13), "#F4EEDD", root, rot=(90, 0, 0), seg=16)
        box((0.012, 0.01, 0.065), (0, -0.088, 0.155), "#1A1A1A", 0, root)
        box((0.05, 0.01, 0.012), (0.022, -0.088, 0.13), "#1A1A1A", 0, root)
        box((0.07, 0.01, 0.06), (0, -0.075, 0.26), dark, 0.1, root, name="deurtje")
        for x in (-0.06, 0.06):
            box((0.006, 0.006, 0.22), (x, 0, -0.11), "#B08A3A", 0, root)
            cyl(0.025, 0.09, (x, 0, -0.26), dark, root, seg=8)
        if q.get("vogel"):
            sphere(0.035, (0, -0.13, 0.26), "#F2C230", root, seg=(8, 6))
            box((0.02, 0.03, 0.015), (0, -0.17, 0.26), "#E86A1B", 0.2, root)
    elif k == "vrachtwagen":  # truck met oplegger, rijrichting +x
        for x in (-3.4, -2.6, 0.2, 2.2):
            for y in (-0.95, 0.95):
                cyl(0.42, 0.3, (x, y, 0.42), "#1A1A1E", root, rot=(90, 0, 0), seg=14, rough=0.8)
        box((1.4, 2.2, 2.2), (2.5, 0, 1.6), q.get("cab", "#D8202A"), 0.12, root, name="cabine")
        box((0.05, 1.9, 0.8), (3.21, 0, 2.05), "#1E2633", 0.1, root, rough=0.1)
        box((6.2, 2.3, 2.6), (-1.4, 0, 2.05), q.get("color", "#EEF1F4"), 0.05, root, name="oplegger")
        box((6.22, 2.32, 0.25), (-1.4, 0, 0.82), "#5A5F68", 0.05, root)
    elif k == "melkpak":  # pak melk (wit met blauw); giet: true = er komt een witte straal uit (naar -z)
        box((0.09, 0.09, 0.2), (0, 0, 0.1), "#F6F6F2", 0.1, root)
        box((0.092, 0.092, 0.06), (0, 0, 0.09), q.get("band", "#3C7DD9"), 0.05, root)
        box((0.09, 0.02, 0.05), (0, 0, 0.215), "#F6F6F2", 0.1, root, rot=(0, 0, 0))
        if q.get("giet"):
            cyl(0.018, 0.5, (0, 0, -0.25), "#FAFAF6", root, seg=8, rough=0.3)
    elif k == "ijsblokjes":  # ijsblokjes verspreid over de grond; n, r = straal van het gebied
        rnd = random.Random(q.get("seed", 6))
        for i in range(q.get("n", 9)):
            a, r = rnd.uniform(0, math.tau), rnd.uniform(0, q.get("r", 0.5))
            box((0.07, 0.07, 0.06), (math.cos(a) * r, math.sin(a) * r, 0.03), "#DDF3FB", 0.2, root,
                rot=(0, 0, rnd.uniform(0, 90)), rough=0.05, spec=1.0)
    elif k == "melkplas":  # witte plas melk op het gras ('sneeuw')
        rnd = random.Random(q.get("seed", 2))
        for i in range(q.get("n", 6)):
            sphere(rnd.uniform(0.15, 0.32) * q.get("size", 1.0), (rnd.uniform(-0.4, 0.4) * q.get("size", 1.0),
                   rnd.uniform(-0.25, 0.25) * q.get("size", 1.0), 0.0), "#FAFAF4", root, scale=(1.3, 1.0, 0.04), seg=(12, 6), rough=0.15, spec=0.6)
    elif k == "weidehek":  # houten weidehek langs x; kapot: true = gat in het midden, planken vliegen weg
        w = q.get("w", 4.0)
        c = q.get("color", "#8A6440")
        for i in range(int(w / 1.0) + 1):
            x = -w / 2 + i * 1.0
            if q.get("kapot") and abs(x) < 0.6:
                continue
            box((0.1, 0.1, 1.1), (x, 0, 0.55), c, 0.2, root)
        for z in (0.45, 0.85):
            if q.get("kapot"):
                for sx in (-1, 1):
                    L = w / 2 - 0.6
                    box((L, 0.05, 0.12), (sx * (0.6 + L / 2), 0, z), c, 0.2, root)
            else:
                box((w, 0.05, 0.12), (0, 0, z), c, 0.2, root)
        if q.get("kapot"):
            rnd = random.Random(4)
            for i in range(5):
                box((rnd.uniform(0.4, 0.8), 0.05, 0.12), (rnd.uniform(-0.6, 0.6), rnd.uniform(-1.2, -0.4), rnd.uniform(0.4, 1.6)), c, 0.2, root,
                    rot=(rnd.uniform(-60, 60), rnd.uniform(-60, 60), rnd.uniform(0, 180)))
    elif k == "ski":  # paar ski's met stokken, rechtop (rot [0, -12, 0] = tegen een muur geleund)
        cols = q.get("colors", ["#D8202A", "#F2C230"])
        for i, x in enumerate((-0.07, 0.07)):
            box((0.09, 0.025, 1.6), (x, 0, 0.82), cols[i % len(cols)], 0.2, root, name="ski", rough=0.3)
            box((0.09, 0.025, 0.2), (x, -0.045, 1.68), cols[i % len(cols)], 0.2, root, rot=(-35, 0, 0))
            box((0.1, 0.08, 0.14), (x, -0.04, 0.78), "#1A1A1E", 0.3, root, name="binding")
        for x in (0.24, 0.32):
            cyl(0.012, 1.25, (x, 0, 0.65), "#C0C6CE", root, seg=6)
            cyl(0.055, 0.012, (x, 0, 0.12), "#1A1A1E", root, seg=8)
            cyl(0.024, 0.18, (x, 0, 1.22), "#1A1A1E", root, seg=6)
    elif k == "kots":  # straal kots van (0,0,0) naar 'naar' [x, y, z] met een plens aan het eind
        tx, ty, tz = q.get("naar", [0, 0.5, 0])
        rnd = random.Random(q.get("seed", 3))
        cols = ["#B5C23A", "#9DB02E", "#D6C94A", "#C8B840"]
        n = q.get("n", 16)
        for i in range(n):
            f = i / (n - 1)
            z = tz * f + 4 * q.get("boog", 0.2) * f * (1 - f)
            sphere(rnd.uniform(0.045, 0.08), (tx * f + rnd.uniform(-0.03, 0.03), ty * f + rnd.uniform(-0.03, 0.03), z + rnd.uniform(-0.03, 0.03)),
                   rnd.choice(cols), root, seg=(6, 4), rough=0.15, spec=0.9)
        for i in range(q.get("plens", 12)):
            sphere(rnd.uniform(0.04, 0.09), (tx + rnd.uniform(-0.16, 0.16), ty + rnd.uniform(-0.14, 0.14), tz + rnd.uniform(-0.06, 0.08)),
                   rnd.choice(cols), root, seg=(6, 4), rough=0.15, spec=0.9)
    elif k == "kaart":  # opengevouwen wegenkaart
        box((0.62, 0.012, 0.44), (0, 0, 0), "#F1E9D2", 0, root, name="kaart")
        for xf_ in (-0.155, 0.155):
            box((0.006, 0.016, 0.44), (xf_, 0, 0), "#D8CDB0", 0, root)
        for (x, z, r, cc) in ((0, 0.02, 20, "#D8202A"), (-0.08, -0.08, -35, "#F2C230"), (0.12, 0.1, 60, "#3C7DD9"), (-0.18, 0.12, 5, "#D8202A")):
            box((0.42, 0.018, 0.012), (x, -0.002, z), cc, 0, root, rot=(0, r, 0))
    elif k == "vuilniswagen":  # rijrichting +x
        for x in (-1.5, -0.65, 1.35):
            for y in (-0.95, 0.95):
                cyl(0.38, 0.3, (x, y, 0.38), "#1A1A1E", root, rot=(90, 0, 0), seg=14, rough=0.8)
        box((1.1, 2.1, 1.7), (1.45, 0, 1.25), q.get("cab", "#F26A1B"), 0.12, root, name="cabine")
        box((0.05, 1.8, 0.6), (2.01, 0, 1.6), "#1E2633", 0.1, root, rough=0.1)
        box((3.0, 2.15, 2.1), (-0.65, 0, 1.55), q.get("color", "#2E8C4F"), 0.08, root, name="laadbak")
        for x in (-1.8, -1.2, -0.6, 0, 0.5):
            box((0.08, 2.18, 1.9), (x, 0, 1.55), _shade(q.get("color", "#2E8C4F"), 0.85), 0.1, root)
        for y in (-0.55, 0.55):
            box((0.5, 0.5, 0.75), (-2.45, y, 0.55), "#5A5F68", 0.2, root, name="container")
    elif k == "klembord":  # examenformulier; tekst 'GESLAAGD', streep: true = doorgestreept
        box((0.5, 0.03, 0.66), (0, 0, 0), "#8A5A3B", 0.1, root, name="bord")
        box((0.44, 0.032, 0.56), (0, -0.003, -0.03), "#FAFAF6", 0, root, name="papier")
        box((0.18, 0.05, 0.08), (0, -0.01, 0.31), "#B8C0C8", 0.3, root, name="clip")
        for i in range(6):
            box((0.3 - 0.04 * (i % 3), 0.034, 0.014), (-0.04, -0.005, 0.19 - i * 0.055), "#9AA0A8", 0, root)
        if q.get("text", "GESLAAGD"):
            text3d(q.get("text", "GESLAAGD"), 0.095, (0, -0.03, -0.2), q.get("ink", "#2E8C4F"), root)
        if q.get("streep"):
            box((0.48, 0.04, 0.035), (0, -0.045, -0.2), "#D8202A", 0.2, root, rot=(0, -6, 0), name="streep")
    elif k == "muur":  # bakstenen muurtje; w = breedte, rijen = hoogte, ring: true = vierkant om iets heen
        c = q.get("color", "#B5502F")
        bw, bh, bd = 0.16, 0.07, q.get("dikte", 0.08)
        rows, w = q.get("rijen", 4), q.get("w", 0.8)
        rnd = random.Random(q.get("seed", 4))
        sides = [(0, -w / 2, 0), (0, w / 2, 0), (-w / 2, 0, 90), (w / 2, 0, 90)] if q.get("ring") else [(0, 0, 0)]
        for (sx, sy, a) in sides:
            wall = empty("muur", (sx, sy, 0), (0, 0, a), root)
            ww = w + bd if q.get("ring") else w
            n = max(1, int(round(ww / bw)))
            bw_ = ww / n
            box((ww - 0.02, bd * 0.7, rows * bh - 0.01), (0, 0, rows * bh / 2), "#D8D0C0", 0, wall, name="voeg")
            for r in range(rows):
                if r % 2:
                    edges = [-ww / 2] + [-ww / 2 + bw_ / 2 + i * bw_ for i in range(n)] + [ww / 2]
                else:
                    edges = [-ww / 2 + i * bw_ for i in range(n + 1)]
                for x0, x1 in zip(edges, edges[1:]):
                    box((x1 - x0 - 0.014, bd, bh - 0.014), ((x0 + x1) / 2, 0, bh / 2 + r * bh),
                        _shade(c, rnd.uniform(0.82, 1.12)), 0.12, wall, name="steen")
    elif k == "paspoort":  # bordeauxrood paspoort met gouden wapen; voorkant naar -y
        box((0.13, 0.016, 0.18), (0, 0, 0), q.get("color", "#6E1A2A"), 0.1, root, name="paspoort")
        cyl(0.032, 0.004, (0, -0.0095, -0.005), "#D9B23A", root, rot=(90, 0, 0), seg=12, emit=0.3)
        text3d("PASPOORT", 0.017, (0, -0.011, 0.06), "#D9B23A", root, extrude=0.002, emit=0.3)
    elif k == "besluit":  # open zwarte map met een getekend vel (handtekening als zigzag); voorkant naar -y
        w, h = 0.36, 0.46
        box((w * 2 + 0.02, 0.02, h), (0, 0, 0), "#16161A", 0.05, root, name="map")
        box((0.012, 0.024, h), (0, -0.002, 0), "#2A2A30", 0, root, name="rug")
        cyl(0.07, 0.004, (-w / 2, -0.012, 0.06), "#D9B23A", root, rot=(90, 0, 0), seg=16, emit=0.4)
        box((w * 0.86, 0.022, h * 0.88), (w / 2 + 0.01, -0.004, 0), "#FAFAF6", 0, root, name="vel")
        text3d(q.get("text", "VOLGEND\nJAAR WEER"), q.get("size", 0.06), (w / 2 + 0.01, -0.017, 0.12), "#1A1A1A", root, extrude=0.002)
        for i in range(3):
            box((0.22, 0.024, 0.008), (w / 2 + 0.01, -0.006, 0.02 - i * 0.035), "#A8AEB6", 0, root)
        rnd = random.Random(9)
        pts, x = [], w / 2 - 0.12
        while x < w / 2 + 0.14:
            pts.append((x, -0.15 + (0.07 if len(pts) % 2 else 0) * rnd.uniform(0.7, 1.15) + (x - w / 2) * 0.12))
            x += rnd.uniform(0.014, 0.022)
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, z1 - z0)
            box((L + 0.004, 0.026, 0.008), ((x0 + x1) / 2, -0.008, (z0 + z1) / 2), "#0E0E12", 0, root,
                rot=(0, -math.degrees(math.atan2(z1 - z0, x1 - x0)), 0), name="handtekening")
    elif k == "slee":  # oranje reddingsslee (akja) van de pistedienst; lang langs y, trekstangen naar -y
        c = q.get("color", "#F26A1B")
        box((0.72, 2.0, 0.08), (0, 0, 0.06), c, 0.3, root, name="bodem")
        for sx in (1, -1):
            box((0.08, 2.0, 0.26), (sx * 0.34, 0, 0.18), c, 0.3, root, name="rand")
        box((0.72, 0.08, 0.26), (0, 0.98, 0.18), c, 0.3, root)
        box((0.72, 0.3, 0.2), (0, -1.05, 0.16), c, 0.3, root, rot=(-30, 0, 0), name="neus")
        for sx in (1, -1):
            box((0.04, 1.0, 0.04), (sx * 0.3, -1.65, 0.62), "#2A2A30", 0.2, root, rot=(-22, 0, 0), name="stang")
        box((0.72, 0.05, 0.05), (0, -2.12, 0.8), "#2A2A30", 0.2, root, name="handvat")
        box((0.5, 0.012, 0.22), (0, 1.03, 0.2), "#F4F4F4", 0, root)
        box((0.22, 0.014, 0.06), (0, 1.04, 0.2), "#D8202A", 0, root)
        box((0.06, 0.014, 0.18), (0, 1.04, 0.2), "#D8202A", 0, root)
    elif k == "pistebord":  # paal met een vierkant pistebord (kleur) en tekst; voorkant naar -y
        cyl(0.04, 1.6, (0, 0, 0.8), "#C8C8CC", root, seg=8)
        box((0.5, 0.04, 0.5), (0, -0.04, 1.45), q.get("color", "#141414"), 0.1, root, name="bord")
        text3d(q.get("text", "ZWART"), q.get("size", 0.11), (0, -0.065, 1.45), q.get("ink", "#F4F4F4"), root)
        if q.get("text2"):  # tweede bord eronder (bv. de rode piste)
            box((0.5, 0.04, 0.3), (0, -0.04, 1.02), q.get("color2", "#D8202A"), 0.1, root, name="bord2")
            text3d(q["text2"], q.get("size", 0.11) * 0.8, (0, -0.065, 1.02), "#F4F4F4", root)
    elif k == "boterham":  # staand sneetje brood met korst, voorkant naar -y
        c = q.get("color", "#E8C48A")
        box((0.3, 0.035, 0.24), (0, 0, 0.12), "#A8692E", 0.15, root, name="korst")
        box((0.27, 0.045, 0.21), (0, 0, 0.12), c, 0.1, root, name="kruim")
        for sx in (1, -1):
            sphere(0.085, (sx * 0.075, 0, 0.25), "#A8692E", root, scale=(1, 0.21, 0.75), seg=(10, 6))
            sphere(0.072, (sx * 0.075, 0, 0.245), c, root, scale=(1, 0.32, 0.75), seg=(10, 6))
    elif k == "pot":  # pot stoofpeertjes uit de supermarkt: rood sap, gouden deksel, etiket met text
        cyl(0.11, 0.24, (0, 0, 0.12), q.get("color", "#9A2E3A"), root, seg=16, rough=0.12, spec=1.0)
        cyl(0.115, 0.05, (0, 0, 0.265), "#D4AF37", root, seg=16, rough=0.3, spec=0.8)
        box((0.17, 0.02, 0.11), (0, -0.104, 0.12), "#F4EEDC", 0.05, root, name="etiket")
        text3d(q.get("text", "STOOF-\nPEREN"), q.get("size", 0.03), (0, -0.116, 0.12), "#7A1E26", root)
    elif k == "stoofpeer":  # gestoofd peertje, rood en glanzend
        c = q.get("color", "#8E2A35")
        sphere(0.05, (0, 0, 0.05), c, root, seg=(10, 8), rough=0.15, spec=1.0)
        sphere(0.035, (0, 0, 0.11), c, root, scale=(1, 1, 1.3), seg=(10, 8), rough=0.15, spec=1.0)
        cyl(0.006, 0.04, (0, 0, 0.165), "#4A2E1A", root, seg=5)
    elif k == "zon":
        sphere(q.get("r", 1.2), (0, 0, 0), "#FFE066", root, seg=(14, 10), emit=q.get("glow", 6))
    elif k == "kapstok":  # staande kapstok met jassen; omgevallen = rot [0, 80, 0] in het script
        wood = q.get("color", "#3A2A20")
        cyl(0.25, 0.05, (0, 0, 0.025), wood, root, seg=12)
        cyl(0.035, 1.8, (0, 0, 0.9), wood, root, seg=8)
        sphere(0.055, (0, 0, 1.83), wood, root, seg=(8, 6))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            box((0.2 if dx else 0.03, 0.2 if dy else 0.03, 0.03), (0.1 * dx, 0.1 * dy, 1.7), wood, 0.3, root)
        box((0.42, 0.16, 0.85), (0.22, 0, 1.22), q.get("coat", "#2F3B4C"), 0.3, root, name="jas")
        box((0.16, 0.4, 0.72), (0, -0.21, 1.3), q.get("coat2", "#8A3A2A"), 0.3, root, name="jas2")
        box((0.07, 0.05, 0.55), (-0.17, 0, 1.4), q.get("scarf", "#D8B03A"), 0.3, root, name="sjaal")
    elif k == "lamp_post":
        cyl(0.05, 3.2, (0, 0, 1.6), "#2A2E36", root, seg=8)
        box((0.3, 0.3, 0.25), (0, 0, 3.25), "#2A2E36", 0.2, root)
        box((0.24, 0.24, 0.12), (0, 0, 3.08), "#FFD9A0", 0.1, root, emit=12)
    elif k == "koe":  # koe met vlekken en een koebel; kop wijst naar +x
        wit, vlek = q.get("color", "#F4F1EA"), q.get("vlek", "#1E1E22")
        box((1.5, 0.78, 0.72), (0, 0, 1.0), wit, 0.25, root, name="koe")
        rnd = random.Random(q.get("seed", 4))
        for i in range(7):  # vlekken op de flanken en de rug
            x, z = rnd.uniform(-0.6, 0.5), rnd.uniform(0.8, 1.25)
            sx_, sz_ = rnd.uniform(0.25, 0.45), rnd.uniform(0.18, 0.32)
            side = rnd.choice((1, -1))
            box((sx_, 0.02, sz_), (x, side * 0.395, z), vlek, 0.3, root, name="vlek")
        for i in range(3):
            box((rnd.uniform(0.25, 0.4), rnd.uniform(0.2, 0.35), 0.02), (rnd.uniform(-0.5, 0.4), rnd.uniform(-0.2, 0.2), 1.365), vlek, 0.3, root)
        for x in (0.55, -0.55):
            for y in (0.25, -0.25):
                box((0.17, 0.17, 0.66), (x, y, 0.33), wit, 0.2, root, name="poot")
                box((0.18, 0.18, 0.1), (x, y, 0.05), "#3A2A20", 0.2, root, name="hoef")
        box((0.42, 0.38, 0.2), (-0.15, 0, 0.6), "#F2A7B0", 0.5, root, name="uier")
        box((0.42, 0.44, 0.48), (0.92, 0, 1.3), wit, 0.25, root, name="kop")
        box((0.16, 0.4, 0.26), (1.18, 0, 1.17), "#F2A7B0", 0.35, root, name="snuit")
        for y in (0.09, -0.09):
            sphere(0.035, (1.265, y, 1.2), "#5A2A30", root, seg=(6, 4))
        for y in (0.18, -0.18):
            sphere(0.06, (1.1, y, 1.42), "#FFFFFF", root, seg=(8, 6))
            sphere(0.035, (1.15, y * 1.05, 1.42), "#111111", root, seg=(6, 4))
            box((0.08, 0.2, 0.1), (0.82, y * 1.6, 1.46), wit, 0.3, root, rot=(y * 100, 0, 0), name="oor")
            cyl(0.035, 0.18, (0.86, y * 1.1, 1.6), "#EFE3C2", root, r2=0.012, seg=6, rot=(y * -120, 0, 0), name="hoorn")
        cyl(0.025, 0.6, (-0.78, 0, 0.95), wit, root, seg=5, rot=(0, -15, 0), name="staart")
        sphere(0.06, (-0.86, 0, 0.66), vlek, root, seg=(6, 4))
        if q.get("bel", True):  # koebel aan een rode band
            box((0.06, 0.46, 0.08), (0.72, 0, 1.08), "#C8202A", 0.3, root, name="band")
            cyl(0.1, 0.2, (0.78, 0, 0.92), "#D8B54A", root, r2=0.07, seg=10, rough=0.25, spec=0.9, name="koebel")
    elif k == "vlaai":  # koeienvlaai: drie platte bruine lagen, glimmend
        for (r, z) in ((0.32, 0.03), (0.23, 0.08), (0.13, 0.12)):
            sphere(r, (0, 0, z), "#5A3A1E", root, scale=(1, 1, 0.3), seg=(10, 6), rough=0.15, spec=0.8)
    elif k == "sneeuwhoop":  # vies hoopje sneeuw (van de sneeuwschuiver)
        rnd = random.Random(q.get("seed", 6))
        for i in range(q.get("n", 7)):
            r = rnd.uniform(0.25, 0.45)
            sphere(r, (rnd.uniform(-0.35, 0.35), rnd.uniform(-0.3, 0.3), rnd.uniform(0.0, 0.25)), "#F2F4F6", root,
                   scale=(1.2, 1, 0.7), seg=(8, 6), rough=0.9)
        for i in range(q.get("vies", 9)):  # grind en modder
            sphere(rnd.uniform(0.04, 0.09), (rnd.uniform(-0.55, 0.55), rnd.uniform(-0.45, 0.45), rnd.uniform(0.05, 0.4)),
                   rnd.choice(["#7A6A58", "#5E5348", "#8C8070"]), root, seg=(5, 4))
    elif k == "sneeuwpop":  # sneeuwpop; color: "#8A7560" = bruin; gesmolten: true = alleen een plasje met wortel en muts
        c = q.get("color", "#F4F7FB")
        if q.get("gesmolten"):
            sphere(0.42, (0, 0, 0.02), c, root, scale=(1.3, 1, 0.16), seg=(10, 6), rough=0.2, spec=0.7)
            cyl(0.04, 0.24, (0.1, -0.1, 0.1), "#F26A1B", root, r2=0.0, seg=8, rot=(80, 0, 30))
            cyl(0.16, 0.06, (-0.15, 0.12, 0.08), q.get("muts", "#C8202A"), root, seg=10, rot=(15, 0, 0))
            for (x, y) in ((0.25, 0.1), (-0.05, -0.2)):
                sphere(0.035, (x, y, 0.08), "#1A1A1A", root, seg=(6, 4))
        else:
            for (r, z) in ((0.32, 0.28), (0.24, 0.78), (0.17, 1.14)):
                sphere(r, (0, 0, z), c, root, seg=(12, 8), rough=0.9)
            for x in (0.06, -0.06):
                sphere(0.025, (x, -0.155, 1.18), "#1A1A1A", root, seg=(6, 4))
            for z in (0.7, 0.85):
                sphere(0.025, (0, -0.235, z), "#1A1A1A", root, seg=(6, 4))
            cyl(0.03, 0.18, (0, -0.24, 1.12), "#F26A1B", root, r2=0.0, seg=8, rot=(90, 0, 0), name="wortel")
            for sx in (1, -1):
                cyl(0.015, 0.42, (sx * 0.38, 0, 0.88), "#5A3A22", root, seg=5, rot=(0, sx * 60, 0), name="tak")
            if q.get("muts", True):
                cyl(0.15, 0.16, (0, 0, 1.33), q.get("muts_kleur", "#C8202A"), root, seg=10)
                sphere(0.05, (0, 0, 1.44), "#F4F4F4", root, seg=(6, 4))
    elif k == "accordeon":  # accordeon, vasthouden met pose: table
        rood = q.get("color", "#C8202A")
        for sx in (1, -1):
            box((0.1, 0.24, 0.36), (sx * 0.2, 0, 0), rood, 0.15, root)
        for i in range(7):  # balg
            box((0.04, 0.22, 0.33), (-0.13 + i * 0.043, 0, 0), "#1E1E22" if i % 2 else "#F4F1EA", 0.3, root)
        for j in range(6):  # toetsen
            box((0.02, 0.03, 0.045), (0.258, -0.06, -0.13 + j * 0.052), "#F4F4F4", 0.1, root)
    elif k == "regen":  # regenstrepen in een blok van 6 x 6 m
        rnd = random.Random(q.get("seed", 2))
        for i in range(q.get("n", 120)):
            cyl(0.006, 0.35, (rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(0.2, 4)), "#B8C8DA", root, seg=4, rot=(0, 8, 0))
    elif k == "kalkoen":  # gebraden kalkoen op een schaal, poten naar +x; poten: 2 | 1 | 0
        loopt = q.get("loopt")  # loopt: true = zonder schaal, op twee pootjes (zet hem op z 0.42)
        if loopt:
            for sx, a in ((0.09, 14), (-0.09, -14)):
                cyl(0.028, 0.42, (sx, 0, -0.16), "#E8A33A", root, seg=6, rot=(a, 0, 0))
                for r in (-30, 0, 30):
                    box((0.03, 0.12, 0.02), (sx, -0.04 + math.sin(math.radians(a)) * 0.2, -0.36), "#E8A33A", 0.2, root, rot=(0, 0, r))
        else:
            cyl(0.44, 0.03, (0, 0, 0.015), "#EDEDED", root, seg=22, rough=0.2, spec=0.6, scale=(1, 0.75, 1))
        br = q.get("color", "#A65A24")
        sphere(0.27, (0, 0, 0.16), br, root, scale=(1.15, 0.92, 0.62), seg=(16, 10), rough=0.3, spec=0.8)
        sphere(0.2, (-0.02, 0, 0.25), _shade(br, 1.18), root, scale=(1.05, 0.85, 0.45), seg=(14, 8), rough=0.25, spec=0.9)
        for sy in (1, -1)[: int(q.get("poten", 2))]:
            _poot(root, (0.2, sy * 0.16, 0.17), (0, -18, sy * 12))
        rnd = random.Random(q.get("seed", 3))
        for i in range(0 if loopt else 10):  # spruitjes en worteltjes op de schaal
            a = i / 10 * math.tau + rnd.uniform(-0.2, 0.2)
            x, y = math.cos(a) * 0.37, math.sin(a) * 0.26
            if i % 2:
                sphere(0.035, (x, y, 0.05), "#4E8B2F", root, seg=(7, 5))
            else:
                box((0.09, 0.03, 0.03), (x, y, 0.045), "#E8792B", 0.4, root, rot=(0, 0, math.degrees(a)))
    elif k == "kalkoenpoot":  # losse kalkoenpoot (vliegt door de lucht), bot wijst naar +x
        _poot(root)
    elif k == "hart":  # los rood hartje dat naar -y kijkt
        _hart(root, (0, 0, 0), q.get("r", 0.1), (90, 0, 0), q.get("color", "#E0283A"))
    elif k == "naamkaartje":  # gevouwen naamkaartje (tentje) met naam en hartje, voorkant naar -y
        w, h = q.get("w", 0.26), q.get("h", 0.11)
        rz = h * math.cos(math.radians(17))
        for sgn in (-1, 1):
            pv = empty("vouw", (0, 0, rz), (sgn * 17, 0, 0), root)
            box((w, 0.006, h), (0, 0, -h / 2), q.get("color", "#FBF8F0"), 0.05, pv, rough=0.6)
            if sgn == -1:
                box((w * 0.92, 0.007, 0.012), (0, -0.001, -0.014), q.get("rand", "#C8202A"), 0, pv)
                hart = q.get("hart", True)
                text3d(q.get("text", "KEVIN"), q.get("size", 0.05), (-0.022 if hart else 0, -0.006, -h * 0.56), q.get("ink", "#1E1E22"), pv, extrude=0.002)
                if hart:
                    _hart(pv, (w * 0.34, -0.007, -h * 0.56), 0.02, (90, 0, 0))
    elif k == "jus":  # juskom met tuit en oor
        c = q.get("color", "#F4F1EA")
        cyl(0.13, 0.012, (0, 0, 0.006), c, root, seg=14, scale=(1.7, 1.1, 1))
        cyl(0.1, 0.07, (0, 0, 0.05), c, root, r2=0.13, seg=14, rough=0.2, spec=0.6, scale=(1.5, 1, 1))
        cyl(0.115, 0.01, (0, 0, 0.082), "#5A2E12", root, seg=14, rough=0.15, spec=0.9, scale=(1.5, 1, 1))
        box((0.08, 0.06, 0.03), (0.21, 0, 0.085), c, 0.3, root, rot=(0, -20, 0))
        box((0.03, 0.03, 0.08), (-0.2, 0, 0.08), c, 0.4, root, rot=(0, 30, 0))
    elif k == "mes":  # vleesmes: lemmet naar +x, zwart heft
        box((0.12, 0.025, 0.03), (-0.06, 0, 0), "#1E1E22", 0.3, root)
        box((0.24, 0.004, 0.045), (0.12, 0, 0.004), "#D6DADF", 0.1, root, rough=0.15)
        box((0.06, 0.0045, 0.03), (0.25, 0, -0.002), "#D6DADF", 0.1, root, rot=(0, -25, 0), rough=0.15)
    elif k == "wijnglas":  # wijnglas (gestileerd); vol = 0..1, spat: true = de wijn spat eruit
        g = "#DCEFF5"
        dr = q.get("drink", "#7A1428")
        cyl(0.05, 0.008, (0, 0, 0.004), g, root, seg=12, rough=0.05, spec=1.0)
        cyl(0.007, 0.11, (0, 0, 0.06), g, root, seg=6, rough=0.05, spec=1.0)
        vol, hb = q.get("vol", 0.5), 0.11
        wh = hb * vol
        if wh > 0:
            cyl(0.032, wh, (0, 0, 0.115 + wh / 2), dr, root, r2=0.032 + 0.02 * vol, seg=12, rough=0.1, spec=0.9)
        cyl(0.032 + 0.02 * vol, hb - wh, (0, 0, 0.115 + wh + (hb - wh) / 2), g, root, r2=0.052, seg=12, rough=0.05, spec=1.0)
        if q.get("spat"):
            rnd = random.Random(5)
            for i in range(14):
                a, r = rnd.uniform(0, math.tau), rnd.uniform(0.04, 0.14)
                sphere(rnd.uniform(0.008, 0.02), (math.cos(a) * r, math.sin(a) * r * 0.5, 0.22 + rnd.uniform(0, 0.14)), dr, root,
                       seg=(6, 4), rough=0.1, spec=0.9)
    elif k == "fototoestel":  # camera, lens naar -y; flits: true = de flits gaat af
        box((0.2, 0.08, 0.13), (0, 0, 0), "#26262B", 0.2, root)
        cyl(0.045, 0.07, (0.02, -0.07, -0.005), "#1A1A1E", root, seg=14, rot=(90, 0, 0))
        cyl(0.03, 0.005, (0.02, -0.106, -0.005), "#3A5A8A", root, seg=14, rot=(90, 0, 0), rough=0.05, spec=1.0)
        box((0.05, 0.03, 0.03), (-0.06, -0.03, 0.08), "#3A3A40", 0.2, root)
        box((0.04, 0.005, 0.02), (-0.06, -0.047, 0.08), "#FFFFFF", 0, root, emit=30 if q.get("flits") else 0.5)
        if q.get("flits"):
            sphere(0.09, (-0.06, -0.09, 0.08), "#FFFFFF", root, emit=40, seg=(8, 6))
    elif k == "brommer":  # scooter, rijrichting +x
        c = q.get("color", "#2B2B30")
        for x in (0.5, -0.45):
            cyl(0.2, 0.1, (x, 0, 0.2), "#1A1A1E", root, seg=16, rot=(90, 0, 0))
            cyl(0.1, 0.11, (x, 0, 0.2), "#B8C0C8", root, seg=12, rot=(90, 0, 0), rough=0.2, spec=0.9)
        box((0.85, 0.34, 0.3), (-0.2, 0, 0.42), c, 0.35, root, name="achterkap")
        box((0.42, 0.22, 0.08), (0.12, 0, 0.27), c, 0.3, root, name="treeplank")
        box((0.12, 0.38, 0.6), (0.38, 0, 0.55), c, 0.3, root, rot=(0, -15, 0), name="schild")
        box((0.55, 0.3, 0.1), (-0.25, 0, 0.62), "#1E1E22", 0.4, root, name="zadel")
        cyl(0.02, 0.4, (0.5, 0, 0.88), "#B8C0C8", root, seg=6, rot=(0, -15, 0))
        box((0.06, 0.62, 0.04), (0.46, 0, 1.08), "#1E1E22", 0.3, root, name="stuur")
        sphere(0.06, (0.57, 0, 0.92), "#FFF6D0", root, emit=q.get("licht", 2), seg=(8, 6))
        box((0.12, 0.14, 0.08), (0.53, 0, 0.36), c, 0.3, root, rot=(0, -40, 0), name="spatbord")
        if q.get("uitlaat", True):
            cyl(0.035, 0.35, (-0.45, -0.17, 0.25), "#9A9EA6", root, seg=8, rot=(0, 80, 0), rough=0.2, spec=0.9)
        box((0.3, 0.005, 0.07), (-0.25, -0.172, 0.45), q.get("streep", "#F2C230"), 0, root)
        box((0.3, 0.005, 0.07), (-0.25, 0.172, 0.45), q.get("streep", "#F2C230"), 0, root)
    elif k == "munten":  # hoopje consumptiemunten (plastic)
        rnd = random.Random(q.get("seed", 6))
        cols = q.get("kleuren", ["#F2C230", "#E8459A", "#3CC8F0"])
        for i in range(q.get("n", 12)):
            cyl(0.035, 0.008, (rnd.uniform(-0.1, 0.1), rnd.uniform(-0.08, 0.08), 0.005 + 0.009 * (i % 4)), rnd.choice(cols), root, seg=14,
                rot=(rnd.uniform(-12, 12), rnd.uniform(-12, 12), 0), rough=0.3, spec=0.6)
    elif k == "bar":  # bar langs x (klanten aan de -y-kant), met taps en bierglazen
        w = q.get("w", 3.0)
        box((w, 0.7, 1.05), (0, 0, 0.525), q.get("color", "#2A1E2E"), 0.05, root)
        box((w + 0.1, 0.8, 0.06), (0, 0, 1.08), q.get("blad", "#5A3A2A"), 0.1, root, rough=0.3)
        box((w, 0.02, 0.04), (0, -0.36, 0.9), q.get("led", "#3CC8F0"), 0, root, emit=6)
        for x in (-0.4, 0.0, 0.4):
            cyl(0.03, 0.35, (x, 0.15, 1.28), "#C9CDD2", root, seg=8, rough=0.2, spec=0.9)
            box((0.05, 0.04, 0.12), (x, 0.15, 1.5), "#1E1E22", 0.3, root)
        for x in q.get("glazen", [-1.0, -0.8, 0.9, 1.1]):
            cyl(0.04, 0.16, (x, -0.15, 1.19), "#F2C230", root, seg=10, rough=0.1, spec=0.9)
            cyl(0.041, 0.04, (x, -0.15, 1.29), "#FFFFFF", root, seg=10, rough=0.6)
    elif k == "urinoir":  # rij urinoirs tegen een betegelde muur (muur op y = 0, urinoirs naar -y)
        n, sp = q.get("n", 4), q.get("tussen", 0.8)
        W = n * sp + 0.6
        if q.get("muur", True):  # muur: false = camera 'vanuit het urinoir' naar de gezichten
            box((W, 0.1, 2.6), (0, 0.05, 1.3), q.get("tegel", "#E8EEF0"), 0, root, rough=0.3)
            for i in range(int(W / 0.2) + 1):
                box((0.008, 0.012, 2.6), (-W / 2 + i * 0.2, -0.002, 1.3), "#B8C4CA", 0, root)
            for j in range(13):
                box((W, 0.012, 0.008), (0, -0.002, j * 0.2), "#B8C4CA", 0, root)
        for i in range(n):
            x = (i - (n - 1) / 2) * sp
            box((0.36, 0.3, 0.62), (x, -0.15, 0.82), "#FAFAFA", 0.45, root, rough=0.15)
            sphere(0.12, (x, -0.29, 0.86), "#C9D3D8", root, scale=(1, 0.25, 1.6), seg=(12, 8), rough=0.1)
            if q.get("muur", True):
                cyl(0.02, 0.4, (x, -0.03, 1.32), "#B8C0C8", root, seg=6, rough=0.2, spec=0.9)
            if i < n - 1:
                box((0.03, 0.5, 0.8), (x + sp / 2, -0.25, 1.0), q.get("schot", "#5A6470"), 0.1, root)
    elif k == "dranghek":  # dranghekken langs de x-as; n stuks
        n, L = q.get("n", 3), 2.0
        for i in range(n):
            x0 = (i - (n - 1) / 2) * (L + 0.05)
            for z in (0.15, 1.0):
                cyl(0.02, L, (x0, 0, z), "#B8C0C8", root, seg=6, rot=(0, 90, 0), rough=0.3, spec=0.8)
            for k2 in range(11):
                cyl(0.008, 0.85, (x0 - L / 2 + 0.1 + k2 * 0.18, 0, 0.575), "#B8C0C8", root, seg=5, rough=0.3, spec=0.8)
            for sx in (-1, 1):
                box((0.04, 0.5, 0.03), (x0 + sx * (L / 2 - 0.05), 0, 0.02), "#9AA0A8", 0.2, root)
    elif k == "kaasplak":  # plastic kaas: oranje plak die niet smelt of buigt; n = stapel
        rnd = random.Random(q.get("seed", 4))
        for i in range(q.get("n", 1)):
            box((0.11, 0.11, 0.006), (rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01), 0.003 + i * 0.0065),
                q.get("color", "#F59A1B"), 0.05, root, rot=(0, 0, rnd.uniform(-12, 12)), rough=0.12, spec=1.0)
    elif k == "vlaggetje":  # prikker met een wit vlaggetje en tekst (tekst leesbaar vanaf -y)
        cyl(0.003, q.get("h", 0.16), (0, 0, q.get("h", 0.16) / 2), "#E8D2A0", root, seg=5)
        w = q.get("w", 0.11)
        box((w, 0.004, 0.05), (w / 2, 0, q.get("h", 0.16) - 0.03), q.get("color", "#FAFAFA"), 0, root)
        text3d(q.get("text", "SCHNITZEL"), q.get("size", 0.022), (w / 2, -0.004, q.get("h", 0.16) - 0.037), q.get("ink", "#C21818"), root)
    elif k == "schnitzel":  # gepaneerde schnitzel; zool: true = het is een schoenzool met paneermeel; hap: true = er is een hap uit
        rnd = random.Random(q.get("seed", 6))
        if q.get("zool"):
            sphere(0.14, (0, 0, 0.018), "#2B2B30", root, scale=(1.25, 0.62, 0.14), seg=(14, 8), rough=0.8)
            sphere(0.1, (0.07, 0, 0.034), "#3A3A40", root, scale=(1.0, 0.75, 0.08), seg=(12, 6), rough=0.8)
            for i in range(7):  # profiel
                box((0.012, 0.15, 0.008), (-0.13 + i * 0.042, 0, 0.038), "#1C1C20", 0, root)
            for i in range(26):  # paneermeel dat er nog aan plakt
                box((0.018, 0.018, 0.01), (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.06, 0.06), 0.04), "#C98A3A", 0.3, root,
                    rot=(rnd.uniform(0, 40), 0, rnd.uniform(0, 90)))
        else:
            c = q.get("color", "#B8702A")
            sphere(0.14, (0, 0, 0.016), c, root, scale=(1.2, 0.75, 0.13), seg=(14, 8), rough=0.85)
            for i in range(30):  # kruimels
                sphere(0.011, (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.08, 0.08), 0.03), _shade(c, rnd.uniform(0.8, 1.15)), root,
                       seg=(5, 3), rough=0.9)
            if q.get("hap"):
                sphere(0.05, (0.15, -0.02, 0.02), q.get("bord", "#FAFAFA"), root, scale=(1, 1, 0.5), seg=(10, 6), rough=0.2)
            if q.get("citroen", True):
                sphere(0.035, (-0.08, -0.03, 0.045), "#F5DA3A", root, scale=(1, 0.5, 0.35), seg=(8, 6), rough=0.4)
        if q.get("vlag"):
            vl = prop("vlaggetje", {"text": q["vlag"]}, root)
            vl.location = (-0.04, 0.02, 0.02)
    elif k == "mousse":  # glazen coupe met chocolademousse (of jus) en een toef slagroom
        cyl(0.035, 0.01, (0, 0, 0.005), "#DCEFF5", root, seg=12, rough=0.05, spec=1.0)
        cyl(0.008, 0.06, (0, 0, 0.04), "#DCEFF5", root, seg=6, rough=0.05, spec=1.0)
        cyl(0.04, 0.07, (0, 0, 0.1), "#DCEFF5", root, r2=0.065, seg=14, rough=0.05, spec=1.0)
        cyl(0.058, 0.055, (0, 0, 0.1), q.get("color", "#5A3420"), root, r2=0.063, seg=14, rough=0.25 if not q.get("jus") else 0.08, spec=0.7)
        if q.get("toef", True):
            sphere(0.03, (0, 0, 0.135), "#FAF6EE", root, scale=(1, 1, 0.8), seg=(10, 6), rough=0.6)
        if q.get("lepel"):
            lp = prop("lepel", {}, root)
            lp.location, lp.rotation_euler = (0.01, 0, 0.13), (0, math.radians(-50), 0)
    elif k == "lepel":  # lepel langs +x
        box((0.12, 0.014, 0.006), (0.06, 0, 0), "#C9CDD2", 0.4, root, rough=0.15, spec=1.0)
        sphere(0.025, (-0.02, 0, 0), "#C9CDD2", root, scale=(1.3, 0.9, 0.3), seg=(10, 6), rough=0.15, spec=1.0)
        if q.get("vol"):
            sphere(0.02, (-0.02, 0, 0.006), q.get("vol"), root, scale=(1.2, 0.8, 0.4), seg=(8, 6), rough=0.1, spec=0.8)
    elif k == "broodje":  # bolletje; beleg: kaas | schnitzel | zool steekt eruit
        c = q.get("color", "#C98A45")
        bel = q.get("beleg")
        if not bel:
            sphere(0.07, (0, 0, 0.04), c, root, scale=(1.1, 0.85, 0.5), seg=(12, 8), rough=0.7)
        else:
            sphere(0.07, (0, 0, 0.028), c, root, scale=(1.1, 0.85, 0.38), seg=(12, 8), rough=0.7)
            if bel == "kaas":
                box((0.13, 0.13, 0.006), (0, 0, 0.057), "#F59A1B", 0.05, root, rot=(0, 0, 18), rough=0.12, spec=1.0)
            elif bel == "schnitzel":
                sphere(0.085, (0, 0, 0.058), "#B8702A", root, scale=(1.15, 0.85, 0.13), seg=(10, 6), rough=0.85)
            elif bel == "zool":  # broodje schoenzool: zwart rubber met profiel
                sphere(0.085, (0, 0, 0.058), "#2B2B30", root, scale=(1.2, 0.9, 0.14), seg=(10, 6), rough=0.8)
                for i in range(5):
                    box((0.01, 0.12, 0.014), (-0.06 + i * 0.03, -0.02, 0.06), "#1C1C20", 0, root)
            sphere(0.07, (0, 0, 0.088), c, root, scale=(1.08, 0.83, 0.42), seg=(12, 8), rough=0.7)
    elif k == "bordstapel":  # stapel lege borden
        for i in range(q.get("n", 8)):
            cyl(0.17, 0.018, (0, 0, 0.01 + i * 0.02), "#FAFAFA", root, seg=16, rough=0.2)
    elif k == "buffet":  # buffet langs x (gasten aan de -y-kant): warmhoudbakken met eten, vlaggetjes en warmtelampen
        w = q.get("w", 3.0)
        box((w, 0.8, 0.88), (0, 0, 0.44), q.get("color", "#6B4325"), 0.05, root)
        for i in range(int(w / 0.3)):  # planken voorkant
            box((0.015, 0.02, 0.8), (-w / 2 + 0.15 + i * 0.3, -0.405, 0.44), _shade(q.get("color", "#6B4325"), 0.8), 0, root)
        box((w + 0.06, 0.86, 0.05), (0, 0, 0.905), "#C9CDD2", 0.05, root, rough=0.25, spec=0.9)
        inhoud = {"kaas": "#F59A1B", "schnitzel": "#B8702A", "mousse": "#5A3420", "jus": "#4A2410", "broodjes": "#C98A45",
                  "friet": "#F2C94C", "erwten": "#5DA03A", "aardappel": "#EFD98A", "worst": "#9A3B2A", "kool": "#C9D98A"}
        bakken = q.get("bakken", ["kaas", "schnitzel", "aardappel", "mousse", "jus"])
        n = len(bakken)
        sp = w / n
        rnd = random.Random(q.get("seed", 8))
        for i, b in enumerate(bakken):
            x = -w / 2 + sp * (i + 0.5)
            bw = sp - 0.08
            box((bw, 0.5, 0.1), (x, 0.02, 0.98), "#B8BEC4", 0.1, root, rough=0.2, spec=1.0)
            c = inhoud.get(b, "#AAAAAA")
            if b == "kaas":
                for j in range(int(bw / 0.1)):
                    for r in range(3):
                        box((0.11, 0.11, 0.03), (x - bw / 2 + 0.07 + j * 0.1, -0.12 + r * 0.13, 1.03), c, 0.05, root,
                            rot=(0, 0, rnd.uniform(-10, 10)), rough=0.12, spec=1.0)
            elif b in ("schnitzel", "worst"):
                box((bw - 0.04, 0.46, 0.04), (x, 0.02, 1.02), _shade(c, 0.85), 0.2, root, rough=0.8)
                for j in range(5):
                    sphere(0.1, (x - bw / 2 + 0.1 + j * (bw - 0.2) / 4, rnd.uniform(-0.1, 0.12), 1.05), c, root,
                           scale=(1.0, 0.7, 0.16), seg=(10, 6), rough=0.85, rot=(0, 0, rnd.uniform(-30, 30)))
            elif b in ("mousse", "jus"):  # mousse en jus zien er precies hetzelfde uit
                box((bw - 0.04, 0.46, 0.05), (x, 0.02, 1.02), c, 0.2, root, rough=0.15, spec=0.8)
                if b == "jus" or q.get("pollepel"):
                    cyl(0.012, 0.36, (x + 0.08, 0.1, 1.15), "#C9CDD2", root, seg=6, rot=(35, 0, 0), rough=0.15, spec=1.0)
            else:
                box((bw - 0.04, 0.46, 0.04), (x, 0.02, 1.02), _shade(c, 0.9), 0.2, root, rough=0.6)
                for j in range(14):
                    sphere(0.035 if b != "erwten" else 0.02, (x + rnd.uniform(-bw / 2 + 0.06, bw / 2 - 0.06), rnd.uniform(-0.16, 0.2), 1.05),
                           c, root, seg=(8, 6), rough=0.6, scale=(1.6, 0.6, 0.6) if b == "friet" else (1, 1, 0.8))
            namen = q.get("namen", {})
            if b in namen or q.get("vlaggen", True):
                vl = prop("vlaggetje", {"text": namen.get(b, b.upper()), "w": 0.2, "size": 0.035, "h": 0.22}, root)
                vl.location = (x - 0.1, -0.24, 1.0)
        if q.get("lampen", True):  # warmtelampen boven de bakken
            box((w, 0.06, 0.06), (0, 0.15, 1.62), "#2A2A2E", 0.1, root)
            for sx in (-w / 2 + 0.05, w / 2 - 0.05):
                cyl(0.025, 0.7, (sx, 0.15, 1.27), "#2A2A2E", root, seg=6)
            for i in range(n):
                x = -w / 2 + sp * (i + 0.5)
                cyl(0.09, 0.1, (x, 0.08, 1.55), "#2A2A2E", root, r2=0.05, seg=10)
                cyl(0.07, 0.01, (x, 0.08, 1.5), "#FF8A3A", root, seg=10, emit=8)
    elif k == "kleurboek":  # Bookberry Lane; standaard rechtop met de kaft naar -y (onderkant op z = 0)
        # open: true = plat opengeslagen, rechts een kleurplaat; plaat: plaat_leeg | plaat_half | plaat_klaar | pip_leeg | pip_klaar | pip_fout
        w = q.get("w", 0.42)
        if q.get("open"):
            for sx in (-1, 1):
                box((w, w, 0.014), (sx * w / 2, 0, 0.007), "#F6D3BE", 0.05, root, name="kaft")
                box((w * 0.96, w * 0.95, 0.02), (sx * w * 0.485, 0, 0.022), "#FBF8F0", 0.1, root, name="blad")
            pl = q.get("plaat", "plaat_half")
            plaatje(w * 0.88, w * 0.88, pl + ".jpg", (w * 0.485, 0, 0.0335), root, (0, 0, 0))
        else:
            box((w, 0.035, w), (0, 0, w / 2), "#F6D3BE", 0.05, root, name="boek")
            box((0.012, 0.027, w * 0.95), (w / 2 + 0.001, 0, w / 2), "#FBF8F0", 0, root, name="snee")
            plaatje(w * 0.995, w * 0.995, "boek_kaft.jpg", (0, -0.0185, w / 2), root)
    elif k == "kleurplaat":  # los vel rechtop, voorkant naar -y (onderkant op z = 0)
        w, h = q.get("w", 0.4), q.get("h", 0.4)
        box((w * 1.06, 0.012, h * 1.06), (0, 0, h / 2), "#FBF8F0", 0, root, name="vel")
        plaatje(w, h, q.get("plaat", "plaat_klaar") + ".jpg", (0, -0.008, h / 2), root)
    elif k == "stift":  # viltstift langs z, punt naar beneden (-z); dop: true = dop erop
        c = q.get("color", "#E93C8C")
        cyl(0.024, 0.2, (0, 0, 0.1), "#F4F4F4", root, seg=10, name="stift")
        cyl(0.0255, 0.05, (0, 0, 0.19), c, root, seg=10, name="achterkant")
        if q.get("dop"):
            cyl(0.027, 0.08, (0, 0, -0.01), c, root, seg=10, name="dop")
        else:
            cyl(0.008, 0.045, (0, 0, -0.022), c, root, r2=0.02, seg=8, name="punt")
    elif k == "stiften":  # losse stiften plat op tafel; n, r = straal
        rnd = random.Random(q.get("seed", 5))
        cols = ["#E93C8C", "#F2C230", "#2F7FD0", "#3FA66A", "#7A4FB8", "#F26A1B", "#3CC8F0", "#C8202A"]
        n, r = q.get("n", 8), q.get("r", 0.25)
        for i in range(n):
            st = prop("stift", {"color": cols[i % len(cols)], "dop": True}, root)
            st.location = (-r + 2 * r * (i + 0.5) / n, rnd.uniform(-0.06, 0.06), 0.027)
            st.rotation_euler = (math.radians(90), 0, math.radians(rnd.uniform(-35, 35)))
    elif k == "kartondoos":  # open kartonnen doos met tekst op de voorkant (-y); inhoud: telefoons | stiften
        w, d, h = q.get("size", (0.62, 0.42, 0.34))
        c = "#C39560"
        for sy in (-1, 1):
            box((w, 0.02, h), (0, sy * d / 2, h / 2), c, 0, root, name="zij")
            box((w, 0.02, 0.16), (0, sy * (d / 2 + 0.06), h + 0.03), _shade(c, 1.08), 0, root, rot=(sy * -50, 0, 0), name="flap")
        for sx in (-1, 1):
            box((0.02, d, h), (sx * w / 2, 0, h / 2), _shade(c, 0.9), 0, root, name="zij")
        box((w, d, 0.02), (0, 0, 0.01), c, 0, root, name="bodem")
        if q.get("text"):
            box((w * 0.86, 0.008, q.get("text_size", 0.12) * 1.25), (0, -d / 2 - 0.012, h * 0.45), "#F7F3EA", 0, root, name="etiket")
            text3d(q["text"], q.get("text_size", 0.12), (0, -d / 2 - 0.02, h * 0.45), "#1E1A18", root, extrude=0.002)
        for i in range(q.get("n", 5)):
            x = -w * 0.38 + w * 0.76 * i / max(1, q.get("n", 5) - 1)
            if q.get("inhoud", "telefoons") == "stiften":
                st = prop("stift", {"color": ["#E93C8C", "#F2C230", "#2F7FD0", "#3FA66A", "#7A4FB8", "#F26A1B"][i % 6], "dop": True}, root)
                st.location, st.scale = (x, (-0.06, 0.05)[i % 2], h + 0.12), (1.6, 1.6, 1.6)
                st.rotation_euler = (math.radians(180 - 12), math.radians((i % 3 - 1) * 16), 0)
            else:
                ph = prop("phone", {"screen": ["#58C8FF", "#FF8AB8", "#8AE07A"][i % 3], "glow": 2}, root)
                ph.location = (x, (-0.07, 0.06)[i % 2], h + 0.03)
                ph.rotation_euler = (math.radians(-8), math.radians((i % 3 - 1) * 14), 0)
    elif k == "eiland":  # klein tropisch eiland in zee, met palmboom en vlaggetje 2027
        cyl(1.6, 0.12, (0, 0, 0), "#2E9FC8", root, seg=28, rough=0.15, spec=0.8, name="zee")
        sphere(0.75, (0, 0, 0.0), "#F2DFA6", root, scale=(1, 0.8, 0.32), seg=(14, 8), rough=0.9, name="zand")
        for i in range(6):
            cyl(0.06, 0.2, (-0.2 + i * i * 0.008, 0, 0.28 + i * 0.17), _shade("#9A6B40", 1.0 + 0.08 * (i % 2)), root, r2=0.05, seg=8, rot=(0, 3 * i, 0), name="stam")
        for i in range(7):
            e = empty("blad", (0.02, 0, 1.24), (0, 0, i * 51.4), root)
            box((0.34, 0.15, 0.03), (0.17, 0, 0.03), "#3FA050", 0.3, e, rot=(0, -8, 0))
            box((0.32, 0.12, 0.03), (0.44, 0, -0.03), "#348A44", 0.3, e, rot=(0, 34, 0))
        for x, y in ((0.07, -0.08), (-0.05, -0.09)):
            sphere(0.06, (x, y, 1.17), "#6B4426", root, seg=(8, 6))
        cyl(0.014, 0.62, (0.42, -0.1, 0.42), "#E8E8E8", root, seg=6)
        box((0.36, 0.015, 0.2), (0.6, -0.1, 0.63), "#E8459A", 0.05, root, name="vlag")
        text3d("2027", 0.13, (0.6, -0.115, 0.63), "#FFFFFF", root, extrude=0.002)
    elif k == "blik":  # blik witte bonen (eigen ontwerp), h 0.24
        _blik(root, (0, 0, 0), q.get("color", "#E8572A"))
        if q.get("tekst", True):
            box((0.17, 0.02, 0.07), (0, -0.095, 0.12), "#FFF6E0", 0.1, root)
            text3d("BONEN", 0.055, (0, -0.109, 0.12), "#1E1E22", root, extrude=0.002)
    elif k == "blikkentoren":  # piramide van blikken; rijen = hoogte; om: true = alles ligt verspreid over de grond
        n = q.get("rijen", 6)
        rnd = random.Random(q.get("seed", 4))
        kl = ("#E8572A", "#F2C230", "#2E8C4F")
        if q.get("om"):
            for i in range(q.get("n", 34)):
                b = empty("b", (rnd.uniform(-1.5, 1.5), rnd.uniform(-0.9, 0.9), 0.1), (90, 0, rnd.uniform(0, 360)) if i % 4 else (0, 0, 0), root)
                if not i % 4:
                    b.location.z = 0.0
                _blik(b, (0, 0, -0.12 if i % 4 else 0), kl[i % 3])
        else:
            for r in range(n):
                for i in range(n - r):
                    _blik(root, ((i - (n - r - 1) / 2) * 0.21, 0, r * 0.245), kl[r % 3])
    elif k == "komkommers":  # groentekrat vol komkommers, voorkant schuin naar -y
        b = empty("krat", (0, 0, 0), (22, 0, 0), root)
        w = q.get("w", 1.2)
        box((w, 0.6, 0.04), (0, 0, 0), "#8A5A3B", 0.1, b)
        for y in (-0.3, 0.3):
            box((w, 0.04, 0.2), (0, y, 0.08), "#A9744A", 0.1, b)
        for x in (-w / 2, w / 2):
            box((0.04, 0.6, 0.2), (x, 0, 0.08), "#A9744A", 0.1, b)
        rnd = random.Random(3)
        for l in range(2):
            x = -w / 2 + 0.09
            while x < w / 2 - 0.06:
                cyl(0.045, 0.46, (x, rnd.uniform(-0.03, 0.03), 0.08 + l * 0.085), rnd.choice(("#2F7A35", "#3C8F3E", "#27682E")), b, seg=8, rot=(90, 0, rnd.uniform(-5, 5)), rough=0.35, spec=0.6)
                x += 0.1
    elif k == "sleutelbos":  # enorme bos sleutels aan een ring (middelpunt ring op 0,0,0, sleutels hangen naar -z)
        for i in range(16):
            a = i / 16 * math.tau
            box((0.022, 0.022, 0.052), (math.cos(a) * 0.11, 0, math.sin(a) * 0.11), "#C8CCD2", 0.2, root, rot=(0, -math.degrees(a), 0), rough=0.2, spec=0.9)
        for i in range(q.get("n", 13)):
            a = math.radians(200 + i * 140 / max(1, q.get("n", 13) - 1))
            b = empty("sl", (math.cos(a) * 0.11, (i % 3 - 1) * 0.02, math.sin(a) * 0.11), (0, 270 - math.degrees(a), 0), root)
            c = ("#E0B23A", "#C8CCD2", "#B8763A")[i % 3]
            cyl(0.038, 0.014, (0, 0, -0.035), c, b, seg=8, rot=(90, 0, 0), rough=0.25, spec=0.9)
            box((0.018, 0.013, 0.13), (0, 0, -0.13), c, 0, b, rough=0.25, spec=0.9)
            for z in (-0.15, -0.18):
                box((0.03, 0.013, 0.014), (0.018, 0, z), c, 0, b, rough=0.25, spec=0.9)
    elif k == "broodtrommel":  # kinderbroodtrommel met handvat en dino
        box((0.42, 0.16, 0.28), (0, 0, 0), q.get("color", "#35B4E8"), 0.35, root)
        box((0.43, 0.165, 0.02), (0, 0, 0.05), "#F2C230", 0, root)
        cyl(0.02, 0.2, (0, 0, 0.19), "#F2C230", root, seg=8, rot=(0, 90, 0))
        for x in (-0.1, 0.1):
            cyl(0.018, 0.07, (x, 0, 0.16), "#F2C230", root, seg=8)
        text3d(q.get("text", "KEVIN"), 0.1, (0, -0.088, -0.065), "#FFFFFF", root, extrude=0.003)
    elif k == "koekenpan":  # pan met de bodem naar -y, steel naar beneden; kleng: true = strepen eromheen (middelpunt op 0,0,0)
        c = q.get("color", "#3A3E46")
        cyl(0.2, 0.05, (0, 0, 0), c, root, r2=0.23, seg=18, rot=(-90, 0, 0), rough=0.3, spec=0.8)
        cyl(0.165, 0.052, (0, -0.002, 0), _shade(c, 1.35), root, seg=18, rot=(90, 0, 0), rough=0.25, spec=0.9)
        box((0.055, 0.03, 0.32), (0, 0.01, -0.34), "#1E1E22", 0.4, root, name="steel")
        if q.get("kleng"):
            for i in range(9):
                a = math.radians(-20 + i * 27.5)
                box((0.13, 0.012, 0.022), (math.cos(a) * 0.35, 0, math.sin(a) * 0.35), "#FFD23C", 0.2, root, rot=(0, -math.degrees(a), 0), emit=4, name="streep")
    elif k == "brein":  # brein dat naar -y kijkt; aan: 0..1 = gloeiend plekje (middelpunt op 0,0,0, breed 1.0)
        rnd = random.Random(q.get("seed", 5))
        c = q.get("color", "#E58FA0")
        for sx in (-1, 1):
            sphere(0.3, (sx * 0.19, 0, 0), _shade(c, 0.72), root, scale=(0.8, 1.15, 0.95), seg=(14, 10), name="helft")
            for i in range(60):  # bolle kronkels gelijk verdeeld over het oppervlak
                b = 1 - 2 * (i + 0.5) / 60
                a, r = i * 2.39996, math.sqrt(1 - b * b)
                sphere(rnd.uniform(0.058, 0.075), (sx * 0.19 + math.cos(a) * r * 0.24, math.sin(a) * r * 0.345, b * 0.285),
                       _shade(c, rnd.choice((0.94, 1.0, 1.06))), root, scale=(1.35, 1, 0.85), seg=(8, 6),
                       rot=(0, rnd.uniform(-60, 60), 0), name="kronkel")
        sphere(0.14, (0, 0.16, -0.27), _shade(c, 0.85), root, scale=(1.5, 1, 0.7), seg=(10, 7), name="kleine_hersenen")
        if q.get("aan", 0):
            sphere(0.12, (0.05, -0.36, -0.02), "#FFC83C", root, seg=(10, 8), emit=9 * q["aan"], name="plekje")
            for i in range(8):
                a = i / 8 * math.tau
                box((0.09, 0.02, 0.022), (0.05 + math.cos(a) * 0.2, -0.42, -0.02 + math.sin(a) * 0.2), "#FFC83C", 0.3, root,
                    rot=(0, -math.degrees(a), 0), emit=6 * q["aan"], name="straal")
    elif k == "hersenscanner":  # grote witte ring met een tafel erin; opening naar -y, patient ligt met zijn hoofd naar -y
        for i in range(20):
            a = i / 20 * math.tau
            box((0.4, 0.95 + i % 2 * 0.016, 0.44), (math.cos(a) * 0.98, 0.3, 1.2 + math.sin(a) * 0.98), "#DCE4EA", 0.08, root, rot=(0, -math.degrees(a), 0), name="ring")
            box((0.05, 0.02, 0.27), (math.cos(a) * 0.86, -0.19, 1.2 + math.sin(a) * 0.86), q.get("licht", "#58C8FF"), 0, root,
                rot=(0, -math.degrees(a), 0), emit=5, name="lichtring")
        box((2.1, 1.03, 0.3), (0, 0.3, 0.15), "#DCE3E8", 0.2, root, name="voet")
        box((0.86, 2.3, 0.14), (0, 0.0, 0.72), "#B8C8D4", 0.3, root, name="tafel")
        box((0.5, 0.5, 0.66), (0, -0.85, 0.34), "#DCE3E8", 0.1, root, name="tafelpoot")
    else:
        print("ONBEKENDE PROP", k)
    return root

def big_hand(root, q):
    skin = q.get("skin", "#F2C29B")
    grip = q.get("grip", "open")
    if grip == "thumb":
        box((0.5, 0.42, 0.55), (0, 0, 0.28), skin, 0.25, root, name="fist")
        for i in range(4):
            box((0.46, 0.16, 0.125), (0.03, -0.2, 0.09 + i * 0.13), _shade(skin, 0.97 if i % 2 else 1.0), 0.45, root, name="knuckle")
        box((0.18, 0.18, 0.46), (-0.13, -0.02, 0.74), skin, 0.4, root, name="thumb")
        box((0.11, 0.02, 0.1), (-0.13, -0.11, 0.89), "#F7DCCB", 0.3, root)
        if q.get("cuff"):
            box((0.56, 0.48, 0.3), (0, 0, -0.12), q["cuff"], 0.2, root)
        return
    box((0.55, 0.18, 0.55), (0, 0, 0.28), skin, 0.2, root, name="palm")
    if q.get("cuff"):
        box((0.6, 0.24, 0.3), (0, 0, -0.1), q["cuff"], 0.2, root)
    for i, x in enumerate((-0.2, -0.067, 0.067, 0.2)):
        length = (0.32, 0.36, 0.34, 0.28)[i]
        f = empty("finger", (x, 0, 0.55), parent=root)
        bend = {"open": 0, "fist": 160, "hold": 95, "point": (0 if i == 1 else 160), "shake": 60}[grip]
        f.rotation_euler = (math.radians(-bend * 0.55), 0, 0)
        box((0.12, 0.15, length * 0.5), (0, 0, length * 0.25), skin, 0.3, f)
        f2 = empty("f2", (0, 0, length * 0.5), (0, 0, 0), f)
        f2.rotation_euler = (math.radians(-bend * 0.45), 0, 0)
        box((0.115, 0.145, length * 0.5), (0, 0, length * 0.23), skin, 0.3, f2)
        box((0.07, 0.02, 0.06), (0, -0.075, length * 0.36), "#F7DCCB", 0.3, f2)
    th = empty("thumb", (-0.3, -0.03, 0.18), (0, 0, 0), root)
    tb = {"open": (0, -40, 0), "fist": (-60, -60, -20), "hold": (-50, -30, 0), "point": (-60, -60, -20), "shake": (-20, -50, 0)}[grip]
    th.rotation_euler = [math.radians(a) for a in tb]
    box((0.13, 0.15, 0.3), (0, 0, 0.15), skin, 0.3, th)

# ---------------------------------------------------------------- decors

def set_world(color, strength):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = col(color)
    bg.inputs[1].default_value = strength

def area(loc, target, energy, color="#FFFFFF", size=3.0, name="area"):
    l = bpy.data.lights.new(name, "AREA")
    l.energy = energy
    l.size = size
    l.color = col(color)[:3]
    ob = bpy.data.objects.new(name, l)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob

def point(loc, energy, color="#FFD9A0", radius=0.2):
    l = bpy.data.lights.new("pt", "POINT")
    l.energy = energy
    l.color = col(color)[:3]
    l.shadow_soft_size = radius
    ob = bpy.data.objects.new("pt", l)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    return ob

def build_set(s):
    t = s.get("type", "studio")
    if t == "studio":
        c = s.get("color", "#3A3F4B")
        # oneindige achtergrond (cyc)
        box((30, 30, 0.1), (0, 0, -0.05), c, 0, name="floor", rough=0.8)
        box((30, 0.1, 30), (0, s.get("back", 3.0), 15), _shade(c, s.get("wall_shade", 1.0)), 0, name="wall", rough=0.8)
    elif t == "room":
        floor = s.get("floor", "#8A5A3B")
        wall = s.get("wall", "#2E4A6B")
        box((12, 12, 0.1), (0, 0, -0.05), floor, 0, name="floor", rough=0.7)
        for i in range(-6, 7):
            box((0.02, 12, 0.105), (i * 0.45, 0, -0.05), _shade(floor, 0.85), 0, name="plank")
        box((12, 0.1, 6), (0, s.get("back", 1.6), 3), wall, 0, name="wall", rough=0.85)
        box((12, 0.12, 0.14), (0, s.get("back", 1.6) - 0.06, 0.07), "#F0EDE6", 0, name="plint")
        if s.get("side_wall", True):
            box((0.1, 12, 6), (s.get("side", -3.2), 0, 3), _shade(wall, 0.85), 0, name="wall2", rough=0.85)
        if s.get("window"):
            wx = s.get("window_x", 1.6)
            box((1.0, 0.12, 1.2), (wx, s.get("back", 1.6) - 0.02, 1.8), "#F0EDE6", 0.05)
            box((0.86, 0.13, 1.06), (wx, s.get("back", 1.6) - 0.02, 1.8), s.get("window_color", "#1B2A4A"), 0, emit=s.get("window_emit", 0.6))
            box((0.04, 0.14, 1.06), (wx, s.get("back", 1.6) - 0.03, 1.8), "#F0EDE6", 0)
            box((0.86, 0.14, 0.04), (wx, s.get("back", 1.6) - 0.03, 1.8), "#F0EDE6", 0)
        if s.get("picture"):
            pr = prop("picture", {}, None)
            pr.location = (s.get("picture_x", -1.0), s.get("back", 1.6) - 0.08, 1.9)
        if s.get("lights"):
            lt = prop("lights", {"w": 4.0, "n": 22}, None)
            lt.location = (0, s.get("back", 1.6) - 0.1, 2.6)
    elif t == "winkel":  # supermarkt: lichte vloer, schappen op y = back, hangbord met tekst
        bk = s.get("back", 1.7)
        box((14, 14, 0.1), (0, 0, -0.05), s.get("floor", "#D9DEE2"), 0, name="floor", rough=0.25, spec=0.6)
        for i in range(-7, 8):
            box((0.015, 14, 0.102), (i * 0.9, 0, -0.05), "#BFC6CC", 0, name="voeg")
            box((14, 0.015, 0.102), (0, i * 0.9, -0.05), "#BFC6CC", 0, name="voeg")
        box((14, 0.1, 6), (0, bk + 0.45, 3), s.get("wall", "#F2C66A"), 0, name="wall", rough=0.9)
        box((14, 0.12, 0.5), (0, bk + 0.38, 2.75), s.get("band", "#2E8C4F"), 0, name="band")
        for i in range(-2, 3):
            sh = prop("shelf", {"w": 2.3, "seed": s.get("seed", 2) + i * 3}, None)
            sh.location = (i * 2.36, bk, 0)
        for x in (-1.6, 1.6):
            box((1.5, 0.16, 0.05), (x, 0.3, 3.6), "#FFFFFF", 0.1, emit=5, name="tl")
        if s.get("bord"):
            sg = prop("sign", {"text": s["bord"], "w": s.get("bord_w", 1.5), "h": 0.36, "size": 0.17, "color": "#2E8C4F", "ink": "#FFFFFF"}, None)
            sg.location = (s.get("bord_x", 0), bk - 0.45, 2.42)
    elif t == "exterior_night":
        sneeuw = s.get("sneeuw", True)
        box((30, 30, 0.1), (0, 0, -0.05), "#EEF3FA" if sneeuw else s.get("grond", "#5E8A45"), 0, name="snowfloor", rough=0.9)
        if not sneeuw:  # stoep voor het huis
            box((30, 2.2, 0.06), (0, -0.2, 0.03), "#9A9EA6", 0.05, name="stoep")
        box((6, 0.3, 4.5), (0, 1.2, 2.25), s.get("wall", "#7B8794"), 0.02, name="house")
        for x in (-1.9, 1.9):
            box((1.0, 0.32, 1.0), (x, 1.15, 1.4), "#F0EDE6", 0.05)
            box((0.86, 0.33, 0.86), (x, 1.15, 1.4), "#FFC870", 0, emit=4)
            box((1.0, 0.32, 1.0), (x, 1.15, 3.2), "#F0EDE6", 0.05)
            box((0.86, 0.33, 0.86), (x, 1.15, 3.2), "#FFC870", 0, emit=2.5)
        d = prop("door", {"color": "#7A1E2A", "wreath": True, "open": s.get("door_open", 0)}, None)
        d.location = (0, 1.03, 0)
        lt = prop("lights", {"w": 6.0, "n": 30}, None)
        lt.location = (0, 1.0, 4.45)
        box((7, 2.2, 0.25), (0, 1.0, 4.65), "#3A2C2C", 0.1, rot=(0, 0, 0))
        if sneeuw:
            box((7.1, 2.3, 0.08), (0, 1.0, 4.82), "#FFFFFF", 0.1)
            for x in (-1.2, 1.2):
                box((0.5, 0.5, 0.25), (x * 2.2, -0.2, 0.12), "#FFFFFF", 0.6)
            sn = prop("snow", {"n": 90}, None)
            sn.location = (0, -0.5, 0)
        point((0, -0.4, 2.4), 60, "#FFD9A0", 0.3)
    elif t == "street_night":
        box((40, 40, 0.1), (0, 0, -0.05), "#2C2F36", 0, name="asphalt", rough=0.35)
        box((40, 1.6, 0.16), (0, 1.9, 0.08), "#6B6E75", 0.05, name="stoep")
        rnd = random.Random(8)
        cols = s.get("houses", ["#7A3B2E", "#D9CBB0", "#5E6470", "#8C4A35", "#3E4A5C", "#B9A27E"])
        for i, x in enumerate(range(-9, 10, 3)):
            c = cols[i % len(cols)]
            box((3.0, 0.4, 5.2), (x, 2.9, 2.6), c, 0.02, name="huis")
            box((3.1, 0.6, 0.3), (x, 2.8, 5.3), "#2A2222", 0.1)
            door_x = s.get("door_pos", (0, 0, 0))[0] if s.get("door") else None
            for wx in (-0.75, 0.75):
                for wz in (1.5, 3.6):
                    lit = rnd.random() < 0.7
                    if door_x is not None and wz < 2 and abs(x + wx - door_x) < 1.2:
                        continue
                    box((0.8, 0.42, 0.9), (x + wx, 2.88, wz), "#F0EDE6", 0.05)
                    box((0.66, 0.43, 0.76), (x + wx, 2.88, wz), "#FFC870" if lit else "#1B2238", 0, emit=3 if lit else 0.2)
        if s.get("door"):
            d = prop("door", dict(s["door"]), None)
            d.location = s.get("door_pos", (0, 2.68, 0))
        for x in s.get("lamps", [-4.5, 4.5]):
            lp = prop("lamp_post", {}, None)
            lp.location = (x, 1.5, 0)
            point((x, 1.4, 2.9), 120, "#FFD9A0", 0.3)
        for b in s.get("bursts", []):
            bp = prop("burst", b, None)
            bp.location = b.get("pos", (0, 6, 9))
            bp.scale = [b.get("scale", 1.0)] * 3
        if s.get("haze", False):
            rnd2 = random.Random(5)
            for i in range(14):
                sphere(rnd2.uniform(0.6, 1.4), (rnd2.uniform(-7, 7), rnd2.uniform(4, 8), rnd2.uniform(6, 10)), "#2A2F45", None, seg=(8, 6), rough=1.0)
    elif t == "bridge":  # ophaalbrug over een gracht; open = hoek van de brugdelen
        ang = s.get("open", 0)
        gap = 1.6
        box((60, 60, 0.1), (0, 0, -1.3), "#1E4466", 0, name="water", rough=0.1)
        for sx in (1, -1):
            box((20, 8, 1.3), (sx * (10 + gap), 0, -0.65), "#6B5A4E", 0.02, name="kade")
            box((20, 3.0, 0.04), (sx * (10 + gap), 0, 0.02), "#2C2F36", 0, name="weg")
            pv = empty("brugpivot", (sx * gap, 0, 0), (0, sx * ang, 0))
            box((gap, 3.0, 0.16), (-sx * gap / 2, 0, -0.06), "#7A5A3E", 0.05, pv, name="brugdek")
            for y in (1.45, -1.45):
                box((gap, 0.06, 0.5), (-sx * gap / 2, y, 0.27), "#F0EDE6", 0.1, pv, name="leuning")
            for y in (1.7, -1.7):
                box((0.2, 0.2, 2.4), (sx * (gap + 0.1), y, 1.2), "#F0EDE6", 0.1)
            box((0.12, 3.0, 0.12), (sx * (gap + 0.9), 0, 0.85), "#D8202A", 0.2, name="slagboom")
            for y in (-1.2, -0.4, 0.4, 1.2):
                box((0.13, 0.3, 0.13), (sx * (gap + 0.9), y, 0.85), "#F4F4F4", 0.2)
        rnd = random.Random(6)
        cols = ["#7A3B2E", "#D9CBB0", "#3E4A5C", "#8C4A35", "#B9A27E", "#5E6470"]
        for i, x in enumerate(range(-12, 13, 2)):
            if abs(x) < 3:
                continue
            h = rnd.uniform(4.5, 6.5)
            box((1.9, 0.4, h), (x, 4.5, h / 2), cols[i % len(cols)], 0.02)
            box((1.0, 0.42, 0.8), (x, 4.5, h + 0.3), cols[i % len(cols)], 0.02, rot=(0, 45, 0))
            for wz in (1.4, 2.8, 4.0):
                lit = rnd.random() < 0.65
                box((0.5, 0.43, 0.7), (x, 4.48, wz), "#FFC870" if lit else "#1B2238", 0, emit=3 if lit else 0.2)
        for x in (-4.0, 4.0):
            lp = prop("lamp_post", {}, None)
            lp.location = (x, 1.9, 0)
            point((x, 1.9, 2.9), 120, "#FFD9A0", 0.3)
        point((0, -3.0, 3.0), 200, "#BFD4FF", 1.5)  # maanlicht op de voorkant
    elif t == "road":  # zonnige weg overdag langs x (y=0), of een rotonde (rotonde: true, middelpunt 0,0)
        wit = s.get("sneeuw", False)  # sneeuw: true = alles wit
        box((90, 90, 0.1), (0, 0, -0.05), "#EEF3FA" if wit else s.get("grass", "#6DAA4A"), 0, name="gras", rough=0.9)
        asf = "#B9BFC8" if wit else "#4A4D55"
        if s.get("rotonde"):
            R = s.get("R", 4.5)
            cyl(R + 1.7, 0.04, (0, 0, 0.02), asf, None, seg=48, rough=0.8, name="ring")
            cyl(R - 1.35, 0.16, (0, 0, 0.08), "#F0EDE6", None, seg=40, name="rand")
            cyl(R - 1.45, 0.2, (0, 0, 0.1), "#5FA040", None, seg=40, name="eiland")
            for a in (0, 90, 180, 270):
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                box((24, 3.4, 0.04), (ca * (R + 13), sa * (R + 13), 0.021), asf, 0, rot=(0, 0, a), name="arm")
                for d in (-0.85, 0.85):  # haaientanden
                    box((0.5, 0.5, 0.045), (ca * (R + 2.0) - sa * d, sa * (R + 2.0) + ca * d, 0.03), "#F4F4F4", 0, rot=(0, 0, a + 45))
            for i in range(9):  # bloemetjes op het eiland
                a = i / 9 * math.tau
                sphere(0.22, (math.cos(a) * (R - 2.3), math.sin(a) * (R - 2.3), 0.3), ["#E8459A", "#F2C230", "#F4F4F4"][i % 3], None, seg=(6, 4))
            cyl(0.12, 1.4, (0, 0, 0.9), "#7A5A3B", None, seg=6)
            sphere(0.9, (0, 0, 2.0), "#4E8F3A", None, seg=(7, 5), rough=0.9)
        else:
            box((90, 3.4, 0.04), (0, 0, 0.02), asf, 0, name="weg", rough=0.8)
            for x in range(-40, 41, 3):
                box((1.4, 0.12, 0.045), (x, 0, 0.025), "#F4F4F4", 0)
            for sy in (1, -1):
                box((90, 0.1, 0.045), (0, sy * 1.55, 0.025), "#F4F4F4", 0)
                box((90, 1.6, 0.16), (0, sy * 2.5, 0.08), "#A8ABB2", 0.05, name="stoep")
        rnd = random.Random(s.get("seed", 4))
        for i in range(26):  # bomen
            x = rnd.uniform(-24, 24)
            y = rnd.choice((-1, 1)) * rnd.uniform(7.5, 14)
            if s.get("rotonde") and abs(x) < 3.5:
                continue
            h = rnd.uniform(1.2, 2.0)
            cyl(0.14, h, (x, y, h / 2), "#7A5A3B", None, seg=6)
            sphere(rnd.uniform(0.9, 1.4), (x, y, h + 0.7), rnd.choice(["#E8EEF5", "#F4F7FB", "#DCE4EE"] if wit else ["#4E8F3A", "#5FA040", "#3F7F35"]), None, seg=(7, 5), rough=0.9)
        cols = ["#C9A27E", "#E8DCC8", "#B5523B", "#D8C9A8", "#8E6A4E"]
        for i, x in enumerate(range(-26, 27, 4)):
            h = rnd.uniform(3.5, 5.5)
            box((3.4, 3.0, h), (x, 18, h / 2), cols[i % len(cols)], 0.02)
            box((3.5, 2.2, 2.2), (x, 18, h + 0.4), "#F4F7FB" if wit else "#7A3B2E", 0.02, rot=(45, 0, 0))
            for wx in (-0.8, 0.8):
                for wz in (1.2, 2.8):
                    if wz < h - 0.5:
                        box((0.7, 0.05, 0.8), (x + wx, 16.48, wz), "#BFD8EE", 0.05, rough=0.1)
    elif t == "alpen":  # besneeuwd bergdorp: bergen, dennen en een chalet (voorgevel op y = cy - 2.25)
        groen = s.get("groen", False)  # groen: true = wintersport zonder sneeuw
        wit = "#F4F7FB"
        box((160, 160, 0.1), (0, 0, -0.05), "#6FA34A" if groen else "#EEF3FA", 0, name="sneeuw", rough=0.9)
        for (x, y, r, h, c) in ((-30, 62, 22, 30, "#5E6E86"), (8, 78, 28, 42, "#53637C"), (42, 60, 20, 27, "#62728A"),
                                (-62, 85, 28, 36, "#4E5D75"), (70, 88, 26, 38, "#56667E")):
            if groen:  # groene hellingen, kale grijze top met een miezerig wit puntje
                cyl(r, h, (x, y, h / 2), "#4F7F3A", None, r2=0.0, seg=7, rough=0.9, name="berg")
                f = 0.45
                cyl(r * f * 1.03, h * f * 1.01, (x, y, h - h * f / 2 + 0.05), c, None, r2=0.0, seg=7, rough=0.9)
                f = 0.1
                cyl(r * f * 1.05, h * f * 1.02, (x, y, h - h * f / 2 + 0.08), wit, None, r2=0.0, seg=7, rough=0.8)
            else:
                cyl(r, h, (x, y, h / 2), c, None, r2=0.0, seg=7, rough=0.9, name="berg")
                f = 0.38
                cyl(r * f * 1.04, h * f * 1.02, (x, y, h - h * f / 2 + 0.05), wit, None, r2=0.0, seg=7, rough=0.8)
        ml = bpy.data.lights.new("maan", "SUN")  # maanlicht, zodat de bergen niet zwart worden (groen: zon)
        dag = groen or s.get("dag", False)  # dag: true = besneeuwd maar overdag (zon in plaats van maan)
        ml.energy = s.get("zon", 2.2) if dag else s.get("maan", 0.8)
        ml.color = col("#FFF0D6" if dag else "#C8D8FF")[:3]
        mo = bpy.data.objects.new("maan", ml)
        bpy.context.scene.collection.objects.link(mo)
        mo.rotation_euler = (math.radians(50 if groen else 55), 0, math.radians(-20))
        if not dag:
            sphere(3.2, (-45, 130, 48), "#F4F1E0", None, emit=4, seg=(14, 10))
        if s.get("piste"):  # groene helling met één witte streep kunstsneeuw en een sleeplift
            px, py = s.get("piste_pos", [0, 10])
            a, Lh, th = s.get("helling", 16), 70, 1.0
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            cy_, cz_ = py + Lh / 2 * ca, Lh / 2 * sa - th / 2 * ca
            hk = s.get("helling_kleur", "#62983F" if groen else "#DDE5EF")  # zonder groen: besneeuwde helling
            box((90, Lh, th), (px, cy_ + th / 2 * sa, cz_), hk, 0, rot=(a, 0, 0), name="helling", rough=0.9)
            pw = s.get("piste_breed", 3.6)
            box((pw, Lh, 0.08), (px, cy_ - 0.04 * sa, cz_ + (th / 2 + 0.04) * ca), wit, 0.1, rot=(a, 0, 0), name="piste", rough=0.6)
            lf = s.get("piste_uitloop", 7)
            box((pw, lf, 0.08), (px, py - lf / 2 + 0.3, 0.04), wit, 0.1, name="uitloop", rough=0.6)
            rnd_p = random.Random(3)
            for i in range(10):  # rafelige randjes: hier houdt de sneeuw op
                sphere(rnd_p.uniform(0.25, 0.5), (px + rnd_p.uniform(-pw / 2, pw / 2), py - lf + 0.2 + rnd_p.uniform(-0.2, 0.3), 0.0),
                       wit, None, scale=(1.3, 1, 0.25), seg=(8, 5), rough=0.6)
            lx = px + pw / 2 + 1.6  # sleeplift langs de piste
            tops = []
            for i in range(9):
                d = 2 + i * 8
                yy, zz = py + d * ca, d * sa
                cyl(0.12, 6.0, (lx, yy, zz + 3.0), "#8C929C", None, seg=8, name="mast")
                box((1.6, 0.12, 0.12), (lx - 0.5, yy, zz + 5.9), "#8C929C", 0.2)
                tops.append((lx - 1.1, yy, zz + 5.8))
            for (p0, p1) in zip(tops, tops[1:]):
                v = Vector(p1) - Vector(p0)
                mid = (Vector(p0) + Vector(p1)) / 2
                kab = cyl(0.025, v.length, tuple(mid), "#2A2A30", None, seg=5, name="kabel")
                kab.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
                for f_ in (0.33, 0.75):
                    q_ = Vector(p0) + v * f_
                    cyl(0.015, 1.4, (q_.x, q_.y, q_.z - 0.7), "#2A2A30", None, seg=4)
                    box((0.7, 0.06, 0.06), (q_.x, q_.y, q_.z - 1.4), "#D8202A", 0.2)
        cx, cy = s.get("chalet", [0, 6])
        wood = "#8A5A3B"
        box((6, 4.5, 3.2), (cx, cy, 1.6), wood, 0.02, name="chalet")
        for z in (0.9, 1.5, 2.1, 2.7):
            box((6.02, 4.52, 0.03), (cx, cy, z), _shade(wood, 0.8), 0)
        box((6.1, 4.6, 0.6), (cx, cy, 0.3), "#8E9096", 0.05)
        box((2.55, 4.5, 2.55), (cx, cy, 3.2), wood, 0.02, rot=(0, 45, 0))
        for sx in (1, -1):
            box((3.7, 5.3, 0.18), (cx + sx * 1.55, cy, 4.1), "#4A2E1E", 0.05, rot=(0, sx * 30, 0), name="dak")
            if not groen:
                box((3.7, 5.4, 0.12), (cx + sx * 1.6, cy, 4.22), "#F4F7FB", 0.2, rot=(0, sx * 30, 0), name="sneeuwdak")
        fy = cy - 2.27
        for x in (-1.8, 1.8):
            box((1.0, 0.1, 1.1), (cx + x, fy, 1.7), "#F0E6D2", 0.05)
            box((0.84, 0.11, 0.94), (cx + x, fy, 1.7), "#9CC4E0" if groen else "#FFD27A", 0, emit=0.3 if groen else 4)
            for d in (-0.68, 0.68):
                box((0.32, 0.08, 1.1), (cx + x + d, fy - 0.02, 1.7), "#2E6B3A", 0.1)
        box((0.8, 0.11, 0.7), (cx, fy, 3.75), "#9CC4E0" if groen else "#FFD27A", 0, emit=0.3 if groen else 4)
        box((1.0, 0.1, 2.05), (cx, fy, 1.03), "#5A3A22", 0.05)
        box((6.2, 1.0, 0.12), (cx, cy - 2.75, 2.45), "#6A4430", 0.1, name="balkon")
        box((6.2, 0.08, 0.6), (cx, cy - 3.22, 2.8), "#6A4430", 0.1)
        box((6.24, 0.14, 0.07), (cx, cy - 3.22, 3.12), "#F4F7FB", 0.3)
        if not groen:
            point((cx, cy - 3.6, 2.0), 140, "#FFC870", 0.5)
        rnd = random.Random(s.get("seed", 21))
        def den(x, y, sz):
            cyl(0.12 * sz, 0.5 * sz, (x, y, 0.25 * sz), "#5A3A22", None, seg=6)
            for (r, z) in ((0.9, 0.9), (0.7, 1.6), (0.48, 2.25)):
                cyl(r * sz, 1.0 * sz, (x, y, z * sz), "#2A6A3E" if groen else "#1E4D34", None, r2=0.0, seg=7, rough=0.9)
                if not groen:
                    cyl(r * sz * 0.5, 0.48 * sz, (x, y, (z + 0.27) * sz), "#F4F7FB", None, r2=0.0, seg=7, rough=0.8)
        pis = s.get("piste_pos", [0, 10]) if s.get("piste") else None
        for i in range(40):
            x, y = rnd.uniform(-30, 30), rnd.uniform(-6, 40)
            if abs(x - cx) < 5.5 and y < cy + 4:
                continue
            if abs(x) < 4 and y < 2:
                continue
            if pis and abs(x - pis[0]) < 6 and y > pis[1] - 9:  # de piste en de lift vrijhouden
                continue
            den(x, y, rnd.uniform(1.0, 2.2))
        for i in range(12):  # sneeuwhopen (groen: geen)
            x, y = rnd.uniform(-12, 12), rnd.uniform(-4, 3)
            if abs(x) < 3.5 or groen:
                continue
            sphere(rnd.uniform(0.4, 0.9), (x, y, 0), "#F4F7FB", None, scale=(1.4, 1, 0.5), seg=(8, 5), rough=0.9)
    elif t == "examencentrum":  # parkeerplaats voor het examencentrum
        box((60, 60, 0.1), (0, 0, -0.05), "#4A4D55", 0, name="asfalt", rough=0.8)
        for x in range(-6, 7, 3):
            box((0.1, 3.2, 0.045), (x - 1.5, 1.2, 0.025), "#F4F4F4", 0)
        box((60, 1.4, 0.16), (0, 3.4, 0.08), "#A8ABB2", 0.05, name="stoep")
        box((12, 0.6, 4.2), (0, 4.6, 2.1), s.get("wall", "#D9DDE3"), 0.02, name="gebouw")
        box((12.1, 0.65, 0.3), (0, 4.6, 4.2), "#1E5BB8", 0.05)
        for x in (-4.5, -2.5, 2.5, 4.5):
            box((1.4, 0.62, 1.6), (x, 4.58, 2.3), "#2A4A6A", 0.05, rough=0.1)
        box((1.6, 0.64, 2.4), (0, 4.57, 1.2), "#22384F", 0.05, rough=0.1, name="deur")
        sg = prop("sign", {"text": s.get("name", "EXAMENCENTRUM"), "w": 5.0, "h": 0.7, "size": 0.42, "color": "#1E5BB8",
                           "ink": "#FFFFFF", "glow": 0.3, "ink_glow": 1.5}, None)
        sg.location = (0, 4.25, 3.4)
        rnd = random.Random(8)
        for x in (-8.5, 8.5, -11, 11):
            h = rnd.uniform(1.4, 2.0)
            cyl(0.14, h, (x, 3.9, h / 2), "#7A5A3B", None, seg=6)
            sphere(1.2, (x, 3.9, h + 0.8), "#4E8F3A", None, seg=(7, 5), rough=0.9)
    elif t == "party":
        # huisfeest / kroeg: donkere kamer, lichtjes, ballonnen, discobal, spandoek
        build_set({"type": "room", "wall": s.get("wall", "#2A2340"), "floor": s.get("floor", "#4A3A3A"),
                   "lights": True, "back": s.get("back", 1.6), "side": s.get("side", -3.2)})
        back = s.get("back", 1.6)
        rnd = random.Random(s.get("seed", 3))
        cols = ["#E8459A", "#3CC8F0", "#F2C230", "#8E5CE6", "#F26A1B"]
        for i, x in enumerate(s.get("balloons", [-2.4, -1.7, 1.8, 2.5])):
            b = prop("balloon", {"color": cols[i % len(cols)], "string": 0.9}, None)
            b.location = (x, back - 0.35, 2.3 + rnd.uniform(-0.2, 0.25))
        if s.get("disco", True):
            d = prop("disco_ball", {}, None)
            d.location = (s.get("disco_x", 0.9), 0.2, 3.1)
        if s.get("banner"):
            bn = prop("sign", {"text": s["banner"], "w": 2.6, "h": 0.42, "size": 0.24, "color": s.get("banner_color", "#F2C230"),
                               "ink": "#2A1A3A"}, None)
            bn.location = (s.get("banner_x", 0), back - 0.08, 3.05)
        if s.get("confetti", True):
            cf = prop("confetti", {"n": 70, "size": 3.0, "height": 0.02, "emit": 0.2}, None)
            cf.location = (0, -0.4, 0.01)
        for (x, c) in ((-2.6, "#E8459A"), (2.6, "#3CC8F0")):
            point((x, back - 0.5, 2.6), 90, c, 0.4)
    elif t == "loods":  # loods op een industrieterrein, 's nachts: feest met lichtreclame (gevel op y = back)
        box((60, 60, 0.1), (0, 0, -0.05), "#2A2D33", 0, name="asfalt", rough=0.4)
        back = s.get("back", 3.0)
        wall = s.get("wall", "#5E646E")
        box((18, 0.4, 6.5), (0, back + 0.2, 3.25), wall, 0.01, name="loods")
        for i in range(90):  # golfplaat
            box((0.06, 0.05, 6.5), (-9 + i * 0.2, back - 0.01, 3.25), _shade(wall, 0.82), 0, name="golf")
        box((18.4, 1.0, 0.3), (0, back + 0.1, 6.6), _shade(wall, 0.7), 0.05, name="dakrand")
        dx = s.get("deur_x", 0.0)
        box((2.4, 0.2, 2.8), (dx, back - 0.05, 1.4), "#15121E", 0, name="deuropening")
        box((2.2, 0.21, 2.6), (dx, back - 0.06, 1.3), s.get("deur_licht", "#8E5CE6"), 0, emit=3.0, name="deurlicht")
        sg = prop("sign", {"text": s.get("tekst", "OUD & NIEUW"), "w": 5.2, "h": 0.95, "size": 0.6, "color": "#1A1426",
                           "ink": s.get("neon", "#FF4DB8"), "ink_glow": 14}, None)
        sg.location = (dx, back - 0.25, 4.3)
        point((dx, back - 1.4, 4.3), 140, s.get("neon", "#FF4DB8"), 0.6)
        point((dx, back - 1.0, 1.6), 160, s.get("deur_licht", "#8E5CE6"), 0.8)
        for x in s.get("lamps", [-6.5, 6.5]):
            lp = prop("lamp_post", {}, None)
            lp.location = (x, back - 2.2, 0)
            point((x, back - 2.3, 2.9), 120, "#FFD9A0", 0.3)
        for (x, y) in s.get("hekken", [(dx - 3.3, back - 2.6)]):
            dh = prop("dranghek", {"n": 2}, None)
            dh.location = (x, y, 0)
        for b in s.get("bursts", []):
            bp = prop("burst", b, None)
            bp.location = b.get("pos", (0, 12, 10))
            bp.scale = [b.get("scale", 1.0)] * 3
    elif t == "eetzaal":  # eetzaal van een skihotel: houten blokhutwanden, ramen met sneeuw, gewei (achterwand op y = back)
        floor = s.get("floor", "#7A4A2A")
        wood = s.get("wall", "#A8703E")
        back, side = s.get("back", 2.0), s.get("side", -3.6)
        box((14, 14, 0.1), (0, 0, -0.05), floor, 0, name="floor", rough=0.7)
        for i in range(-15, 16):
            box((0.02, 14, 0.105), (i * 0.45, 0, -0.05), _shade(floor, 0.82), 0, name="plank")
        box((14, 0.1, 6), (0, back, 3), wood, 0, name="wall", rough=0.85)
        for j in range(24):  # boomstammen
            box((14, 0.04, 0.03), (0, back - 0.06, 0.12 + j * 0.25), _shade(wood, 0.72), 0, name="log")
        if s.get("side_wall", True):
            box((0.1, 14, 6), (side, 0, 3), _shade(wood, 0.9), 0, name="wall2", rough=0.85)
            for j in range(24):
                box((0.04, 14, 0.03), (side + 0.06, 0, 0.12 + j * 0.25), _shade(wood, 0.65), 0, name="log2")
        for wx in s.get("windows", [-1.6, 1.6]):
            box((1.2, 0.14, 1.4), (wx, back - 0.03, 1.75), "#5A3A22", 0.05)
            box((1.04, 0.15, 1.24), (wx, back - 0.03, 1.75), "#1E3358", 0, emit=0.7)
            box((1.04, 0.16, 0.22), (wx, back - 0.04, 1.2), "#F4F7FA", 0.3, emit=0.4)  # sneeuw tegen het raam
            box((0.05, 0.17, 1.24), (wx, back - 0.05, 1.75), "#5A3A22", 0)
            box((1.04, 0.17, 0.05), (wx, back - 0.05, 1.85), "#5A3A22", 0)
            rnd = random.Random(int(wx * 10) + 50)
            for i in range(10):
                sphere(0.018, (wx + rnd.uniform(-0.48, 0.48), back - 0.12, rnd.uniform(1.35, 2.3)), "#FFFFFF", None, emit=1.5, seg=(5, 3))
            for sx in (-1, 1):  # rood-wit geruite gordijnen
                for k2 in range(8):
                    box((0.22, 0.05, 0.19), (wx + sx * 0.72, back - 0.14, 2.45 - k2 * 0.19),
                        "#C8202A" if (k2 % 2 == 0) else "#F4F1EA", 0, name="gordijn")
        if s.get("gewei", True):
            gx = s.get("gewei_x", 0.0)
            gr = empty("gewei", (gx, back - 0.08, 2.55))
            box((0.34, 0.06, 0.42), (0, 0, 0), "#5A3A22", 0.3, gr)
            box((0.14, 0.12, 0.2), (0, -0.07, -0.02), "#8A5A3A", 0.3, gr)
            for sx in (1, -1):
                cyl(0.025, 0.5, (sx * 0.2, -0.06, 0.25), "#E8DCC0", gr, seg=6, rot=(0, sx * 40, 0))
                for (h, a) in ((0.12, 0), (0.25, -10), (0.38, -20)):
                    cyl(0.018, 0.2, (sx * (0.12 + h * 0.6) - sx * 0.04, -0.06, 0.12 + h), "#E8DCC0", gr, seg=6, rot=(0, sx * (-15 + a), 0))
        if s.get("tekst"):
            sg = prop("sign", {"text": s["tekst"], "w": s.get("tekst_w", 2.4), "h": 0.5, "size": 0.26, "color": "#F4E4C0",
                               "ink": s.get("ink", "#B8202A")}, None)
            sg.location = (s.get("tekst_x", 0.0), back - 0.1, s.get("tekst_z", 3.4))
        for (x, y) in s.get("lamps", [(-1.5, 0.0), (1.5, 0.0)]):
            cyl(0.008, 1.2, (x, y, 3.6), "#1E1E22", None, seg=5)
            cyl(0.22, 0.22, (x, y, 2.95), "#C8202A", None, r2=0.06, seg=12)
            point((x, y, 2.75), 60, "#FFC98A", 0.25)
    elif t == "tankstation":  # tankstation langs de snelweg, 's avonds: overkapping op y 0, winkel met wc op y = back
        back = s.get("back", 7.0)
        box((60, 60, 0.1), (0, 0, -0.05), "#2C2F36", 0, name="asphalt", rough=0.35)
        for x in (-4.6, 4.6):
            for y in (-2.0, 2.0):
                box((0.3, 0.3, 4.2), (x, y, 2.1), "#C9CDD2", 0.1)
        box((10.4, 5.4, 0.5), (0, 0, 4.45), "#EEF1F4", 0.05, name="kap")
        box((10.42, 5.42, 0.18), (0, 0, 4.6), s.get("kleur", "#2E8C4F"), 0.05)
        box((9.8, 4.8, 0.02), (0, 0, 4.19), "#FFFFFF", 0, emit=6, name="kaplicht")
        for x in (-2.2, 2.2):
            box((1.2, 0.6, 0.2), (x, 0, 0.1), "#9AA0A8", 0.05)
            box((0.6, 0.4, 1.5), (x, 0, 0.95), "#F4F4F4", 0.1, name="pomp")
            box((0.42, 0.42, 0.35), (x, 0, 1.4), s.get("kleur", "#2E8C4F"), 0.1)
            box((0.3, 0.02, 0.18), (x, -0.21, 1.4), "#101820", 0, emit=3)
            box((0.06, 0.06, 0.5), (x + 0.33, -0.1, 0.9), "#1A1A1E", 0.2)
        box((12, 4, 3.6), (0, back + 2.0, 1.8), s.get("wall", "#D9D4CB"), 0.02, name="winkel")
        box((5.0, 0.1, 2.2), (-2.0, back, 1.3), "#FFE9B8", 0, emit=2.5, name="etalage")
        box((1.0, 0.12, 2.1), (3.6, back, 1.05), "#3C4A5A", 0.05, name="wcdeur")
        wc = prop("sign", {"text": "WC  1 €", "w": 1.2, "h": 0.4, "size": 0.22, "color": "#1E5BB8", "ink": "#FFFFFF",
                           "glow": 1.0, "ink_glow": 4}, None)
        wc.location = (3.6, back - 0.08, 2.45)
        sg = prop("sign", {"text": s.get("name", "TANKSTATION"), "w": 5.0, "h": 0.8, "size": 0.5, "color": s.get("kleur", "#2E8C4F"),
                           "ink": "#FFFFFF", "glow": 1.2, "ink_glow": 6}, None)
        sg.location = (-2.0, back - 0.1, 3.1)
        point((0, 0, 3.8), 260, "#FFFFFF", 1.5)
        point((-2.0, back - 1.5, 2.2), 120, "#FFE0A8", 1.0)
        point((3.6, back - 1.2, 2.4), 60, "#FFE0A8", 0.6)
        rnd = random.Random(3)
        for i in range(14):  # donkere dennen rondom
            x, y = rnd.uniform(-22, 22), rnd.uniform(back + 5, back + 14)
            sz = rnd.uniform(2.0, 3.2)
            cyl(0.12 * sz, 0.5 * sz, (x, y, 0.25 * sz), "#3A2A1C", None, seg=6)
            for (r_, z_) in ((0.7, 0.9), (0.55, 1.5), (0.38, 2.0)):
                cyl(r_ * sz, 0.8 * sz, (x, y, z_ * sz), "#1E3B2A", None, r2=0.0, seg=7, rough=0.9)
    elif t == "snackbar":
        box((40, 40, 0.1), (0, 0, -0.05), "#2C2F36", 0, name="asphalt", rough=0.35)
        box((40, 1.6, 0.16), (0, 1.9, 0.08), "#6B6E75", 0.05, name="stoep")
        box((7, 0.4, 5.0), (0, 2.9, 2.5), s.get("wall", "#B9A27E"), 0.02, name="pand")
        box((5.2, 0.42, 2.0), (0, 2.88, 1.3), "#F0EDE6", 0.05)
        box((5.0, 0.43, 1.8), (0, 2.88, 1.3), "#FFE3A8", 0, emit=2.2, name="etalage")
        box((5.0, 0.6, 1.0), (0, 2.6, 0.5), "#C9CDD2", 0.05, name="toonbank", rough=0.3)
        sg = prop("sign", {"text": s.get("name", "SNACKBAR"), "w": 4.6, "h": 0.8, "size": 0.5, "color": "#C8202A",
                           "ink": "#FFF4B0", "glow": 1.2, "ink_glow": 6}, None)
        sg.location = (0, 2.62, 2.85)
        for x in s.get("lamps", [-4.0, 4.0]):
            lp = prop("lamp_post", {}, None)
            lp.location = (x, 1.5, 0)
            point((x, 1.4, 2.9), 120, "#FFD9A0", 0.3)
        point((0, 1.6, 2.0), 160, "#FFE0A8", 1.0)
    elif t == "none":
        pass

def lighting(preset, target=(0, 0, 1.2)):
    tx, ty, tz = target
    sc = bpy.context.scene
    if preset == "warm":
        set_world("#4A3A35", 0.6)
        area((tx - 2.5, ty - 3.5, tz + 2.5), target, 420, "#FFE7C8", 3)
        area((tx + 3.0, ty - 2.0, tz + 0.5), target, 140, "#C8DAFF", 3)
        area((tx + 0.5, ty + 3.0, tz + 2.5), target, 350, "#FFD6A0", 2)
    elif preset == "night":
        set_world("#0E1A33", 0.9)
        area((tx - 2.5, ty - 4, tz + 3.5), target, 260, "#B8CCFF", 4)
        area((tx + 2.5, ty - 2.5, tz + 1.0), target, 90, "#FFC890", 2)
        area((tx, ty + 2.5, tz + 2.5), target, 200, "#9DB8FF", 2)
    elif preset == "studio":
        set_world("#55555A", 0.7)
        area((tx - 2.2, ty - 3.0, tz + 2.5), target, 380, "#FFF3E6", 3)
        area((tx + 2.8, ty - 2.0, tz + 0.8), target, 160, "#E6EEFF", 3)
        area((tx, ty + 2.0, tz + 2.8), target, 260, "#FFFFFF", 2)
    elif preset == "alarm":
        set_world("#2A0A0A", 0.7)
        area((tx - 2.2, ty - 3.0, tz + 2.5), target, 300, "#FF5A4A", 3)
        area((tx + 2.8, ty - 2.0, tz + 0.8), target, 120, "#FFB0A0", 3)
        area((tx, ty + 2.0, tz + 2.8), target, 260, "#FF3030", 2)
    elif preset == "newyear":
        set_world("#0B1026", 0.8)
        area((tx - 2.5, ty - 4, tz + 3.0), target, 300, "#FFE6C8", 4)
        area((tx + 3.0, ty - 2.0, tz + 1.0), target, 110, "#7FA0FF", 3)
        area((tx + 0.5, ty + 2.5, tz + 2.5), target, 240, "#FF7AB0", 2)
    elif preset == "party":
        set_world("#1A1030", 0.7)
        area((tx - 2.5, ty - 3.5, tz + 2.5), target, 300, "#FFE2D0", 3)
        area((tx + 3.0, ty - 1.5, tz + 1.0), target, 220, "#3CC8F0", 2.5)
        area((tx - 1.0, ty + 2.5, tz + 2.5), target, 320, "#E8459A", 2)
    elif preset == "club":
        set_world("#0C0818", 0.5)
        area((tx - 2.0, ty - 3.0, tz + 2.2), target, 200, "#FFD8F0", 2.5)
        area((tx + 3.0, ty - 1.0, tz + 1.0), target, 300, "#8E5CE6", 2.5)
        area((tx - 2.5, ty + 2.0, tz + 2.0), target, 380, "#3CC8F0", 2)
    elif preset == "morning":
        set_world("#C8D8E8", 0.8)
        area((tx - 2.5, ty - 3.5, tz + 2.5), target, 380, "#FFF6E8", 3)
        area((tx + 3.0, ty - 2.0, tz + 0.8), target, 160, "#DDE8FF", 3)
        area((tx + 0.5, ty + 3.0, tz + 2.5), target, 300, "#FFF0D0", 2)
    elif preset == "film":  # filmavond: donker, blauw tv-licht van voren, warm kaarslicht
        set_world("#0C1224", 0.6)
        area((tx, ty - 3.5, tz + 0.6), target, 330, "#9DB8FF", 3)
        area((tx - 2.5, ty - 1.5, tz + 0.2), target, 120, "#FFB060", 2)
        area((tx + 0.5, ty + 2.5, tz + 2.5), target, 160, "#6A7CFF", 2)
    elif preset == "romantic":  # de film op tv: roze en zacht
        set_world("#3A1A2E", 0.7)
        area((tx - 2.5, ty - 3.5, tz + 2.5), target, 380, "#FFD6E6", 3)
        area((tx + 3.0, ty - 2.0, tz + 0.8), target, 160, "#FF8AB8", 3)
        area((tx + 0.5, ty + 3.0, tz + 2.5), target, 300, "#FFB070", 2)
    elif preset == "day":  # zonnige dag buiten: blauwe lucht, warme zon
        set_world("#9CCBF0", 1.0)
        area((tx - 3.0, ty - 3.5, tz + 4.0), target, 650, "#FFF2D8", 4)
        area((tx + 3.0, ty - 2.0, tz + 1.0), target, 170, "#DDEBFF", 3)
        area((tx + 0.5, ty + 3.0, tz + 3.0), target, 280, "#FFF6E0", 3)
    elif preset == "sneeuw":  # zonnige dag in de sneeuw: zachter dan day, anders wordt alles wit
        set_world("#9CCBF0", 0.5)
        area((tx - 3.0, ty - 3.5, tz + 4.0), target, 340, "#FFF2D8", 4)
        area((tx + 3.0, ty - 2.0, tz + 1.0), target, 100, "#DDEBFF", 3)
        area((tx + 0.5, ty + 3.0, tz + 3.0), target, 170, "#FFF6E0", 3)
    elif preset == "spot":
        set_world("#101014", 0.25)
        area((tx, ty - 1.5, tz + 3.0), target, 520, "#FFF0D8", 1.2)
        area((tx, ty + 2.0, tz + 2.0), target, 120, "#C8D8FF", 2)
    else:
        set_world("#808080", 1.0)

# ---------------------------------------------------------------- camera

FRAMES = {"xclose": 1.05, "face": 1.75, "bust": 2.7, "full": 3.8, "wide": 6.5}

def camera(c, anchors):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("cam")
    cd.lens = c.get("lens", 40)
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = 22
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    tgt = c.get("target", [0, 0, 1.0])
    if isinstance(tgt, str):
        tgt = anchors.get(tgt, [0, 0, 1.0])
    tgt = Vector(tgt) + Vector(c.get("offset", (0, 0, 0)))
    dist = c.get("dist", FRAMES.get(c.get("frame", "bust"), 2.7)) * cd.lens / 40
    yaw = math.radians(c.get("yaw", 0))
    pitch = math.radians(c.get("pitch", 5))
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    cam.location = tgt + d * dist
    # gezicht iets boven het midden houden, zodat de ondertitels onder de kin vallen
    default_aim = {"face": (0, 0, -0.17), "xclose": (0, 0, -0.1), "bust": (0, 0, -0.12)}.get(c.get("frame"), (0, 0, 0))
    look = tgt + Vector(c.get("aim", default_aim))
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    if c.get("roll"):
        cam.rotation_euler.rotate_axis("Z", math.radians(c["roll"]))
    if c.get("dof", True):
        cd.dof.use_dof = True
        cd.dof.focus_distance = (look - cam.location).length
        cd.dof.aperture_fstop = c.get("fstop", 2.8)
    return cam

# ---------------------------------------------------------------- shot

def world_pos(ob, local):
    bpy.context.view_layer.update()
    return list(ob.matrix_world @ Vector(local))

def build_shot(spec):
    random.seed(1)
    build_set(spec.get("set", {"type": "studio"}))
    anchors = {}
    named = {}
    cast = spec.get("cast", {})
    for pq in spec.get("set", {}).get("props", []):
        pr = prop(pq["type"], pq, None)
        pos = pq.get("pos", [0, 0, 0])
        pr.location = (pos[0], pos[1], pos[2] if len(pos) > 2 else 0)
        pr.rotation_euler = [math.radians(a) for a in pq.get("rot", (0, 0, 0))]
        sc = pq.get("scale", 1.0)
        pr.scale = sc if isinstance(sc, (list, tuple)) else (sc, sc, sc)
    for nm, c in (spec.get("chars") or {}).items():
        if c is None:
            continue
        base = dict(cast.get(nm, {}))
        base.update(c)
        pos = base.get("pos", [0, 0])
        loc = (pos[0], pos[1], pos[2] if len(pos) > 2 else 0)
        if base.get("preset", nm) == "dog" or nm == "hond":
            ob = dog(base, loc, base.get("rot", 0))
            anchors[nm] = world_pos(ob, ob["head_center"])
            named[nm] = ob
            continue
        ob, hands = character(nm, base, None, loc, base.get("rot", 0))
        bpy.context.view_layer.update()
        hg = bpy.data.objects[ob["head_obj"]]
        anchors[nm] = list(hg.matrix_world.translation)
        anchors[nm + ".body"] = world_pos(ob, (0, 0, 0.8))
        anchors[nm + ".feet"] = world_pos(ob, (0, 0, 0.1))
        named[nm] = ob
        if base.get("hold"):
            hq = base["hold"] if isinstance(base["hold"], dict) else {"type": base["hold"]}
            hand = hands[hq.get("hand", "R")]
            pr = prop(hq["type"], hq, hand)
            # hand-assen: lokaal -Y wijst omhoog als de onderarm horizontaal naar voren staat
            pr.location = hq.get("at", (0, 0.1, -0.02))
            pr.rotation_euler = [math.radians(a) for a in hq.get("rot", (90, 0, 0))]
            pr.scale = [hq.get("scale", 0.6)] * 3
            bpy.context.view_layer.update()
            anchors[nm + ".hold"] = list(pr.matrix_world.translation)
    for i, pq in enumerate(spec.get("props", [])):
        pr = prop(pq["type"], pq, None)
        pos = pq.get("pos", [0, 0, 0])
        pr.location = (pos[0], pos[1], pos[2] if len(pos) > 2 else 0)
        pr.rotation_euler = [math.radians(a) for a in pq.get("rot", (0, 0, 0))]
        s = pq.get("scale", 1.0)
        pr.scale = s if isinstance(s, (list, tuple)) else (s, s, s)
        bpy.context.view_layer.update()
        anchors[pq.get("id", "prop%d" % i)] = list(pr.matrix_world.translation + Vector(pq.get("anchor", (0, 0, 0))))
    cam = camera(spec.get("cam", {}), anchors)
    tgt = spec.get("cam", {}).get("target", [0, 0, 1])
    lt = anchors.get(tgt, [0, 0, 1]) if isinstance(tgt, str) else tgt  # onbekend id: niet de hele batch laten vallen
    lighting(spec.get("light", "warm"), tuple(lt))

def setup_render(w, h, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.05
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 2
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = 0.0
    sc.render.film_transparent = False

def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    jobs = json.load(open(argv[0]))
    outdir = argv[1]
    os.makedirs(outdir, exist_ok=True)
    for j in jobs:
        out = os.path.join(outdir, j["out"])
        if os.path.exists(out) and not j.get("force"):
            continue
        import time as _time
        t0 = _time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        MATS.clear()
        spec = j["spec"]
        setup_render(j.get("w", 1188), j.get("h", 2112), j.get("samples", 24))
        build_shot(spec)
        bpy.context.scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print("RENDERED", out, "%.1fs" % (_time.time() - t0), flush=True)

if __name__ == "__main__":
    main()
