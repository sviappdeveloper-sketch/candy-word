"""Candy Word tile art, built and rendered with bpy (Cycles).
usage: python tiles.py [--final] [name-prefix ...]
Pieces face +Z (screen up = +Y); camera is orthographic, tilted slightly from above."""
import bpy, bmesh, math, os, sys, random
from math import sin, cos, pi, sqrt, atan2, hypot
from mathutils import Vector, Matrix, Euler
from PIL import Image, ImageFilter, ImageDraw, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT + '/app/src/main/assets/img'
SCRATCH = '/home/claude/w/tiles'
TAU = 2 * pi

# ---------------------------------------------------------------- materials
def lin(h):
    c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c) + (1,)

def darker(h, f=.55):
    return ''.join('%02x' % int(int(h[i:i+2], 16) * f) for i in (0, 2, 4))

_mats = {}
def mat(col, rough=.28, metal=0., coat=1., glow=.09, rim=None, vcol=False, alpha=1., trans=0., emit=None):
    key = (col, rough, metal, coat, glow, rim, vcol, alpha, trans, emit)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new('m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .045
    b.inputs['Specular IOR Level'].default_value = .35
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Transmission Weight'].default_value = trans
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5
    ramp = nt.nodes.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value = .35; ramp.inputs['From Max'].default_value = .92
    nt.links.new(lw.outputs['Facing'], ramp.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(ramp.outputs['Result'], mix.inputs['Factor'])
    if vcol:
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'c'
        nt.links.new(at.outputs['Color'], mix.inputs['A'])
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1
        nt.links.new(at.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = lin(rim or '9a8ab0')
        nt.links.new(mul.outputs['Result'], mix.inputs['B'])
    else:
        mix.inputs['A'].default_value = lin(col)
        mix.inputs['B'].default_value = lin(rim or darker(col, .62))
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    if emit:
        b.inputs['Emission Color'].default_value = lin(emit)
    else:
        nt.links.new(mix.outputs['Result'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = glow
    _mats[key] = m
    return m

def gold(): return mat('ffbe1c', rough=.22, metal=.75, coat=.6, glow=.16, rim='c06a00')
def white(): return mat('fbf6ff', rough=.25, glow=.14, rim='b9a6d6')
def black(): return mat('1d1030', rough=.15, glow=0, rim='100818')

# ---------------------------------------------------------------- geometry
def link(name, verts, faces, m, smooth=True, cols=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if cols:
        a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT')
        for i, c in enumerate(cols): a.data[i].color = c
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if m: me.materials.append(m)
    return o

def place(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; o.scale = scale
    return o

def grid(rows, m, cols=None, smooth=True, close=True):
    """rows: list of rings (equal length) -> surface, ends closed by ngons."""
    n = len(rows[0]); V = [v for r in rows for v in r]; F = []
    for i in range(len(rows) - 1):
        for j in range(n):
            a = i * n + j; b = i * n + (j + 1) % n
            F.append((a, b, b + n, a + n))
    if close:
        F.append(tuple(range(n))); F.append(tuple(range((len(rows)-1)*n, len(rows)*n)))
    return link('g', V, F, m, smooth, cols)

def puffy(outline, depth, m, n=2.2, p=.55, rings=40, colfn=None, back=.6):
    """pillow from a star-shaped outline [(x,y)]; dome on front, flatter on back."""
    N = len(outline); rows = []; cols = [] if colfn else None
    ts = [sin((i / rings) * pi / 2) for i in range(1, rings + 1)]
    def ring(t, z):
        r = [(x * t, y * t, z) for x, y in outline]
        rows.append(r)
        if colfn: cols.extend(colfn(v) for v in r)
    zf = lambda t: max(0, 1 - t ** n) ** p
    for t in ts: ring(t * .999 if t > .999 else t, depth * zf(t if t < .999 else .999))
    for t in reversed(ts): ring(t if t < .999 else .999, -depth * back * zf(t if t < .999 else .999))
    # centre caps
    rows.insert(0, [(x * .002, y * .002, depth) for x, y in outline])
    rows.append([(x * .002, y * .002, -depth * back) for x, y in outline])
    if colfn:
        cols = [colfn(v) for v in rows[0]] + cols + [colfn(v) for v in rows[-1]]
    return grid(rows, m, cols)

def polar(f, N=240):
    return [(f(a) * cos(a), f(a) * sin(a)) for a in (i / N * TAU for i in range(N))]

def smooth_closed(pts, it=6):
    n = len(pts)
    for _ in range(it):
        pts = [tuple((pts[i-1][k] + 2 * pts[i][k] + pts[(i+1) % n][k]) / 4 for k in (0, 1)) for i in range(n)]
    return pts

def resample(poly, N=240):
    seg = []; L = 0
    for i in range(len(poly)):
        a, b = poly[i], poly[(i+1) % len(poly)]; l = hypot(b[0]-a[0], b[1]-a[1])
        seg.append((L, l, a, b)); L += l
    out = []; k = 0
    for i in range(N):
        s = i / N * L
        while seg[k][0] + seg[k][1] < s: k += 1
        s0, l, a, b = seg[k]; u = (s - s0) / (l or 1)
        out.append((a[0] + (b[0]-a[0]) * u, a[1] + (b[1]-a[1]) * u))
    return out

def star_outline(ro=1., ri=.56, pts=5, soft=10, rot=pi/2):
    poly = [((ro if i % 2 == 0 else ri) * cos(rot + i * pi / pts), (ro if i % 2 == 0 else ri) * sin(rot + i * pi / pts)) for i in range(pts * 2)]
    return smooth_closed(resample(poly), soft)

def heart_outline(s=1.):
    pts = []
    for i in range(240):
        t = i / 240 * TAU
        x = 16 * sin(t) ** 3
        y = 13 * cos(t) - 5 * cos(2*t) - 2 * cos(3*t) - cos(4*t)
        pts.append((x / 15.5 * s, (y + 2.6) / 15.5 * s))
    return smooth_closed(pts, 4)

def sphere(loc=(0,0,0), scale=(1,1,1), m=None, rot=(0,0,0), seg=48):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1)
    me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); o = bpy.data.objects.new('s', me); bpy.context.collection.objects.link(o)
    return place(o, loc, rot, scale)

def lathe(profile, m, N=64, colfn=None, deform=None):
    """profile [(r, y)] revolved around the Y axis."""
    rows = []; cols = [] if colfn else None
    for r, y in profile:
        ring = [(r * cos(j / N * TAU), y, r * sin(j / N * TAU)) for j in range(N)]
        if colfn: cols.extend(colfn(v) for v in ring)
        if deform: ring = [deform(v) for v in ring]
        rows.append(ring)
    return grid(rows, m, cols)

def tube(path, rad, m, N=20, colfn=None):
    """swept circle along path [(x,y,z)]; rad float or function of u. Rounded ends."""
    P = [Vector(p) for p in path]; K = len(P)
    R = [rad(i / (K-1)) if callable(rad) else rad for i in range(K)]
    T = [(P[min(i+1, K-1)] - P[max(i-1, 0)]).normalized() for i in range(K)]
    def caps(i, d):
        return [(P[i] + T[i] * d * R[i] * sin(a), R[i] * cos(a), T[i]) for a in (pi*.48, pi*.33, pi*.17)]
    st = caps(0, -1) + [(P[i], R[i], T[i]) for i in range(K)] + caps(K-1, 1)[::-1]
    rows = []; cols = [] if colfn else None
    up = Vector((0, 0, 1)); nrm = None
    for idx, (c, r, t) in enumerate(st):
        if nrm is None:
            nrm = t.orthogonal().normalized()
        nrm = (nrm - t * nrm.dot(t)).normalized(); bi = t.cross(nrm)
        ring = [c + (nrm * cos(j/N*TAU) + bi * sin(j/N*TAU)) * r for j in range(N)]
        if colfn: cols.extend(colfn(idx / (len(st)-1), j / N) for j in range(N))
        rows.append([tuple(v) for v in ring])
    return grid(rows, m, cols)

def torus(loc, R, r, m, rot=(0,0,0), scale=(1,1,1), N=80):
    rows = [[((R + r*cos(b)) * cos(a), (R + r*cos(b)) * sin(a), r*sin(b)) for b in (j/20*TAU for j in range(20))] for a in (i/N*TAU for i in range(N))]
    n = 20; V = [v for x in rows for v in x]
    F = [(i*n+j, i*n+(j+1)%n, ((i+1)%N)*n+(j+1)%n, ((i+1)%N)*n+j) for i in range(N) for j in range(n)]
    return place(link('t', V, F, m), loc, rot, scale)

def box(loc, size, m, bev=.12, rot=(0,0,0), seg=5):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=seg, affect='EDGES', profile=.5)
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); o = bpy.data.objects.new('b', me); bpy.context.collection.objects.link(o)
    sharpen(o)
    return place(o, loc, rot)

def sharpen(o):
    md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True

def prism(outline, depth, m, bev=.06, z=0, seg=4):
    """flat bevelled extrude of a 2D polygon."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, y in outline]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6]
    bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=seg, affect='EDGES', profile=.5, clamp_overlap=True)
    me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o)
    sharpen(o)
    return o

def sparkle(x, y, z, s, col='fff6b0'):
    o = prism(star_outline(1, .22, 4, 1), .08, mat(col, glow=1.6, coat=0), bev=.01)
    s *= .8
    return place(o, (x, y, z), (0, 0, 0), (s, s, s))

def eyes(x, y, z, r, iris='2a1248', look=(0, 0), white_r=1.0):
    for sx in (-1, 1):
        ex = sx * x
        sphere((ex, y, z), (r*.92, r, r*.55), white())
        sphere((ex - sx*r*.08 + look[0], y - r*.06 + look[1], z + r*.38), (r*.62, r*.68, r*.34), mat(iris, rough=.1, glow=.05))
        sphere((ex - sx*r*.08 + look[0], y - r*.06 + look[1], z + r*.62), (r*.36, r*.4, r*.16), black())
        sphere((ex - r*.28 + look[0], y + r*.28 + look[1], z + r*.8), (r*.2, r*.2, r*.08), mat('ffffff', glow=1.3))
        sphere((ex + r*.2 + look[0], y - r*.3 + look[1], z + r*.78), (r*.09, r*.09, r*.05), mat('ffffff', glow=1.3))

def arc(cx, cy, z, rx, ry, a0, a1, rad, m, n=24):
    return tube([(cx + rx*cos(a0 + (a1-a0)*i/(n-1)), cy + ry*sin(a0 + (a1-a0)*i/(n-1)), z) for i in range(n)], rad, m, N=14)

# ---------------------------------------------------------------- basic candies
COL = ['f5142f', '0a7cff', '22c51c', 'ffd21a', 'ff3fb4', 'f4f2ff']
TEAL = '00b7b0'

def g0():
    puffy(heart_outline(1.), .55, mat(COL[0], rim='8c0024', glow=.1), n=2.3, p=.52)

def g1():
    mats = [mat(c, rough=.14, rim='0630a8', glow=g) for c, g in (('52b8ff', .2), ('168cff', .16), ('0a74f2', .13), ('0a5cd8', .11))]
    ang = [pi/2 + i*pi/3 for i in range(6)]
    def ring(r, z, off=0): return [(r*cos(a + off), r*sin(a + off)*1.03, z) for a in ang]
    V = ring(.84, -.22) + ring(1.0, .02) + ring(.91, .24) + ring(.58, .52)
    F = []; lum = []
    for j in range(6):
        k = (j+1) % 6
        F += [(j, k, 6+k, 6+j), (6+j, 6+k, 12+k, 12+j), (12+j, 12+k, 18+k, 18+j)]
    F.append(tuple(range(5, -1, -1))); F.append(tuple(range(18, 24)))
    o = link('gem', V, F, mats[0], smooth=True)
    for m in mats[1:]: o.data.materials.append(m)
    light = Vector((-.55, .83, 0))
    for p in o.data.polygons:
        n = p.normal; d = Vector((n.x, n.y, 0)).dot(light)
        p.material_index = 1 if n.z > .97 else 0 if d > .3 else 1 if d > -.05 else 2 if d > -.45 else 3
    prism([(.40*cos(q), .412*sin(q)) for q in ang], .09, mat('38acff', rough=.12, rim='0a60d0', glow=.2), bev=.05, z=.47)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = .085; bv.segments = 5; bv.limit_method = 'ANGLE'; bv.angle_limit = .12
    sharpen(o)
    sphere((-.14, .17, .57), (.2, .075, .02), mat('ffffff', glow=1.0), rot=(0, 0, 35))

def g2():
    m = mat('27c81f', rim='086b12', glow=.1)
    for k in range(4):
        a = pi/4 + k*pi/2
        o = puffy([(x*.6, y*.6) for x, y in heart_outline(1.)], .34, m, n=2.4, p=.5)
        place(o, (cos(a)*.50, sin(a)*.50, 0), (0, 0, math.degrees(a) - 90))
        tube([(cos(a)*r, sin(a)*r, .36 - .12*r*r) for r in (.2, .35, .5, .62)], lambda u: .045*(1-u*.6), mat('b7f56a', glow=.2))
    sphere((0, 0, .2), (.22, .22, .24), mat('a6ee4e', glow=.15, rim='3f9a18'))

def g3():
    puffy(star_outline(1., .57, 5, 12), .52, mat(COL[3], rim=RIM[COL[3]], glow=.27), n=2.0, p=.56)

def g4():
    m = mat(COL[4], rim=RIM[COL[4]], glow=.13)
    for k in range(6):
        a = pi/2 + k*pi/3
        o = puffy(polar(lambda t: 1/sqrt((cos(t)/.50)**2 + (sin(t)/.385)**2)), .30 + (k % 2)*.004, m, n=2.2, p=.5)
        place(o, (cos(a)*.57, sin(a)*.57, 0), (0, 0, math.degrees(a)))
    sphere((0, 0, .16), (.37, .37, .32), mat('ffb8e4', glow=.22, rim='e860b0'))
    for k in range(7):
        a = k*TAU/6; r = .17 if k < 6 else 0
        sphere((cos(a)*r, sin(a)*r, .45 if r else .48), (.05,)*3, mat('fff0ff', glow=.5))

def swirl_col(c1, c2, arms=6, twist=2.6, duty=.5):
    a, b = lin(c1), lin(c2)
    def f(v):
        x, y = v[0], v[1]
        s = ((atan2(y, x) + twist*hypot(x, y)) / TAU * arms) % 1
        e = .04
        w = min(max((s - (1-duty)) / e + .5, 0), 1) * min(max((1 - s) / e + .5, 0), 1)
        return tuple(a[i]*(1-w) + b[i]*w for i in range(4))
    return f

def g5():
    puffy(polar(lambda a: 1.0, 600), .50, mat('ffffff', vcol=True, rim='b8a4dc', glow=.13), n=2.6, p=.5,
          rings=170, colfn=swirl_col('fbf8ff', TEAL, 6, 2.2, .45))
    torus((0, 0, 0), .99, .07, mat(TEAL, rim='006a78', glow=.14))
    sphere((0, 0, .47), (.17, .17, .1), mat(TEAL, glow=.15))

# ---------------------------------------------------------------- specials
SP = ['f5142f', '0a7cff', '22c51c', 'ffd21a', 'ff3fb4', '00bdb8']
RIM = {'ffd21a': 'e89600', 'ff3fb4': 'c0106e'}   # warm rims: plain darkening turns lemon olive

def stripe_mat(c):
    """capsule body: stripes computed per shading sample, so edges stay smooth."""
    m = mat(c, rim=RIM.get(c, darker(c, .62)), glow=.24 if c == SP[3] else .13).copy()
    nt = m.node_tree
    mix = next(n for n in nt.nodes if n.type == 'MIX')
    def op(kind, a, b=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = kind
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], sep.inputs[0])
    d = op('ABSOLUTE', op('ADD', sep.outputs['Y'], op('MULTIPLY', sep.outputs['X'], .12)))
    w = op('MAXIMUM', op('LESS_THAN', d, .12), op('LESS_THAN', op('ABSOLUTE', op('SUBTRACT', d, .50)), .105))
    for slot, white_col in (('A', 'fdfaff'), ('B', 'c4b4e0')):
        sw = nt.nodes.new('ShaderNodeMix'); sw.data_type = 'RGBA'
        sw.inputs['A'].default_value = mix.inputs[slot].default_value; sw.inputs['B'].default_value = lin(white_col)
        nt.links.new(w, sw.inputs['Factor']); nt.links.new(sw.outputs['Result'], mix.inputs[slot])
    return m

def capsule_h(n, vertical):
    c = SP[n]
    H, R = 1.02, .92
    prof = []
    K = 24
    for i in range(K+1):
        a = -pi/2 + i/K*pi/2; prof.append((max(R*cos(a), .002), -H/2 + R*sin(a)*.62))
    for i in range(1, 60): prof.append((R*(1 + .04*sin(i/60*pi)), -H/2 + H*i/60))
    for i in range(K+1):
        a = i/K*pi/2; prof.append((max(R*cos(a), .002), H/2 + R*sin(a)*.62))
    root = bpy.data.objects.new('root', None); bpy.context.collection.objects.link(root)
    body = lathe(prof, stripe_mat(c), N=120)
    place(body, rot=(0, 0, -90)); body.parent = root
    am = mat('ffffff', glow=.3, rim=darker(RIM.get(c, c), .95))
    for sx in (-1, 1):
        # centroid-centred triangle, pointing along +/-x, sitting over the capsule end
        tri = smooth_closed(resample([(sx*.66, 0), (-sx*.34, .76), (-sx*.34, -.76)], 150), 55)
        a = puffy(tri, .36, am, n=2.2, p=.5); a.location = (sx*1.17, 0, .62); a.parent = root
    if vertical: root.rotation_euler.z = pi/2

def lolli(n):
    stick = [(.0, -.55, -.05), (.0, -1.0, -.05), (.0, -1.45, -.05)]
    tube(stick, .11, white())
    o = puffy(polar(lambda a: 1.0, 600), .36, mat('ffffff', vcol=True, glow=.11), n=3, p=.5, rings=170,
              colfn=swirl_col(SP[n], 'fdfaff', 4, 6.0, .42))
    place(o, (0, .1, 0))
    torus((0, .1, 0), .99, .085, mat(SP[n], glow=.14, rim=RIM.get(SP[n])))
    bow = mat('ffb81f', glow=.18, rim='d07800')
    for sx in (-1, 1):
        place(puffy(polar(lambda a: 1/sqrt((cos(a)/.3)**2 + (sin(a)/.17)**2), 100), .11, bow), (sx*.27, -.95, .1), (0, 0, sx*22))
    sphere((0, -.95, .14), (.13, .13, .13), bow)
    # tilt the whole lolly
    R = Matrix.Rotation(math.radians(-28), 4, 'Z')
    bpy.context.view_layer.update()
    for ob in list(bpy.context.collection.objects):
        ob.matrix_world = R @ ob.matrix_world

def wrapped(n):
    c = SP[n]; rm = RIM.get(c, darker(c, .55)); m = mat(c, rim=rm, glow=.24 if n == 3 else .12)
    sphere((0, 0, 0), (.80, .74, .60), m, seg=72)
    # white diagonal bands
    for d, w in ((-.2, .085), (.2, .085)):
        k = sqrt(max(0, 1 - (d/.8)**2))
        torus((d*1.0, 0, 0), 1.0, w, mat('fdf6ff', glow=.2, rim=darker(c, .9)), rot=(0, 90, 0), scale=(.60*k, .74*k, .80*k*.3 + .2))
    for sx in (-1, 1):
        K, N = 16, 96; rows = []
        for i in range(K+1):
            u = i/K
            x = sx*(.76 + .60*u)
            rr = .13 + .46*u**1.25
            ring = []
            for j in range(N):
                a = j/N*TAU
                q = 1 + .17*u**.5*sin(8*a + u*2.0)
                ring.append((x + sx*.06*u*cos(8*a + 2), rr*q*cos(a), rr*q*.42*sin(a)))
            rows.append(ring)
        rows += [[(x*.955, y*.4, z*.4) for x, y, z in rows[-1]]]
        grid(rows, mat(c, rim=rm, glow=.2, rough=.2))
        torus((sx*.79, 0, 0), .2, .075, gold(), rot=(0, 90, 0), scale=(1, 1, 1))
    for i, (x, y) in enumerate(((-.3, .28), (.3, -.26))):
        sphere((x, y, .56 if y > 0 else .55), (.09 if y > 0 else .04, .055 if y > 0 else .03, .03), mat('ffffff', glow=1.1), rot=(0, 0, 35))

def gc():
    random.seed(7)
    sphere((0, 0, 0), (1, 1, 1), mat('6b2f14', rough=.22, rim='2e0f08', glow=.09), seg=72)
    cs = ['ff2040', '20a0ff', '40e030', 'ffd000', 'ff50e0', 'ffffff', 'ff8a00']
    N = 150; ga = pi*(3 - sqrt(5)); k = 0
    for i in range(N):
        z = 1 - 2*(i+.5)/N
        if z < -.2: continue
        r = sqrt(1 - z*z); a = i*ga
        p = Vector((r*cos(a), r*sin(a), z))
        p += Vector((random.uniform(-.04, .04), random.uniform(-.04, .04), 0)); p.normalize()
        if abs(p.y + .22*p.x + .12) < .17: continue
        t = p.orthogonal().normalized(); t = Matrix.Rotation(random.random()*TAU, 3, p) @ t
        c = p*1.035
        tube([tuple(c - t*.08), tuple(c), tuple(c + t*.08)], .052, mat(cs[k % 7], glow=.3), N=10); k += 1
    q = Vector((.22, 1, 0)).normalized()
    o = torus((-.026, -.118, 0), .995, .12, gold())
    o.rotation_euler = q.to_track_quat('Z', 'Y').to_euler()
    sparkle(-.55, .58, 1.0, .13, 'ffffff')

# ---------------------------------------------------------------- obstacles
def fire():
    def flame(sc, z, m, sway, flat):
        K = 48; prof = []
        for i in range(K+1):
            u = i/K
            if u < .36:
                a = (u/.36)*pi/2; r = sin(a)*.82; y = -.95 + (1-cos(a))*.75
            else:
                v = (u-.36)/.64; r = .82*(1 - v**1.35)*(1 - .12*sin(v*pi)) ; y = -.2 + 1.45*v
            prof.append((max(r, .004), y))
        def df(v):
            x, y, zz = v; t = max(0, (y + .2)/1.45)
            return (x*sc + sway*sin(t*pi*1.35)*t*sc, y*sc - (1-sc)*.62, zz*flat*sc + z)
        lathe(prof, m, N=64, deform=df)
    def lick(x, y, s, ang, m):
        o = tube([(0, 0, 0), (.06, .22, 0), (.04, .42, 0), (-.08, .6, 0)], lambda u: .24*(1-u)**.8 + .015, m)
        place(o, (x, y, -.1), (0, 0, ang), (s, s, s))
    om = mat('ff5200', glow=.38, rim='d81800', rough=.3)
    flame(1.0, 0, om, .30, .6)
    lick(-.55, -.25, 1.15, 28, om); lick(.56, -.3, .95, -34, om)
    flame(.74, .36, mat('ff9a00', glow=.5, rim='ff5a00'), .18, .45)
    flame(.50, .58, mat('ffd21a', glow=.55, rim='ffa000'), .10, .36)
    eyes(.23, -.33, .78, .17, iris='7a1c00')
    br = mat('6a1000', glow=.05)
    tube([(-.44, -.05, .93), (-.25, -.11, .99), (-.09, -.18, .98)], .05, br)
    tube([(.44, -.05, .93), (.25, -.11, .99), (.09, -.18, .98)], .05, br)
    arc(0, -.70, .84, .15, .09, pi*.15, pi*.85, .036, br)

def ear(x, y, ang, s, outer, inner):
    o = puffy(smooth_closed(resample([(-.36, -.3), (.36, -.3), (.02, .56)], 120), 6), .2, outer, n=2.4, p=.5)
    place(o, (x, y, -.1), (0, 0, ang), (s, s, s))
    i = puffy(smooth_closed(resample([(-.2, -.24), (.2, -.24), (.01, .34)], 120), 5), .12, inner, n=2.4, p=.5)
    place(i, (x, y, .08*s), (0, 0, ang), (s, s, s))

def wolf():
    fur = mat('8a6ad6', rough=.45, coat=.5, glow=.1, rim='3f2784')
    light = mat('efe6ff', rough=.45, coat=.5, glow=.14, rim='a890d8')
    dk = mat('56399c', rough=.45, coat=.5, glow=.1, rim='2c1a60')
    pink = mat('ff8fc0', glow=.16, rim='c04880')
    for sx in (-1, 1):
        ear(sx*.62, .70, -sx*24, 1.12, fur, pink)
        for k, (dx, dy, a, s) in enumerate(((.86, -.14, 105, .75), (.82, -.42, 128, .66), (.66, -.62, 148, .55))):
            o = puffy(smooth_closed(resample([(-.3, -.3), (.3, -.3), (0, .55)], 90), 4), .2, light if k else fur, n=2.3, p=.5)
            place(o, (sx*dx, dy, -.12 + k*.03), (0, 0, -sx*a), (s, s, s))
    sphere((0, 0, 0), (.96, .84, .66), fur, seg=72)
    # forehead tuft
    for dx, a, s in ((-.16, 22, .5), (.02, 0, .68), (.2, -26, .46)):
        o = puffy(smooth_closed(resample([(-.26, -.3), (.26, -.3), (0, .55)], 90), 4), .2, dk, n=2.3, p=.5)
        place(o, (dx, .78, .2), (0, 0, a), (s, s, s))
    for sx in (-1, 1):
        sphere((sx*.34, -.35, .42), (.46, .35, .30), light)
        sphere((sx*.33, .12, .53), (.30, .34, .16), light, rot=(0, 0, sx*14))
    eyes(.33, .10, .66, .235, iris='f0a000')
    sphere((0, -.36, .66), (.36, .27, .30), light)
    sphere((0, -.22, .95), (.165, .115, .11), mat('2a1550', rough=.12, glow=.04))
    sphere((-.05, -.18, 1.055), (.05, .025, .02), mat('ffffff', glow=1))
    mouth = mat('3a1050', glow=.02)
    tube([(0, -.3, .97), (0, -.43, .96)], .022, mouth)
    arc(-.13, -.41, .95, .13, .09, pi*1.05, pi*1.98, .026, mouth)
    arc(.14, -.40, .95, .14, .11, pi*1.02, pi*2.1, .026, mouth)
    o = prism([(-.055, 0), (.055, 0), (0, -.15)], .06, white(), bev=.015); o.location = (.17, -.49, .93)
    br = mat('3b2078', glow=.05)
    tube([(-.55, .40, .66), (-.38, .47, .74), (-.18, .39, .77)], .048, br)
    tube([(.55, .50, .66), (.38, .54, .74), (.18, .44, .77)], .048, br)

def bird():
    body = mat('12cfd6', rough=.4, coat=.6, glow=.12, rim='05708c')
    wing = mat('0aa6c4', rough=.4, coat=.6, glow=.12, rim='045078')
    belly = mat('c9fbf2', rough=.45, coat=.5, glow=.16, rim='68c8c8')
    beak = mat('ff9b12', glow=.18, rim='d84e00')
    for dx, a, s in ((-.17, 30, .9), (.02, 2, 1.15), (.2, -30, .8)):
        tube([(0, 0, 0), (-.02, .18*s, 0), (.04*s, .34*s, .02)], lambda u: .09*(1-u*.35), body).matrix_world = \
            Matrix.Translation((dx, .78, 0)) @ Matrix.Rotation(math.radians(a), 4, 'Z')
    for sx in (-1, 1):
        for x in (-.09, .0, .09):
            tube([(sx*.3, -.86, .2), (sx*.3 + x, -1.0, .42)], .055, beak)
    sphere((0, 0, 0), (.90, .92, .70), body, seg=72)
    sphere((0, -.40, .33), (.60, .48, .46), belly)
    for sx in (-1, 1):
        for i, (dy, dz, l) in enumerate(((0, .12, .42), (-.14, .08, .36), (-.26, .03, .28))):
            sphere((sx*(.90 + .02*i), -.12 + dy, dz), (l, .15, .13), wing, rot=(0, 0, -sx*(28 - i*10)))
        sphere((sx*.56, -.16, .56), (.14, .085, .07), mat('ff7aa8', glow=.25, coat=.3, rim='e06090'), rot=(0, sx*32, 0))
    eyes(.31, .18, .66, .27, iris='0a4a8a')
    br = mat('055a72', glow=.05)
    for sx in (-1, 1):
        tube([(sx*.46, .50, .64), (sx*.32, .57, .68), (sx*.17, .53, .72)], .033, br)
    up = puffy(smooth_closed(resample([(-.25, .02), (0, .17), (.25, .02), (0, -.07)], 120), 5), .22, beak, n=2, p=.6)
    place(up, (0, -.13, .82))
    lo = puffy(smooth_closed(resample([(-.16, .02), (.16, .02), (0, -.14)], 90), 5), .14, mat('f06a00', glow=.15), n=2, p=.6)
    place(lo, (0, -.25, .78))

def thief():
    fur = mat('a9a6c0', rough=.5, coat=.4, glow=.1, rim='55507a')
    light = mat('f4f1ff', rough=.45, coat=.4, glow=.16, rim='aaa0c8')
    mask = mat('2e2448', rough=.35, glow=.07, rim='120c24')
    for sx in (-1, 1):
        ear(sx*.72, .50, -sx*42, .92, fur, mask)
        for dx, dy, a, s in ((.85, -.2, 108, .66), (.76, -.46, 132, .56)):
            o = puffy(smooth_closed(resample([(-.3, -.3), (.3, -.3), (0, .55)], 90), 4), .2, light, n=2.3, p=.5)
            place(o, (sx*dx, dy, -.12), (0, 0, -sx*a), (s, s, s))
    sphere((0, -.05, 0), (.96, .80, .66), fur, seg=72)
    for sx in (-1, 1):
        sphere((sx*.33, .27, .47), (.34, .20, .17), light, rot=(0, 0, sx*14))
        sphere((sx*.43, .0, .50), (.48, .33, .22), mask, rot=(0, 0, sx*24))
        sphere((sx*.34, -.42, .42), (.40, .30, .28), light)
    sphere((0, .06, .50), (.13, .34, .18), light)
    eyes(.36, .02, .70, .225, iris='e08a10', look=(.04, 0))
    sphere((0, -.40, .66), (.33, .25, .28), light)
    sphere((0, -.29, .93), (.14, .10, .10), black())
    sphere((-.04, -.21, 1.02), (.045, .022, .02), mat('ffffff', glow=1))
    mouth = mat('2a1040', glow=.02)
    tube([(0, -.33, .93), (0, -.43, .93)], .02, mouth)
    arc(.05, -.40, .925, .19, .10, pi*1.18, pi*1.92, .026, mouth)
    # striped beanie
    cols = [lin('f5243c'), lin('fdf8ff')]
    prof = [(.80*cos(a)**.8 if a < pi/2 - .01 else .004, .60*sin(a)) for a in (i/48*pi/2 for i in range(49))]
    def stripe(v):
        return cols[0] if int(v[1]/.60*5.999) % 2 == 0 else cols[1]
    b = lathe(prof, mat('ffffff', vcol=True, rough=.45, coat=.3), N=64, colfn=stripe)
    place(b, (0, .47, -.02), (10, 0, -4), (1, 1, .84))
    t = torus((0, .50, -.01), .79, .12, mat('c4102e', rough=.45, coat=.3, rim='700018'), rot=(100, -4, 0), scale=(1, .84, 1))
    sphere((-.08, 1.12, -.05), (.2, .2, .2), mat('fdf8ff', rough=.6, coat=.2, glow=.2, rim='c0b0e0'))

def ice():
    random.seed(3)
    m = mat('8fdcff', rough=.08, glow=.28, alpha=.50, rim='2f86e0')
    box((0, 0, 0), (1.9, 1.9, .55), m, bev=.26, seg=8)
    box((0, 0, .1), (1.45, 1.45, .42), mat('c8f2ff', rough=.1, glow=.2, alpha=.3, rim='80c8ff'), bev=.2, seg=6)
    fr = mat('f6fdff', rough=.35, glow=.35, rim='b8e4ff')
    def rrect(h, r, z):
        pts = []
        for cx, cy, a0 in ((h-r, h-r, 0), (-h+r, h-r, pi/2), (-h+r, -h+r, pi), (h-r, -h+r, 3*pi/2)):
            for i in range(13):
                a = a0 + i/12*pi/2; pts.append((cx + r*cos(a), cy + r*sin(a), z))
        return pts + [pts[0]]
    pts = rrect(.83, .24, .25)
    tube(pts, .055, fr, N=12)
    for x, y, s in ((-.66, .68, 1), (-.46, .76, .7), (-.76, .47, .65), (.68, -.66, .9), (.47, -.75, .65), (.76, -.45, .55)):
        sphere((x, y, .24), (.14*s, .12*s, .08*s), fr)
    z = .34
    def crack(p, r=.022):
        tube([(x, y, z) for x, y in p], lambda u: r*(1 - u*.75), fr, N=8)
    crack([(.80, .46), (.50, .34), (.38, .12), (.14, .10), (.02, -.08)])
    crack([(.50, .34), (.42, .56), (.26, .64)], .018); crack([(.38, .12), (.52, -.04), (.50, -.2)], .016)
    crack([(-.80, -.34), (-.52, -.30), (-.40, -.48), (-.18, -.52)]); crack([(-.52, -.30), (-.46, -.12)], .016)
    for w, l, x, y in ((.085, .42, -.45, .28), (.045, .22, -.23, .50)):
        sphere((x, y, .36), (w, l, .02), mat('ffffff', glow=.9, alpha=.75), rot=(0, 0, -45))
    sparkle(.55, .66, .42, .17, 'ffffff'); sparkle(-.55, -.62, .42, .12, 'ffffff')

# ---------------------------------------------------------------- boosters
def cane_col(a, b, k=6):
    A, B = lin(a), lin(b)
    return lambda u, v: B if (u*k + v) % 1 < .45 else A

def hammer():
    path = [(0, -1.35 + i*2.1/60, 0) for i in range(61)]
    tube(path, .19, mat('ffffff', vcol=True, glow=.13), N=64, colfn=cane_col('fdf8ff', 'f5142f', 7))
    sphere((0, -1.38, 0), (.26, .2, .26), gold())
    g = gold()
    head = lathe([(.004, -.82), (.34, -.82), (.46, -.78), (.50, -.66), (.43, -.56), (.43, .56), (.50, .66), (.46, .78), (.34, .82), (.004, .82)], g, N=64)
    place(head, (0, .78, 0), (0, 0, 90))
    for sx in (-1, 1):
        torus((sx*.42, .78, 0), .45, .07, mat('f5142f', glow=.14), rot=(0, 90, 0))
    o = prism(star_outline(.27, .14, 5, 3), .09, mat('fff3a0', glow=.4, rim='ffb000'), bev=.03); o.location = (0, .78, .41)
    rot_all(-38)
    sparkle(.85, -.35, .3, .18); sparkle(.55, -.75, .3, .11)

def rot_all(deg):
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(deg), 4, 'Z')
    for ob in list(bpy.context.collection.objects):
        ob.matrix_world = R @ ob.matrix_world

def rocket():
    A, B = lin('fdf8ff'), lin('f5182f')
    prof = [(.004, -.78), (.36, -.78), (.47, -.68), (.56, -.35), (.60, 0), (.57, .35), (.47, .66), (.31, .92), (.15, 1.09), (.05, 1.16), (.004, 1.18)]
    fine = []
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        fine += [(r0 + (r1-r0)*i/8, y0 + (y1-y0)*i/8) for i in range(8)]
    fine.append(prof[-1])
    lathe(fine, mat('ffffff', vcol=True, glow=.12), N=72, colfn=lambda v: B if (v[1] > .58 or -.55 < v[1] < -.36) else A)
    g = gold()
    torus((0, .58, 0), .50, .06, g, rot=(90, 0, 0))
    torus((0, .10, .57), .25, .08, g)
    sphere((0, .10, .55), (.23, .23, .12), mat('35c8ff', rough=.08, glow=.25, rim='0860c0'))
    sphere((-.07, .18, .66), (.07, .05, .02), mat('ffffff', glow=1.2))
    for sx in (-1, 1):
        fin = prism(smooth_closed(resample([(sx*.4, -.1), (sx*.98, -.62), (sx*.95, -1.02), (sx*.4, -.74)], 100), 3), .2, g, bev=.08, z=-.1)
    prism(smooth_closed(resample([(-.07, -.3), (.07, -.3), (.1, -.9), (-.1, -.9)], 80), 3), .14, g, bev=.05, z=.5)
    box((0, -.82, 0), (.52, .14, .5), mat('8a7aa8', metal=.6, glow=.05), bev=.05)
    for s, z, c, r in ((1.0, 0, 'ff5a00', 'e02000'), (.66, .22, 'ffb400', 'ff7000'), (.36, .4, 'fff06a', 'ffc000')):
        lathe([(.004, -1.66*s - .9*(1-s)), (.12*s, -1.45*s - .88*(1-s)), (.29*s, -1.12*s - .86*(1-s)), (.25*s, -.95), (.004, -.86)], mat(c, glow=.7, rim=r, coat=.3), N=40).location.z = z
    rot_all(-38)
    sparkle(-.75, .55, .4, .17); sparkle(.65, -.5, .5, .12)

def fuse(path):
    tube(path, .06, mat('8a5a2a', rough=.5, glow=.1), N=12)
    x, y, z = path[-1]
    sparkle(x, y, z + .1, .38, 'ffb000'); sparkle(x, y, z + .2, .23, 'fff8a0')
    for dx, dy, s in ((.3, .18, .09), (-.27, .2, .07), (.24, -.22, .06)):
        sparkle(x+dx, y+dy, z, s)

def grenade():
    m = mat('ff3f9e', rim='a8005c', glow=.14, rough=.18)
    sphere((0, -.12, 0), (.95, .95, .85), m, seg=72)
    wm = mat('fff4fb', glow=.22, rim='e090c0')
    # icing drip band and candy dots
    torus((0, -.12, 0), .96, .085, wm, rot=(98, 0, 0), scale=(1, .9, 1))
    for x, y, c in ((-.45, .17, 'fff06a'), (.08, .25, '50e0ff'), (.55, .10, 'fff4fb'), (-.55, -.55, '50e0ff'), (-.05, -.68, 'fff06a'), (.5, -.55, '8af04a')):
        yy = y + .12
        z = .85*sqrt(max(0, 1 - (x/.95)**2 - ((yy)/.95)**2))
        n = Vector((x/.9025, yy/.9025, z/.7225)).normalized()
        o = sphere((x, y, z), (.13, .13, .06), mat(c, glow=.3))
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = n.to_track_quat('Z', 'Y')
    sphere((-.38, .36, .72), (.17, .09, .03), mat('ffffff', glow=1), rot=(0, 0, 40))
    g = gold()
    lathe([(.004, .70), (.36, .70), (.40, .76), (.38, .98), (.30, 1.04), (.004, 1.04)], g, N=48)
    torus((0, .78, 0), .39, .055, g, rot=(90, 0, 0))
    fuse([(0, 1.0, 0), (.03, 1.22, .05), (.18, 1.36, .08), (.40, 1.37, .1), (.55, 1.25, .12)])

def dyn():
    for x, z, c in ((-.48, 0, 'f5182f'), (.48, 0, '0a8cff'), (0, .3, '2cc820')):
        col = cane_col(c, 'fdf8ff', 4)
        tube([(x, -.95 + i*1.6/160, z) for i in range(161)], .30, mat('ffffff', vcol=True, glow=.12), N=128, colfn=col)
        sphere((x, .80, z), (.2, .1, .2), mat('fff4d8', glow=.2))
    g = gold()
    box((0, -.22, .2), (1.66, .32, .94), g, bev=.15, seg=6)
    for sx in (-1, 1):
        place(puffy(polar(lambda a: 1/sqrt((cos(a)/.34)**2 + (sin(a)/.2)**2), 100), .13, g), (sx*.31, -.2, .73), (0, 0, sx*20))
        tube([(0, -.25, .72), (sx*.16, -.45, .74), (sx*.27, -.66, .68)], .075, g)
    sphere((0, -.22, .76), (.15, .15, .14), mat('f5182f', glow=.15))
    fuse([(0, .82, .3), (-.02, 1.1, .3), (.14, 1.28, .3), (.4, 1.3, .3), (.55, 1.14, .3)])

# ---------------------------------------------------------------- UI
def coin():
    g = gold()
    o = lathe([(.004, -.16), (.9, -.16), (1.0, -.09), (1.0, .09), (.9, .18), (.82, .16), (.76, .07), (.004, .07)], g, N=96)
    place(o, rot=(90, 0, 0))
    torus((0, 0, .17), .875, .085, mat('ffd428', metal=.7, rough=.2, glow=.2, rim='d08000'))
    puffy(star_outline(.62, .30, 5, 5), .14, mat('ffe45a', metal=.5, glow=.3, rim='e08a00'), n=3, p=.6).location = (0, -.03, .12)
    for i in range(20):
        a = i/20*TAU; sphere((cos(a)*.68, sin(a)*.68, .08), (.035,)*3, g)
    sparkle(-.62, .62, .4, .22, 'ffffff')

def heart():
    puffy(heart_outline(1.), .52, mat('f5102c', rim='90001c', glow=.11, rough=.15), n=2.3, p=.52)
    tube([(x*1.01, y*1.01, 0) for x, y in heart_outline(1.)] + [(heart_outline(1.)[0][0]*1.01, heart_outline(1.)[0][1]*1.01, 0)], .095, gold(), N=16)
    sphere((-.45, .33, .46), (.2, .11, .04), mat('ffffff', glow=1, alpha=.9), rot=(0, -12, 40))

def star():
    puffy(star_outline(1., .55, 5, 8), .46, mat('ffc400', rough=.18, metal=.25, glow=.2, rim='e07000'), n=1.7, p=.7)
    o = star_outline(1., .55, 5, 8)
    tube([(x*1.01, y*1.01, 0) for x, y in o + o[:1]], .085, mat('ff9800', metal=.6, glow=.14, rim='b05000'), N=16)
    sparkle(-.2, .3, .6, .19, 'ffffff')

def star0():
    o = star_outline(1., .55, 5, 8)
    puffy(o, .16, mat('523089', rough=.5, coat=.3, glow=.07, rim='2e1458'), n=8, p=.5)
    tube([(x*1.01, y*1.01, .06) for x, y in o + o[:1]], .11, mat('a988dc', rough=.35, glow=.1, rim='55328c'), N=16)
    tube([(x*.80, y*.80, .17) for x, y in o + o[:1]], .035, mat('2c1256', rough=.5, glow=.05), N=10)

def chest():
    wood = mat('e0246a', rim='800036', glow=.11)
    lid = mat('a81ee0', rim='6a0cb0', glow=.2, rough=.2)
    g = gold()
    box((0, -.38, 0), (1.9, .92, 1.0), wood, bev=.14)
    K = 24
    outline = [(-.95, 0)] + [(-.95*cos(i/K*pi), .66*sin(i/K*pi)) for i in range(1, K)] + [(.95, 0)]
    o = prism(outline, 1.02, lid, bev=.13, z=-.5, seg=5); o.location.y = .08
    tube([(-.93*cos(i/32*pi), .08 + .65*sin(i/32*pi), .50) for i in range(33)], .09, g)
    tube([(-.95*cos(i/32*pi), .08 + .66*sin(i/32*pi), -.42) for i in range(33)], .08, g)
    box((0, .08, .02), (2.04, .2, 1.12), g, bev=.08)
    box((0, -.82, .02), (2.0, .17, 1.08), g, bev=.07)
    for sx in (-1, 1):
        box((sx*.66, -.38, .02), (.2, .92, 1.08), g, bev=.07)
        tube([(sx*.66, .1 + .66*sqrt(1-(.66/.95)**2)*f, .54) for f in (0, .5, .95)], .1, g)
        for yy in (-.3, -.56): sphere((sx*.66, yy, .57), (.055,)*3, mat('fff0a0', glow=.4))
    box((0, -.05, .56), (.46, .52, .16), g, bev=.1)
    sphere((0, -.01, .66), (.09, .09, .05), black())
    box((0, -.13, .65), (.07, .17, .05), black(), bev=.02)
    for x, y, c in ((-.3, .5, '30d8ff'), (0, .57, '7ae830'), (.3, .5, 'ffd000')):
        sphere((x, y, .52), (.11, .11, .1), mat(c, glow=.3))
    sparkle(.82, .7, .7, .22, 'ffffff')

def gift():
    pink = mat('ff3f98', rim='a40058', glow=.12)
    g = gold()
    box((0, -.36, 0), (1.62, 1.18, 1.0), pink, bev=.14)
    box((0, .33, .02), (1.9, .40, 1.14), mat('ff62b0', rim='b80866', glow=.13), bev=.14)
    box((0, -.36, .02), (.34, 1.2, 1.06), g, bev=.07)
    box((0, .33, .04), (.37, .43, 1.18), g, bev=.08)
    for x, y in ((-.52, -.12), (-.48, -.66), (.5, -.14), (.52, -.66)):
        sphere((x, y, .5), (.085, .085, .03), mat('ffd0ea', glow=.3))
    for sx in (-1, 1):
        o = [(0, .55, .3), (sx*.28, .98, .3), (sx*.66, 1.04, .3), (sx*.72, .76, .32), (sx*.45, .60, .34), (0, .56, .36)]
        pts = [Vector(p) for p in o]
        path = []
        for i in range(len(pts)-1):
            p0, p1, p2, p3 = pts[max(i-1, 0)], pts[i], pts[i+1], pts[min(i+2, len(pts)-1)]
            for k in range(8):
                t = k/8
                path.append(tuple(.5*((2*p1) + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t*t + (-p0+3*p1-3*p2+p3)*t**3)))
        path.append(tuple(pts[-1]))
        tube(path, .13, g, N=18)
        tube([(sx*.1, .56, .55), (sx*.36, .40, .62), (sx*.45, .12, .64)], .09, g)
    sphere((0, .58, .46), (.21, .19, .19), g)
    sparkle(-.75, .85, .5, .17, 'ffffff')

def bulb():
    glass = mat('ffd417', rough=.08, glow=.48, rim='ff9000')
    sphere((0, .36, 0), (.80, .80, .72), glass, seg=72)
    lathe([(.004, -.62), (.36, -.62), (.38, -.45), (.50, -.20), (.66, .02), (.004, .05)], glass, N=64)
    m = mat('b0a0d0', metal=.85, rough=.25, glow=.08, rim='504078')
    lathe([(.004, -1.16), (.22, -1.14), (.33, -1.02), (.37, -.62), (.004, -.60)], m, N=48)
    for y in (-.70, -.86, -1.01):
        torus((0, y, 0), .37, .065, m, rot=(96, 0, 0))
    sphere((0, -1.17, 0), (.16, .1, .16), black())
    f = mat('fff8d0', glow=1.4, coat=0)
    tube([(-.17, -.5, .6), (-.22, .0, .72), (-.26, .3, .76), (-.12, .42, .78), (0, .26, .79), (.12, .42, .78), (.26, .3, .76), (.22, .0, .72), (.17, -.5, .6)], .045, f)
    sphere((-.42, .66, .58), (.19, .11, .04), mat('ffffff', glow=1.3), rot=(0, -20, 42))
    ry = mat('ffe45a', glow=.7, rim='ffa800')
    for a in (15, 52, 90, 128, 165):
        c, s = cos(math.radians(a)), sin(math.radians(a))
        tube([(c*1.02, .36 + s*1.02, 0), (c*1.30, .36 + s*1.30, 0)], .075, ry)

def shop():
    box((0, -.45, -.1), (1.78, 1.2, .6), mat('ffe2b0', rim='d09050', glow=.14), bev=.1)
    box((0, -.66, .22), (.56, .80, .14), mat('a02ad8', rim='4a0878', glow=.12), bev=.09)
    sphere((.14, -.68, .32), (.05,)*3, gold())
    for sx in (-1, 1):
        box((sx*.58, -.48, .22), (.40, .42, .12), gold(), bev=.08)
        box((sx*.58, -.48, .28), (.29, .31, .06), mat('50d0ff', rough=.08, glow=.35), bev=.04)
    box((0, -1.06, .02), (1.96, .18, .8), mat('ff3f98', rim='a40058', glow=.12), bev=.07)
    n = 5; w = 2.1/n
    for i in range(n):
        x = -1.05 + w*(i+.5)
        m = mat('f5182f', rim='900020', glow=.13) if i % 2 == 0 else white()
        top = x*.74
        o = [(top - w*.37, .86), (top + w*.37, .86), (x + w/2, .16)]
        o += [(x + w/2*cos(a), .16 + w*.55*sin(a)) for a in (-k*pi/16 for k in range(1, 16))]
        o += [(x - w/2, .16)]
        prism(o, .34 + .002*i, m, bev=.085, z=.1)
    box((0, .92, .14), (1.7, .2, .66), gold(), bev=.09)
    sphere((0, 1.14, .2), (.2, .2, .18), mat('ff3f98', glow=.14))
    sparkle(.8, .86, .65, .17, 'ffffff')

def crown():
    g = gold()
    pts = [(-.98, -.45), (-1.06, .55), (-.55, .08), (0, .82), (.55, .08), (1.06, .55), (.98, -.45)]
    prism(smooth_closed(resample(pts, 210), 2), .42, g, bev=.13, z=-.2, seg=6)
    box((0, -.56, .03), (2.08, .36, .58), mat('ffa60a', metal=.7, rough=.22, glow=.16, rim='b05800'), bev=.14)
    for x, y in ((-1.06, .64), (0, .93), (1.06, .64)):
        sphere((x, y, .0), (.17, .17, .17), g)
    def jewel(x, y, z, rx, ry, c):
        torus((x, y, z), 1, .2, mat('ffe070', metal=.7, glow=.2), scale=(rx, ry, (rx+ry)/2))
        sphere((x, y, z), (rx, ry, .13), mat(c, rough=.06, glow=.25))
        sphere((x - rx*.3, y + ry*.35, z + .12), (rx*.22, ry*.18, .03), mat('ffffff', glow=1.3))
    jewel(0, .03, .26, .2, .26, 'f5102c')
    jewel(-.6, -.2, .25, .14, .15, '0a8cff'); jewel(.6, -.2, .25, .14, .15, '22c51c')
    jewel(0, -.56, .34, .15, .12, '22d0e0')
    jewel(-.55, -.56, .33, .11, .11, 'd21ee8'); jewel(.55, -.56, .33, .11, .11, 'd21ee8')
    sparkle(-.82, .2, .42, .17, 'ffffff')

# ---------------------------------------------------------------- scene, render
def setup(px, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True); _mats.clear()
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = 12
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = px
    s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.55, .45, .8, 1); bg.inputs['Strength'].default_value = .38
    def area(loc, energy, size, col=(1, 1, 1), sy=None):
        l = bpy.data.lights.new('a', 'AREA'); l.energy = energy; l.color = col; l.size = size
        if sy: l.shape = 'RECTANGLE'; l.size_y = sy
        o = bpy.data.objects.new('a', l); s.collection.objects.link(o); o.location = loc
        o.rotation_euler = Vector(loc).to_track_quat('Z', 'Y').to_euler()
        o.visible_camera = False
    area((-4, 3.2, 4.5), 190, 2.0, (1, .97, .93))   # key
    area((4.5, -.5, 3.5), 55, 3.5, (.85, .9, 1))     # fill
    area((3.5, 3.0, -2.0), 190, 2.0, (.9, .8, 1))    # rim
    area((-3.5, -3.0, -1.0), 70, 2.0, (1, .75, .85))  # under rim
    area((0, 4.6, 2.6), 90, 4.5, sy=2.2)             # overhead soft box

def frame(fill):
    s = bpy.context.scene
    bpy.context.view_layer.update()
    tilt = math.radians(-13)
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'
    co = bpy.data.objects.new('c', cam); s.collection.objects.link(co); s.camera = co
    co.rotation_euler = (tilt, 0, 0)
    R = co.rotation_euler.to_matrix(); Ri = R.inverted()
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e9,)*3); hi = Vector((-1e9,)*3)
    for o in s.collection.all_objects:
        if o.type != 'MESH': continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = Ri @ ev.matrix_world.to_3x3(); t = Ri @ ev.matrix_world.translation
        for v in me.vertices:
            p = M @ v.co + t
            for k in range(3):
                lo[k] = min(lo[k], p[k]); hi[k] = max(hi[k], p[k])
        ev.to_mesh_clear()
    c = (lo + hi) / 2
    cam.ortho_scale = max(hi.x - lo.x, hi.y - lo.y) / fill
    co.location = R @ Vector((c.x, c.y, hi.z + 8))

def outline(im, strength=.95):
    """thin dark rim of the piece's own colour so it reads on the purple board."""
    a = im.getchannel('A')
    # colour bled outwards, then darkened
    pre = Image.new('RGBA', im.size)
    pre.paste(im.convert('RGB'), mask=a.point(lambda v: 255 if v > 128 else 0))
    pre.putalpha(a.point(lambda v: 255 if v > 128 else 0))
    blur = pre.convert('RGBa').filter(ImageFilter.GaussianBlur(4)).convert('RGBA')
    dark = blur.convert('RGB').point(lambda v: int(v * .34))
    k = max(3, im.width // 75) | 1
    d = a.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(.8))
    under = dark.convert('RGBA'); under.putalpha(d.point(lambda v: int(v * strength)))
    return Image.alpha_composite(under, im)

PIECES = {}
for i, f in enumerate((g0, g1, g2, g3, g4, g5)): PIECES['g%d' % i] = f
for i in range(6): PIECES['rh%d' % i] = lambda i=i: capsule_h(i, False)
for i in range(6): PIECES['rv%d' % i] = lambda i=i: capsule_h(i, True)
for i in range(6): PIECES['x%d' % i] = lambda i=i: lolli(i)
for i in range(6): PIECES['b%d' % i] = lambda i=i: wrapped(i)
for f in (gc, fire, wolf, bird, thief, ice, hammer, rocket, grenade, dyn, coin, heart, star, star0, chest, gift, bulb, shop, crown):
    PIECES[f.__name__] = f
# optical size correction (fraction of the frame the bounding box fills)
FILL = {'g1': .93, 'g5': .88, 'gc': .91, 'coin': .90, 'ice': .90}

def render(name, final):
    setup(448 if final else 224, 80 if final else 20)
    PIECES[name]()
    frame(FILL.get(name, .93))
    tmp = '%s/%s.png' % (SCRATCH, name)
    bpy.context.scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    im = Image.open(tmp).convert('RGBA')
    im = outline(im, .6 if name == 'ice' else .95)
    if final:
        im = im.convert('RGBa').resize((224, 224), Image.LANCZOS).convert('RGBA')
        im = im.filter(ImageFilter.UnsharpMask(.6, 60, 1))
    im.save(tmp)
    if final: im.save('%s/t_%s.webp' % (OUT, name), 'WEBP', quality=88, alpha_quality=95, method=6)

def sheet(names, path):
    cols = 7; cw, ch = 300, 250
    rows = (len(names) + cols - 1) // cols
    S = Image.new('RGB', (cols*cw, rows*ch), (0x6e, 0x3b, 0xb8)); d = ImageDraw.Draw(S)
    for i, n in enumerate(names):
        p = OUT + '/t_%s.webp' % n if path.endswith('sheet.png') else '%s/%s.png' % (SCRATCH, n)
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGBA'); x, y = i % cols * cw, i // cols * ch
        S.paste(im, (x + 4, y + 4), im)
        sm = im.convert('RGBa').resize((48, 48), Image.LANCZOS).convert('RGBA')
        S.paste(sm, (x + 240, y + 160), sm)
        d.text((x + 8, y + 232), n, fill='white')
    S.save(path)

if __name__ == '__main__':
    args = sys.argv[1:]; final = '--final' in args
    args = [a for a in args if a != '--final']
    names = [n for n in PIECES if not args or n in args]
    os.makedirs(OUT, exist_ok=True); os.makedirs(SCRATCH, exist_ok=True)
    for n in names:
        render(n, final); print('done', n, flush=True)
    sheet(names, SCRATCH + ('/sheet.png' if final and not args else '/preview.png'))
