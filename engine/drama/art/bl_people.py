"""Sculpt and render the cartoon people, once, as tintable layers.
blender -b --python-exit-code 1 -P bl_people.py -- OUTDIR [part ...]      part = body:teen:idle | head:bob:0 | acc:bow:bob:0 (worn on the head) | neck:pins:woman (worn on the chest) | prop:key (hidden clue)
Two PNGs per part: NAME.png (neutral clay, lit) and NAME.id.png (red = skin, green = shirt, blue = trousers or hair)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Vector
from bl_common import *

PPU = 450                                         # pixels per unit
BODY_BOX = (-1.5, 1.5, -.12, 2.28)                # x0 x1 z0 z1 seen by the body camera
HEAD_BOX = (-1.3, 1.3, -1.35, 1.15)
POSES = ("idle", "hips", "crossed", "clasp", "gesture", "open", "shock", "point", "phone", "card")
BUILDS = {   # shoulder half width, chest, waist, hip, height factor of the body, outfit
    "kid":   dict(sw=.31, chest=.33, waist=.33, hip=.35, hf=.86, outfit="tee"),
    "teen":  dict(sw=.335, chest=.345, waist=.325, hip=.335, hf=.97, outfit="hoodie"),
    "woman": dict(sw=.35, chest=.355, waist=.30, hip=.355, hf=1.03, outfit="cardigan"),
    "man":   dict(sw=.45, chest=.45, waist=.365, hip=.36, hf=1.10, outfit="shirt"),
    "coat":  dict(sw=.335, chest=.36, waist=.36, hip=.36, hf=.97, outfit="coat"),
    "suit":  dict(sw=.46, chest=.46, waist=.375, hip=.365, hf=1.10, outfit="suit"),
}
STYLES = ("ponytail", "pigtails", "bob", "short", "long", "bun", "spiky", "curls")
ACCS = ("bow", "star", "hoops", "flower", "headphones", "shades")
NECKS = ("pins", "bowtie")
PROPS = ("key", "letter", "cap", "bracelet", "lockbox", "phone", "trophy", "money")
RX, RY, RZ = .515, .53, .62                       # head size
JAW = {"pigtails": .10, "short": .02, "spiky": .02}  # how much the face narrows to the chin: round for kids, strong for men, else heart shaped
jaw = .20

M = {}
def materials():
    M.clear(); g = (.62, .62, .62)
    M.update(skin=mat("skin", g, .55, sss=.0), shirt=mat("shirt", g, .82), pants=mat("pants", g, .85), hair=mat("hair", g, .42),
             white=mat("white", rgb(244, 242, 238), .7), dark=mat("dark", rgb(44, 42, 54), .5), shoe=mat("shoe", rgb(236, 234, 232), .5),
             sole=mat("sole", rgb(120, 116, 122), .7), tie=mat("tie", rgb(168, 40, 52), .5), glow=mat("glow", rgb(120, 205, 255), .3, emit=.9),
             paper=mat("paper", rgb(252, 246, 226), .7), pink=mat("pink", rgb(240, 84, 130), .4), metal=mat("metal", rgb(230, 200, 120), .25, .8),
             coat=mat("coat", g, .28, coat=.5), acc=mat("acc", g, .32, coat=.4))
ID = {"skin": (1, 0, 0), "shirt": (0, 1, 0), "pants": (0, 0, 1), "hair": (0, 0, 1), "coat": (0, 1, 0), "acc": (0, 1, 0)}

# ---------- body ----------
class Torso:
    """a loft of rounded rings; also answers 'how far forward is the chest here'"""
    def __init__(s, b):
        h = b["hf"]
        s.rings = [(.80 * h, b["hip"], .27), (.92 * h, b["hip"] * 1.0, .28), (1.10 * h, b["waist"], .265), (1.32 * h, (b["waist"] + b["chest"]) / 2, .28),
                   (1.50 * h, b["chest"], .285), (1.62 * h, b["chest"] * .97, .26), (1.70 * h, b["sw"] * .78, .21), (1.755 * h, .20, .16)]
    def at(s, z):
        r = s.rings
        z = min(max(z, r[0][0]), r[-1][0])
        for k in range(len(r) - 1):
            if z <= r[k + 1][0]:
                f = (z - r[k][0]) / (r[k + 1][0] - r[k][0])
                p = [r[max(0, min(len(r) - 1, j))] for j in (k - 1, k, k + 1, k + 2)]
                cr = lambda i: .5 * (2 * p[1][i] + (p[2][i] - p[0][i]) * f + (2 * p[0][i] - 5 * p[1][i] + 4 * p[2][i] - p[3][i]) * f * f + (3 * p[1][i] - p[0][i] - 3 * p[2][i] + p[3][i]) * f ** 3)
                return cr(1), cr(2)
    def front(s, x, z, off=0.0):
        rx, ry = s.at(z)
        q = max(0, 1 - abs(x / rx) ** 2.4)
        return Vector((x, -(ry * q ** (1 / 2.4)) - off, z))
    def build(s, pick):
        n, m_ = 128, 90
        z0, z1 = s.rings[0][0], s.rings[-1][0]
        vs, fs, zs = [], [], []
        for i in range(m_ + 1):
            z = z0 + (z1 - z0) * i / m_; rx, ry = s.at(z)
            for j in range(n):
                a = math.tau * j / n; c, d = math.cos(a), math.sin(a)
                vs.append((rx * math.copysign(abs(c) ** (2 / 2.4), c), ry * math.copysign(abs(d) ** (2 / 2.4), d), z))
        for i in range(m_):
            for j in range(n):
                fs.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
        fs += [tuple(reversed(range(n))), tuple(m_ * n + j for j in range(n))]
        ob = mesh("torso", vs, fs, M["shirt"])
        extra = [M["white"], M["tie"]]
        for e in extra: ob.data.materials.append(e)
        for p in ob.data.polygons:
            c = p.center; p.material_index = pick(c.x, c.y, c.z)
        return ob

def hand(wrist, d, n, side, shape="open", size=1.0):
    """fingers along d, back of the hand along n"""
    d, n = Vector(d).normalized(), Vector(n).normalized()
    t = n.cross(d).normalized() * side; n = d.cross(t) * side if side > 0 else t.cross(d)
    R = Matrix((d, t, n)).transposed().to_4x4()
    at = lambda x, y, z: Vector(wrist) + (d * x + t * y + n * z) * size
    k = .92 * size
    if shape == "fist":
        obs = [ball(at(.09, 0, 0), (.115 * k, .105 * k, .095 * k), None, 24, R)]
        obs += [tube([at(.13, y, .05), at(.185, y, -.01), at(.13, y, -.07)], [.036 * k] * 3) for y in (-.065, -.02, .025, .07)]
        obs += [tube([at(.03, .09, -.03), at(.11, .10, -.075), at(.16, .04, -.10)], [.04 * k, .038 * k, .034 * k])]
    else:
        obs = [ball(at(.085, 0, 0), (.115 * k, .098 * k, .055 * k), None, 24, R)]
        curl = {"open": .02, "relax": -.05, "point": -.03}[shape]
        for i, (y, L) in enumerate(((.068, .15), (.022, .175), (-.026, .165), (-.070, .13))):
            if shape == "point" and i:
                obs.append(tube([at(.13, y, .03), at(.19, y, -.02), at(.13, y, -.07)], [.036 * k] * 3)); continue
            fan = 1.55 if shape == "open" else 1.1
            obs.append(tube([at(.13, y, 0), at(.13 + L * .55, y * fan, curl * .4), at(.13 + L, y * fan * 1.12, curl)], [.037 * k, .034 * k, .028 * k]))
        obs.append(tube([at(.03, .07, -.01), at(.09, .145, -.02), at(.15, .17 if shape == "open" else .13, -.03)], [.042 * k, .037 * k, .03 * k]))
    obs.append(ball(at(-.0, 0, 0), (.07 * k, .068 * k, .062 * k), None, 20, R))
    f = []
    for o in obs: f.append(o)
    # tube() adds its own end balls, collect everything without a material
    f = [o for o in bpy.context.scene.objects if o.type in ("MESH", "CURVE") and not o.data.materials]
    return fuse(f, .011, 5, M["skin"])

def arm(b, s, pose, T):
    h, sw = b["hf"], b["sw"]
    S = Vector((s * (sw - .065), .0, 1.565 * h))
    v = lambda x, y, z: Vector((s * x, y, z * h))
    up, side_n = (0, 0, 1), (s, 0, 0)
    p = pose
    if p in ("gesture", "point", "phone", "card") and s < 0: p = "idle"
    if p == "idle":
        E, Wr, d, n, sh = v(sw + .13, .03, 1.27), v(sw + .12, -.10, .98), (0, -.12, -1), side_n, "relax"
    elif p == "hips":
        E, Wr, d, n, sh = v(sw + .36, .06, 1.27), v(sw + .06, -.20, 1.02), (-s, -.12, -.25), (0, -1, .1), "fist"
    elif p == "crossed":
        if s > 0: E, Wr, d, n, sh = v(sw + .10, -.16, 1.22), v(-sw + .16, -.46, 1.34), (-s, .02, .22), (0, -1, 0), "relax"
        else: E, Wr, d, n, sh = v(sw + .10, -.16, 1.22), v(-.02, -.30, 1.25), (-s, .1, 0), (0, -1, 0), None
    elif p == "clasp":
        E, Wr, d, n, sh = v(sw + .13, -.06, 1.23), v(.12, -.46, 1.20 if s > 0 else 1.17), (-s, -.12, .25), (0, -1, .2), "fist"
    elif p == "gesture":
        E, Wr, d, n, sh = v(sw + .20, -.08, 1.26), v(sw + .40, -.36, 1.50), (s * .55, -.25, .8), (.0, 1, .25), "open"
    elif p == "open":
        E, Wr, d, n, sh = v(sw + .20, -.06, 1.25), v(sw + .42, -.34, 1.36), (s * .85, -.3, .45), (0, 1, -.5), "open"
    elif p == "shock":
        E, Wr, d, n, sh = v(sw + .24, -.10, 1.22), v(sw + .24, -.36, 1.50), (s * .15, -.1, 1), (0, 1, 0), "open"
    elif p == "point":
        E, Wr, d, n, sh = v(sw + .30, -.10, 1.44), v(sw + .56, -.34, 1.56), (s * .9, -.35, .28), (0, .3, 1), "point"
    else:
        E, Wr, d, n, sh = v(sw + .10, -.16, 1.20), v(.27, -.52, 1.36), (-s * .25, -.1, 1), (.2, -1, .1), "relax"
    outfit = b["outfit"]
    w = Wr - Vector(d).normalized() * .03
    ar = .118 if outfit in ("shirt", "suit") else .108
    if b["hf"] < .9: ar = .10
    if outfit == "tee":
        mid = S.lerp(E, .72)
        tube([S, S.lerp(E, .4), mid], [ar * 1.04, ar * 1.08, ar * 1.10], M["shirt"], caps=False); ball(S, ar * 1.04, M["shirt"], 32)
        tube([S.lerp(E, .5), E, E.lerp(w, .5), w], [ar * .74, ar * .74, ar * .68, ar * .56], M["skin"])
    else:
        tube([S, S.lerp(E, .5) + Vector((0, 0, .015)), E, E.lerp(w, .55), w], [ar * 1.04, ar * 1.02, ar * .98, ar * .92, ar * .88], M["shirt"], caps=False)
        ball(S, ar * 1.04, M["shirt"], 32)
        cu = (w - E.lerp(w, .55)).normalized()
        tube([w - cu * .045, w + cu * .012], [ar * 1.02, ar * 1.02], M["white"] if outfit == "suit" else M["shirt"], caps=False)
    if sh: hand(Wr, d, n, s, sh, .88 if b["hf"] < .9 else 1.0 if b["sw"] < .4 else 1.1)
    if s > 0 and pose in ("phone", "card"):
        c = Wr + Vector((-.05, -.10, .20))
        if pose == "phone":
            box(c, (.25, .035, .46), M["dark"], .035, (-.12, 0, .12)); box(c + Vector((0, .022, 0)), (.21, .01, .41), M["glow"], .01, (-.12, 0, .12))
        else:
            box(c, (.50, .012, .34), M["paper"], .01, (-.10, .1, .05))

def body(build, pose):
    b = BUILDS[build]; h, T = b["hf"], Torso(b); outfit = b["outfit"]
    if outfit == "coat": M["shirt"] = M["coat"]
    top = T.rings[-1][0]
    vee = lambda z: max(0, (z - 1.18 * h) / (.56 * h)) * .20 if outfit == "suit" else (.075 + .10 * max(0, (z - 1.0 * h) / (.7 * h)))
    def pick(x, y, z):
        if y > -.02: return 0
        if outfit == "suit" and abs(x) < vee(z): return 2 if abs(x) < .038 + .012 * (1.6 * h - z) and z < 1.70 * h else 1
        if outfit == "cardigan" and abs(x) < vee(z): return 1
        return 0
    T.build(pick)
    if outfit == "tee":
        for z in (1.30 * h, 1.40 * h):                                   # chest stripes, wrapped round the body
            pts = [T.front(T.at(z)[0] * .985 * math.sin(a / 14 * math.pi / 2), z, .002) for a in range(-14, 15)]
            tube(pts, [.024] * len(pts), M["white"], 4, False)
        tube([T.front(x / 10 * .19, 1.72 * h, .012) for x in range(-10, 11)], [.026] * 21, M["shirt"], 4)
    if outfit == "hoodie":
        tube([(.21 * math.cos(a), .02 + .19 * math.sin(a), 1.73 * h + .05 * math.sin(a)) for a in [math.radians(x) for x in range(-78, 259, 24)]], [.06 + .035 * max(0, math.sin(math.radians(x))) for x in range(-78, 259, 24)], M["shirt"])
        for s in (-1, 1):
            tube([T.front(s * .075, 1.68 * h, .03), T.front(s * .09, 1.55 * h, .022), T.front(s * .085, 1.42 * h, .018)], [.012, .012, .015], M["white"])
        k = [(-.24, .93), (-.24, 1.00), (-.15, 1.17), (.15, 1.17), (.24, 1.00), (.24, .93)]
        tube([T.front(x, z * h, .004) for x, z in k], [.014] * 6, M["shirt"], 6)
        tube([T.front(T.at(.83 * h)[0] * .985 * math.sin(a / 14 * math.pi / 2), .83 * h, .0) for a in range(-14, 15)], [.034] * 29, M["shirt"], 4, False)
    if outfit == "coat":                                                # raincoat: flared hem, snaps, big hood, flap pockets
        n, m_ = 96, 24; vs, fs = [], []
        for i in range(m_ + 1):
            f = i / m_; z = (1.16 - .56 * f) * h; rx, ry = .352 + .125 * f ** 1.2, .272 + .10 * f ** 1.2
            for j in range(n):
                a = math.tau * j / n; w = 1 + .018 * f * math.sin(a * 9); vs.append((rx * w * math.cos(a), ry * w * math.sin(a), z))
        for i in range(m_):
            for j in range(n): fs.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
        so = mesh("skirt", vs, fs, M["coat"]).modifiers.new("s", "SOLIDIFY"); so.thickness = .03
        fr = lambda x, z, off=0: T.front(x, z * h, .012 + off) if z > 1.12 else Vector((x, -(.272 + .10 * max(0, (1.16 - z) / .56) ** 1.2) * math.sqrt(max(.05, 1 - (x / .47) ** 2)) - .010 - off, z * h))
        tube([fr(0, z) for z in (.62, .8, 1.0, 1.2, 1.4, 1.6, 1.70)], [.020] * 7, M["coat"], 8)
        for z in (.74, .92, 1.10, 1.28, 1.46, 1.62): ball(fr(.045, z, .012), (.024, .014, .024), M["white"], 24)
        for q in (-1, 1): tube([fr(q * .15, .96, .004), fr(q * .23, .965, .004), fr(q * .31, .96, .004)], [.030] * 3, M["coat"], 6)
        tube([(.23 * math.cos(a), .03 + .21 * math.sin(a), 1.735 * h + .06 * math.sin(a)) for a in [math.radians(x) for x in range(-74, 255, 24)]], [.06 + .055 * max(0, math.sin(math.radians(x))) for x in range(-74, 255, 24)], M["coat"])
    if outfit == "cardigan":
        for s in (-1, 1):
            zs = [.82, .95, 1.1, 1.25, 1.4, 1.55, 1.68, 1.75]
            tube([T.front(s * vee(z * h), z * h, .004) for z in zs], [.026] * 8, M["shirt"], 6)
        for z in (.95, 1.08, 1.21): ball(T.front(-vee(z * h), z * h, .03), (.022, .012, .022), M["metal"], 20)
        tube([T.front(x / 10 * .16, 1.70 * h, .010) for x in range(-10, 11)], [.018] * 21, M["white"], 4)
    if outfit in ("shirt", "suit"):
        for s in (-1, 1):                                                # collar flaps
            c = M["shirt"] if outfit == "shirt" else M["white"]
            a_, b_, c_ = T.front(s * .015, 1.695 * h, .035), T.front(s * .15, 1.585 * h, .035), T.front(s * .20, 1.72 * h, .02)
            ob = mesh("collar", [a_, b_, c_, Vector((s * .18, -.02, 1.79 * h)), Vector((s * .05, -.17, 1.755 * h))], [(0, 1, 2, 3, 4)], c, False)
            so = ob.modifiers.new("s", "SOLIDIFY"); so.thickness = .028; so.offset = 0
            be = ob.modifiers.new("b", "BEVEL"); be.width = .012; be.segments = 3
    if outfit == "shirt":
        tube([T.front(0, z * h, .001) for z in (.82, 1.0, 1.2, 1.4, 1.6, 1.68)], [.022] * 6, M["shirt"], 6)
        for z in (.95, 1.10, 1.25, 1.40, 1.55): ball(T.front(0, z * h, .022), (.018, .010, .018), M["white"], 20)
        x0, x1, z0, z1 = .13, .30, 1.30 * h, 1.47 * h                    # chest pocket
        tube([T.front(x0, z1, .003), T.front(x0, z0, .003), T.front(x1, z0, .003), T.front(x1, z1, .003), T.front(x0, z1, .003)], [.009] * 5, M["shirt"], 2)
    if outfit == "suit":
        for s in (-1, 1):                                                # lapels
            zs = [1.18, 1.30, 1.45, 1.60, 1.71]
            tube([T.front(s * (vee(z * h) + .035), z * h, .006) for z in zs], [.020, .045, .058, .052, .036], M["shirt"], 8)
        for z in (1.12, 1.0): ball(T.front(0, z * h, .012), (.022, .012, .022), M["dark"], 20)
        ball(T.front(0, 1.665 * h, .028), (.045, .035, .04), M["tie"], 24)
    cyl((0, .015, 1.80 * h), .135 if b["sw"] < .4 else .16, .34, M["skin"], bevel=0)
    # trousers and shoes
    ball((0, 0, .82 * h), (b["hip"] * .97, .255, .15), M["pants"])
    for s in (-1, 1):
        x = b["hip"] * .50
        tube([(s * x, 0, .82 * h), (s * x * 1.04, -.01, .48 * h), (s * x * 1.08, 0, .13)], [.165 if b["sw"] < .4 else .182, .138, .125], M["pants"], caps=False)
        shoe = M["dark"] if outfit in ("suit", "shirt") else M["shoe"]
        fuse([ball((s * x * 1.12, .0, .10), (.135, .16, .10), None, 32), ball((s * x * 1.16, -.16, .075), (.145, .19, .082), None, 32)], .014, 3, shoe)
        fuse([ball((s * x * 1.15, -.08, .012), (.150, .27, .045), None, 32)], .014, 1, M["sole"])
    for s in (-1, 1): arm(b, s, pose, T)

# ---------- head ----------
def skull(x, y, z):
    """unit sphere point to head surface: round cranium, soft cheeks, tapered jaw, neat chin"""
    if z < 0:
        t = min(1, -z); k = 1 + .055 * math.sin(math.pi * min(1, t * 1.15)) ** 2 - jaw * t ** 2.6
        x *= k; y *= 1 - .10 * t ** 1.6; z *= 1.06
    return x * RX, y * RY, z * RZ

def on(az, pol, r=1.0):
    """az: degrees from the front (positive = screen right); pol: degrees down from the crown"""
    a, p = math.radians(az), math.radians(pol)
    q = Vector(skull(math.sin(p) * math.sin(a), -math.sin(p) * math.cos(a), math.cos(p)))
    return q * r

def lock(pts, r0, taper=.35, mid=1.1):
    n = len(pts)
    rad = []
    for i in range(n):
        f = i / (n - 1)
        rad.append(r0 * (.55 + (mid - .55) * min(1, f / .35)) if f < .35 else r0 * (mid + (taper - mid) * ((f - .35) / .65) ** 1.5))
    return tube(pts, rad)

def shell(line, r=1.055):
    """hair base over the skull, down to line(az) degrees"""
    n, m_ = 96, 36; vs, fs = [], []
    for i in range(m_ + 1):
        for j in range(n):
            az = -180 + 360 * j / n; vs.append(on(az, line(az) * i / m_ + .01, r))
    for i in range(m_):
        for j in range(n): fs.append((i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n))
    ob = mesh("shell", vs, fs)
    s = ob.modifiers.new("s", "SOLIDIFY"); s.thickness = .06; s.offset = -.2
    return ob

def smoothstep(a, b, x):
    x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x)

def hair(style, back):
    """back: only the hair that hangs behind the neck and shoulders (drawn behind the body)"""
    import random
    rr = random.Random(STYLES.index(style) + 3)
    bald_front = {"ponytail": 48, "pigtails": 49, "bob": 46, "short": 42, "long": 40, "bun": 43, "spiky": 43, "curls": 40}[style]
    nape = {"short": 118, "spiky": 116, "ponytail": 122, "bun": 116, "pigtails": 122}.get(style, 130)
    side = {"short": 78, "spiky": 78, "bun": 82, "ponytail": 88, "pigtails": 88}.get(style, 100)
    def line(az):
        a = abs(az)
        return bald_front + (side - bald_front) * smoothstep(38, 80, a) + (nape - side) * smoothstep(95, 150, a)
    if not back: shell(line)
    J = lambda k: rr.uniform(-k, k)
    if style in ("ponytail", "bun"):                                    # swept back from the hairline
        for az in range(-88, 89, 13):
            e = line(az)
            lock([on(az, e + 2, 1.05), on(az * 1.02, e * .72, 1.11), on(az * 1.1, e * .40, 1.12), on(az * 1.3, 10, 1.08)], .085, .6)
    if style == "ponytail":
        for x0, pts in ((-1, [(-14, 26), (-34, 48), (-60, 68), (-80, 92), (-84, 112)]), (1, [(-8, 26), (18, 46), (46, 60), (70, 80), (80, 108)]),
                        (1, [(-10, 24), (6, 48), (28, 60), (50, 66)]), (-1, [(-14, 28), (-22, 50), (-40, 64), (-58, 78)])):   # side-swept fringe
            lock([on(a, p, 1.12) for a, p in pts], .085, .25)
        ball((.24, .40, .56), (.10, .10, .10), M["pink"])
        for k in range(9):
            a = k / 9 * math.tau; o = Vector((.07 * math.cos(a), .10 * math.sin(a), .02 * math.sin(a)))
            c = [Vector(p) for p in ((.24, .42, .56), (.58, .42, .62), (.86, .36, .34), (.92, .30, -.10), (.80, .28, -.52 + J(.05)))]
            lock([c[0] + o * .5, c[1] + o * 1.1, c[2] + o * 1.6, c[3] + o * 1.5, c[4] + o * .5], .095, .22, 1.15)
    if style == "curls":                                                # big springy ringlets, shoulder length
        def ringlet(az, pol, L, r0, turns, out=1.16):
            a = on(az, pol, out - .10); o = Vector((a.x, a.y, 0)); o = o.normalized() if o.length > .05 else Vector((0, -1, 0)); t_ = Vector((-o.y, o.x, 0)); ph = rr.uniform(0, 6)
            pts = []
            for k in range(turns * 5 + 1):
                f = k / (turns * 5); c = on(az, min(150, pol + 14 * f), out + .05 * math.sin(math.pi * f)); c = Vector((c.x, c.y, a.z - L * f)) if pol > 55 else a + o * (.10 + .10 * f) + Vector((0, 0, .10 * math.sin(math.pi * f) - L * f))
                pts.append(c + (o * math.cos(k * math.tau / 5 + ph) + t_ * math.sin(k * math.tau / 5 + ph)) * .048 * (1 - .4 * f))
            tube(pts, [r0 * (1 - .35 * k / (len(pts) - 1)) for k in range(len(pts))], res=5)
        for pol, step, L, turns in ((10, 60, .10, 2), (26, 30, .14, 2), (42, 22, .18, 2), (60, 17, .34, 3), (80, 15, .42, 4), (100, 15, .44, 4)):
            for k in range(int(360 / step)):
                az = -180 + k * step + J(4)
                if abs(az) < {60: 62, 80: 72, 100: 78}.get(pol, 0) or (pol == 42 and abs(az) < 52): continue
                if back != (abs(az) > 112 and pol > 50): continue
                ringlet(az, pol + J(3), L + J(.04), .066, turns)
        if not back:
            for az, pol, L in ((-40, 40, .16), (-26, 36, .10), (-10, 33, .09), (8, 33, .10), (24, 35, .13), (40, 39, .18), (-54, 46, .26), (54, 46, .28)): ringlet(az, pol, L, .058, 2, 1.18)
    if style == "bun":
        ball((0, .10, .80), (.27, .26, .22))
        for k in range(8):
            a = k / 8 * math.tau
            tube([(.10 * math.cos(a), .10 + .10 * math.sin(a), .98), (.27 * math.cos(a + .5), .10 + .26 * math.sin(a + .5), .84), (.18 * math.cos(a + 1), .10 + .17 * math.sin(a + 1), .64)], [.05, .07, .05])
    if style == "pigtails":
        for s in (-1, 1):
            for pts in ([(4, 14), (16, 40), (34, 60), (60, 78), (78, 100)], [(3, 18), (10, 44), (22, 60), (40, 70)], [(8, 10), (40, 36), (70, 58), (88, 84)], [(20, 8), (80, 34), (110, 60), (100, 92)]):
                lock([on(s * a, p, 1.12) for a, p in pts], .09, .3)
            ball((s * .59, .06, .20), (.085, .10, .10), M["pink"])
            for k in range(8):
                a = k / 8 * math.tau; o = Vector((.09 * math.cos(a), .09 * math.sin(a), 0))
                c = [Vector((s * x, y, z)) for x, y, z in ((.59, .06, .20), (.80, .04, .17), (.93, .02, -.16), (.86, .0, -.56 + J(.04)))]
                lock([c[0] + o * .5, c[1] + o, c[2] + o * 1.4, c[3] + o * .4], .10, .2, 1.15)
    if style in ("bob", "long"):
        L = -.62 if style == "bob" else -1.18
        part = -18 if style == "long" else 0
        for az in list(range(62, 299, 10)):
            a = az if az <= 180 else az - 360
            p1, p2 = on(a, 40, 1.12), on(a, 82, 1.13)
            front = abs(a) < 80
            if back != (abs(a) > 112): continue
            out = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
            wav = .06 * (1 if style == "long" else 0)
            z = L + (.10 if front else 0) + J(.03)
            tip = Vector((p2.x, p2.y, z)) + out * (-.10 if style == "bob" else .03)
            midp = Vector((p2.x, p2.y, z * .5)) + out * (.05 + wav * math.sin(az))
            low = Vector((p2.x, p2.y, z * .78)) + out * (.05 - wav * math.sin(az * 1.7))
            lock([on(a * .6 + part, 8, 1.09), p1, p2 + out * .02, midp, low, tip], .15 if back else .105, .6 if back else .35, 1.1)
        if back: pass
        elif style == "bob":                                             # full fringe
            for pts in ([(-24, 14), (-30, 36), (-46, 56), (-62, 78), (-68, 102)], [(-24, 12), (-46, 34), (-66, 58), (-78, 86)],
                        [(-22, 14), (-4, 34), (20, 50), (44, 64), (62, 86), (68, 106)], [(-22, 12), (8, 28), (38, 44), (62, 62), (76, 88)], [(-22, 16), (-14, 36), (4, 52), (26, 62), (46, 72)], [(-18, 10), (34, 24), (66, 44), (84, 70)]):
                lock([on(a, p, 1.13) for a, p in pts], .115, .35)
        else:                                                            # side part, face-framing waves
            for s, pts in ((-1, [(-20, 18), (-34, 44), (-56, 66), (-70, 92)]), (1, [(-16, 18), (12, 40), (40, 56), (62, 76), (72, 98)]), (1, [(-18, 14), (24, 32), (58, 50), (78, 80)])):
                lock([on(a, p, 1.13) for a, p in pts], .105, .5)
    if style == "short":
        for az in range(-55, 56, 11):                                    # combed up and over from a side part
            e = line(az)
            up = .13 * math.exp(-(az / 38) ** 2)
            lock([on(az - 4, e, 1.03), on(az + 1, e - 7, 1.15 + up), on(az + 13, e - 20, 1.20 + up), on(az + 34, 12, 1.13)], .090, .55, 1.15)
        for a0 in (-28, -8, 14, 34):
            lock([on(a0 - 14, 38, 1.14), on(a0, 28, 1.30), on(a0 + 26, 20, 1.27), on(a0 + 60, 22, 1.14)], .080, .25, 1.1)
        for az in range(64, 297, 14):
            a = az if az <= 180 else az - 360
            lock([on(a, 24, 1.10), on(a, 52, 1.12), on(a, line(a) - 4, 1.06)], .10, .5)
    if style == "spiky":                                                # tousled, longer on top
        for az in range(-54, 55, 12):
            e = line(az); up = .16 * math.exp(-(az / 45) ** 2) + J(.03); d_ = J(9)
            lock([on(az, e, 1.03), on(az - 4 + d_, e - 8, 1.16 + up), on(az - 16 + d_, e - 20, 1.24 + up), on(az - 30 + d_, 14, 1.18 + J(.05))], .098, .25, 1.15)
        for az, pol in ((-20, 30), (12, 32), (40, 28), (-50, 34), (0, 18)):
            lock([on(az + 16, pol + 10, 1.12), on(az, pol, 1.32), on(az - 24, pol - 6, 1.36 + J(.04)), on(az - 46, pol + 4, 1.26)], .085, .12, 1.1)
        for az in range(-170, 180, 28): lock([on(az, 34, 1.08), on(az + J(8), 18, 1.17), on(az + 30, 6, 1.16)], .11, .3)
        for az in range(64, 297, 16):
            a = az if az <= 180 else az - 360
            lock([on(a, 30, 1.10), on(a, 56, 1.12), on(a, line(a) - 4, 1.05)], .10, .5)
    raw = [o for o in bpy.context.scene.objects if o.type in ("MESH", "CURVE") and not o.data.materials]
    fuse(raw, .012, 3, M["hair"])

def head(style, yaw, back=False):
    global jaw
    jaw = JAW.get(style, .20); hair(style, back)
    n, m_ = 96, 64; vs, fs = [], []
    for i in range(m_ + 1):
        p = math.pi * (i + .001) / (m_ + .002)
        for j in range(n):
            a = math.tau * j / n; vs.append(skull(math.sin(p) * math.cos(a), math.sin(p) * math.sin(a), math.cos(p)))
    for i in range(m_):
        for j in range(n): fs.append((i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n))
    parts = [] if back else [mesh("skull", vs, fs), ball((0, -.548, -.105), (.046, .055, .038), None, 24)]
    for s in () if back else (-1, 1):
        parts.append(ball((s * (RX - .005), .03, -.06), (.062, .09, .118), None, 32))
    if parts: fuse(parts, .012, 4, M["skin"])
    # turn everything together
    pivot = Matrix.Rotation(math.radians(-yaw), 4, "Z")
    for o in bpy.context.scene.objects:
        if o.type in ("MESH", "CURVE"): o.matrix_world = pivot @ o.matrix_world

# ---------- signature pieces and hidden clues ----------
def ribbon(c, w, m, tilt=0.0, face=None):
    """a plump bow round the point c"""
    R_ = (face or Matrix()) @ Matrix.Rotation(tilt, 4, "Y"); at = lambda x, y, z: Vector(c) + (R_ @ Vector((x * w, y * w, z * w)))
    for q in (-1, 1):
        fuse([tube([at(q * .12, 0, 0), at(q * .55, -.10, .30), at(q * .98, 0, .34), at(q * 1.0, .02, -.30), at(q * .55, -.10, -.28), at(q * .12, 0, 0)], [.13 * w, .17 * w, .15 * w, .15 * w, .17 * w, .13 * w]), ball(at(q * .62, .03, .01), (.40 * w, .10 * w, .30 * w), None, 24, R_)], .010, 4, m)
    ball(at(0, -.10, 0), (.20 * w, .17 * w, .23 * w), m, 32, R_)

def outward(p):
    """turn so that local -Y looks away from the head centre"""
    return Vector((-p[0], -p[1], -p[2] * .6)).to_track_quat("Y", "Z").to_matrix().to_4x4()

def accessory(name, style, turn):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); back_ = turn.inverted(); spots = {}
    def out(az, pol, off):
        """point just outside the hair in that direction (measured on the sculpted hair)"""
        o = turn @ on(az, pol, 2.4); hit, loc, *_ = bpy.context.scene.ray_cast(dg, o, -o.normalized())
        q = back_ @ (loc if hit else turn @ on(az, pol, 1.1)); return q + q.normalized() * off
    if name == "bow":
        p = out(34, 32, .09); ribbon(p, .33, M["acc"], .35, outward(p))
    if name == "star":
        for p, w in [(out(az, pol, .045), w) for az, pol, w in ((46, 50, .125), (60, 66, .095))]:
            pts = [(math.sin(k * math.pi / 5) * w * (1 if k % 2 == 0 else .50), math.cos(k * math.pi / 5) * w * (1 if k % 2 == 0 else .50)) for k in range(10)]
            ob = mesh("star", [(x, y, z) for y in (-.025, .025) for x, z in pts], [tuple(range(10)), tuple(range(19, 9, -1))] + [(k, 10 + k, 10 + (k + 1) % 10, (k + 1) % 10) for k in range(10)], M["acc"], False)
            ob.matrix_world = Matrix.Translation(p) @ outward(p) @ Matrix.Rotation(.25, 4, "Y"); be = ob.modifiers.new("b", "BEVEL"); be.width = .012; be.segments = 4
    if name == "hoops":
        loose = style in ("bob", "long", "curls"); c = Vector((.50, -.44, -.36)) if loose else Vector((RX + .035, -.08, -.27))
        for q in (-1, 1): tube([Vector((q * (c.x + .055 * math.sin(a)), c.y + .02 * math.sin(a), c.z + .105 * math.cos(a))) for a in [math.tau * k / 16 for k in range(18)]], [.018] * 18, M["metal"], 6, False)
    if name == "flower":
        p = out(46, 56, .045); R_ = outward(p)
        for k in range(6):
            a = math.tau * k / 6; ball(p + R_ @ Vector((.115 * math.cos(a), 0, .115 * math.sin(a))), (.082, .036, .082), M["acc"], 24, R_)
        ball(p + R_ @ Vector((0, -.04, 0)), (.060, .042, .060), M["metal"], 24, R_)
    if name == "headphones":
        r = max(out(q * 90, pol, .02).length for q in (-1, 1) for pol in (5, 25, 45, 65))
        w = max(abs(out(q * 90, 95, .0).x) for q in (-1, 1))
        tube([(w * math.sin(a) * (1 + .04 * math.cos(a)), .03, r * math.cos(a) - .02) for a in [math.radians(x) for x in range(-94, 95, 12)]], [.040] * 16, M["dark"])
        for q in (-1, 1):
            cyl((q * (w + .03), .0, -.09), .18, .11, M["acc"], rot=(0, math.pi / 2, 0), bevel=.035); cyl((q * (w - .06), .0, -.09), .16, .10, M["dark"], rot=(0, math.pi / 2, 0), bevel=.04)
    if name == "shades":
        P = [out(q * 20, 34, .05) for q in (-1, 1)]; side = [[out(q * 38, 36, .025), out(q * 60, 46, .02), out(q * 84, 62, .015)] for q in (-1, 1)]
        for p, t_ in zip(P, side):
            R_ = outward(p); ball(p, (.180, .050, .130), M["acc"], 40, R_); ball(p + R_ @ Vector((0, -.024, 0)), (.152, .046, .105), M["dark"], 40, R_); tube(t_, [.022, .020, .016], M["acc"])
        tube([P[0].lerp(P[1], .35) + Vector((0, -.04, .02)), P[0].lerp(P[1], .5) + Vector((0, -.05, .03)), P[0].lerp(P[1], .65) + Vector((0, -.04, .02))], [.020] * 3, M["acc"])

def necklet(name, build):
    b = BUILDS[build]; h, T = b["hf"], Torso(b)
    if name == "bowtie": ribbon(T.front(0, 1.665 * h, .075), .155, M["acc"])
    if name == "pins":
        c = [M["acc"], mat("p1", rgb(255, 206, 64), .25, coat=.6), mat("p2", rgb(66, 190, 186), .25, coat=.6), mat("p3", rgb(250, 250, 246), .25, coat=.6), mat("p4", rgb(238, 78, 74), .25, coat=.6), mat("p5", rgb(126, 98, 214), .25, coat=.6)]
        for k, (x, z, r) in enumerate(((-.27, 1.585, .036), (-.20, 1.545, .042), (-.275, 1.495, .042), (-.205, 1.455, .034), (.235, 1.565, .044), (.265, 1.475, .036))):
            p = T.front(x * b["sw"] / .35, z * h, .016); r *= 1.2; ball(p, (r * 1.18, .014, r * 1.18), M["metal"], 32); ball(p + Vector((0, -.008, 0)), (r, .018, r), c[(k + 1) % 6], 32)

def prop(name):
    """small things that can stand in a set, about half a unit high, bottom at z = 0"""
    red, blue, gold, cream = (mat(n, rgb(*c), r, me) for n, c, r, me in (("r", (196, 44, 48), .45, 0), ("b", (46, 84, 150), .8, 0), ("g", (238, 186, 80), .22, .9), ("c", (250, 242, 222), .7, 0)))
    if name == "key":
        tube([Vector((.0, 0, .66)) + Vector((.13 * math.sin(a), 0, .13 * math.cos(a))) for a in [math.tau * k / 16 for k in range(18)]], [.034] * 18, gold, 6, False)
        tube([(0, 0, .53), (0, 0, .03)], [.034, .034], gold)
        for z, w in ((.07, .17), (.17, .13)): box((w / 2, 0, z), (w, .05, .055), gold, .012)
    if name == "letter":
        box((0, .03, .24), (.72, .03, .48), cream, .012, (-.12, 0, .03)); tube([(-.35, -.02, .465), (0, -.045, .22), (.35, -.02, .485)], [.007] * 3, mat("fold", rgb(196, 180, 150), .8), 2); cyl((0, -.05, .225), .062, .03, red, rot=(math.pi / 2, 0, 0), bevel=.012)
    if name == "cap":
        dome = ball((0, .02, .06), (.31, .31, .27), blue)
        for v in dome.data.vertices: v.co.z = max(v.co.z, -.02)
        ball((0, -.29, .065), (.25, .23, .030), blue); tube([(.312 * math.sin(a), .02 - .312 * math.cos(a), .075) for a in [math.tau * k / 20 for k in range(21)]], [.030] * 21, mat("band", rgb(26, 44, 84), .7), 6, False); ball((0, .02, .33), .026, gold); ball((0, -.285, .185), (.062, .02, .062), gold)
    if name == "bracelet":
        for k in range(18):
            a = math.tau * k / 18; ball((.24 * math.cos(a), .10 * math.sin(a), .25 + .24 * math.sin(a)), .040, gold if k % 3 else mat(f"gem{k}", rgb(240, 80, 150), .1, coat=1), 24)
    if name == "lockbox":
        box((0, 0, .19), (.66, .40, .36), mat("steel", rgb(92, 104, 122), .35, .6), .03); box((0, -.02, .385), (.68, .42, .05), mat("steel2", rgb(120, 132, 150), .3, .6), .02); cyl((0, -.215, .20), .055, .03, gold, rot=(math.pi / 2, 0, 0)); box((0, -.232, .185), (.016, .01, .05), M["dark"], .004)
        tube([(-.12, 0, .41), (-.10, 0, .48), (.10, 0, .48), (.12, 0, .41)], [.018] * 4, gold)
    if name == "phone":
        box((0, .02, .30), (.31, .04, .60), M["dark"], .045, (-.14, 0, .05)); box((0, -.010, .30), (.27, .01, .54), M["glow"], .02, (-.14, 0, .05))
    if name == "trophy":
        box((0, 0, .06), (.30, .22, .12), M["dark"], .02); cyl((0, 0, .18), .035, .14, gold); cyl((0, 0, .40), .09, .32, gold, .20, bevel=.02)
        for q in (-1, 1): tube([(q * .15, 0, .50), (q * .29, 0, .46), (q * .24, 0, .32), (q * .11, 0, .30)], [.020] * 4, gold)
    if name == "money":
        for k in range(3): box((.02 * (k - 1), 0, .05 + .095 * k), (.62, .30, .085), mat(f"cash{k}", rgb(122, 176, 118), .8), .01, (0, 0, .06 * (k - 1))); box((.02 * (k - 1), 0, .05 + .095 * k), (.13, .305, .09), cream, .008, (0, 0, .06 * (k - 1)))

# ---------- render ----------
def shoot(kind, a, *rest):
    *more, out = rest; b = more[0] if more else ""
    x0, x1, z0, z1 = BODY_BOX if kind in ("body", "neck") else (-.55, .55, -.08, .92) if kind == "prop" else HEAD_BOX
    sc = reset(96, round((x1 - x0) * PPU), round((z1 - z0) * PPU), True)
    materials()
    if kind == "body": body(a, b)
    elif kind == "neck": necklet(a, b)
    elif kind == "prop": prop(a)
    elif kind == "acc":                                                   # the head only cuts out what it hides
        head(b, float(more[1])); worn = set(bpy.context.scene.objects)
        for o in worn: o.is_holdout = True
        turn = Matrix.Rotation(math.radians(-float(more[1])), 4, "Z"); accessory(a, b, turn)
        bpy.context.view_layer.update()
        for o in bpy.context.scene.objects:
            if o not in worn: o.matrix_world = turn @ o.matrix_world
    else: head(a, float(b), kind == "back")
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    cam.type = "ORTHO"; cam.ortho_scale = max(x1 - x0, z1 - z0)
    co.location = ((x0 + x1) / 2, -10, (z0 + z1) / 2); co.rotation_euler = (math.pi / 2, 0, 0)
    c = (0, 0, 1.2 if kind in ("body", "neck") else .4 if kind == "prop" else 0)
    zz = c[2]
    area((-3.2, -4.2, zz + 3.4), c, 2.6, 250, (1, .96, .90))              # key: upper left, warm (same side as every set)
    area((3.8, -3.6, zz + .6), c, 3.5, 62, (.86, .92, 1))                # fill
    area((2.8, 3.2, zz + 2.6), c, 1.6, 300, (1, .97, .94))                # rim from behind
    area((-3.0, 3.0, zz + 1.2), c, 1.2, 80, (.9, .95, 1))
    world((.75, .80, .9), .30)
    sc.view_settings.view_transform = "Standard"
    name = "_".join((kind, a, *more))
    render(os.path.join(out, name + ".png"))
    if kind == "prop": return                                             # clues keep their own colours
    for m in bpy.data.materials:                                          # everything without a code (gold, white, dark) keeps its colour
        if m.name not in M and m.use_nodes: M["_" + m.name] = m
    for k, m in list(M.items()):                                                # second pass: flat colour codes
        nt = m.node_tree; nt.nodes.clear()
        e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        e.inputs[0].default_value = (*ID.get(k, (0, 0, 0)), 1); nt.links.new(e.outputs[0], o.inputs[0])
    sc.view_settings.view_transform = "Raw"; sc.cycles.samples = 24; sc.cycles.use_denoising = False
    render(os.path.join(out, name + ".id.png"))

if __name__ == "__main__":
    a = args()
    parts = a[1:] or [f"body:{b}:{p}" for b in BUILDS for p in POSES] + [f"head:{s}:{y}" for s in STYLES for y in (-26, 0, 26)] + [f"back:{s}:{y}" for s in ("bob", "long", "curls") for y in (-26, 0, 26)]\
        + [f"acc:{n}:{s}:{y}" for n in ACCS for s in STYLES for y in (-26, 0, 26)] + [f"neck:{n}:{b}" for n in NECKS for b in BUILDS] + [f"prop:{n}" for n in PROPS]
    for p in parts: shoot(*p.split(":"), a[0]); print("DONE", p, flush=True)
