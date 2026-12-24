"""Bogaz Koskuu props: jewels, specials, blocks, boosters, icons (bpy / Cycles).
usage: python props.py [--draft] [name-prefix ...]   |   python props.py --sheet
Pieces face +Z (screen up = +Y); orthographic camera."""
import bpy, bmesh, math, os, sys, random
from math import sin, cos, pi, sqrt, atan2, hypot
from mathutils import Vector, Matrix, noise
from PIL import Image, ImageFilter, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT + '/app/src/main/assets/img'
SCRATCH = '/home/claude/w/v3'
TAU = 2 * pi

# ---------------------------------------------------------------- materials
def lin(h):
    c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c) + (1,)

_mats = {}
def mat(col, rough=.25, metal=0., coat=.5, glow=0., name=None):
    key = (col, rough, metal, coat, glow)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new('m'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    I = b.inputs
    I['Base Color'].default_value = lin(col); I['Roughness'].default_value = rough
    I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat
    I['Coat Roughness'].default_value = .05; I['Specular IOR Level'].default_value = .4
    I['Emission Color'].default_value = lin(col); I['Emission Strength'].default_value = glow
    _mats[key] = m
    return m

def gold():   return mat('e8b64c', rough=.2, metal=1, coat=.3, glow=.05)
def goldL():  return mat('ffdc85', rough=.16, metal=1, coat=.3, glow=.08)
def goldD():  return mat('a8782c', rough=.32, metal=1, coat=.2, glow=.03)
def goldB():  return mat('f4c65c', rough=.24, metal=.8, coat=.5, glow=.24)
def iron():   return mat('565a66', rough=.38, metal=1, coat=.2)
def burg():   return mat('8c1e38', rough=.12, coat=1, glow=.12)
def teal():   return mat('1f9aa0', rough=.1, coat=1, glow=.15)
def ivory():  return mat('f4ebdc', rough=.3, coat=.6, glow=.08)
def dark():   return mat('2a1710', rough=.4, coat=.2)

def vmat(rough=.1, glow=.3, coat=1., metal=0., spec=.4):
    """colour from the point attribute 'c' (base + emission)."""
    key = ('v', rough, glow, coat, metal, spec)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new('v'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs
    I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .04
    I['Specular IOR Level'].default_value = spec; I['Emission Strength'].default_value = glow
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'c'
    nt.links.new(at.outputs['Color'], I['Base Color']); nt.links.new(at.outputs['Color'], I['Emission Color'])
    _mats[key] = m
    return m

def noisemat(key, stops, scale, stretch=(1, 1, 1), rough=.3, coat=.6, glow=.04, distort=2.0, detail=6):
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(key); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs
    I['Roughness'].default_value = rough; I['Coat Weight'].default_value = coat
    I['Coat Roughness'].default_value = .08; I['Emission Strength'].default_value = glow
    tc = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['Position'], mp.inputs['Vector']); mp.inputs['Scale'].default_value = stretch
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    nz.inputs['Distortion'].default_value = distort; nz.inputs['Roughness'].default_value = .55
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements
    while len(el) < len(stops): el.new(.5)
    for e, (p, c) in zip(el, stops): e.position = p; e.color = lin(c)
    nt.links.new(nz.outputs['Fac'], rp.inputs['Fac'])
    nt.links.new(rp.outputs['Color'], I['Base Color']); nt.links.new(rp.outputs['Color'], I['Emission Color'])
    _mats[key] = m
    return m

def walnut(vert=False, tone=0):
    s = (9, 1, 4) if vert else (1, 9, 4)
    t = [('3c1f10', '6e3d22', '96592f'), ('4a2816', '7d4828', 'a86838'), ('2c160b', '4e2a18', '6c3d22')][tone]
    return noisemat('wal%d%d' % (vert, tone), [(.35, t[0]), (.5, t[1]), (.66, t[2])], 1.6, s, rough=.34, coat=.5, glow=.07)

# ---------------------------------------------------------------- geometry
def link(verts, faces, m, smooth=True, cols=None):
    me = bpy.data.meshes.new('g'); me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if cols:
        a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT')
        for i, c in enumerate(cols): a.data[i].color = c
    o = bpy.data.objects.new('g', me); bpy.context.collection.objects.link(o)
    if m: me.materials.append(m)
    return o

def place(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; o.scale = scale
    return o

def grid(rows, m, cols=None, smooth=True, close=True):
    n = len(rows[0]); V = [v for r in rows for v in r]; F = []
    for i in range(len(rows) - 1):
        for j in range(n):
            a = i*n + j; b = i*n + (j+1) % n
            F.append((a, b, b+n, a+n))
    if close:
        F.append(tuple(range(n))); F.append(tuple(range((len(rows)-1)*n, len(rows)*n)))
    return link(V, F, m, smooth, cols)

def resample(poly, N=240):
    seg = []; L = 0
    for i in range(len(poly)):
        a, b = poly[i], poly[(i+1) % len(poly)]; l = hypot(b[0]-a[0], b[1]-a[1])
        seg.append((L, l, a, b)); L += l
    out = []; k = 0
    for i in range(N):
        s = i / N * L
        while k < len(seg)-1 and seg[k][0] + seg[k][1] < s: k += 1
        s0, l, a, b = seg[k]; u = (s - s0) / (l or 1)
        out.append((a[0] + (b[0]-a[0])*u, a[1] + (b[1]-a[1])*u))
    return out

def smooth_closed(pts, it=6):
    n = len(pts)
    for _ in range(it):
        pts = [tuple((pts[i-1][k] + 2*pts[i][k] + pts[(i+1) % n][k]) / 4 for k in (0, 1)) for i in range(n)]
    return pts

def polar(f, N=240):
    return [(f(a)*cos(a), f(a)*sin(a)) for a in (i/N*TAU for i in range(N))]

def ell(rx, ry, N=160, cx=0, cy=0, n=2.):
    s = lambda v: math.copysign(abs(v) ** (2/n), v)
    return [(cx + rx*s(cos(i/N*TAU)), cy + ry*s(sin(i/N*TAU))) for i in range(N)]

def star_pts(ro, ri, k=5, rot=pi/2):
    return [((ro if i % 2 == 0 else ri)*cos(rot + i*pi/k), (ro if i % 2 == 0 else ri)*sin(rot + i*pi/k)) for i in range(2*k)]

def sphere(loc=(0, 0, 0), scale=(1, 1, 1), m=None, rot=(0, 0, 0), seg=40):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg//2, radius=1)
    me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); o = bpy.data.objects.new('s', me); bpy.context.collection.objects.link(o)
    if isinstance(scale, (int, float)): scale = (scale,)*3
    return place(o, loc, rot, scale)

def lathe(profile, m, N=96, colfn=None, z=0, x=0):
    rows = []; cols = [] if colfn else None
    for r, y in profile:
        ring = [(x + r*cos(j/N*TAU), y, z + r*sin(j/N*TAU)) for j in range(N)]
        if colfn: cols.extend(colfn(v) for v in ring)
        rows.append(ring)
    return grid(rows, m, cols)

def tube(path, rad, m, N=16, closed=False):
    P = [Vector(p) for p in path]; K = len(P)
    T = [(P[(i+1) % K if closed else min(i+1, K-1)] - P[i-1 if closed else max(i-1, 0)]).normalized() for i in range(K)]
    rows = []; nrm = T[0].orthogonal().normalized()
    for i in range(K):
        r = rad(i/(K-1)) if callable(rad) else rad
        nrm = (nrm - T[i]*nrm.dot(T[i])).normalized(); bi = T[i].cross(nrm)
        rows.append([tuple(P[i] + (nrm*cos(j/N*TAU) + bi*sin(j/N*TAU))*r) for j in range(N)])
    if closed:
        rows.append(rows[0]); return grid(rows, m, close=False)
    o = grid(rows, m)
    if not callable(rad):
        for p in (P[0], P[-1]): sphere(p, rad, m, seg=16)
    return o

def loop(outline, z, rad, m, N=16):
    return tube([(x, y, z) for x, y in outline], rad, m, N, closed=True)

def ring(x, y, z, R, r, m, rot=(0, 0, 0)):
    o = loop(ell(R, R, 72), 0, r, m)
    return place(o, (x, y, z), rot)

def soften(o, bev, seg=4):
    md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = seg; md.limit_method = 'ANGLE'; md.angle_limit = .6
    md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True

def prism(outline, depth, m, bev=.05, z=0, seg=4):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, y in outline]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6]
        bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=seg, affect='EDGES', profile=.5, clamp_overlap=True)
    me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True
    return o

def box(cx, cy, z, w, h, d, m, bev=.05, rot=0):
    o = prism([(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)], d, m, bev=bev)
    return place(o, (cx, cy, z), (0, 0, rot))

def beads(outline, z, n, r, m):
    for x, y in resample(outline, n): sphere((x, y, z), r, m, seg=16)

def mixc(a, b, t):
    t = min(max(t, 0), 1); return tuple(a[i]*(1-t) + b[i]*t for i in range(4))

LIGHT = Vector((-.55, .65, .52)).normalized()

def gemcut(outline, levels, M, cols, glow=.42, seed=3, step=False, center=(0, 0)):
    """faceted stone. outline: closed polyline; levels: [(scale,z)] girdle->table;
    cols: (deep, base, light, flash). Every facet has its own tone and an inner gradient."""
    rnd = random.Random(seed)
    deep, base, light, flash = [lin(c) for c in cols]
    cx, cy = center
    dense = resample(outline, M*40)
    rings = []
    for k, (s, z) in enumerate(levels):
        off = 0 if step else (k % 2)*20
        rings.append([Vector((cx + (dense[(i*40 + off) % len(dense)][0]-cx)*s, cy + (dense[(i*40 + off) % len(dense)][1]-cy)*s, z)) for i in range(M)])
    faces = []
    for k in range(len(rings)-1):
        A, B = rings[k], rings[k+1]
        for i in range(M):
            j = (i+1) % M
            if step: faces.append(((A[i], A[j], B[j], B[i]), k, i))
            elif k % 2 == 0: faces += [((A[i], A[j], B[i]), k, 2*i), ((A[j], B[j], B[i]), k, 2*i+1)]
            else: faces += [((A[i], B[j], B[i]), k, 2*i), ((A[i], A[j], B[j]), k, 2*i+1)]
    V = []; F = []; C = []
    ys = [p.y for p in rings[0]]; y0, y1 = min(ys), max(ys)
    def tone(t):
        return mixc(deep, base, t*2) if t < .5 else mixc(base, light, (t-.5)*2)
    for pts, k, i in faces:
        n = (pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
        if n.z < 0: n = -n
        s = Vector((n.x, n.y, 0)).dot(Vector((LIGHT.x, LIGHT.y, 0)))
        t = .48 + .55*s + (.2 if (i + k) % 2 else -.17) + rnd.uniform(-.1, .1)
        if step: t = .5 + .75*s + (.16 if k % 2 else -.14)
        base_i = len(V)
        for q, p in enumerate(pts):
            V.append(tuple(p)); c = tone(t + (.2 if q == 0 else -.1 if q == 1 else 0))
            if t > .86: c = mixc(c, flash, (t-.86)*2.4)
            C.append(c)
        F.append(tuple(range(base_i, len(V))))
    top = rings[-1]; base_i = len(V)
    for p in top:
        u = (y1 - p.y) / (y1 - y0) + (p.x*.12)
        V.append(tuple(p)); C.append(tone(.18 + .95*(u - .18)))
    F.append(tuple(range(base_i, len(V))))
    return link(V, F, vmat(rough=.07, glow=glow, coat=.45, spec=.16), smooth=False, cols=C)

def glint(x, y, z, s):
    m = mat('ffffff', glow=3.0, coat=0)
    prism(star_pts(s, s*.11, 4), .01, m, bev=0, z=z).location = (x, y, 0)

def diamond(x, y, z, r):
    ring(x, y, z, r*1.08, r*.3, goldL())
    gemcut(ell(r, r, 64), [(1, z), (.55, z + r*.6)], 8, ('8ea6c8', 'dcebff', 'ffffff', 'ffffff'), glow=.55, center=(0, 0)).location = (x, y, 0)

def moved_cut(x, y, outline, levels, M, cols, **k):
    o = gemcut(outline, levels, M, cols, **k); o.location = (x, y, 0); return o

# ---------------------------------------------------------------- gems
# V2: six colours far apart in hue, lightness and silhouette
RUBY = ('a0000a', 'ee0c14', 'ff2a2c', 'ff9c98')
SAPH = ('003cd8', '006cff', '1c94ff', 'a8dcff')
EMER = ('004234', '00946c', '16d29e', 'ccffec')
TOPZ = ('d89a00', 'ffd000', 'ffe81c', 'fffbb0')
AMET = ('6c0468', 'b80cae', 'e854dc', 'ffe0fa')
PEAR = ('aab4cc', 'e8ecf6', 'ffffff', 'ffffff')
GEMC = [RUBY, SAPH, EMER, TOPZ, AMET, PEAR]

def g0():
    out = ell(1.0, .93, n=3.1)
    gemcut(out, [(1, .05), (.84, .27), (.57, .43)], 12, RUBY, glow=.36, seed=5)
    loop(ell(1.0, .93, n=3.1), .05, .042, gold())
    for x, y in ((0, .95), (0, -.95), (1.02, 0), (-1.02, 0)):
        diamond(x, y, .1, .055)
    glint(-.42, .42, .75, .26)

def bottle_outline():
    return smooth_closed(resample([(-.4, .52), (.4, .52), (.95, .28), (1.17, -.24), (1.04, -.8), (.55, -1.12), (-.55, -1.12), (-1.04, -.8), (-1.17, -.24), (-.95, .28)], 200), 6)

def g1():
    body = bottle_outline()
    gemcut(body, [(1, .0), (.82, .28), (.55, .43)], 12, SAPH, glow=.82, seed=11, center=(0, -.3))
    loop(body, .0, .03, gold())
    box(0, .59, -.1, .52, .12, .34, gold(), bev=.05)
    box(0, .7, -.1, .3, .13, .3, mat('006cff', rough=.4, coat=.15, glow=.8), bev=.05)
    moved_cut(0, .99, ell(.31, .27), [(1, .0), (.74, .2), (.4, .29)], 8, SAPH, glow=.84, seed=2)
    sphere((0, 1.29, 0), .065, goldL())
    glint(-.5, -.1, .7, .26)

def octagon(w, h, c):
    return [(-w+c, -h), (w-c, -h), (w, -h+c), (w, h-c), (w-c, h), (-w+c, h), (-w, h-c), (-w, -h+c)]

def g2():
    def cut(w, h, c, z):
        return [Vector((x, y, z)) for x, y in octagon(w, h, c)]
    deep, base, light, flash = [lin(c) for c in EMER]
    rings = [cut(.80, 1.0, .34, .02), cut(.69, .885, .295, .20), cut(.575, .76, .25, .33), cut(.45, .63, .2, .42)]
    V = []; F = []; C = []
    # facet tones for the 8 sides (bottom, br, right, tr, top, tl, left, bl)
    T = [.92, .5, .12, .6, .18, 1.0, .55, .7]
    def tone(t): return mixc(deep, base, t*2) if t < .5 else mixc(base, light, (t-.5)*2)
    for k in range(3):
        for i in range(8):
            j = (i+1) % 8
            t = T[i] + (.0, -.34, .2)[k]*(1 if i % 2 == 0 else .7)
            n = len(V)
            for q, p in enumerate((rings[k][i], rings[k][j], rings[k+1][j], rings[k+1][i])):
                V.append(tuple(p)); C.append(tone(t + (.12, -.1, 0, .08)[q]))
            F.append((n, n+1, n+2, n+3))
    n = len(V)
    for p in rings[3]:
        V.append(tuple(p)); C.append(tone(.36 - p.y*.7 + p.x*.3))
    F.append(tuple(range(n, len(V))))
    link(V, F, vmat(rough=.07, glow=.4, coat=.4, spec=.12), smooth=False, cols=C)
    loop(resample(octagon(.82, 1.02, .35), 160), .02, .038, gold())
    for k, (w, h) in enumerate(((.33, .48), (.2, .3))):
        loop(resample(octagon(w, h, w*.42), 90), .425, .011, mat('04ac80' if k == 0 else '50d8b4', glow=.37))
    for i, a in enumerate(rings[0]):
        tube([tuple(a), tuple(rings[3][i])], .009, mat('68e8c8', glow=.37), N=6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube([(sx*.80, sy*.72, .1), (sx*.68, sy*.64, .29)], .032, goldL())
    glint(-.42, .55, .7, .22)

def g3():
    y0 = -.1
    def disc(r, z, d, m, bev): prism(ell(r, r, 128, 0, y0), d, m, bev=bev, z=z)
    yel = mat('ffaa00', rough=.45, coat=.15, glow=.33)
    disc(1.02, -.3, .46, yel, .17)
    ring(0, y0, .15, .98, .03, goldD())
    ring(0, y0, .19, .80, .026, goldD())
    disc(.78, 0, .19, mat('ffc000', rough=.5, coat=.1, glow=.45), .02)
    for i in range(12):
        a = i/12*TAU; big = i % 3 == 0
        r = .65
        box(r*cos(a), y0 + r*sin(a), .19, .15 if big else .07, .07 if big else .034, .04, mat('8a4400', rough=.3), bev=.01, rot=math.degrees(a))
    for ang, ln, w in ((150, .42, .08), (32, .56, .052)):
        a = math.radians(ang)
        tube([(-.12*cos(a), y0 - .12*sin(a), .26), (ln*cos(a), y0 + ln*sin(a), .26)], lambda u, w=w: w*(1 - .75*u), mat('6a3000', rough=.25))
    sphere((0, y0, .27), .08, goldD())
    # crown and bow
    box(0, .99, -.15, .24, .17, .22, yel, bev=.05)
    box(0, 1.1, -.18, .36, .13, .3, yel, bev=.055)
    ring(0, 1.29, -.06, .2, .065, yel)
    glint(-.55, .25, .7, .13)

def tulip(cx, cy, z, s, m, stem=True, d=.1, bev=.04):
    def P(pts, it=3, z_=z):
        q = [(cx + x*s, cy + y*s) for x, y in pts]
        prism(smooth_closed(resample(q, 90), it), d, m, bev=bev, z=z_)
    P([(0, -.02), (-.22, .10), (-.34, .34), (-.36, .66), (-.2, .52), (-.1, .38), (0, .2)], 2)
    P([(0, -.02), (.22, .10), (.34, .34), (.36, .66), (.2, .52), (.1, .38), (0, .2)], 2)
    P([(0, .02), (-.17, .22), (-.16, .46), (0, .78), (.16, .46), (.17, .22)], 2, z + .02)
    if stem:
        P([(-.04, -.55), (.04, -.55), (.045, .04), (-.045, .04)], 1)
        P([(0, -.45), (-.3, -.3), (-.42, .08), (-.24, -.08), (-.02, -.2)], 2)
        P([(0, -.45), (.3, -.3), (.42, .08), (.24, -.08), (.02, -.2)], 2)

def g4():
    wax = mat('a20498', rough=.5, coat=.05, glow=.07)
    out = polar(lambda a: .98 + .095*abs(sin(6*a)) ** .6 - .055, 480)
    prism(out, .34, wax, bev=.14, z=-.2, seg=6)
    ring(0, 0, .14, .755, .075, mat('dc38d0', rough=.4, coat=.2, glow=.12))
    prism(ell(.69, .69), .05, mat('680464', rough=.5, coat=.05, glow=.12), bev=.02, z=.115)
    tulip(0, -.1, .15, .82, mat('eeb0ff', rough=.25, coat=.4, glow=.32))
    beads(ell(.885, .885), .15, 24, .028, mat('f4a8ff', glow=.4))
    glint(-.55, .55, .6, .2)

def drop_outline(s=1.0, n=200):
    """teardrop: round below, pointed above; spans y -1 .. 1.12."""
    pts = []
    for i in range(n):
        t = i/n*TAU
        x = .98*sin(t)*abs(sin(t/2)) ** .62
        y = .06 + 1.06*cos(t)
        pts.append((x*s, .06 + (y - .06)*s))
    return pts

def pearl_body(s=1.0, z=0.):
    """domed teardrop pearl with soft iridescence."""
    out = drop_outline(s, 160)
    cx, cy = 0, -.2*s
    rows = []; cols = []
    pink, blue, white = lin('eee6ff'), lin('c0deff'), lin('e8f4ff')
    shade = lin('7e90c4')
    for k in range(25):
        u = k/24; f = cos(u*pi/2*.985); h = sin(u*pi/2)*.56*s
        ring_ = [(cx + (x-cx)*f, cy + (y-cy)*f, z + h) for x, y in out]
        rows.append(ring_)
        for x, y, _ in ring_:
            d = ((x + .34*s)**2 + (y - cy - .34*s)**2) ** .5/s
            c = mixc(white, shade, (d - .42)*1.0)
            w = noise.noise(Vector((x*1.7, y*1.7, 3)))
            c = mixc(c, pink if w > 0 else blue, abs(w)*1.3)
            cols.append(c)
    grid(rows, vmat(rough=.1, glow=.52, coat=1, spec=.5), cols)

def g5():
    silver = mat('e6e2d4', rough=.18, metal=1, coat=.3, glow=.1)
    pearl_body(1.0)
    loop(drop_outline(1.035), 0, .045, silver)
    ring(0, 1.27, 0, .14, .048, silver)
    sphere((0, 1.1, .05), .085, goldL())
    glint(-.34, .1, .75, .3); glint(.32, -.55, .75, .12)

# ---------------------------------------------------------------- specials
def core_glow(y, r, col='fff1b0'):
    sphere((0, y, .3), r, mat(col, glow=2.2, coat=0))

def arrow_h():
    for sx in (-1, 1):
        head = [(sx*1.40, 0), (sx*.58, .90), (sx*.58, .44), (sx*.2, .38), (sx*.2, -.38), (sx*.58, -.44), (sx*.58, -.90)]
        prism(head, .34, gold(), bev=.08, z=-.12)
        inner = [(sx*1.2, 0), (sx*.73, .54), (sx*.73, .2), (sx*.34, .18), (sx*.34, -.18), (sx*.73, -.2), (sx*.73, -.54)]
        prism(inner, .09, mat('86062a', rough=.08, coat=1, glow=.5), bev=.04, z=.2)
        tube([(sx*.58, .90, .08), (sx*1.40, 0, .08), (sx*.58, -.90, .08)], .065, goldL())
        sphere((sx*1.43, 0, .08), .1, goldL())
    prism(ell(.46, .46), .42, gold(), bev=.14, z=-.14)
    ring(0, 0, .3, .33, .06, goldL())
    gemcut(ell(.3, .3), [(1, .26), (.66, .44), (.3, .52)], 8, ('e07800', 'ffcf40', 'fff4b0', 'ffffff'), glow=1.25)
    glint(0, 0, .75, .5)

def sp_arrowh(): arrow_h()

def sp_arrowv():
    arrow_h()
    R = Matrix.Rotation(pi/2, 4, 'Z'); bpy.context.view_layer.update()
    for o in list(bpy.context.collection.objects): o.matrix_world = R @ o.matrix_world

def sp_prop():
    brass = mat('f0c25a', rough=.18, metal=1, coat=.3, glow=.1)
    for k in range(3):
        a = pi/2 + k*TAU/3
        blade = [(.18, -.16), (.62, -.46), (1.05, -.48), (1.36, -.14), (1.28, .26), (.9, .42), (.45, .26), (.18, .16)]
        blade = smooth_closed(resample(blade, 120), 9)
        o = prism(blade, .13, brass, bev=.055, z=-.06); place(o, rot=(16, 0, math.degrees(a)))
        inner = smooth_closed(resample([(.48, -.16), (.8, -.3), (1.08, -.28), (1.22, -.04), (1.08, .2), (.78, .22), (.48, .07)], 90), 6)
        o = prism(inner, .045, mat('0d7480', rough=.08, coat=1, glow=.45), bev=.02, z=.075); place(o, rot=(16, 0, math.degrees(a)))
        b = a + pi/3
        prism([(.0, -.11), (.95, 0), (0, .11)], .08, goldD(), bev=.03, z=-.14).rotation_euler.z = b
        sphere((.98*cos(b), .98*sin(b), -.1), .085, goldL())
    prism(ell(.46, .46), .3, gold(), bev=.11, z=.02)
    sphere((0, 0, .3), (.33, .33, .22), mat('10a0ac', rough=.06, coat=1, glow=.45))
    ring(0, 0, .33, .34, .055, goldL())
    for k in range(6):
        a = k*TAU/6; sphere((.41*cos(a), .41*sin(a), .32), .037, goldL(), seg=16)
    glint(-.11, .11, .65, .22)

def sp_bomb():
    r = .95
    sphere((0, -.05, 0), r, mat('14286a', rough=.07, coat=1, glow=.34), seg=80)
    ring(0, -.05, 0, r*1.0, .06, gold())
    # gold firework burst
    for k in range(8):
        a = k*TAU/8; L = .72 if k % 2 == 0 else .5
        def onball(d, off=.012):
            x, y = d*cos(a), d*sin(a); return (x, -.05 + y, sqrt(max(0, r*r - x*x - y*y)) + off)
        tube([onball(.17 + (L-.17)*i/7) for i in range(8)], lambda u: .085*(1-u) + .016, goldL())
        x, y, z = onball(L + .1); sphere((x, y, z), .045, goldL(), seg=16)
    sphere((0, -.05, r - .02), (.17, .17, .1), mat('ffd860', glow=.9, coat=1))
    d = Vector((.45, .8, .35)).normalized()
    cap = lathe([(.001, -.05), (.3, -.05), (.3, .16), (.24, .2), (.001, .2)], gold(), N=48)
    cap.location = Vector((0, -.05, 0)) + d*r; cap.rotation_euler = d.to_track_quat('Y', 'Z').to_euler()
    a = Vector((0, -.05, 0)) + d*(r + .15)
    path = [a, a + Vector((.06, .26, 0)), a + Vector((.24, .34, 0)), a + Vector((.40, .24, 0))]
    pts = []
    for i in range(17):
        t = i/16
        pts.append(path[0]*(1-t)**3 + path[1]*3*t*(1-t)**2 + path[2]*3*t*t*(1-t) + path[3]*t**3)
    tube(pts, .055, mat('d9b98a', rough=.6, glow=.15))
    e = pts[-1]
    sphere(e, .1, mat('fff4c0', glow=3, coat=0))
    prism(star_pts(.36, .08, 8), .02, mat('ffa022', glow=2.2, coat=0), bev=0, z=e.z).location = (e.x, e.y, 0)
    prism(star_pts(.22, .06, 4, 0), .02, mat('fff0a0', glow=2.6, coat=0), bev=0, z=e.z + .05).location = (e.x, e.y, 0)
    glint(-.42, .34, 1.0, .25)

def sp_orb():
    hues = [lin(c) for c in ('ff2a50', 'ffb21a', '22e07a', '18b8ff', '9a48ff', 'ff2a50')]
    def col(v):
        x, y, z = v; d = hypot(x, y)
        w = noise.noise(Vector((x*2.2, y*2.2, z*2.2)))
        a = (atan2(y, x)/TAU + .62*d + .10*w) % 1
        f = a*(len(hues)-1); i = min(int(f), len(hues)-2); c = mixc(hues[i], hues[i+1], (f-i - .5)*1.8 + .5)
        ribbon = max(0, .5 + .5*sin((atan2(y, x) + 5.2*d + .8*w)*3)) ** 2.2
        c = mixc(lin('10083a'), c, .16 + .95*ribbon)
        c = mixc(c, (1, 1, 1, 1), max(0, ribbon - .82)*2.2)
        return mixc(c, lin('fff6d0'), max(0, 1 - d/.36) ** 1.3)
    prof = [(max(cos(a)*.92, .002), sin(a)*.92) for a in (-pi/2 + pi*i/140 for i in range(141))]
    o = lathe(prof, vmat(rough=.03, glow=.75, coat=1, spec=.25), N=180)
    me = o.data
    o.rotation_euler.x = pi/2; bpy.context.view_layer.update()
    me.transform(o.matrix_world); o.rotation_euler.x = 0
    at = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices): at.data[i].color = col(v.co)
    t = loop(ell(1.0, 1.0, 120), 0, .075, gold())
    t = loop(ell(.985, .34, 120), 0, .05, goldL()); place(t, rot=(62, 0, -24))
    for y in (1.04, -1.04):
        sphere((0, y, 0), .13, gold())
        sphere((0, y*1.14, 0), .065, goldL())
    for x in (-1.04, 1.04): sphere((x, 0, 0), .1, goldL())
    glint(-.4, .45, 1.1, .3); glint(.42, -.3, 1.05, .14)

# ---------------------------------------------------------------- blocks (tile = square [-1,1])
def rivet(x, y, z, r=.05, m=None): sphere((x, y, z), (r, r, r*.7), m or goldL(), seg=16)

def corners(z, m, L=.52, w=.2):
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = [(sx*.99, sy*.99), (sx*(.99-L), sy*.99), (sx*(.99-L), sy*(.99-w)), (sx*(.99-w), sy*(.99-w)), (sx*(.99-w), sy*(.99-L)), (sx*.99, sy*(.99-L))]
            prism(p, .12, m, bev=.04, z=z)
            for a, b in ((.89, .89), (.89, .60), (.60, .89)):
                rivet(sx*a, sy*b, z + .12, .048, goldL())

def planks(z, tone=0):
    box(0, 0, z - .3, 1.96, 1.96, .28, dark(), bev=.06)
    for i in range(4):
        y = -.645 + i*.43
        box(0, y, z - .06, 1.52, .405, .12, walnut(False, tone), bev=.04)
    for sx in (-1, 1):
        box(sx*.865, 0, z - .04, .25, 1.96, .2, walnut(True, 1), bev=.055)
        box(0, sx*.865, z - .05, 1.5, .25, .2, walnut(False, 1), bev=.055)

def crack(pts, z, w=.04, seed=1):
    rnd = random.Random(seed); fine = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for i in range(4):
            t = i/4; j = .07 if i else .02
            fine.append((x0 + (x1-x0)*t + rnd.uniform(-j, j), y0 + (y1-y0)*t + rnd.uniform(-j, j), z))
    fine.append((*pts[-1], z))
    m = mat('0c0504', rough=.9, coat=0)
    tube(fine, lambda u: w*(1 - .7*abs(2*u-1)) + .006, m, N=8)
    tube([(x + .035, y - .035, z - .012) for x, y, _ in fine], lambda u: w*.35*(1-u*.5), mat('d79a60', glow=.2), N=6)

def b_crate2():
    planks(0)
    tube([(-.70, -.70, .08), (.70, .70, .08)], .001, dark())
    box(0, 0, .03, 2.05, .26, .12, walnut(False, 1), bev=.05, rot=45)
    for s in (-1, 1): rivet(s*.62, s*.62, .16, .07)
    corners(.15, gold())

def b_crate1():
    planks(0)
    crack([(-.62, .80), (-.28, .34), (-.36, -.02), (.02, -.3), (.12, -.82)], .11, .075, 4)
    crack([(-.3, .1), (.22, .28), (.45, .12), (.74, .36)], .11, .055, 8)
    crack([(.02, -.3), (.5, -.52), (.72, -.5)], .11, .045, 2)
    corners(.15, goldD(), L=.42)

def b_crate3():
    planks(0, 2)
    for r in (0, 90):
        box(0, 0, .1 if r else .115, 1.94, .34, .12, iron(), bev=.04, rot=r)
    for d in (-.72, -.38, .38, .72):
        rivet(d, 0, .25, .075, iron()); rivet(0, d, .25, .075, iron())
    for sx in (-1, 1):
        box(sx*.91, 0, .14, .17, 1.96, .1, iron(), bev=.035); box(0, sx*.91, .14, 1.96, .17, .1, iron(), bev=.035)
    corners(.18, gold(), L=.46)
    prism(ell(.3, .3), .14, gold(), bev=.06, z=.2)
    ring(0, 0, .34, .19, .03, goldL()); rivet(0, 0, .35, .1)

def vase(cracked):
    box(0, 0, -1.6, 1.98, 1.98, .12, noisemat('plaster', [(.3, '5a3a2c'), (.7, '72503c')], 2.5, glow=.06, coat=.1, rough=.6), bev=.04)
    # niche arch
    arch = [(-.82, -.86)] + [(.82*cos(a), .14 + .80*sin(a)) for a in (pi - pi*i/40 for i in range(41))] + [(.82, -.86)]
    prism(arch, .05, noisemat('niche', [(.3, '123a50'), (.7, '1d566a')], 2, glow=.12, coat=.3, rough=.4), bev=.01, z=-1.47)
    tube([(x, y, -1.38) for x, y in arch], .07, gold())
    box(0, -.89, -1.45, 1.9, .16, .6, ivory(), bev=.05)
    white = lin('f6f2e8'); cob = lin('1c3f9c'); tq = lin('1795a8'); red = lin('c8321e')
    def col(v):
        x, y, z = v; th = atan2(x, z + .7)
        u = -th*-.62
        c = white
        def petal(du, dv, rx, ry): return (du/rx)**2 + (dv/ry)**2 < 1
        for cu in (0, -.78, .78):
            du = u - cu; dv = y + .14
            if petal(du, dv - .06, .13, .2) or petal(du - .13*(1 if dv > 0 else 1), dv - .12, .07, .19) or petal(du + .13, dv - .12, .07, .19): c = red
            if petal(du, dv + .24, .035, .16): c = tq
            if petal(du - .17, dv + .22, .08, .17) or petal(du + .17, dv + .22, .08, .17): c = cob
        for cu in (-.39, .39):
            du = u - cu; dv = y + .12; r = hypot(du, dv); a = atan2(dv, du)
            if r < .13 + .035*cos(6*a): c = cob
            if r < .06: c = tq
        if -.54 < y < -.44 or .24 < y < .34: c = cob
        if -.50 < y < -.48 or .28 < y < .30: c = white
        if y > .62: c = cob
        if .72 < y < .75: c = white
        if y < -.66: c = cob
        if .36 < y < .52 and sin(th*16) > .35: c = tq
        return c
    ctrl = [(.001, -.82), (.34, -.82), (.36, -.72), (.28, -.66), (.48, -.52), (.64, -.28), (.66, -.05), (.57, .18), (.38, .36), (.22, .48), (.2, .62), (.27, .76), (.33, .84), (.29, .87), (.2, .82), (.001, .8)]
    prof = []
    for (r0, y0), (r1, y1) in zip(ctrl, ctrl[1:]):
        n = max(2, int(hypot(r1-r0, y1-y0)*220))
        prof += [(r0 + (r1-r0)*i/n, y0 + (y1-y0)*i/n) for i in range(n)]
    prof.append(ctrl[-1])
    for _ in range(90):
        prof = [prof[0]] + [((prof[i-1][0] + 2*prof[i][0] + prof[i+1][0])/4, (prof[i-1][1] + 2*prof[i][1] + prof[i+1][1])/4) for i in range(1, len(prof)-1)] + [prof[-1]]
    lathe(prof, vmat(rough=.06, glow=.16, coat=1), N=360, colfn=col, z=-.7)
    ring(0, .85, -.7, .31, .028, goldL(), rot=(90, 0, 0))
    if cracked:
        def R(y):
            return min(prof, key=lambda p: abs(p[1]-y) + (0 if p[0] > .15 else 9))[0]
        def on(pts, w, seed):
            rnd = random.Random(seed); fine = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                for i in range(5):
                    t = i/5; j = .045 if i else .01
                    x = x0 + (x1-x0)*t + rnd.uniform(-j, j); y = y0 + (y1-y0)*t + rnd.uniform(-j, j)
                    r = R(y) + .012; x = max(-r*.95, min(r*.95, x))
                    fine.append((x, y, -.7 + sqrt(r*r - x*x)))
            tube(fine, lambda u: w*(1 - .6*u) + .008, mat('160d0a', rough=.8, coat=0), N=8)
        on([(-.14, .46), (.1, .2), (-.08, -.08), (.16, -.3), (.04, -.66)], .024, 3)
        on([(-.08, -.08), (-.34, -.14), (-.56, -.34)], .017, 6)
        on([(.1, .2), (.34, .06), (.56, .1)], .016, 9)
        hole = [(.06, .2), (.3, .16), (.26, -.08), (.16, -.02), (.02, -.04)]
        prism(hole, .03, mat('3a1c10', rough=.8, coat=0), bev=.008, z=-.7 + .66)

def b_vase2(): vase(False)
def b_vase1(): vase(True)

def leaf(x, y, z, s, ang, m):
    pts = [(0, -.1), (.34, -.04), (.56, .28), (.3, .34), (.36, .66), (.1, .62), (0, 1.0), (-.1, .62), (-.36, .66), (-.3, .34), (-.56, .28), (-.34, -.04)]
    o = prism(smooth_closed(resample(pts, 100), 2), .06, m, bev=.025)
    place(o, (x, y, z), (0, 0, ang), (s, s, s))
    a = math.radians(ang + 90)
    tube([(x, y, z + .075*s), (x + .72*s*cos(a), y + .72*s*sin(a), z + .075*s)], lambda u: .022*(1-u) + .004, mat('8fb850', glow=.15), N=8)

def b_ivy():
    rnd = random.Random(5)
    stem = mat('55461c', rough=.5, glow=.08)
    greens = [mat(c, rough=.3, coat=.6, glow=.13) for c in ('3f7d2a', '5c9a34', '2f6426', '78a83c')]
    paths = []
    def vine(p0, p1, amp, ph, n=40):
        d = Vector((p1[0]-p0[0], p1[1]-p0[1])); nv = Vector((-d.y, d.x)).normalized()
        pts = []
        for i in range(n+1):
            t = i/n; w = amp*sin(t*TAU*1.5 + ph)
            pts.append((p0[0] + d.x*t + nv.x*w, p0[1] + d.y*t + nv.y*w, .05*sin(t*9 + ph)))
        tube(pts, .045, stem, N=10); paths.append(pts)
    vine((-.9, -.9), (-.84, .9), .07, 0); vine((-.9, .84), (.9, .88), .07, 1.3)
    vine((.86, .9), (.88, -.9), .07, 2.2); vine((.9, -.86), (-.9, -.88), .07, 3.6)
    vine((-.95, .05), (-.05, -.95), .08, 1, 30); vine((.02, .95), (.95, .0), .08, 2, 30)
    for pts in paths:
        for i in range(3, len(pts)-2, 6 if len(pts) > 35 else 7):
            x, y, z = pts[i]
            inward = math.degrees(atan2(-y, -x)) - 90
            s = rnd.uniform(.24, .36)
            ang = inward + rnd.choice((-1, 1))*rnd.uniform(60, 140)
            leaf(max(-.8, min(.8, x)), max(-.8, min(.8, y)), .08 + rnd.random()*.1, s, ang, rnd.choice(greens))
    for x, y in ((-.82, -.82), (.82, .82), (-.82, .82), (.82, -.82)):
        leaf(x, y, .24, .34, math.degrees(atan2(-y, -x)) - 90 + rnd.uniform(-25, 25), rnd.choice(greens))

GEM_OUT = [lambda: ell(1, .93, n=3.1), lambda: smooth_closed(resample([(-.3, 1.06), (.3, 1.06), (.34, .6), (.98, .2), (1.08, -.4), (.8, -.95), (.4, -1.08), (-.4, -1.08), (-.8, -.95), (-1.08, -.4), (-.98, .2), (-.34, .6)], 160), 3),
           lambda: resample(octagon(.8, 1.02, .35), 160), lambda: ell(1, 1), lambda: polar(lambda a: .95 + .12*abs(sin(6*a))**.6 - .06, 240),
           lambda: drop_outline(1.0)]

def drawer(i):
    box(0, 0, -.45, 1.98, 1.98, .3, walnut(False, 2), bev=.07)
    box(0, 0, -.2, 1.72, 1.72, .2, walnut(False, 1), bev=.09)
    loop(resample([(-.74, -.74), (.74, -.74), (.74, .74), (-.74, .74)], 160), .02, .03, gold())
    for sx in (-1, 1):
        for sy in (-1, 1):
            rivet(sx*.85, sy*.85, -.14, .07)
    out = [(x*.6, y*.6) for x, y in GEM_OUT[i]()]
    prism([(x*1.14, y*1.14) for x, y in out], .14, goldD(), bev=.04, z=-.04)
    if i == 5:
        pearl_body(.6, .08)
    else:
        gemcut(out, [(1, .11), (.8, .26), (.5, .35)], 12 if i in (1, 4) else 8, GEMC[i], glow=.6 if i != 3 else .55, seed=i+4)
    glint(-.2, .2, .75, .17)

def b_drawer0(): drawer(0)
def b_drawer1(): drawer(1)
def b_drawer2(): drawer(2)
def b_drawer3(): drawer(3)
def b_drawer4(): drawer(4)
def b_drawer5(): drawer(5)

def b_marble():
    m = noisemat('marble', [(.0, 'e4e0d9'), (.45, 'efebe3'), (.485, 'b4aea6'), (.497, '928d8c'), (.51, 'ddd8ce'), (.6, 'f1eee7'), (.8, 'dcd8d0')], .8, rough=.12, coat=1, glow=.06, distort=.55, detail=5)
    box(0, 0, -.5, 1.97, 1.97, .5, m, bev=.17)
    box(0, 0, -.06, 1.52, 1.52, .12, m, bev=.08)
    loop(resample([(-.83, -.83), (.83, -.83), (.83, .83), (-.83, .83)], 160), .0, .022, goldD())

# ---------------------------------------------------------------- boosters
def rot_all(deg):
    R = Matrix.Rotation(math.radians(deg), 4, 'Z'); bpy.context.view_layer.update()
    for o in list(bpy.context.collection.objects): o.matrix_world = R @ o.matrix_world

def bo_hammer():
    lathe([(.001, -1.55), (.19, -1.55), (.21, -1.4), (.13, -1.2), (.14, .3), (.001, .3)], walnut(True, 1), N=48)
    for y, r in ((-1.38, .23), (-.42, .17), (.2, .18)):
        ring(0, y, 0, r - .02, .045, gold(), rot=(90, 0, 0))
    def cyl(prof, m):
        o = lathe(prof, m, N=64); place(o, (0, .55, 0), (0, 0, -90)); return o
    cyl([(.001, -.78), (.4, -.78), (.45, -.7), (.45, -.48), (.34, -.4), (.34, .4), (.45, .48), (.45, .7), (.4, .78), (.001, .78)], gold())
    cyl([(.355, -.27), (.37, -.2), (.37, .2), (.355, .27)], burg())
    for x in (-.55, .55): ring(x, .55, 0, .44, .035, goldL(), rot=(0, 90, 0))
    gemcut(ell(.15, .15), [(1, .34), (.55, .45)], 8, RUBY, center=(0, 0)).location = (0, .55, .02)
    glint(-.55, .8, .7, .2)
    rot_all(38)

def bo_glove():
    leather = mat('8e2038', rough=.28, coat=.7, glow=.12)
    def cap(a, b, r0, r1, z=0):
        n = 12
        tube([(a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n, z) for i in range(n+1)], lambda u: r0 + (r1-r0)*u, leather, N=28)
        sphere((a[0], a[1], z), r0, leather); sphere((b[0], b[1], z), r1, leather)
    for x0, x1, y1 in ((-.42, -.55, .86), (-.13, -.17, 1.1), (.18, .21, 1.04), (.45, .57, .76)):
        cap((x0, .02), (x1, y1), .19, .15)
    cap((-.42, -.18), (-.98, .24), .25, .17, .06)
    sphere((.02, -.2, 0), (.64, .58, .27), leather)
    lathe([(.001, -1.22), (.56, -1.22), (.6, -1.14), (.46, -.66), (.001, -.62)], gold(), N=64).scale = (1, 1, .45)
    for y, w in ((-.72, .5), (-1.16, .6)):
        tube([(w*cos(a), y - .02*sin(a), .45*w*sin(a) + .02) for a in (pi*i/24 for i in range(25))], .045, goldL())
    for dx in (-.24, 0, .24):
        tube([(dx*.8, -.32, .28), (dx, .08, .26)], .022, goldL())
    gemcut(ell(.15, .15), [(1, .3), (.55, .4)], 8, SAPH, center=(0, 0)).location = (0, -.94, .05)
    glint(-.3, .15, .6, .18)
    rot_all(-14)

def bo_rowblast():
    def cyl(prof, m): o = lathe(prof, m, N=64); place(o, rot=(0, 0, -90)); return o
    cyl([(.001, -.72), (.36, -.72), (.4, -.65), (.4, .5), (.001, .5)], burg())
    cyl([(.001, .46), (.45, .46), (.45, .58), (.34, .82), (.16, 1.1), (.001, 1.28)], gold())
    for x in (-.66, -.2, .24, .46): ring(x, 0, 0, .405, .05, goldL(), rot=(0, 90, 0))
    for s in (-1, 1):
        prism([(-.7, s*.32), (-.05, s*.36), (-.52, s*.82), (-1.0, s*.82)], .14, gold(), bev=.05, z=-.07)
    flame = [('ff7a14', 1.62, .34, 0), ('ffc62a', 1.38, .24, .08), ('fff6c0', 1.1, .13, .16)]
    for c, x, h, z in flame:
        prism(smooth_closed(resample([(-.74, h), (-1.0, h*.6), (-x, h*.45), (-1.1, 0), (-x, -h*.45), (-1.0, -h*.6), (-.74, -h)], 90), 1), .1, mat(c, glow=1.3, coat=0), bev=.03, z=z)
    sphere((.0, 0, .42), (.17, .17, .07), mat('ffd866', glow=.6))
    for x, y, s in ((-1.3, .62, .2), (-1.55, -.5, .14), (1.0, .55, .16), (.55, -.68, .12)):
        glint(x, y, .3, s)
    rot_all(24)

def bo_shuffle():
    for k in range(2):
        a0 = math.radians(28 + 180*k); a1 = a0 + math.radians(128)
        pts = [(.86*cos(a0 + (a1-a0)*i/30), .86*sin(a0 + (a1-a0)*i/30), 0) for i in range(31)]
        tube(pts, lambda u: .11 + .11*u, gold(), N=28)
        sphere(pts[0], .11, gold())
        tube([(p[0], p[1], .2) for p in pts[2:]], .03, mat('22a8ae', glow=.5), N=10)
        e = Vector((cos(a1), sin(a1))); t = Vector((-sin(a1), cos(a1)))
        head = [e*(.86+.42) - t*.02, e*.86 + t*.55, e*(.86-.42) - t*.02]
        prism([tuple(v) for v in head], .28, goldL(), bev=.08, z=-.14)
    prism(ell(.42, .42), .26, gold(), bev=.1, z=-.12)
    gemcut(ell(.31, .31), [(1, .14), (.7, .32), (.4, .4)], 8, ('0a4a54', '1fa4ac', '7ce8e8', 'ffffff'), glow=.5)
    glint(-.12, .13, .6, .2)

# ---------------------------------------------------------------- icons
def facet_star(tip, mid, centre_z, pts_r, cols):
    """pyramidal faceted star."""
    P = star_pts(*pts_r); V = []; F = []; C = []
    for i in range(10):
        a = P[i]; b = P[(i+1) % 10]
        tri = [Vector((a[0], a[1], mid)), Vector((b[0], b[1], mid)), Vector((0, 0, centre_z))]
        n = (tri[1]-tri[0]).cross(tri[2]-tri[0]).normalized()
        s = Vector((n.x, n.y, 0)).dot(Vector((LIGHT.x, LIGHT.y, 0)))
        t = min(max(.5 + 1.1*s + (.16 if i % 2 else -.16), 0), 1)
        k = len(V); V += [tuple(v) for v in tri]
        c = mixc(lin(cols[0]), lin(cols[1]), t*2) if t < .5 else mixc(lin(cols[1]), lin(cols[2]), t*2-1)
        C += [c, c, mixc(c, lin(cols[2]), .3)]; F.append((k, k+1, k+2))
    link(V, F, vmat(rough=.14, glow=.34, metal=.35), smooth=False, cols=C)

def i_star():
    prism(star_pts(1.12, .55), .18, gold(), bev=.05, z=-.18)
    facet_star(0, .03, .45, (.98, .47), ('b86e00', 'ffbe1c', 'fff0a0'))
    loop(resample(star_pts(1.08, .53), 200), .0, .04, goldL())
    glint(-.2, .25, .7, .28)

def i_star0():
    prism(star_pts(1.12, .55), .18, mat('46507a', rough=.35, metal=.8, glow=.08), bev=.05, z=-.18)
    facet_star(0, .02, -.0 + .06, (.90, .43), ('080e20', '121c38', '26345c'))
    loop(resample(star_pts(1.02, .5), 200), .02, .06, mat('8a7a58', rough=.3, metal=1, glow=.05))

def i_coin():
    prism(ell(1, 1), .2, goldB(), bev=.07, z=-.14)
    ring(0, 0, .06, .88, .065, goldL())
    beads(ell(.74, .74), .08, 32, .032, goldL())
    prism(ell(.66, .66), .03, mat('e8a92c', rough=.22, metal=.85, glow=.22), bev=.01, z=.05)
    tulip(0, -.04, .07, .72, goldL(), d=.09, bev=.035)
    glint(-.62, .58, .4, .24)

def heart_pts(s):
    pts = []
    for i in range(200):
        t = i/200*TAU
        pts.append((16*sin(t)**3/15.5*s, (13*cos(t) - 5*cos(2*t) - 2*cos(3*t) - cos(4*t) + 2.6)/15.5*s))
    return pts

def i_heart():
    out = heart_pts(1.0)
    gemcut(out, [(.95, .05), (.75, .3), (.45, .45)], 14, RUBY, glow=.45, center=(0, .05))
    loop(out, .05, .09, gold())
    glint(-.48, .38, .75, .28)

def i_moves():
    for y in (1.0, -1.0):
        lathe([(.001, -.13), (.76, -.13), (.8, -.06), (.8, .06), (.76, .13), (.001, .13)], gold(), N=64).location.y = y
        ring(0, y, 0, .8, .03, goldL(), rot=(90, 0, 0))
    glass = mat('8fd4e0', rough=.05, coat=1, glow=.3)
    prof = [(.001, -.88), (.56, -.88), (.6, -.68), (.5, -.42), (.12, -.05), (.12, .05), (.5, .42), (.6, .68), (.56, .88), (.001, .88)]
    lathe(prof, glass, N=64)
    sand = mat('ffbc28', rough=.5, glow=.55)
    prism([(-.5, -.84), (.5, -.84), (.46, -.7), (.14, -.46), (0, -.4), (-.14, -.46), (-.46, -.7)], .05, sand, bev=.02, z=.58)
    prism([(-.38, .48), (.38, .48), (.06, .13), (-.06, .13)], .05, sand, bev=.02, z=.58)
    tube([(0, .12, .6), (0, -.42, .6)], .025, sand)
    for x in (-.68, .68):
        tube([(x, -.95, .1), (x, .95, .1)], .06, goldL())
        for y in (-.45, 0, .45): sphere((x, y, .1), .095 if y == 0 else .07, gold())

def chest_base():
    w = walnut(False, 1)
    box(0, -.42, -.45, 2.0, .92, .9, w, bev=.08)
    for x in (-.82, .82): box(x, -.42, -.43, .2, .96, .94, gold(), bev=.04)
    box(0, -.84, -.43, 2.08, .14, .94, gold(), bev=.05)
    for x in (-.82, .82):
        for y in (-.68, -.42, -.16): rivet(x, y, .53, .05)

def lock_plate(y):
    prism(smooth_closed(resample([(-.24, .2), (.24, .2), (.24, -.12), (0, -.34), (-.24, -.12)], 100), 3), .1, goldL(), bev=.04, z=.48).location.y = y
    sphere((0, y + .02, .6), (.065, .065, .04), dark()); box(0, y - .1, .57, .05, .16, .04, dark(), bev=.01)

def lid(y, z, rx):
    parts = []
    def half(r, x0, x1, m):
        rows = [[(x, r*sin(a)*.75, r*cos(a)) for a in (-pi/2 + pi*i/32 for i in range(33))] for x in (x0, x1)]
        parts.append(grid(rows, m))
    half(.5, -1.0, 1.0, walnut(False, 0))
    for x in (-.82, .82): half(.53, x-.1, x+.1, gold())
    parts.append(box(0, 0, .0, 2.08, .14, .52, gold(), bev=.04))
    return parts

def i_chest():
    chest_base()
    box(0, .04, -.45, 2.04, .1, .96, goldL(), bev=.03)
    for o in lid(0, 0, 0): o.location.y += .1; o.location.z += .0
    for o in bpy.context.collection.objects: pass
    lock_plate(-.02)
    glint(-.6, .35, .75, .22)

def i_chestopen():
    chest_base()
    box(0, .02, -.42, 1.86, .1, .8, mat('ffcf48', glow=1.3), bev=.02)
    # raised lid: inner face in burgundy
    box(0, .72, -.75, 2.0, .86, .16, walnut(False, 0), bev=.3)
    box(0, .68, -.6, 1.66, .6, .06, burg(), bev=.12)
    for x in (-.82, .82): box(x, .72, -.66, .2, .9, .2, gold(), bev=.04)
    box(0, 1.13, -.68, 1.9, .12, .18, gold(), bev=.05)
    rnd = random.Random(2)
    for i in range(34):
        x = rnd.uniform(-.78, .78); y = .06 + (1 - (x/.9)**2)*rnd.uniform(0, .3); z = rnd.uniform(-.25, .25)
        o = prism(ell(.17, .17, 40), .05, goldL() if i % 2 else gold(), bev=.02)
        place(o, (x, y, z), (rnd.uniform(-35, 35), rnd.uniform(-35, 35), 0))
    moved_cut(-.3, .34, ell(.17, .17), [(1, .2), (.55, .32)], 8, RUBY)
    moved_cut(.35, .28, ell(.15, .15), [(1, .22), (.55, .34)], 8, SAPH)
    lock_plate(-.2)
    for x, y, s in ((-.55, .72, .22), (.5, .85, .18), (.1, .5, .26)): glint(x, y, .7, s)

def i_gift():
    paper = mat('8c1e38', rough=.22, coat=.8, glow=.14)
    box(0, -.3, -.5, 1.7, 1.25, 1.0, paper, bev=.08)
    box(0, .4, -.55, 1.92, .36, 1.1, mat('a32846', rough=.2, coat=.8, glow=.16), bev=.08)
    box(0, -.3, -.48, .28, 1.27, 1.02, gold(), bev=.02)
    box(0, .4, -.53, .3, .38, 1.12, goldL(), bev=.02)
    for s in (-1, 1):
        pts = []
        for i in range(41):
            t = i/40*TAU
            u = (1 - cos(t))/2
            pts.append((s*(.66*u), .62 + .3*sin(t)*u + .28*u, .35))
        tube(pts, .085, goldL(), N=16)
        tube([(0, .62, .5), (s*.22, .4, .66), (s*.42, .02, .6)], lambda u: .075*(1 - .4*u), gold())
    sphere((0, .64, .45), (.17, .15, .14), gold())
    glint(-.62, .05, .7, .2)

def i_settings():
    pts = []
    for k in range(8):
        for da, r in ((-.27, .78), (-.17, 1.05), (.17, 1.05), (.27, .78)):
            a = k*TAU/8 + da; pts.append((r*cos(a), r*sin(a)))
    prism(resample(pts, 400), .3, goldB(), bev=.07, z=-.2)
    ring(0, 0, .1, .58, .07, goldL())
    prism(ell(.5, .5), .05, mat('1a2c54', rough=.2, glow=.15), bev=.02, z=.08)
    gemcut(ell(.3, .3), [(1, .13), (.7, .28), (.4, .36)], 8, SAPH, glow=.45)
    glint(-.55, .55, .4, .2)

def i_lock():
    arch = [(-.55, -.1, 0)] + [(.55*cos(a), .45 + .55*sin(a), 0) for a in (pi - pi*i/32 for i in range(33))] + [(.55, -.1, 0)]
    tube(arch, .15, mat('d6dae6', rough=.18, metal=1, glow=.05), N=28)
    prism(smooth_closed(resample([(-.86, .18), (.86, .18), (.86, -.7), (.55, -1.05), (-.55, -1.05), (-.86, -.7)], 200), 6), .4, goldB(), bev=.12, z=-.2)
    loop(resample([(-.68, .02), (.68, .02), (.68, -.64), (.45, -.88), (-.45, -.88), (-.68, -.64)], 200), .21, .034, goldL())
    sphere((0, -.32, .2), (.17, .17, .08), dark())
    prism([(-.06, -.38), (.06, -.38), (.12, -.68), (-.12, -.68)], .06, dark(), bev=.015, z=.18)
    glint(-.55, -.1, .5, .2)

def i_check():
    prism(ell(1, 1), .24, gold(), bev=.1, z=-.2)
    prism(ell(.82, .82), .12, mat('1f7a5a', rough=.1, coat=1, glow=.45), bev=.08, z=0)
    ring(0, 0, .09, .84, .045, goldL())
    tick = [(-.56, .02), (-.34, .24), (-.14, .04), (.36, .52), (.58, .30), (-.14, -.42)]
    prism(tick, .14, ivory(), bev=.05, z=.12)

def i_hammerwork():
    # crossed chisel-brush and hammer
    lathe([(.001, -1.35), (.13, -1.33), (.11, .25), (.001, .25)], walnut(True, 1), N=40)
    box(0, .42, -.12, .42, .34, .24, gold(), bev=.05)
    prism([(-.23, .58), (.23, .58), (.3, 1.14), (.14, 1.24), (-.02, 1.16), (-.16, 1.26), (-.3, 1.12)], .14, ivory(), bev=.05, z=-.07)
    for x in (-.14, 0, .14): tube([(x, .62, .08), (x*1.25, 1.1, .08)], .014, mat('b89868'))
    rot_all(-42)
    before = set(bpy.context.collection.objects)
    lathe([(.001, -1.35), (.15, -1.35), (.11, -1.1), (.11, .5), (.001, .5)], walnut(True, 0), N=40, z=.3)
    o = prism([(-.62, .5), (-.5, .9), (.3, .9), (.46, .8), (.76, .74), (.76, .62), (.3, .52)], .36, mat('c8ccd8', rough=.22, metal=1, glow=.06), bev=.07, z=.12)
    box(0, .7, .1, .3, .46, .42, gold(), bev=.06)
    ring(0, -.98, .3, .13, .035, gold(), rot=(90, 0, 0))
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(42), 4, 'Z')
    for ob in set(bpy.context.collection.objects) - before: ob.matrix_world = R @ ob.matrix_world

def i_map():
    paper = noisemat('parch', [(.3, 'e2cb96'), (.7, 'f6e8c2')], 2.2, rough=.6, coat=.1, glow=.14)
    paper2 = noisemat('parch2', [(.3, 'c9ae76'), (.7, 'ddc692')], 2.2, rough=.6, coat=.1, glow=.12)
    for i in range(3):
        x0 = -1.14 + i*.76; x1 = x0 + .76
        dy0 = .12 if i % 2 else -.02; dy1 = -.02 if i % 2 else .12
        prism([(x0, -.8 + dy0), (x1, -.8 + dy1), (x1, .76 + dy1), (x0, .76 + dy0)], .08, paper2 if i == 1 else paper, bev=.025)
    water = mat('2e7f86', rough=.3, glow=.3)
    tube([(x, .26*sin(x*2.6) - .18 - x*.22, .09) for x in (-1.08 + 2.16*i/40 for i in range(41))], .09, water)
    for i in range(9):
        t = i/8; sphere((-.82 + 1.3*t, -.62 + .72*t + .18*sin(t*pi*2), .1), (.045, .045, .03), burg())
    tube([(.5, .16, .12), (.5, .58, .45)], .035, goldD())
    sphere((.5, .68, .5), .26, mat('c0203c', rough=.08, coat=1, glow=.3))
    ring(.5, .68, .5, .26, .022, goldL())
    for x in (-1.16, 1.16):
        tube([(x, -.82, .05), (x, .82, .05)], .09, goldD())

def i_book():
    cover = mat('7a1830', rough=.3, coat=.6, glow=.14)
    box(.06, -.06, -.45, 1.62, 2.02, .12, cover, bev=.05)
    box(.08, -.04, -.33, 1.5, 1.9, .34, ivory(), bev=.04)
    box(-.04, .04, .0, 1.62, 2.02, .14, cover, bev=.06)
    box(-.78, .04, -.45, .2, 2.02, .6, cover, bev=.09)
    for y in (-.6, .68): box(-.78, y, -.45, .23, .12, .63, gold(), bev=.02)
    loop(resample([(-.5, -.78), (.56, -.78), (.56, .86), (-.5, .86)], 160), .15, .032, goldL())
    for x, sx in ((.77, 1), (-.71, -1)):
        for y, sy in ((1.05, 1), (-.97, -1)):
            prism([(x, y), (x - sx*.34, y), (x, y - sy*.34)], .06, gold(), bev=.02, z=.13)
    prism(ell(.36, .44, 80, .03, .04), .07, gold(), bev=.03, z=.13)
    tulip(.03, -.02, .2, .52, mat('8c1e38', glow=.2), d=.04, bev=.012)
    box(.3, -1.12, -.2, .2, .3, .04, teal(), bev=.01)

def i_trophy():
    g = goldL()
    lathe([(.001, -.05), (.14, -.02), (.4, .14), (.62, .45), (.7, .85), (.74, 1.12), (.68, 1.14), (.001, 1.02)], g, N=72)
    lathe([(.001, -.72), (.3, -.72), (.14, -.56), (.09, -.3), (.18, -.14), (.09, -.02), (.001, 0)], gold(), N=56)
    lathe([(.001, -1.16), (.56, -1.16), (.56, -.92), (.46, -.88), (.38, -.74), (.001, -.72)], walnut(False, 0), N=56)
    ring(0, -1.12, 0, .56, .04, gold(), rot=(90, 0, 0)); ring(0, 1.13, 0, .72, .045, gold(), rot=(90, 0, 0))
    for s in (-1, 1):
        tube([(s*.66, .92, 0), (s*1.02, .96, 0), (s*1.08, .66, 0), (s*.9, .36, 0), (s*.5, .24, 0)], .075, gold())
    gemcut(ell(.2, .2), [(1, .66), (.6, .78), (.3, .84)], 8, RUBY).location = (0, .56, .02)
    ring(0, .56, .68, .22, .035, gold())
    glint(-.38, .85, 1.0, .24)

# ================================================================ V2 elements (1 cell = 2 units)
def brass():  return mat('d7a548', rough=.26, metal=1, coat=.3, glow=.07)
def bronze(): return mat('b06c34', rough=.32, metal=1, coat=.3, glow=.07)
def steel():  return mat('cfd4de', rough=.2, metal=1, coat=.3, glow=.07)
def black():  return mat('14100e', rough=.5, coat=.1)

def sq(w, h, r=.1, cx=0, cy=0, n=160):
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(9):
            a = math.radians(a0 + i*11.25)
            pts.append((cx + sx*(w/2 - r) + r*cos(a), cy + sy*(h/2 - r) + r*sin(a)))
    return pts

def slab(cx, cy, z, w, h, d, m, r=.1, bev=.05): return prism(sq(w, h, r, cx, cy), d, m, bev=bev, z=z)
def cyl(cx, cy, z, r, d, m, bev=.04): return prism(ell(r, r, 96, cx, cy), d, m, bev=bev, z=z)
def bez(p0, p1, p2, p3, n=24):
    P = [Vector(p) for p in (p0, p1, p2, p3)]
    return [tuple(P[0]*(1-t)**3 + P[1]*3*t*(1-t)**2 + P[2]*3*t*t*(1-t) + P[3]*t**3) for t in (i/n for i in range(n+1))]

def safe(hp):
    iron_ = mat('454b5c', rough=.36, metal=1, coat=.3, glow=.02)
    door = mat('5a6276', rough=.3, metal=1, coat=.3, glow=.03)
    slab(0, 0, -.7, 3.92, 3.92, .6, iron_, .3, .18)
    loop(sq(3.6, 3.6, .24), -.08, .07, brass())
    open_ = hp == 1
    if open_:
        slab(.05, 0, -.12, 3.0, 3.0, .04, black(), .15, .01)
        slab(.95, 0, -.1, 1.0, 2.8, .05, mat('ffb830', glow=1.1, coat=0), .15, .01)
        rnd = random.Random(4)
        for i in range(26):
            cyl(rnd.uniform(.65, 1.3), rnd.uniform(-1.25, -.1), -.04 + i*.004, .2, .05, goldL() if i % 2 else gold(), .015)
        dx, w = -.55, 2.2
    else:
        dx, w = 0, 3.0
    slab(dx, 0, -.1, w, 3.0, .2, door, .2, .08)
    loop(sq(w - .3, 2.7, .16, dx), .12, .035, goldL() if hp == 3 else goldD())
    for y in (.85, -.85):
        tube([(dx - w/2 - .02, y - .3, .1), (dx - w/2 - .02, y + .3, .1)], .12, brass())
    for sx in (-1, 1):
        for sy in (-1, 1):
            if hp == 2 and (sx, sy) == (1, 1) or hp == 1 and sx == 1: continue
            p = [(sx*1.92, sy*1.92), (sx*1.1, sy*1.92), (sx*1.1, sy*1.62), (sx*1.62, sy*1.1), (sx*1.92, sy*1.1)]
            prism(p, .16, brass(), bev=.05, z=-.08)
            for a, b in ((1.72, 1.72), (1.32, 1.76), (1.76, 1.32)): rivet(sx*a, sy*b, .08, .085)
    # dial and handle
    y = .35
    cyl(dx, y, .08, .72, .14, brass(), .06); cyl(dx, y, .2, .52, .08, mat('f1e6cc', rough=.3, glow=.12), .02)
    for i in range(16):
        a = i/16*TAU + (.3 if hp < 3 else 0)
        tube([(dx + .37*cos(a), y + .37*sin(a), .29), (dx + .47*cos(a), y + .47*sin(a), .29)], .022, dark(), N=6)
    cyl(dx, y, .28, .2, .16, goldL(), .06)
    hy = -.78; base = -2.0 if open_ else 0
    for k in range(3):
        a = pi/2 + k*TAU/3 + base*.4
        tube([(dx, hy, .24), (dx + .55*cos(a), hy + .55*sin(a), .24)], .075, brass())
        sphere((dx + .58*cos(a), hy + .58*sin(a), .24), .12, goldL())
    sphere((dx, hy, .26), .2, brass())
    if hp < 3:
        crack([(dx - 1.3, 1.45), (dx - .75, .95), (dx - .95, .45), (dx - .55, -.1)], .14, .08, 3)
        crack([(1.0 if not open_ else .3, -1.4), (.65, -.8), (.9, -.45), (.45, -.15)], .14, .07, 7)
        for x, yy, s in ((dx + .95, 1.0, .34), (dx - .9, -1.0, .26)):
            sphere((x, yy, .08), (s*.8, s*.6, .02), mat('2c3040', rough=.5, metal=1))
            tube([(x + s*.8*cos(a), yy + s*.6*sin(a), .1) for a in (i*pi/12 for i in range(13, 23))], .018, steel(), N=6)
    if open_:
        crack([(dx + .4, 1.45), (dx + .1, .95), (dx + .55, .75)], .14, .08, 11)
        o = tube([(1.5, 1.9, .1), (1.85, 1.3, .2)], .09, brass())
    if hp == 3: glint(-1.2, 1.2, .5, .32)

def b_safe3(): safe(3)
def b_safe2(): safe(2)
def b_safe1(): safe(1)

def b_key():
    g = mat('e0aa50', rough=.22, metal=1, coat=.4, glow=.1)
    for x, y in ((0, .95), (-.4, .55), (.4, .55)):
        ring(x, y, 0, .33, .11, g)
    sphere((0, .62, 0), .2, goldL())
    tube([(0, .4, 0), (0, -1.15, 0)], .14, g)
    for y, r in ((.2, .25), (-.02, .2)): ring(0, y, 0, r - .06, .07, goldL(), rot=(90, 0, 0))
    prism([(0, -1.2), (.62, -1.2), (.62, -.96), (.38, -.96), (.38, -.84), (.56, -.84), (.56, -.62), (0, -.62)], .2, g, bev=.05, z=-.1)
    sphere((0, -1.24, 0), .15, goldL())
    rb = mat('b0203c', rough=.35, coat=.5, glow=.18)
    tube(bez((.1, .42, .14), (-.5, .1, .25), (-.75, -.1, .2), (-.66, -.65, .15)), .065, rb)
    tube(bez((.0, .42, .16), (-.25, 0, .3), (-.35, -.3, .25), (-.28, -.82, .2)), .065, rb)
    glint(-.45, .75, .5, .24)
    rot_all(-38)

def b_exit():
    prism([(-.95, -.96), (.95, -.96), (.78, -.5), (-.78, -.5)], .14, brass(), bev=.05, z=-.4)
    loop(resample([(-.82, -.9), (.82, -.9), (.7, -.57), (-.7, -.57)], 120), -.24, .025, goldL())
    cyl(0, -.66, -.27, .11, .04, black(), .01)
    prism([(-.05, -.68), (.05, -.68), (.1, -.88), (-.1, -.88)], .04, black(), bev=.008, z=-.27)
    for sx in (-1, 1):
        tube([(sx*.62, -.64, -.22), (sx*.46, -.8, -.22), (sx*.3, -.64, -.22)], .05, mat('35e0c0', glow=1.0))

def b_turn():
    cyl(0, 0, -.8, 1.94, .3, mat('8a5a2c', rough=.34, metal=1, coat=.3, glow=.04), .12)
    cyl(0, 0, -.55, 1.7, .08, mat('1d4a58', rough=.3, coat=.6, glow=.12), .03)
    for r, t, m in ((1.82, .07, goldL()), (1.62, .04, brass()), (.62, .04, brass())):
        ring(0, 0, -.44, r, t, m)
    for i in range(24):
        a = i/24*TAU; rivet(1.82*cos(a), 1.82*sin(a), -.38, .055)
    for k in range(4):
        a0 = k*pi/2 + .45
        pts = [(1.2*cos(a0 - a), 1.2*sin(a0 - a), -.42) for a in (i/16*1.0 for i in range(17))]
        tube(pts, .085, goldL())
        a1 = a0 - 1.0; e = Vector((cos(a1), sin(a1))); t = Vector((sin(a1), -cos(a1)))
        prism([tuple(v) for v in (e*1.48, e*1.2 + t*.4, e*.92)], .1, goldL(), bev=.03, z=-.47)
    for x, y in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        tube([(x*.62, y*.62, -.45), (x*1.6, y*1.6, -.45)], .025, brass())
    cyl(0, 0, -.5, .3, .14, brass(), .06); sphere((0, 0, -.32), (.16, .16, .1), goldL())

def b_cabinet():
    slab(0, 0, -.9, 3.96, 3.96, .4, walnut(False, 2), .2, .1)
    for sx in (-1, 1):
        slab(sx*1.82, 0, -.55, .3, 3.94, .4, walnut(True, 1), .08, .08)
        slab(0, sx*1.82, -.55, 3.4, .3, .4, walnut(False, 1), .08, .08)
    velvet = mat('1f5560', rough=.75, coat=0, glow=.3)
    for x in (-.84, .84):
        for y in (-.84, .84):
            slab(x, y, -.5, 1.5, 1.5, .04, velvet, .12, .01)
            sphere((x, y - .02, -.5), (.55, .55, .04), mat('58a0a0', rough=.9, coat=0, glow=.55))
            loop(sq(1.5, 1.5, .14, x, y), -.4, .045, brass())
            tube([(x - .6, y - .5, -.38), (x + .6, y - .5, -.38)], .04, goldL())
    slab(0, 0, -.45, .14, 3.4, .3, brass(), .05, .04); slab(0, 0, -.44, 3.4, .14, .3, brass(), .05, .04)
    for sx in (-1, 1):
        for sy in (-1, 1): rivet(sx*1.82, sy*1.82, -.1, .11)
    cyl(0, 0, -.2, .2, .12, goldL(), .05)

def profile_lathe(ctrl, m, N=64):
    return lathe(ctrl, m, N=N)

def b_cab0():
    r = mat('f02a28', rough=.14, coat=.6, glow=.36)
    lathe([(.001, -1), (.4, -1), (.34, -.86), (.68, -.4), (.66, -.05), (.3, .35), (.22, .6), (.42, .96), (.34, 1.0), (.001, .9)], r)
    for y, rr in ((-.9, .39), (.45, .26), (.97, .4), (-.22, .7)): ring(0, y, 0, rr, .045, goldL(), rot=(90, 0, 0))
    glint(-.3, -.15, .9, .2)

def b_cab1():
    b = mat('1e8cff', rough=.14, coat=.6, glow=.36)
    lathe([(.001, -.75), (.45, -.75), (.4, -.64), (.8, -.3), (.82, .05), (.55, .4), (.001, .45)], b)
    lathe([(.001, .38), (.44, .4), (.3, .6), (.001, .64)], b); sphere((0, .72, 0), .13, goldL())
    for y, rr in ((-.72, .44), (.42, .5)): ring(0, y, 0, rr, .05, goldL(), rot=(90, 0, 0))
    tube(bez((.65, -.3, 0), (1.15, -.2, 0), (.85, .25, 0), (1.3, .45, 0)), lambda u: .17 - .08*u, b)
    tube(bez((-.65, .28, 0), (-1.35, .5, 0), (-1.35, -.55, 0), (-.68, -.42, 0)), .085, goldL())
    glint(-.35, .05, 1.0, .2)

def b_cab2():
    g = mat('10b850', rough=.1, coat=1, glow=.35)
    lathe([(.001, .15), (.92, .15), (.84, .45), (.55, .8), (.2, .94), (.001, .96)], g)
    ring(0, .15, 0, .91, .05, goldL(), rot=(90, 0, 0)); sphere((0, 1.02, 0), .1, goldL())
    lathe([(.001, -.95), (.55, -.95), (.5, -.8), (.2, -.66), (.11, -.45), (.2, -.25), (.09, -.05), (.09, .15), (.001, .15)], brass())
    sphere((0, .02, .1), (.3, .12, .2), mat('fff0a0', glow=2.0, coat=0))
    glint(-.4, .55, .9, .2)

def b_cab3():
    y = mat('ffc400', rough=.25, coat=.8, glow=.35)
    slab(0, -.82, -.3, 1.7, .26, .6, y, .08, .06)
    prism([(-.7, -.72), (.7, -.72)] + [(.7*cos(a), .2 + .7*sin(a)) for a in (pi*i/24 for i in range(25))], .45, y, bev=.1, z=-.25)
    cyl(0, .15, .2, .5, .06, ivory(), .02); ring(0, .15, .27, .52, .05, goldD())
    for a, l in ((1.9, .34), (.45, .26)): tube([(0, .15, .3), (l*cos(a), .15 + l*sin(a), .3)], .045, dark())
    sphere((0, 1.0, 0), .12, goldD())
    for x in (-.65, .65): sphere((x, -1.0, 0), .12, goldD())

def b_cab4():
    v = mat('c030f0', rough=.08, coat=1, glow=.3)
    gemcut(smooth_closed(resample([(-.3, .15), (.3, .15), (.72, -.4), (.55, -1.0), (-.55, -1.0), (-.72, -.4)], 100), 4), [(1, 0), (.75, .25), (.4, .4)], 10, AMET, glow=.45, center=(0, -.42))
    slab(0, .25, -.1, .34, .22, .3, goldL(), .05, .04)
    sphere((0, .65, 0), (.34, .32, .28), v); sphere((0, 1.02, 0), .09, goldL())
    ring(0, .4, 0, .2, .045, goldL(), rot=(90, 0, 0))
    glint(-.3, -.35, .6, .2)

def b_cab5():
    w = mat('f6f4ee', rough=.1, coat=1, glow=.3)
    lathe([(.001, -.55), (.38, -.55), (.42, -.45), (.66, -.1), (.76, .55), (.68, .57), (.001, .5)], w)
    ring(0, .56, 0, .72, .045, goldL(), rot=(90, 0, 0)); ring(0, -.02, 0, .68, .025, goldL(), rot=(90, 0, 0))
    tube(bez((.68, .35, 0), (1.3, .5, 0), (1.2, -.3, 0), (.55, -.25, 0)), .085, w)
    lathe([(.001, -.82), (.7, -.8), (1.0, -.62), (.95, -.58), (.66, -.68), (.001, -.66)], w)
    ring(0, -.6, 0, .98, .035, goldL(), rot=(90, 0, 0))

def b_clock():
    loop(ell(.86, .86, 140, 0, -.04), 0, .085, brass())
    loop(ell(.78, .78, 140, 0, -.04), .06, .024, goldL())
    for i in range(12):
        a = i/12*TAU; sphere((.86*cos(a), -.04 + .86*sin(a), .09), .032, dark(), seg=12)
    for s in (-1, 1):
        x, y = s*.6, .66
        o = lathe([(.001, -.02), (.3, -.02), (.28, .1), (.18, .23), (.001, .27)], goldL(), N=48)
        o.location = (x, y, .1); o.rotation_euler.z = -s*.75
        sphere((s*.79, .87, .1), .065, brass())
    tube([(0, .8, .05), (0, .93, .1)], .035, goldD()); sphere((0, .93, .1), .09, steel())
    slab(0, -.72, .06, .82, .48, .1, brass(), .16, .04)
    slab(0, -.72, .15, .66, .34, .04, mat('fbf3e0', rough=.4, glow=.3), .1, .01)

def shell_fan(cy, sy, z, h, R=.96, m=None, ribs=9, cup=False, rimm=None):
    """scallop valve: hinge at (0,cy), fan opening toward sy."""
    rows = []; N = 90
    for k in range(17):
        u = k/16; row = []
        for i in range(N + 1):
            t = -1 + 2*i/N; a = t*1.22
            sc = 1 + .05*abs(cos(t*ribs*pi/2))
            r = .1 + u*R*1.42*sc*(1 - .2*t*t)
            x = r*sin(a)*.83; y = cy + sy*r*cos(a)
            zz = z + (h*(u*u if cup else sin(min(u*1.08, 1)*pi*.62))) + .055*abs(cos(t*ribs*pi/2))*u*(1 if not cup else .5)
            row.append((x, y, zz))
        rows.append(row)
    grid(rows, m, close=False)
    tube(rows[-1], .055, rimm or brass(), N=8)
    if not cup:
        for i in range(ribs + 1):
            tube([rows[k][int(i/ribs*N)] for k in range(1, 17)], .018, rimm or brass(), N=6)

def oyster(open_):
    out = mat('8c6f86', rough=.3, coat=.8, glow=.1, metal=.4)
    nac = mat('ffc4d4', rough=.15, coat=1, glow=.35)
    if not open_:
        cyl(0, 0, -.8, .93, .1, black(), .04)
        shell_fan(-.72, 1, -.4, .5, R=1.1, m=out)
        for s in (-1, 1): prism([(0, -.9), (s*.45, -.82), (s*.3, -.58), (0, -.64)], .14, mat('6e556a', rough=.3, metal=.4, glow=.08), bev=.04, z=-.2)
        sphere((0, -.76, .05), .12, brass())
    else:
        shell_fan(-.12, 1, -.55, .25, R=.74, m=mat('e090a8', rough=.2, coat=1, glow=.25), rimm=goldL())
        shell_fan(.02, -1, -.5, .38, R=.68, m=nac, cup=True, rimm=goldL())
        sphere((0, -.42, .02), .38, mat('ffffff', rough=.08, coat=1, glow=.55))
        sphere((0, .0, -.2), .13, brass())
        glint(-.16, -.28, .6, .24)

def b_oysterc(): oyster(False)
def b_oystero(): oyster(True)

def flame(x, y, z, s):
    for col, k, dz, g in (('ff7a10', 1.0, 0, 1.4), ('ffd040', .68, .06, 2.0), ('fffbe0', .36, .11, 3.0)):
        pts = bez((0, -.3*k, 0), (.42*k, -.22*k, 0), (.18*k, .15*k, 0), (0, .62*k, 0), 16) + bez((0, .62*k, 0), (-.18*k, .15*k, 0), (-.42*k, -.22*k, 0), (0, -.3*k, 0), 16)[1:-1]
        prism([(x + px*s, y + py*s) for px, py, _ in pts], .04, mat(col, glow=g, coat=0), bev=.01, z=z + dz*s)

def crystal(x, y, z, s):
    gemcut(smooth_closed([(0, s*1.6), (s*.7, 0), (0, -s), (-s*.7, 0)], 0), [(1, z), (.45, z + s*.7)], 4, ('6f90c0', 'cfe4ff', 'ffffff', 'ffffff'), glow=.75, center=(0, 0)).location = (x, y, 0)

def swag(a, b, sag, z, n, r=.05):
    for i in range(n + 1):
        t = i/n
        sphere((a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t - sag*4*t*(1-t), z), r, mat('dcecff', rough=.05, coat=1, glow=.7), seg=12)

def chandelier(state):
    """3x3 showpiece: state 3 full, 2 damaged, 1 barely hanging."""
    rnd = random.Random(8)
    # ceiling rose medallion
    cyl(0, 0, -1.6, 2.93, .2, mat('101c3c', rough=.45, coat=.4, glow=.12), .08)
    for r, t, m in ((2.88, .09, brass()), (2.66, .03, goldD()), (1.5, .025, goldD())):
        ring(0, 0, -1.36, r, t, m)
    for i in range(32):
        a = i/32*TAU
        sphere((2.77*cos(a), 2.77*sin(a), -1.3), .055, goldL(), seg=12)
    for i in range(16):
        a = i/16*TAU
        tube([(1.55*cos(a), 1.55*sin(a), -1.38), (2.55*cos(a), 2.55*sin(a), -1.38)], lambda u: .05*(1-u) + .008, goldD(), N=8)
    if state < 3:
        crack([(-2.5, 1.2), (-1.7, .9), (-1.55, .2), (-.9, -.1)], -1.3, .1, 2)
        crack([(1.2, 2.5), (1.0, 1.7), (1.6, 1.2)], -1.3, .09, 5)
    if state == 1:
        crack([(2.6, -.8), (1.7, -.9), (1.4, -1.8), (.5, -2.3)], -1.3, .12, 9)
        crack([(-1.0, -2.5), (-1.1, -1.6), (-1.9, -1.3)], -1.3, .1, 12)
    g = mat('f0bc58', rough=.18, metal=1, coat=.4, glow=.09) if state > 1 else mat('b88a44', rough=.35, metal=1, glow=.04)
    before = set(bpy.context.collection.objects)
    lathe([(.001, -1.55), (.16, -1.5), (.34, -1.25), (.14, -1.0), (.2, -.8), (.55, -.62), (.6, -.45), (.2, -.28), (.13, .15), (.34, .45), (.4, .7), (.15, .95), (.12, 1.35), (.3, 1.55), (.001, 1.62)], g)
    for y, r in ((-.45, .62), (.7, .42), (1.55, .3), (-1.25, .34)): ring(0, y, 0, r, .05, goldL(), rot=(90, 0, 0))
    broken = {3: (), 2: ((-1, 1), (1, 0)), 1: ((-1, 1), (1, 0), (1, 1), (-1, 0))}[state]
    lit = {3: 8, 2: 4, 1: 1}[state]; n = 0
    # (tier, x end, y end, z)
    arms = [(0, 2.35, -.25, .1), (0, 1.45, -.72, .7), (1, 1.6, 1.0, .0), (1, .85, .72, .55)]
    for tier, ex, ey, ez in arms:
        for s in (-1, 1):
            y0 = -.5 if tier == 0 else .65
            idx = 0 if ex > 1.5 or (tier == 1 and ex > 1) else 1
            broke = (s, tier) in broken and idx == 0
            end = (s*ex, ey, ez)
            path = bez((s*.2, y0, ez*.3), (s*ex*.45, y0 - .85, ez*.7), (s*ex*1.08, ey - .95, ez), end)
            if broke:
                path = path[:15]
                tube(path, .085, g); sphere(path[-1], .1, black())
                continue
            tube(path, .085, g)
            tube(bez((s*.3, y0 + .1, 0), (s*ex*.5, y0 + .55, .1), (s*ex*.75, y0 + .15, .2), (s*ex*.55, y0 - .25, ez*.6)), .04, goldL())
            x, y, z = end
            lathe([(.001, 0), (.28, .08), (.3, .15), (.001, .13)], goldL(), N=32, x=x, z=z).location.y = y
            candle = mat('fff4dc', rough=.4, glow=.35)
            tube([(x, y + .1, z), (x, y + .52, z)], .085, candle)
            n += 1
            if (state == 3 or (state == 2 and n % 2) or (state == 1 and n == 6)):
                flame(x, y + .8, z + .1, .55)
            else:
                tube([(x, y + .6, z), (x + .02, y + .72, z)], .02, black())
            if state == 3 or rnd.random() < (.7 if state == 2 else .25):
                tube([(x, y - .02, z + .1), (x, y - .25, z + .1)], .012, goldL()); crystal(x, y - .42, z + .1, .12)
    pts = [(-2.35, -.25), (-1.45, -.72), (0, -1.0), (1.45, -.72), (2.35, -.25)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        if state == 3 or (state == 2 and i % 2 == 0):
            swag(a, b, .4, .75, 14, .062)
            swag(a, b, .68, .7, 18, .045)
    if state > 1:
        for s in (-1, 1): swag((s*1.6, 1.0), (s*.12, 1.6), .25, .4, 12)
    for x, y in ((-.9, -1.2), (.9, -1.2), (-.42, -1.45), (.42, -1.45), (-1.9, -.85), (1.9, -.85)):
        if state == 3 or (state == 2 and x < .5): crystal(x, y - .1, .7, .15 if abs(x) < 1 else .12)
    if state > 1:
        sphere((0, -1.95, .1), .36, mat('cfe4ff', rough=.03, coat=1, glow=.55, metal=.35), seg=48)
        ring(0, -1.62, .1, .16, .05, goldL(), rot=(90, 0, 0))
        crystal(0, -2.45, .2, .13)
    body = set(bpy.context.collection.objects) - before
    # chain and crown
    before = set(bpy.context.collection.objects)
    top = 2.6 if state > 1 else 2.75
    for i, y in enumerate((1.75, 2.02, 2.29, 2.56)):
        if state == 1 and y in (2.02, 2.29): continue
        o = loop(ell(.12, .19, 32), 0, .045, g); place(o, (0, y, 0), (0, 0 if i % 2 else 70, 0))
    lathe([(.001, 2.66), (.5, 2.66), (.3, 2.8), (.001, 2.86)], g)
    if state < 3:
        for p in ((-2.2, -2.0), (1.8, -1.9), (.9, -2.4), (-1.2, -2.4), (2.3, -1.3))[:3 if state == 2 else 5]:
            crystal(p[0], p[1], -1.1, .13)
    if state == 1:
        tube(bez((0, 2.66, 0), (.4, 2.2, .3), (-.1, 2.0, .3), (.45, 1.55, .3)), .025, black())
        sphere((-.9, -2.25, -1.0), .34, mat('8fa4c8', rough=.1, coat=1, glow=.3, metal=.3))
        crack([(-1.1, -2.05), (-.9, -2.25), (-.75, -2.5)], -.62, .045, 3)
        bpy.context.view_layer.update()
        M = Matrix.Translation((0, 1.6, 0)) @ Matrix.Rotation(math.radians(19), 4, 'Z') @ Matrix.Translation((0, -1.75, 0))
        for o in body: o.matrix_world = M @ o.matrix_world
    else:
        glint(-1.55, 1.75, 1.0, .4); glint(.55, -1.75, 1.2, .28)
        if state == 3: glint(1.9, .75, 1.0, .3); glint(-.3, .3, 1.0, .2)

def b_chand3(): chandelier(3)
def b_chand2(): chandelier(2)
def b_chand1(): chandelier(1)

# ---------------------------------------------------------------- V4 elements
def plate(col, col2, glow=.1):
    slab(0, 0, -.9, 1.94, 1.94, .2, mat(col, rough=.4, coat=.4, glow=glow), .22, .06)
    loop(sq(1.78, 1.78, .18), -.68, .03, mat(col2, rough=.25, metal=1, glow=.08))

def candlestick(lit):
    plate('a05a14' if lit else '1c2236', 'ffd070' if lit else '7a7460', .45 if lit else .08)
    g = brass() if lit else mat('8a7448', rough=.4, metal=1)
    lathe([(.001, -.84), (.55, -.84), (.5, -.7), (.2, -.62), (.11, -.45), (.2, -.3), (.1, -.14), (.34, -.04), (.36, .04), (.001, .02)], g)
    tube([(0, 0, 0), (0, .34, 0)], .17, mat('fff4dc' if lit else 'b8b4a8', rough=.4, glow=.4 if lit else .08))
    if lit:
        for k in range(8):
            a = k*TAU/8
            tube([(.34*cos(a), .56 + .3*sin(a), -.5), (.5*cos(a), .56 + .42*sin(a), -.5)], .03, mat('ffe080', glow=1.2, coat=0), N=8)
        flame(0, .6, .15, .46)
    else:
        tube([(0, .46, .1), (.04, .62, .12)], .03, black())

def b_candle0(): candlestick(False)
def b_candle1(): candlestick(True)

def b_veil():
    velvet = mat('5a3c2c', rough=.7, coat=.15, glow=.16)
    N = 90; rows = []
    for j in range(N + 1):
        v = -1 + 2*j/N; row = []
        for i in range(N + 1):
            u = -1 + 2*i/N
            k = max(abs(u), abs(v)); rr = (abs(u)**6 + abs(v)**6) ** (1/6)
            s = k/rr if rr else 1
            wav = 1 + .03*sin(atan2(v, u)*12)*k**4
            z = .5*max(0, 1 - (u*u + v*v)*.55) + .055*sin(u*7 + v*3.2)*(.4 + .6*abs(u)) + .025*sin(v*9 - u*5)
            row.append((u*s*.95*wav, v*s*.95*wav, z - .5))
        rows.append(row)
    grid(rows, velvet, close=False)
    edge = [rows[0][i] for i in range(N+1)] + [rows[j][N] for j in range(1, N+1)] + [rows[N][i] for i in range(N-1, -1, -1)] + [rows[j][0] for j in range(N-1, 0, -1)]
    tube([(x, y, z + .03) for x, y, z in edge], .05, brass(), N=8, closed=True)
    ring(0, 0, .12, .28, .06, goldL())
    sphere((0, 0, .05), (.17, .17, .1), goldL())
    for s in (-1, 1):
        tube([(0, -.12, .16), (s*.2, -.5, .14)], .035, brass()); sphere((s*.22, -.58, .14), (.09, .13, .08), goldL())

def b_valve():
    plate('20303c', '8a7448', .12)
    pipe = mat('7a6a50', rough=.35, metal=1, glow=.04)
    tube([(-.82, -.45, -.5), (.82, -.45, -.5)], .2, pipe)
    for x in (-.72, .72): ring(x, -.45, -.5, .23, .07, brass(), rot=(0, 90, 0))
    tube([(0, -.45, -.5), (0, .08, -.1)], .17, pipe)
    red = mat('c8481c', rough=.25, coat=.8, glow=.22)
    loop(ell(.66, .66, 96, 0, .1), .1, .12, red)
    for k in range(5):
        a = pi/2 + k*TAU/5
        tube([(0, .1, .14), (.66*cos(a), .1 + .66*sin(a), .1)], .065, red)
    cyl(0, .1, .06, .2, .18, goldL(), .07)

def portal(entry):
    stone = noisemat('stone_p', [(.3, '8d8270'), (.7, 'b4a892')], 3, rough=.6, coat=.15, glow=.1)
    col = '25e0d0' if entry else 'ffac28'
    s = -1 if entry else 1
    # arch lip at the bottom (entry) or top (exit)
    pts = [(.9*cos(a), s*(.52 + .42*sin(a))) for a in (pi*i/30 for i in range(31))]
    for i in range(0, 30, 5):
        a, b = pts[i], pts[i+5]
        tube([(a[0], a[1], -.4), (b[0], b[1], -.4)], .11, stone, N=10)
    tube([(x*.82, y - s*.1, -.45) for x, y in pts], .06, mat(col, glow=1.6), N=10)
    tube([(-.78, s*.42, -.45), (.78, s*.42, -.45)], .045, mat(col, glow=1.0), N=8)
    y = s*.7
    tube([(-.2, y + .1, -.2), (0, y - .1, -.2), (.2, y + .1, -.2)], .06, goldL())

def b_portala(): portal(True)
def b_portalb(): portal(False)

def b_piano():
    w, w2 = walnut(False, 0), walnut(False, 1)
    slab(0, 0, -1.2, 5.92, 3.92, .5, walnut(False, 2), .25, .12)
    slab(0, 1.72, -.75, 5.86, .34, .5, w2, .1, .1)
    for s in (-1, 1):
        slab(s*2.68, -.05, -.75, .5, 3.6, .55, walnut(True, 1), .12, .12)
        slab(s*2.68, -1.72, -.4, .62, .4, .4, w2, .1, .1)
        x = s*2.05
        tube(bez((s*2.55, .5, -.1), (s*2.3, .1, .1), (x, .2, .1), (x, .55, .1)), .055, brass())
        tube([(x, .55, .1), (x, 1.0, .1)], .08, mat('fff4dc', glow=.35)); flame(x, 1.24, .15, .42)
    slab(0, .62, -.72, 3.3, 1.85, .14, w, .12, .06)
    loop(sq(3.1, 1.65, .1, 0, .62), -.54, .035, brass())
    slab(0, .6, -.56, 2.7, 1.3, .05, mat('efe2c2', rough=.6, glow=.16), .06, .01)
    for y in (.98, .82, .66, .4, .24, .08):
        tube([(-1.2, y, -.5), (1.2, y, -.5)], .009, dark(), N=4)
    tube([(-1.55, -.33, -.45), (1.55, -.33, -.45)], .06, goldL())
    slab(0, -.98, -.65, 4.95, 1.02, .34, black(), .06, .04)
    n = 18; kw = 4.8/n
    for i in range(n):
        slab(-2.4 + kw*(i + .5), -1.0, -.35, kw - .035, .9, .1, mat('f6f0e0', rough=.2, glow=.18), .03, .02)
    for i in range(n - 1):
        if i % 7 not in (2, 6):
            slab(-2.4 + kw*(i + 1), -.8, -.22, kw*.56, .52, .14, black(), .03, .03)
    slab(0, -1.6, -.55, 5.0, .24, .4, w2, .08, .07)
    cyl(0, 1.72, -.3, .14, .1, goldL(), .04)
    for s in (-1, 1): tube(bez((s*.25, 1.72, -.22), (s*.8, 1.9, -.22), (s*1.1, 1.55, -.22), (s*1.6, 1.72, -.22)), .035, goldL())

def b_samovar():
    plate('17364a', '8a7448', .14)
    g = mat('f0b850', rough=.18, metal=1, coat=.4, glow=.09)
    lathe([(.001, -.86), (.4, -.86), (.36, -.76), (.16, -.66), (.2, -.56), (.48, -.45), (.56, -.1), (.52, .24), (.36, .36), (.42, .42), (.2, .5), (.16, .62), (.001, .66)], g)
    for y, r in ((-.45, .49), (.3, .46)): ring(0, y, 0, r, .035, goldL(), rot=(90, 0, 0))
    for s in (-1, 1):
        tube(bez((s*.5, .18, 0), (s*.98, .25, 0), (s*.95, -.28, 0), (s*.52, -.25, 0)), .06, g)
        sphere((s*.83, -.02, .02), .09, walnut(False, 0))
    tube(bez((0, -.3, .5), (0, -.32, .75), (0, -.36, .75), (0, -.55, .75)), .065, g)
    tube([(-.14, -.2, .72), (.14, -.2, .72)], .04, goldL())
    lathe([(.001, .66), (.22, .68), (.26, .82), (.16, .9), (.001, .9)], mat('f6f2e8', rough=.1, glow=.25)); sphere((0, .93, 0), .06, goldL())
    glint(-.28, .12, .8, .2)

def carpet_mat(c, g=.14): return mat(c, rough=.8, coat=0, glow=g)

def b_carpetroll():
    red = carpet_mat('9c1c34', .18)
    o = lathe([(.001, -.9), (.56, -.9), (.6, -.86), (.6, .66), (.56, .7), (.001, .7)], red, N=72)
    o.location.y = .02
    for y in (-.66, .46):
        ring(0, y, 0, .61, .06, brass(), rot=(90, 0, 0))
    for y in (-.36, -.1, .16):
        sphere((0, y, .6), (.12, .12, .03), goldL()) 
    # top end showing the spiral
    cyl_top = lathe([(.001, .7), (.56, .7), (.001, .74)], carpet_mat('e8d4a8'), N=72)
    pts = []
    for i in range(141):
        a = i/140*TAU*3; r = .52*(1 - i/165)
        pts.append((r*cos(a), .77, r*sin(a)))
    tube(pts, .04, carpet_mat('8c1830', .2), N=8)
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(32), 4, 'X')
    for ob in list(bpy.context.collection.objects): ob.matrix_world = R @ ob.matrix_world

def b_cat():
    before = set(bpy.context.collection.objects)
    m = vmat(rough=.6, glow=.14, coat=.05, spec=.2)
    def ball(loc, s, rot=(0, 0, 0)): return sphere(loc, s, m, rot)
    parts = [ball((0, -.38, 0), (.55, .55, .42)), ball((0, -.02, .08), (.4, .5, .34)),
             ball((-.34, -.62, .14), (.3, .32, .3)), ball((.34, -.62, .14), (.3, .32, .3)),
             ball((0, .5, .22), (.44, .38, .36)), ball((-.15, .4, .48), (.18, .14, .14)), ball((.15, .4, .48), (.18, .14, .14))]
    for s in (-1, 1):
        parts.append(tube([(s*.15, -.15, .3), (s*.16, -.82, .42)], .125, m))
        parts.append(ball((s*.17, -.87, .46), (.16, .11, .18)))
        parts.append(prism(smooth_closed(resample([(s*.1, .74), (s*.45, .58), (s*.43, 1.04)], 60), 2), .14, m, bev=.04, z=.12))
    parts.append(tube(bez((.4, -.72, 0), (1.05, -.95, .2), (.6, -1.08, .65), (-.25, -.92, .66)), lambda u: .14 - .05*u, m))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    V = []; F = []
    for o in set(bpy.context.collection.objects) - before:
        ev = o.evaluated_get(dg); me = ev.to_mesh(); k = len(V)
        V += [tuple(ev.matrix_world @ v.co) for v in me.vertices]
        F += [tuple(k + i for i in p.vertices) for p in me.polygons]
        ev.to_mesh_clear()
    for o in set(bpy.context.collection.objects) - before: bpy.data.objects.remove(o)
    o = link(V, F, m)
    md = o.modifiers.new('r', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = .03; md.use_smooth_shade = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    base, darkc, light = lin('858a94'), lin('34363f'), lin('e6e2da')
    a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices):
        x, y, z = v.co
        w = noise.noise(Vector((x*5, y*5, z*5)))
        c = mixc(base, darkc, (sin((y + .16*abs(x)*2 + w*.12)*21) - .35)*2.2 if (abs(x) > .2 or y < -.9) and y < .3 else 0)
        if y > .6: c = mixc(base, darkc, (sin(x*24 + w) - .3)*2*(abs(x) < .24))
        chest = 1 - ((x/.3)**2 + ((y + .05)/.42)**2)
        muzzle = 1 - ((x/.3)**2 + ((y - .38)/.17)**2)
        c = mixc(c, light, max(chest, muzzle)*2.4 if z > .2 else 0)
        if y < -.8 and z > .4 and abs(x) < .34: c = light
        a.data[i].color = mixc(c, darkc, max(0, -w)*.25)
    for s in (-1, 1):
        sphere((s*.17, .55, .55), (.085, .075, .05), mat('c8d83c', rough=.05, coat=1, glow=.55))
        sphere((s*.17, .55, .598), (.022, .062, .015), black())
        sphere((s*.19, .575, .615), .016, mat('ffffff', glow=2))
        prism([(s*.21, .75), (s*.37, .66), (s*.37, .9)], .04, mat('c88890', rough=.6, glow=.2), bev=.012, z=.24)
        for dy in (.04, -.02, -.08):
            tube(bez((s*.13, .4, .62), (s*.3, .42 + dy, .64), (s*.45, .4 + dy, .58), (s*.62, .35 + dy*1.8, .5)), .006, mat('f4f2ea', glow=.6), N=5)
    prism([(-.06, .47), (.06, .47), (0, .4)], .05, mat('b8606c', rough=.3, glow=.2), bev=.015, z=.6)
    tube([(0, .4, .63), (0, .36, .62), (-.07, .32, .6)], .01, black(), N=5); tube([(0, .36, .62), (.07, .32, .6)], .01, black(), N=5)
    loop(ell(.3, .1, 48, 0, .2), .34, .035, mat('8c1e38', glow=.2)); sphere((0, .08, .46), .075, goldL())

def tower(state):
    """3x4 boss: 6 x 8 units. Enamel window at x=0, y=-.96 (50%, 62% from the top)."""
    rnd = random.Random(3)
    stone = [noisemat('tw%d' % i, [(.3, a), (.7, b)], 2.5, rough=.65, coat=.1, glow=.1) for i, (a, b) in enumerate((('a8977a', 'cbb999'), ('968468', 'b8a587'), ('b5a68c', 'd8c9aa')))]
    mortar = mat('5c5040', rough=.9, coat=0, glow=.06)
    slab(0, -.75, -1.3, 4.6, 6.3, .3, mortar, .08, .03)
    def blocks(x0, x1, y0, y1, h=.42, w=.8, z=-1.05):
        r = 0; y = y0
        while y < y1 - .05:
            x = x0; first = True
            while x < x1 - .05:
                ww = min(w*(.5 if first and r % 2 else 1), x1 - x)
                if not (state == 1 and rnd.random() < .05 or state == 2 and rnd.random() < .018):
                    slab(x + ww/2, y + h/2, z + rnd.uniform(-.03, .05), ww - .04, min(h, y1 - y) - .04, .22, rnd.choice(stone), .04, .05)
                x += ww; first = False
            y += h; r += 1
    blocks(-2.3, 2.3, -3.6, 2.4)
    for s in (-1, 1): blocks(s*2.3 - .4, s*2.3 + .4, -3.6, 2.4, .5, .8, -.85)
    for y, w in ((2.45, 5.6), (.2, 5.3), (-2.15, 5.3), (-3.75, 5.9)):
        slab(0, y, -.8, w, .28, .4, stone[2], .08, .08)
    # merlons
    for x in (-2.45, -1.65, 1.65, 2.45): slab(x, 2.82, -.85, .48, .5, .35, stone[0], .06, .06)
    # roof
    roof = mat('2c5a68', rough=.35, metal=.6, coat=.4, glow=.1) if state > 1 else mat('4a7078', rough=.55, metal=.4, glow=.14)
    before = set(bpy.context.collection.objects)
    prism([(-1.45, 2.56), (1.45, 2.56), (.75, 2.95), (.12, 3.62), (-.12, 3.62), (-.75, 2.95)], .4, roof, bev=.07, z=-.75)
    for x in (-1.45, -.7, 0, .7, 1.45): tube([(x, 2.62, -.3), (x*.08, 3.6, -.3)], .03, brass(), N=8)
    tube([(0, 3.55, -.4), (0, 3.93, -.4)], .045, brass()); sphere((0, 3.64, -.4), .12, goldL())
    prism([(0, 3.93), (.85, 3.8), (.62, 3.72), (.85, 3.6), (0, 3.62)], .05, mat('8c1e38', glow=.25), bev=.015, z=-.4)
    if state == 1:
        bpy.context.view_layer.update()
        M = Matrix.Translation((-.4, -.1, 0)) @ Matrix.Translation((0, 2.6, 0)) @ Matrix.Rotation(math.radians(14), 4, 'Z') @ Matrix.Translation((0, -2.6, 0))
        for o in set(bpy.context.collection.objects) - before: o.matrix_world = M @ o.matrix_world
    # clock face
    cy = 1.3
    cyl(0, cy, -.8, 1.1, .35, brass(), .12); ring(0, cy, -.42, .96, .07, goldL())
    cyl(0, cy, -.52, .88, .1, mat('f6ecd2', rough=.3, coat=.6, glow=.22), .02)
    for i in range(12):
        a = i/12*TAU; big = i % 3 == 0
        tube([((.62 if big else .7)*cos(a), cy + (.62 if big else .7)*sin(a), -.38), (.8*cos(a), cy + .8*sin(a), -.38)], .045 if big else .022, dark(), N=8)
    for a, l, w in ((2.55, .46, .07), (.6, .66, .048)):
        tube([(-.14*cos(a), cy - .14*sin(a), -.3), (l*cos(a), cy + l*sin(a), -.3)], lambda u, w=w: w*(1 - .7*u), black())
    sphere((0, cy, -.28), .11, goldL())
    # empty enamel window (UI draws the current colour here)
    wy = -.96
    cyl(0, wy, -.8, .92, .4, brass(), .12); ring(0, wy, -.36, .78, .08, goldL())
    cyl(0, wy, -.43, .68, .08, mat('cfcabb', rough=.85, coat=0, glow=.22), .03)
    for k in range(8):
        a = k*TAU/8 + pi/8; rivet(.79*cos(a), wy + .79*sin(a), -.26, .07)
    for s in (-1, 1):
        for x, y in ((s*1.65, .95), (s*1.65, -1.1)):
            arch = [(x - .27, y - .5), (x + .27, y - .5)] + [(x + .27*cos(a), y + .25 + .27*sin(a)) for a in (pi*i/16 for i in range(17))]
            prism(arch, .1, mat('ffbc50' if state > 1 else '241c14', glow=.75 if state > 1 else .05), bev=.02, z=-.78)
            tube([(a, b, -.66) for a, b in arch[1:]] + [(x - .27, y - .5, -.66)], .055, brass(), N=8)
            tube([(x, y - .5, -.66), (x, y + .52, -.66)], .025, dark(), N=6)
    # door
    door = [(-.66, -3.6), (.66, -3.6)] + [(.66*cos(a), -2.9 + .55*sin(a)) for a in (pi*i/20 for i in range(21))]
    prism(door, .14, walnut(True, 1), bev=.04, z=-.8)
    tube([(a, b, -.62) for a, b in door[1:]] + [(-.66, -3.6, -.62)], .09, stone[2], N=10)
    tube([(0, -3.55, -.62), (0, -2.4, -.62)], .025, black(), N=6)
    for s in (-1, 1):
        sphere((s*.14, -3.05, -.6), .075, goldL())
        x = s*1.45
        slab(x, -2.9, -.75, .34, .5, .2, brass(), .06, .05); flame(x, -2.9, -.5, .35 if state > 1 else .2)
    if state < 3:
        crack([(-2.2, 2.2), (-1.4, 1.6), (-1.5, .9), (-.9, .55), (-.95, .1)], -.55, .1, 4)
        crack([(2.3, -.2), (1.5, -.5), (1.45, -1.4), (.95, -1.9), (1.1, -2.6)], -.55, .1, 6)
        crack([(.55, 1.95), (.2, 1.5), (.45, 1.1), (.15, .75)], -.2, .045, 8)
        for i in range(7):
            o = slab(rnd.uniform(-2.5, 2.5), rnd.uniform(-3.9, -3.55), -.35, .3, .2, .2, rnd.choice(stone), .05, .05)
    if state == 1:
        crack([(-.3, 2.4), (-.55, 1.6), (-.1, 1.3), (-.5, .6), (-.2, .2), (-1.2, -.5), (-1.0, -1.7), (-1.9, -2.5)], -.15, .13, 14)
        crack([(2.4, 2.0), (1.3, 1.5), (1.7, .7), (1.0, .3)], -.55, .12, 17)
        crack([(-.4, 1.9), (.35, 1.2), (.2, .65)], -.2, .06, 19)
        for x, y in ((-1.9, .4), (1.6, -2.75)):
            prism([(x, y + .42), (x + .38, y + .1), (x + .2, y - .36), (x - .34, y - .22), (x - .24, y + .2)], .05, black(), bev=.02, z=-.76)

def b_tower3(): tower(3)
def b_tower2(): tower(2)
def b_tower1(): tower(1)

# ---------------------------------------------------------------- V6 army equipment and materials
def leather(c='8a4a22'): return mat(c, rough=.45, coat=.4, glow=.12)
def cloth(c, g=.14): return mat(c, rough=.7, coat=.05, glow=g)

def e_kilic():
    blade = bez((-.05, -.4, 0), (-.05, .5, 0), (.1, 1.2, 0), (.42, 1.75, 0))
    tube(blade, lambda u: .13*(1 - u**3) + .012, steel())
    tube([(x, y, .12) for x, y, _ in blade[:-4]], .018, goldL(), N=8)
    tube(bez((-.45, -.45, 0), (-.15, -.32, 0), (.15, -.5, 0), (.4, -.38, 0)), .08, brass()); sphere((-.47, -.45, 0), .11, goldL())
    tube([(-.05, -.5, 0), (-.05, -1.1, 0)], .12, leather('5a1c24'))
    for y in (-.62, -.78, -.94): ring(-.05, y, 0, .12, .025, goldL(), rot=(90, 0, 0))
    tube(bez((.4, -.4, 0), (.6, -.8, .1), (.4, -1.2, .1), (-.03, -1.15, 0)), .045, goldL())
    sphere((-.05, -1.22, 0), .16, brass())
    before = set(bpy.context.collection.objects)
    rot_all(-38)
    sc = bez((-.75, 1.4, -.35), (-.3, .6, -.35), (.3, -.4, -.35), (1.1, -1.2, -.35))
    tube(sc, lambda u: .17 - .07*u, leather('6e1f2f'))
    for i in (1, 11, 23): sphere(sc[i], .2 - i*.003, brass())

def e_tufek():
    w = walnut(False, 1)
    stock = [(-1.9, -.5), (-1.95, .12), (-1.45, .14), (-.85, -.02), (.1, .04), (1.25, .06), (1.25, -.12), (.1, -.2), (-.55, -.22), (-.8, -.4), (-1.1, -.3)]
    prism(smooth_closed(resample(stock, 200), 3), .3, w, bev=.09, z=-.15)
    tube([(-.55, .12, .05), (1.95, .12, .05)], .075, mat('8d95a8', rough=.25, metal=1, glow=.05))
    for x in (.1, .8, 1.25): ring(x, .05, .02, .15, .035, brass(), rot=(0, 90, 0))
    tube([(-.3, -.06, .22), (1.6, -.02, .1)], .025, steel())
    slab(-.45, .0, .15, .6, .22, .08, brass(), .08, .02)
    tube(bez((-.55, .1, .24), (-.75, .25, .24), (-.62, .42, .24), (-.45, .34, .24)), .05, steel())
    tube(bez((-.65, -.22, 0), (-.6, -.5, 0), (-.25, -.5, 0), (-.2, -.2, 0)), .04, brass())
    slab(-1.92, -.19, -.17, .1, .62, .34, brass(), .03, .02)
    tube(bez((-1.5, -.38, .2), (-.9, -.95, .2), (.2, -.85, .2), (1.0, -.18, .2)), .05, leather())
    rot_all(38)

def wheel(x, y, z, r, m, rim):
    loop(ell(r, r, 80, x, y), z, r*.13, rim)
    loop(ell(r*.86, r*.86, 80, x, y), z, r*.07, m)
    for k in range(8):
        a = k*TAU/8 + .2
        tube([(x, y, z), (x + r*.85*cos(a), y + r*.85*sin(a), z)], r*.06, m, N=10)
    cyl(x, y, z - .08, r*.22, .24, rim, .05)

def e_top():
    bz = mat('c8893a', rough=.24, metal=1, coat=.4, glow=.07)
    o = lathe([(.001, -1.35), (.12, -1.33), (.14, -1.2), (.4, -1.05), (.42, -.8), (.36, -.7), (.33, .1), (.27, .2), (.24, 1.2), (.31, 1.3), (.3, 1.45), (.14, 1.45), (.001, 1.2)], bz)
    place(o, (.1, .3, -.1), (0, 0, -78))
    bpy.context.view_layer.update()
    for y in (-.8, -.3, .55, 1.28):
        r = ring(0, 0, 0, .41 if y < -.5 else .35 if y < 0 else .3, .04, goldL())
        r.matrix_world = o.matrix_world @ Matrix.Translation((0, y, 0)) @ Matrix.Rotation(pi/2, 4, 'X')
    prism(smooth_closed(resample([(-.9, .1), (.5, .3), (.45, -.15), (-1.5, -.82), (-1.62, -.52)], 120), 3), .3, walnut(False, 1), bev=.08, z=-.45)
    wheel(-.05, -.42, .4, .72, walnut(False, 0), brass())
    for x, y in ((1.05, -.95), (1.42, -.95), (1.235, -.66)):
        sphere((x, y, .3), .19, mat('30343e', rough=.3, metal=1, glow=.03))

def e_gulle():
    ball = mat('454b5a', rough=.26, metal=1, coat=.4, glow=.05)
    for x, y, z in ((-.62, .05, -.2), (0, .02, -.2), (.62, .05, -.2), (-.32, .46, -.1), (.32, .46, -.1), (0, .88, -.05)):
        sphere((x, y, z), .36, ball)
    slab(0, -.55, -.1, 2.3, .95, .5, walnut(False, 1), .06, .06)
    for y in (-.32, -.56, -.8): tube([(-1.1, y - .12, .42), (1.1, y - .12, .42)], .012, black(), N=6)
    for x in (-1.0, 1.0):
        slab(x, -.55, .02, .2, 1.02, .46, iron(), .04, .03)
        for y in (-.18, -.55, -.92): rivet(x, y, .5, .055)
    slab(0, -.1, .05, 2.34, .14, .5, brass(), .03, .03)

def e_migfer():
    st = mat('c4cad8', rough=.18, metal=1, coat=.4, glow=.06)
    lathe([(.001, -.45), (.96, -.45), (.94, -.1), (.8, .35), (.5, .7), (.001, .86)], st)
    lathe([(.001, -.62), (1.12, -.62), (1.15, -.52), (.98, -.42), (.001, -.42)], brass())
    ring(0, -.36, 0, .965, .07, goldL(), rot=(90, 0, 0))
    lathe([(.001, .82), (.24, .84), (.1, .96), (.09, 1.1), (.15, 1.18), (.001, 1.2)], brass())
    for i in range(11):
        t = i/10 - .5
        tube(bez((0, 1.15, 0), (t*.9, 1.75, .1), (t*1.5 + .2, 1.5, .1), (t*1.8 + .35, .75 - abs(t)*.3, .4)), lambda u: .09*(1-u*.7), cloth('a8142c', .25), N=10)
    prism(star_pts(.3, .14, 8), .06, goldL(), bev=.02, z=0).location = (0, .05, .92)
    gemcut(ell(.12, .12), [(1, 1.0), (.5, 1.07)], 8, RUBY, center=(0, 0)).location = (0, .05, 0)
    for s in (-1, 1):
        for i in range(6): sphere((s*(.9 - i*.07), -.62 - i*.1, .45), (.11, .07, .05), goldL())
    glint(-.45, .4, 1.1, .2)

def e_uniforma():
    c = cloth('1c3466', .2)
    body = [(-.62, -1.2), (.62, -1.2), (.52, -.35), (.78, .65), (.28, .9), (-.28, .9), (-.78, .65), (-.52, -.35)]
    prism(body, .34, c, bev=.14, z=-.2)
    for s in (-1, 1):
        tube([(s*.66, .6, 0), (s*1.0, .05, 0), (s*.96, -.75, 0)], lambda u: .23 - .07*u, c)
        ring(s*.962, -.62, 0, .18, .05, goldL(), rot=(90, 0, 0))
        slab(s*.58, .72, .14, .46, .2, .12, goldL(), .09, .04)
        for i in range(5): tube([(s*(.64 + i*.04), .66, .2), (s*(.68 + i*.055), .42, .24)], .022, brass(), N=6)
    prism([(-.3, .92), (.3, .92), (.2, 1.14), (-.2, 1.14)], .2, cloth('8c1e38', .2), bev=.05, z=-.05)
    tube([(0, -1.18, .2), (0, .86, .2)], .03, goldL())
    for y in (.55, .24, -.07):
        for s in (-1, 1):
            sphere((s*.24, y, .2), .07, goldL()); tube([(s*.04, y, .19), (s*.22, y, .19)], .022, brass(), N=8)
    slab(0, -.42, .06, 1.14, .24, .18, leather('3a1c10'), .06, .04)
    slab(0, -.42, .22, .3, .26, .08, goldL(), .06, .03)

def e_cizme():
    for dx, z, c in ((.45, -.35, '4a2410'), (-.35, .15, '6a3418')):
        m = leather(c)
        out = [(-.36, 1.1), (.34, 1.1), (.28, .2), (.26, -.4), (.34, -.65), (.85, -.82), (.92, -1.02), (-.34, -1.02), (-.36, -.4), (-.3, .2)]
        prism([(x + dx, y) for x, y in smooth_closed(resample(out, 200), 2)], .42, m, bev=.18, z=z)
        slab(dx + .28, -1.1, z - .02, 1.3, .16, .46, black(), .05, .04)
        slab(dx - .2, -1.21, z, .36, .14, .42, black(), .04, .03)
        slab(dx - .01, 1.07, z - .02, .78, .2, .46, leather('a86a30'), .06, .06)
        tube([(dx - .3, -.55, z + .46), (dx + .3, -.6, z + .46)], .04, brass())
        ring(dx, -.57, z + .48, .08, .03, goldL())

def e_eyer():
    m = leather('8a4420')
    prism(smooth_closed(resample([(-1.35, .05), (-1.1, -.85), (.9, -.95), (1.3, -.15), (1.0, .25), (-1.0, .3)], 200), 6), .14, cloth('7a1830', .2), bev=.05, z=-.45)
    loop(smooth_closed(resample([(-1.22, .0), (-1.0, -.72), (.82, -.82), (1.17, -.14), (.92, .14), (-.92, .18)], 200), 6), -.28, .035, goldL())
    seat = [(-1.15, .75), (-.85, .72), (-.35, .3), (.3, .34), (.68, .9), (.92, .86), (1.02, .25), (.75, -.15), (-.9, -.15), (-1.2, .2)]
    prism(smooth_closed(resample(seat, 200), 4), .5, m, bev=.2, z=-.28)
    prism(smooth_closed(resample([(-.55, .2), (.45, .2), (.3, -.65), (-.35, -.68)], 100), 4), .16, leather('a05628'), bev=.07, z=.2)
    tube([(-.05, -.1, .38), (-.05, -.9, .38)], .06, leather('4a2410'))
    st = bez((-.3, -1.25, .4), (-.45, -.75, .4), (.35, -.75, .4), (.2, -1.25, .4))
    tube(st, .065, steel()); tube([st[0], st[-1]], .075, steel())
    sphere((.82, .9, 0), .14, brass()); sphere((-1.02, .76, 0), .11, brass())

def e_durbun():
    br = mat('e0a848', rough=.18, metal=1, coat=.5, glow=.08)
    def cylx(x0, x1, r, m):
        o = lathe([(.001, x0), (r - .03, x0), (r, x0 + .03), (r, x1 - .03), (r - .03, x1), (.001, x1)], m, N=64); place(o, rot=(0, 0, -90)); return o
    cylx(-1.5, -.75, .24, br); cylx(-.8, .15, .31, br); cylx(.1, 1.3, .39, leather('5a1c24'))
    for x, r in ((-1.5, .25), (-.78, .32), (.12, .4), (.3, .4), (1.05, .4), (1.3, .44)):
        ring(x, 0, 0, r, .065, goldL() if x != 1.3 else br, rot=(0, 90, 0))
    cylx(1.3, 1.52, .45, br)
    sphere((1.52, 0, 0), (.1, .37, .37), mat('50b8e0', rough=.02, coat=1, glow=.5))
    cylx(-1.62, -1.5, .17, black())
    glint(.55, .2, .7, .2)
    rot_all(33)

def e_pusula():
    cyl(0, 0, -.3, 1.1, .38, brass(), .14)
    ring(0, 0, .1, .96, .08, goldL())
    cyl(0, 0, .02, .86, .08, mat('f4ead0', rough=.3, glow=.2), .02)
    prism(star_pts(.68, .12, 4, pi/4), .03, mat('b08a48', metal=1, rough=.3), bev=.01, z=.1)
    for i in range(32):
        a = i/32*TAU; l = .68 if i % 4 == 0 else .76
        tube([(l*cos(a), l*sin(a), .12), (.82*cos(a), .82*sin(a), .12)], .012, dark(), N=6)
    a = math.radians(62)
    for k, c in ((1, 'c01828'), (-1, '23408c')):
        prism([(k*.74*cos(a), k*.74*sin(a)), (-.14*sin(a), .14*cos(a)), (.14*sin(a), -.14*cos(a))], .06, mat(c, rough=.15, coat=1, glow=.3), bev=.02, z=.14)
    sphere((0, 0, .22), .11, goldL())
    ring(0, 1.3, -.1, .22, .07, brass()); slab(0, 1.12, -.2, .26, .14, .24, goldL(), .04, .03)
    glint(-.45, .45, .6, .22)

def e_davul():
    red = mat('8c1e38', rough=.25, coat=.7, glow=.16)
    y0, y1 = -.85, .35
    lathe([(.001, y0), (1.02, y0), (1.02, y1), (.001, y1)], red, N=96)
    for y in (y0, y1): ring(0, y, 0, 1.04, .1, brass(), rot=(90, 0, 0))
    lathe([(.001, y1), (.98, y1), (.94, y1 + .1), (.001, y1 + .14)], mat('efe0bc', rough=.5, glow=.14))
    n = 9
    for i in range(n*2):
        a0 = -.2 + i/(n*2)*TAU; a1 = -.2 + (i + 1)/(n*2)*TAU
        p = lambda a, y: (1.06*cos(a), y, 1.06*sin(a))
        tube([p(a0, y0 if i % 2 else y1), p(a1, y1 if i % 2 else y0)], .028, goldL(), N=8)
    for s in (-1, 1):
        tube([(s*1.05, 1.3, .2), (-s*.3, .62, .5)], .06, walnut(False, 1)); sphere((-s*.34, .6, .5), .13, ivory())

def e_sancak():
    tube([(-.95, -1.5, 0), (-.95, 1.35, 0)], .075, walnut(True, 1))
    sphere((-.95, 1.4, 0), .1, brass())
    prism(smooth_closed(resample([(-.95, 1.48), (-.8, 1.68), (-.95, 2.0), (-1.1, 1.68)], 80), 2), .1, goldL(), bev=.03, z=-.05)
    N = 50; rows = []
    for j in range(13):
        v = j/12; row = []
        for i in range(N + 1):
            u = i/N
            top = 1.25 - .38*u; bot = -.25 + .38*u
            x = -.9 + 2.3*u
            row.append((x, bot + (top - bot)*v + .13*sin(u*7)*u, .16*sin(u*9)*u))
        rows.append(row)
    grid(rows, cloth('8c1830', .22), close=False)
    for r in (rows[0], rows[-1], [rows[j][-1] for j in range(13)]):
        tube([(x, y, z + .03) for x, y, z in r], .05, goldL(), N=8)
    tube([(x, y, z + .04) for x, y, z in rows[2]], .022, brass(), N=6); tube([(x, y, z + .04) for x, y, z in rows[10]], .022, brass(), N=6)
    tulip(-.28, .42, .14, .6, goldL(), d=.06, bev=.02)
    for dy in (0, -.35):
        tube(bez((-.95, 1.25, .1), (-.6, .7, .3), (-.7, .2 + dy, .3), (-.55, -.35 + dy, .2)), .03, goldL())
        sphere((-.55, -.45 + dy, .2), (.09, .15, .09), brass())

def e_araba():
    w, w2 = walnut(False, 1), walnut(False, 0)
    for x, y, s in ((-.95, .42, .95), (.05, .36, .82), (-.45, 1.2, .72)):
        slab(x, y, -.55, s, s, .5, walnut(False, 1), .06, .07)
        loop(sq(s - .2, s - .2, .04, x, y), -.02, .035, w2)
        tube([(x - s*.36, y - s*.36, -.01), (x + s*.36, y + s*.36, -.01)], .06, w2)
    for y in (.25, .62): 
        tube([(.55, y, -.4), (1.75, y, -.4)], .2, leather('7a3c1a' if y < .4 else '9a5424'))
        for x in (.8, 1.5): ring(x, y, -.4, .2, .035, brass(), rot=(0, 90, 0))
    sphere((1.15, 1.02, -.5), (.42, .34, .3), cloth('b89c6c')); sphere((1.15, 1.34, -.5), (.14, .12, .1), cloth('a88c5c'))
    slab(.2, -.3, -.35, 3.7, .55, .6, w, .08, .08)
    slab(.2, -.04, -.3, 3.85, .12, .66, brass(), .04, .03)
    for x in (-1.6, -.6, .4, 1.4, 2.0): slab(x, -.32, -.2, .12, .58, .5, w2, .03, .03)
    tube([(-1.6, -.45, .1), (-2.9, -.85, .1)], .08, w2); sphere((-2.9, -.85, .1), .11, brass())
    for x in (-.95, 1.35): wheel(x, -.78, .45, .66, w, iron())

def m_demir():
    ir = mat('9aa2b4', rough=.3, metal=1, coat=.3, glow=.06)
    def ingot(x, y, z, m):
        prism([(x - .66, y - .26), (x + .66, y - .26), (x + .48, y + .26), (x - .48, y + .26)], .42, m, bev=.08, z=z)
        loop(resample([(x - .4, y - .08), (x + .4, y - .08), (x + .34, y + .1), (x - .34, y + .1)], 80), z + .42, .016, steel())
    ingot(-.7, -.45, -.2, ir); ingot(.7, -.45, -.2, ir); ingot(0, .15, -.05, ir)
    glint(-.3, .35, .6, .24)

def m_ahsap():
    end = mat('e0b478', rough=.6, glow=.16); bark = walnut(False, 1)
    def log(x, y, z):
        o = lathe([(.001, -1.0), (.42, -1.0), (.42, .7), (.001, .7)], bark, N=40); place(o, (x, y, z), (0, 0, -90))
        sphere((x - 1.0, y, z), (.1, .4, .4), end)
        for r in (.27, .14):
            o = ring(x - 1.1, y, z, r, .022, mat('8a5a30', glow=.1), rot=(0, 90, 0))
    log(0, -.45, -.2); log(.25, .3, -.45)
    slab(.15, -.05, .2, 2.2, .3, .16, mat('d69a58', rough=.5, glow=.14), .05, .04)
    tube([(-.9, -.03, .38), (1.2, -.03, .38)], .012, mat('8a5a30'), N=6)
    rot_all(20)

def m_pirinc():
    br = mat('f0b83c', rough=.2, metal=1, coat=.4, glow=.09)
    def gear(cx, cy, r, z, n):
        pts = []
        for k in range(n):
            for da, rr in ((-.3, .8), (-.18, 1.0), (.18, 1.0), (.3, .8)):
                a = (k + da*1.3)*TAU/n; pts.append((cx + r*rr*cos(a), cy + r*rr*sin(a)))
        prism(resample(pts, 300), .24, br, bev=.05, z=z)
        ring(cx, cy, z + .26, r*.5, r*.08, goldL()); cyl(cx, cy, z + .2, r*.17, .1, black(), .02)
    gear(-.35, .25, .95, -.15, 10); gear(.72, -.52, .62, .12, 8)
    tube([(-1.1, -.9, .1), (.2, -1.0, .1)], .14, br); ring(-.95, -.91, .1, .15, .04, goldL(), rot=(0, 90, 0))
    glint(-.65, .65, .6, .22)

def m_deri():
    m = leather('b06a30'); inner = leather('d69a5c')
    pts = [(-1.0, .85), (-.55, .65), (0, .8), (.55, .66), (1.0, .88), (.82, .35), (1.05, -.1), (.8, -.45), (.95, -.9), (.45, -.72), (0, -.9), (-.5, -.72), (-.98, -.92), (-.8, -.4), (-1.05, -.05), (-.82, .38)]
    prism(smooth_closed(resample(pts, 240), 3), .2, m, bev=.08, z=-.25)
    loop(smooth_closed(resample([(x*.82, y*.82) for x, y in pts], 240), 5), -.04, .014, mat('f0d0a0', glow=.2))
    o = lathe([(.001, -.95), (.32, -.95), (.34, -.9), (.34, .9), (.32, .95), (.001, .95)], inner, N=48); place(o, (0, -.3, .25), (0, 0, -90))
    for x in (-.45, .45): ring(x, -.3, .25, .35, .06, leather('4a2410'), rot=(0, 90, 0))
    for r in (.24, .13): ring(.96, -.3, .25, r, .025, leather('6a3418'), rot=(0, 90, 0))
    rot_all(-18)

# ---------------------------------------------------------------- 2D overlays and tiles
def ss(w, h): 
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)

def finish2d(name, im, w=200, h=200):
    im = im.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
    im.save('%s/%s.webp' % (OUT, name), 'WEBP', quality=90, alpha_quality=95, method=6)

def web2d():
    W = 800; rnd = random.Random(6); im, d = ss(W, W)
    c = (W*.46, W*.47); ang = [i*TAU/11 + rnd.uniform(-.12, .12) for i in range(11)]
    def edge(a):
        dx, dy = cos(a), sin(a)
        tx = ((W - 14 if dx > 0 else 14) - c[0])/dx if dx else 1e9
        ty = ((W - 14 if dy > 0 else 14) - c[1])/dy if dy else 1e9
        t = min(tx, ty); return (c[0] + dx*t, c[1] + dy*t)
    segs = [[c, edge(a)] for a in ang]
    for k in range(1, 6):
        r = k*(k + 4)*7.6 + 12
        for i in range(11):
            a, b = ang[i], ang[(i+1) % 11]
            p = (c[0] + r*cos(a), c[1] + r*sin(a)); q = (c[0] + r*cos(b), c[1] + r*sin(b))
            m = ((p[0] + q[0])/2*.86 + c[0]*.14, (p[1] + q[1])/2*.86 + c[1]*.14)
            segs.append([tuple((1-t)**2*p[j] + 2*t*(1-t)*m[j] + t*t*q[j] for j in (0, 1)) for t in (i2/10 for i2 in range(11))])
    sh, ds = ss(W, W)
    for s in segs: ds.line(s, fill=(8, 10, 22, 190), width=19, joint='curve')
    im = sh.filter(ImageFilter.GaussianBlur(5))
    top, dt = ss(W, W)
    for s in segs: dt.line(s, fill=(238, 244, 255, 245), width=8, joint='curve')
    for s in segs[11:]:
        if rnd.random() < .3:
            x, y = s[5]; dt.ellipse((x - 11, y - 11, x + 11, y + 11), fill=(255, 255, 255, 255))
    # denser silk in the corners
    for cx, cy, sx, sy in ((0, 0, 1, 1), (W, W, -1, -1), (W, 0, -1, 1)):
        for r in (70, 120, 170):
            dt.line([(cx + sx*r*cos(t), cy + sy*r*sin(t)) for t in (i*pi/20 for i in range(11))], fill=(225, 232, 248, 200), width=7)
    finish2d('b_web', Image.alpha_composite(im, top))

def glass2d(hp):
    W = 800; im, d = ss(W, W)
    def dome(sc=1.0):
        pts = [(400 - 318*sc, 660)]
        pts += [(400 + 318*sc*cos(a), 340 - 300*sc*sin(a)) for a in (pi - pi*i/48 for i in range(49))]
        pts.append((400 + 318*sc, 660)); return pts
    d.polygon(dome(), fill=(170, 215, 255, 34))
    edge, de = ss(W, W)
    de.line(dome(), fill=(196, 230, 255, 215), width=26, joint='curve')
    im = Image.alpha_composite(im, edge)
    hl, dh = ss(W, W)
    dh.arc((135, 100, 665, 660), 185, 255, fill=(255, 255, 255, 230), width=38)
    dh.line([(152, 420), (152, 600)], fill=(255, 255, 255, 190), width=30)
    dh.arc((140, 100, 660, 650), 300, 335, fill=(255, 255, 255, 150), width=22)
    im = Image.alpha_composite(im, hl.filter(ImageFilter.GaussianBlur(3)))
    top, dt = ss(W, W)
    brass_, lite, deep = (196, 150, 62, 255), (246, 214, 130, 255), (112, 76, 28, 255)
    if hp >= 2:
        dt.line(dome()[1:-1], fill=brass_, width=16, joint='curve') if hp == 3 else None
    if hp == 3:
        dt.line([(400, 46), (400, 140)], fill=brass_, width=20)
        for x in (84, 716): dt.line([(x, 330), (x, 660)], fill=brass_, width=24)
    dt.rounded_rectangle((46, 640, 754, 752), 40, fill=brass_, outline=deep, width=8)
    dt.rounded_rectangle((70, 656, 730, 680), 12, fill=lite)
    for x in range(120, 700, 90): dt.ellipse((x, 700, x + 30, 730), fill=lite)
    if hp >= 2:
        dt.ellipse((362, 4, 438, 76), fill=lite, outline=deep, width=8)
    rnd = random.Random(4)
    def crack2(p, ang, ln, wd):
        pts = [p]
        for i in range(6):
            ang += rnd.uniform(-.7, .7); p = (p[0] + cos(ang)*ln/6, p[1] + sin(ang)*ln/6); pts.append(p)
            if i in (2, 4) and wd > 8: crack2(p, ang + rnd.choice((-1.1, 1.1)), ln*.35, wd - 6)
        dt.line(pts, fill=(14, 22, 44, 215), width=wd + 8, joint='curve')
        dt.line(pts, fill=(255, 255, 255, 250), width=wd, joint='curve')
    if hp == 2:
        crack2((640, 190), 2.3, 330, 12)
    if hp == 1:
        crack2((640, 190), 2.3, 420, 16); crack2((140, 260), .5, 330, 15); crack2((200, 630), -1.0, 300, 13); crack2((650, 620), -2.3, 260, 13)
        dt.polygon([(330, 46), (470, 46), (430, 128), (400, 92), (358, 140)], fill=(10, 18, 40, 190), outline=(255, 255, 255, 255))
    finish2d('b_glass%d' % hp, Image.alpha_composite(im, top))

def b_belt2d():
    W = 800; random.seed(12)
    base = Image.new('RGBA', (W, W), (40, 70, 92, 255)); d = ImageDraw.Draw(base)
    d.rectangle((0, 0, 92, W), fill=(96, 28, 46, 255)); d.rectangle((W - 92, 0, W, W), fill=(96, 28, 46, 255))
    for x in (92, 112, W - 100, W - 120): d.rectangle((x, 0, x + 8, W), fill=(201, 162, 75, 255))
    for y in range(-400, W + 400, 400):
        d.polygon([(400, y + 70), (610, y + 240), (610, y + 318), (400, y + 150), (190, y + 318), (190, y + 240)], fill=(226, 190, 106, 255))
        d.line([(190, y + 240), (400, y + 70), (610, y + 240)], fill=(255, 232, 168, 255), width=14)
        for x in (200, 600): d.polygon([(x, y + 40), (x + 26, y + 66), (x, y + 92), (x - 26, y + 66)], fill=(120, 170, 176, 255))
    for y in range(50, W, 100):
        for x in (46, W - 46): d.polygon([(x, y - 28), (x + 24, y), (x, y + 28), (x - 24, y)], fill=(201, 162, 75, 255))
    g = Image.new('L', (200, 200)); g.putdata([random.randrange(256) for _ in range(40000)])
    g = g.resize((W, W), Image.NEAREST)
    px = base.load(); gp = g.load()
    for y in range(W):
        weave = 7 if (y//8) % 2 else -7
        for x in range(W):
            k = (gp[x, y] - 128)*.11 + weave + (-30 if x < 12 or x >= W - 12 else 0)
            r, gg, b, a = px[x, y]
            px[x, y] = (max(0, min(255, int(r + k))), max(0, min(255, int(gg + k))), max(0, min(255, int(b + k))), 255)
    finish2d('b_belt', base)

def water2d():
    W = 400; im = Image.new('RGBA', (W, W)); px = im.load()
    for y in range(W):
        for x in range(W):
            u, v = x/W*TAU, y/W*TAU
            a = sin(2*u + .9*sin(v*2)) + sin(3*v + 1.3*sin(u))
            line = max(0, 1 - abs(sin(2*v + .55*sin(3*u) + .25*sin(5*u + v))))
            line = max(0, 1 - abs(sin(v*2 + .55*sin(3*u) + .2*sin(5*u + v)))*5)
            r, g, b = 24 + 12*a, 122 + 22*a, 180 + 20*a
            px[x, y] = (int(r + line*170), int(g + line*110), int(b + line*60), int(118 + 14*a + line*85))
    finish2d('b_water', im)

def carpetbody2d():
    W = 800; random.seed(5); im, d = ss(W, W)
    d.rectangle((0, 90, W, 710), fill=(146, 28, 50, 255))
    for y in (90, 690): d.rectangle((0, y, W, y + 20), fill=(82, 14, 30, 255))
    for y in (140, 646): d.rectangle((0, y, W, y + 14), fill=(214, 170, 82, 255))
    for x in range(0, W + 1, 200):
        d.polygon([(x, 250), (x + 92, 400), (x, 550), (x - 92, 400)], fill=(214, 170, 82, 255))
        d.polygon([(x, 290), (x + 66, 400), (x, 510), (x - 66, 400)], fill=(36, 62, 96, 255))
        d.polygon([(x, 350), (x + 30, 400), (x, 450), (x - 30, 400)], fill=(244, 226, 180, 255))
        for y in (200, 600): d.ellipse((x + 78, y - 22, x + 122, y + 22), fill=(214, 170, 82, 255))
    px = im.load()
    for y in range(W):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a:
                k = random.randrange(-14, 15) + (6 if (x//8) % 2 else -6)
                px[x, y] = (max(0, min(255, r + k)), max(0, min(255, g + k)), max(0, min(255, b + k)), 255)
    finish2d('b_carpetbody', im)

def mosaic2d(n):
    """tesserae picture: flat shapes sampled onto irregular little stones."""
    cw, ch = {1: (2, 2), 2: (3, 2), 3: (3, 3)}[n]
    W, H = cw*400, ch*400
    pic = Image.new('RGB', (W, H), (232, 218, 186)); d = ImageDraw.Draw(pic)
    sea, deep, gold_, red, ivory_, green = (34, 118, 138), (18, 44, 86), (222, 166, 52), (150, 34, 52), (246, 238, 214), (60, 122, 84)
    cx, cy = W/2, H/2
    if n == 1:
        d.ellipse((cx - 330, cy - 330, cx + 330, cy + 330), fill=deep)
        d.ellipse((cx - 270, cy - 270, cx + 270, cy + 270), fill=sea)
        for k, r, c in ((pi/4, 215, ivory_), (0, 305, gold_)):
            d.polygon([(cx + x, cy + y) for x, y in star_pts(r, r*.24, 4, k)], fill=c)
        d.polygon([(cx, cy - 305), (cx + 52, cy - 52), (cx, cy)], fill=red)
        d.ellipse((cx - 55, cy - 55, cx + 55, cy + 55), fill=red)
    elif n == 2:
        d.rectangle((0, 0, W, 470), fill=(120, 170, 190))
        d.ellipse((880, 90, 1070, 280), fill=(244, 196, 84))
        d.rectangle((0, 500, W, H), fill=sea)
        for y, c in ((545, deep), (650, deep), (735, (120, 190, 196))):
            d.line([(x, y + 26*sin(x/70 + y)) for x in range(0, W + 20, 20)], fill=c, width=34)
        d.polygon([(220, 470), (940, 470), (850, 600), (330, 600)], fill=(110, 56, 30))
        d.line([(220, 470), (940, 470)], fill=gold_, width=30)
        for x, top in ((440, 90), (690, 150)):
            d.line([(x, 470), (x, top - 40)], fill=(70, 36, 20), width=28)
            d.polygon([(x + 16, top), (x + 200, top + 130), (x + 180, 420), (x + 16, 420)], fill=ivory_)
            d.polygon([(x - 16, top + 40), (x - 190, 420), (x - 16, 420)], fill=(226, 206, 160))
            d.polygon([(x, top - 40), (x + 90, top - 20), (x, top)], fill=red)
    else:
        d.ellipse((100, 100, 1100, 1100), fill=deep); d.ellipse((165, 165, 1035, 1035), fill=(214, 228, 214))
        def leafp(pts, c): d.polygon(smooth_closed(resample(pts, 90), 2), fill=c)
        d.line([(600, 640), (600, 980)], fill=green, width=56)
        leafp([(590, 920), (380, 860), (270, 620), (430, 730), (600, 820)], green); leafp([(610, 920), (820, 860), (930, 620), (770, 730), (600, 820)], green)
        leafp([(600, 690), (410, 600), (330, 420), (350, 230), (470, 340), (540, 470)], (172, 32, 50))
        leafp([(600, 690), (790, 600), (870, 420), (850, 230), (730, 340), (660, 470)], (172, 32, 50))
        leafp([(600, 700), (470, 540), (480, 380), (600, 200), (720, 380), (730, 540)], (214, 62, 66))
        d.line([(600, 300), (600, 560)], fill=(240, 150, 110), width=34)
        for k in range(16):
            a = k*TAU/16; d.ellipse((600 + 468*cos(a) - 26, 600 + 468*sin(a) - 26, 600 + 468*cos(a) + 26, 600 + 468*sin(a) + 26), fill=gold_)
    # border
    d.rectangle((0, 0, W - 1, H - 1), outline=deep, width=80); d.rectangle((40, 40, W - 41, H - 41), outline=gold_, width=40)
    rnd = random.Random(n); out = Image.new('RGBA', (W, H), (96, 80, 62, 255)); o = ImageDraw.Draw(out)
    s = 30; src = pic.load()
    for j in range(H//s):
        for i in range(W//s):
            x, y = i*s, j*s
            col = src[min(W-1, x + s//2), min(H-1, y + s//2)]
            k = rnd.uniform(.88, 1.12); col = tuple(min(255, int(c*k)) for c in col)
            jt = lambda: rnd.uniform(-3, 3)
            q = [(x + 4 + jt(), y + 4 + jt()), (x + s - 3 + jt(), y + 4 + jt()), (x + s - 3 + jt(), y + s - 3 + jt()), (x + 4 + jt(), y + s - 3 + jt())]
            o.polygon(q, fill=col)
            o.line([q[3], q[0], q[1]], fill=tuple(min(255, int(c*1.3 + 14)) for c in col), width=4)
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((3, 3, W - 4, H - 4), 40, fill=255); out.putalpha(m)
    finish2d('b_mosaic%d' % n, out, cw*200, ch*200)

FLAT = {'b_web': web2d, 'b_glass1': lambda: glass2d(1), 'b_glass2': lambda: glass2d(2), 'b_glass3': lambda: glass2d(3),
        'b_belt': b_belt2d, 'b_water': water2d, 'b_carpetbody': carpetbody2d,
        'b_mosaic1': lambda: mosaic2d(1), 'b_mosaic2': lambda: mosaic2d(2), 'b_mosaic3': lambda: mosaic2d(3)}
# name -> output size (default 200x200); tiles are modelled with 2 units per cell
SIZE = {'b_safe1': (400, 400), 'b_safe2': (400, 400), 'b_safe3': (400, 400), 'b_turn': (400, 400), 'b_cabinet': (400, 400),
        'b_chand1': (600, 600), 'b_chand2': (600, 600), 'b_chand3': (600, 600), 'b_piano': (600, 400),
        'b_tower1': (600, 800), 'b_tower2': (600, 800), 'b_tower3': (600, 800), 'e_araba': (600, 400),
        **{'b_cab%d' % i: (150, 150) for i in range(6)}}
FIT = {'b_key', 'b_cat'} | {'b_cab%d' % i for i in range(6)}
V2 = [f.__name__ for f in (b_safe3, b_safe2, b_safe1, b_key, b_exit, b_turn, b_cabinet, b_cab0, b_cab1, b_cab2, b_cab3, b_cab4, b_cab5, b_clock, b_oysterc, b_oystero, b_chand3, b_chand2, b_chand1,
      b_candle0, b_candle1, b_veil, b_valve, b_portala, b_portalb, b_piano, b_samovar, b_carpetroll, b_cat, b_tower3, b_tower2, b_tower1,
      e_kilic, e_tufek, e_top, e_gulle, e_migfer, e_uniforma, e_cizme, e_eyer, e_durbun, e_pusula, e_davul, e_sancak, e_araba, m_demir, m_ahsap, m_pirinc, m_deri)]

# ---------------------------------------------------------------- scene, render
PIECES = {f.__name__: f for f in (
    g0, g1, g2, g3, g4, g5, sp_arrowh, sp_arrowv, sp_prop, sp_bomb, sp_orb,
    b_crate1, b_crate2, b_crate3, b_vase2, b_vase1, b_ivy, b_drawer0, b_drawer1, b_drawer2, b_drawer3, b_drawer4, b_drawer5, b_marble,
    bo_hammer, bo_glove, bo_rowblast, bo_shuffle,
    i_star, i_star0, i_coin, i_heart, i_moves, i_chest, i_chestopen, i_gift, i_settings, i_lock, i_check, i_hammerwork, i_map, i_book, i_trophy)}
PIECES.update({n: globals()[n] for n in V2})
DUST = ['b_dust1', 'b_dust2']
ALL = list(PIECES) + DUST + list(FLAT)
TILE = lambda n: n.startswith('b_') and n not in FIT

def environment(s):
    """dim studio dome with softboxes: what the gold and facets reflect."""
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    def node(t, **kw):
        n = nt.nodes.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def mr(src, a, b, c=0, d=1):
        n = node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        nt.links.new(src, n.inputs['Value'])
        for k, v in (('From Min', a), ('From Max', b), ('To Min', c), ('To Max', d)): n.inputs[k].default_value = v
        return n.outputs['Result']
    def dot(d):
        n = node('ShaderNodeVectorMath', operation='DOT_PRODUCT')
        nt.links.new(tc.outputs['Generated'], n.inputs[0]); n.inputs[1].default_value = Vector(d).normalized()
        return n.outputs['Value']
    def scaled(fac, col, k):
        n = node('ShaderNodeVectorMath', operation='SCALE')
        n.inputs[0].default_value = col
        m = node('ShaderNodeMath', operation='MULTIPLY'); nt.links.new(fac, m.inputs[0]); m.inputs[1].default_value = k
        nt.links.new(m.outputs[0], n.inputs['Scale'])
        return n.outputs[0]
    def add(a, b):
        n = node('ShaderNodeVectorMath'); nt.links.new(a, n.inputs[0]); nt.links.new(b, n.inputs[1]); return n.outputs[0]
    acc = scaled(mr(dot((0, 1, .2)), -.9, .9, .12, .75), (1, .9, .8), 1)
    for d, a, b, col, k in (((-.6, .6, .5), .80, .93, (1, .97, .92), 2.6), ((.9, .15, .35), .86, .95, (.8, .88, 1), 1.8),
                            ((.15, -.85, .45), .82, .97, (1, .7, .45), .9), ((.25, .35, .9), .955, .985, (1, 1, 1), 1.3),
                            ((-.9, -.25, .1), .85, .95, (.9, .75, 1), 1.0)):
        acc = add(acc, scaled(mr(dot(d), a, b), col, k))
    nt.links.new(acc, bg.inputs['Color']); bg.inputs['Strength'].default_value = .78

def setup(px, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True); _mats.clear()
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 5; s.cycles.adaptive_threshold = .02
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = px
    s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    environment(s)
    def area(loc, energy, size, col=(1, 1, 1)):
        l = bpy.data.lights.new('a', 'AREA'); l.energy = energy; l.color = col; l.size = size
        o = bpy.data.objects.new('a', l); s.collection.objects.link(o); o.location = loc
        o.rotation_euler = Vector(loc).to_track_quat('Z', 'Y').to_euler()
        o.visible_camera = False; o.visible_glossy = False
    area((-3.5, 3.5, 3.5), 140, 2.0, (1, .95, .88))
    area((4, -1, 3), 30, 3.0, (.85, .9, 1))
    area((3, 3, -.5), 70, 1.5)

def frame(name):
    s = bpy.context.scene
    bpy.context.view_layer.update()
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'
    co = bpy.data.objects.new('c', cam); s.collection.objects.link(co); s.camera = co
    w, h = SIZE.get(name, (200, 200))
    if TILE(name):
        if max(w, h) > 200:   # built in cell units: scale the whole scene into the 2-unit studio
            k = 200 / max(w, h)
            M = Matrix.Scale(k, 4)
            for o in list(s.collection.objects):
                if o.type == 'MESH': o.matrix_world = M @ o.matrix_world
        cam.ortho_scale = 2.0; co.location = (0, 0, 10); return
    co.rotation_euler = (math.radians(-9 if name.startswith(('g', 'sp_')) else -14), 0, 0)
    R = co.rotation_euler.to_matrix(); Ri = R.inverted()
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e9,)*3); hi = Vector((-1e9,)*3)
    for o in s.collection.all_objects:
        if o.type != 'MESH': continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world
        for v in me.vertices:
            p = Ri @ (M @ v.co)
            for k in range(3): lo[k] = min(lo[k], p[k]); hi[k] = max(hi[k], p[k])
        ev.to_mesh_clear()
    c = (lo + hi)/2
    cam.ortho_scale = max(hi.x - lo.x, (hi.y - lo.y)*w/h) / .94 if w >= h else (hi.x - lo.x)/.94
    co.location = R @ Vector((c.x, c.y, hi.z + 8))

def outline(im, strength=.9):
    a = im.getchannel('A')
    pre = Image.new('RGBA', im.size)
    hard = a.point(lambda v: 255 if v > 128 else 0)
    pre.paste(im.convert('RGB'), mask=hard); pre.putalpha(hard)
    blur = pre.convert('RGBa').filter(ImageFilter.GaussianBlur(5)).convert('RGBA')
    d = a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.8))
    under = blur.convert('RGB').point(lambda v: int(v*.28)).convert('RGBA')
    under.putalpha(d.point(lambda v: int(v*strength)))
    return Image.alpha_composite(under, im)

def save(name, im):
    im = im.convert('RGBa').resize(SIZE.get(name, (200, 200)), Image.LANCZOS).convert('RGBA')
    a = im.getchannel('A')
    im = im.filter(ImageFilter.UnsharpMask(.7, 55, 1)); im.putalpha(a)
    im.save('%s/%s.webp' % (OUT, name), 'WEBP', quality=90, alpha_quality=95, method=6)

def dust(name):
    """soft grey-beige dust cloth, drawn in 2D."""
    thick = name.endswith('2'); W = 400
    random.seed(9 if thick else 4)
    def nz(res, amp=255):
        g = Image.new('L', (res, res)); g.putdata([random.randrange(256) for _ in range(res*res)])
        return g.resize((W, W), Image.BICUBIC)
    base = (170, 156, 136) if thick else (196, 170, 132)
    lo = tuple(int(v*(.72 if thick else .84)) for v in base); hi = tuple(min(255, int(v*(1.2 if thick else 1.1))) for v in base)
    mott = Image.blend(nz(6), nz(18), .4)
    im = Image.composite(Image.new('RGB', (W, W), hi), Image.new('RGB', (W, W), lo), mott)
    # folds of the dust sheet
    d = Image.new('L', (W, W), 128); dr = ImageDraw.Draw(d)
    for i in range(7 if thick else 3):
        x = random.uniform(-80, W); y = random.uniform(30, W - 30); pts = []
        for k in range(9):
            pts.append((x + k*55, y + 22*sin(k*.8 + i) - k*(18 if i % 2 else -9)))
        dr.line(pts, fill=205, width=14 if thick else 10, joint='curve')
        dr.line([(px, py + 15) for px, py in pts], fill=62, width=16 if thick else 10, joint='curve')
    d = d.filter(ImageFilter.GaussianBlur(7))
    k = 1.0 if thick else .6
    px = im.load(); f = d.load(); g = nz(160).load()
    for y in range(W):
        for x in range(W):
            add = (f[x, y] - 128)*k + (g[x, y] - 128)*.14
            px[x, y] = tuple(max(0, min(255, int(c + add))) for c in px[x, y])
    m = Image.new('L', (W, W), 0)
    ImageDraw.Draw(m).rounded_rectangle((5, 5, W-6, W-6), 44, fill=240 if thick else 185)
    m = m.filter(ImageFilter.GaussianBlur(3))
    out = im.convert('RGBA'); out.putalpha(m)
    if thick:
        e = Image.new('RGBA', (W, W), (0, 0, 0, 0))
        ImageDraw.Draw(e).rounded_rectangle((11, 11, W-12, W-12), 38, outline=(226, 214, 190, 210), width=8)
        out = Image.alpha_composite(out, e.filter(ImageFilter.GaussianBlur(1.5)))
    save(name, out)

def render(name, draft):
    if name in DUST: return dust(name)
    if name in FLAT: return FLAT[name]()
    w, h = SIZE.get(name, (200, 200))
    big = max(w, h) > 200
    k = (1.2 if big else 1.5) if not draft else 1
    setup(int(max(w, h)*k), 32 if draft else (64 if big else 128))
    bpy.context.scene.render.resolution_x = int(w*k); bpy.context.scene.render.resolution_y = int(h*k)
    PIECES[name]()
    frame(name)
    tmp = '%s/%s.png' % (SCRATCH, name)
    bpy.context.scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    im = Image.open(tmp).convert('RGBA')
    if not TILE(name): im = outline(im)
    elif name in ('b_ivy', 'b_clock', 'b_carpetroll', 'b_veil'): im = outline(im, .7)
    save(name, im)

def sheet(names, path):
    cols = 10; cw, ch = 270, 224
    rows = (len(names) + cols - 1)//cols
    S = Image.new('RGB', (cols*cw, rows*ch), (0x16, 0x29, 0x4a)); d = ImageDraw.Draw(S)
    for i, n in enumerate(names):
        p = OUT + '/%s.webp' % n
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGBA'); x, y = i % cols*cw, i//cols*ch
        im.thumbnail((200, 200), Image.LANCZOS)
        S.paste(im, (x + 2, y + 2), im)
        sm = im.convert('RGBa').resize((44, 44), Image.LANCZOS).convert('RGBA')
        S.paste(sm, (x + 214, y + 150), sm)
        d.text((x + 6, y + 208), n, fill='white')
    S.save(path)

def mock(path, cell=40):
    """9x9 boards at 40px cells: left gems and specials, right with blocks and overlays."""
    random.seed(3)
    S = Image.new('RGBA', (cell*18 + 48, cell*9 + 32), (0x22, 0x30, 0x4a, 255))
    def put(n, x0, r, c, w=1, h=1, pad=0):
        im = Image.open(OUT + '/%s.webp' % n).convert('RGBA').convert('RGBa').resize((cell*w - pad, cell*h - pad), Image.LANCZOS).convert('RGBA')
        S.alpha_composite(im, (x0 + c*cell + pad//2, 16 + r*cell + pad//2))
    for x0, extra in ((16, False), (cell*9 + 32, True)):
        big = {}
        if extra:
            big = {'b_safe3': (0, 0, 2, 2), 'b_cabinet': (0, 7, 2, 2), 'b_chand3': (3, 3, 3, 3), 'b_turn': (7, 0, 2, 2), 'b_piano': (7, 6, 3, 2)}
        taken = {(r + i, c + j) for n, (r, c, w, h) in big.items() for i in range(h) for j in range(w) if n != 'b_turn'}
        if extra: put('b_turn', x0, 7, 0, 2, 2)
        over = ['b_web', 'b_glass3', 'b_glass1', 'b_ivy', 'b_water', 'b_cat', 'b_clock']
        blocks = ['b_drawer0', 'b_drawer1', 'b_drawer2', 'b_drawer3', 'b_drawer4', 'b_drawer5', 'b_oysterc', 'b_oystero', 'b_candle0', 'b_candle1', 'b_valve', 'b_samovar', 'b_veil', 'b_crate2']
        for r in range(9):
            for c in range(9):
                if (r, c) in taken: continue
                n = 'g%d' % random.randrange(6)
                if not extra and (r, c) in ((2, 2), (2, 6), (4, 4), (6, 2), (6, 6)):
                    n = ['sp_arrowh', 'sp_arrowv', 'sp_prop', 'sp_bomb', 'sp_orb'][[(2, 2), (2, 6), (4, 4), (6, 2), (6, 6)].index((r, c))]
                if extra and r == 2: put(over[c % 7], x0, r, c) if False else None
                if extra and r in (1, 6) and 1 < c < 7 or extra and r == 8 and 1 < c < 6:
                    n = blocks[(c - 2 + {1: 0, 6: 5, 8: 10}[r]) % len(blocks)]
                put(n, x0, r, c, pad=0 if n.startswith('b_') else 3)
                if extra and r == 2: put(over[c % 7], x0, r, c)
        for n, (r, c, w, h) in big.items():
            if n != 'b_turn': put(n, x0, r, c, w, h)
    S.save(path)

if __name__ == '__main__':
    args = sys.argv[1:]; draft = '--draft' in args
    only = '--sheet' in args
    args = [a for a in args if not a.startswith('--')]
    os.makedirs(OUT, exist_ok=True); os.makedirs(SCRATCH, exist_ok=True)
    if not only:
        for n in ALL:
            if args and not any(n == a or (a.endswith('*') and n.startswith(a[:-1])) for a in args): continue
            render(n, draft); print('done', n, flush=True)
    sheet(ALL, SCRATCH + '/sheet.png'); mock(SCRATCH + '/board.png')
