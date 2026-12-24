"""Bogaz Koskuu props: jewels, specials, blocks, boosters, icons (bpy / Cycles).
usage: python props.py [--draft] [name-prefix ...]   |   python props.py --sheet
Pieces face +Z (screen up = +Y); orthographic camera."""
import bpy, bmesh, math, os, sys, random
from math import sin, cos, pi, sqrt, atan2, hypot
from mathutils import Vector, Matrix, noise
from PIL import Image, ImageFilter, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT + '/app/src/main/assets/img'
SCRATCH = '/home/claude/w/k3'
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
    return link(V, F, vmat(rough=.07, glow=glow, coat=1, spec=.35), smooth=False, cols=C)

def glint(x, y, z, s):
    m = mat('ffffff', glow=3.0, coat=0)
    prism(star_pts(s, s*.11, 4), .01, m, bev=0, z=z).location = (x, y, 0)

def diamond(x, y, z, r):
    ring(x, y, z, r*1.08, r*.3, goldL())
    gemcut(ell(r, r, 64), [(1, z), (.55, z + r*.6)], 8, ('8ea6c8', 'dcebff', 'ffffff', 'ffffff'), glow=.55, center=(0, 0)).location = (x, y, 0)

def moved_cut(x, y, outline, levels, M, cols, **k):
    o = gemcut(outline, levels, M, cols, **k); o.location = (x, y, 0); return o

# ---------------------------------------------------------------- gems
RUBY = ('520014', 'c2002a', 'f83448', 'ffc4c4')
SAPH = ('08308f', '1668ee', '55b6ff', 'e4f6ff')
EMER = ('00331f', '00924a', '3fe07e', 'dcffe8')
TOPZ = ('8a5200', 'eaa514', 'ffe060', 'fffbe0')
AMET = ('3d0f7a', '8c35d8', 'cd86ff', 'f8e8ff')
GEMC = [RUBY, SAPH, EMER, TOPZ, AMET]

def g0():
    out = ell(1.0, .93, n=3.1)
    gemcut(out, [(.95, .05), (.80, .27), (.55, .43)], 12, RUBY, glow=.34, seed=5)
    loop(ell(1.0, .93, n=3.1), .05, .085, gold())
    loop(ell(.93, .865, n=3.1), .14, .028, goldL())
    for a in (45, 135, 225, 315):
        x, y = .84*cos(math.radians(a)), .78*sin(math.radians(a))
        for d in (-.07, .07):
            sphere((x + d*sin(math.radians(a)), y - d*cos(math.radians(a)), .18), .055, goldL(), seg=20)
    for x, y in ((0, 1.02), (0, -1.02), (1.09, 0), (-1.09, 0)):
        diamond(x, y, .1, .085)
    glint(-.42, .42, .75, .26)

def g1():
    body = smooth_closed(resample([(-.36, .30), (.36, .30), (.88, -.02), (.98, -.5), (.72, -1.0), (-.72, -1.0), (-.98, -.5), (-.88, -.02)], 200), 5)
    gemcut(body, [(1, .0), (.79, .27), (.50, .42)], 12, SAPH, glow=.46, seed=11, center=(0, -.38))
    loop(body, .0, .052, gold())
    box(0, .39, -.1, .56, .18, .34, gold(), bev=.06)
    box(0, .54, -.1, .34, .18, .3, goldL(), bev=.05)
    box(0, .66, -.1, .58, .11, .34, gold(), bev=.045)
    moved_cut(0, 1.01, ell(.34, .32), [(1, .0), (.72, .2), (.38, .3)], 8, SAPH, glow=.5, seed=2)
    ring(0, 1.01, 0, .345, .035, goldL())
    sphere((0, 1.36, 0), .075, goldL())
    glint(-.45, -.2, .7, .24)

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
    link(V, F, vmat(rough=.07, glow=.36, spec=.3), smooth=False, cols=C)
    loop(resample(octagon(.83, 1.03, .355), 160), .02, .075, gold())
    # window reflections on the table
    for k, (w, h) in enumerate(((.33, .48), (.2, .3))):
        loop(resample(octagon(w, h, w*.42), 90), .425, .011, mat('35d886' if k == 0 else '7af0b0', glow=.55))
    for i, a in enumerate(rings[0]):
        tube([tuple(a), tuple(rings[3][i])], .009, mat('8affc0', glow=.5), N=6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube([(sx*.82, sy*.70, .1), (sx*.66, sy*.62, .3)], .055, goldL())
            tube([(sx*.58, sy*1.0, .1), (sx*.47, sy*.83, .3)], .055, goldL())
    diamond(0, 1.13, .08, .11); diamond(0, -1.13, .08, .11)
    glint(-.42, .55, .7, .22)

def g3():
    y0 = -.1
    def disc(r, z, d, m, bev): prism(ell(r, r, 128, 0, y0), d, m, bev=bev, z=z)
    disc(.99, -.3, .46, gold(), .17)
    ring(0, y0, .17, .84, .05, goldL())
    face = noisemat('face', [(.3, 'ffcf4a'), (.7, 'ffdc6a')], 3, rough=.18, coat=1, glow=.42)
    disc(.80, 0, .19, face, .02)
    ring(0, y0, .195, .55, .012, goldD())
    for i in range(12):
        a = i/12*TAU; big = i % 3 == 0
        r = .66
        box(r*cos(a), y0 + r*sin(a), .19, .17 if big else .09, .075 if big else .036, .04, mat('43200c', rough=.3), bev=.01, rot=math.degrees(a))
    for ang, ln, w in ((150, .42, .085), (32, .58, .055)):
        a = math.radians(ang)
        tube([(-.12*cos(a), y0 - .12*sin(a), .26), (ln*cos(a), y0 + ln*sin(a), .26)], lambda u, w=w: w*(1 - .75*u), mat('2c1508', rough=.25))
    sphere((0, y0, .27), .085, goldL())
    # crown and bow
    box(0, .92, -.15, .2, .2, .22, gold(), bev=.04)
    box(0, 1.05, -.18, .38, .17, .3, goldL(), bev=.07)
    for i in range(-2, 3): tube([(i*.07, .99, .12), (i*.07, 1.11, .12)], .016, goldD())
    ring(0, 1.26, -.06, .23, .058, gold())
    glint(-.55, .25, .7, .22)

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
    wax = mat('7a24c0', rough=.16, coat=1, glow=.3)
    out = polar(lambda a: .98 + .095*abs(sin(6*a)) ** .6 - .055, 480)
    prism(out, .34, wax, bev=.14, z=-.2, seg=6)
    ring(0, 0, .14, .755, .075, mat('a54ae8', rough=.12, coat=1, glow=.34))
    prism(ell(.69, .69), .05, mat('43107a', rough=.2, coat=1, glow=.28), bev=.02, z=.115)
    tulip(0, -.1, .15, .82, mat('e2b4ff', rough=.14, coat=1, glow=.38))
    beads(ell(.885, .885), .15, 24, .028, mat('c98bff', glow=.4))
    glint(-.55, .55, .6, .2)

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

GEM_OUT = [lambda: ell(1, .93, n=3.1), lambda: smooth_closed(resample([(-.3, 1.1), (.3, 1.1), (.34, .45), (.95, -.05), (.95, -.6), (.6, -1), (-.6, -1), (-.95, -.6), (-.95, -.05), (-.34, .45)], 160), 3),
           lambda: resample(octagon(.78, 1.0, .34), 160), lambda: ell(.98, .98), lambda: polar(lambda a: .94 + .11*abs(sin(4*a))**.6 - .05, 240)]

def drawer(i):
    box(0, 0, -.45, 1.98, 1.98, .3, walnut(False, 2), bev=.07)
    box(0, 0, -.2, 1.68, 1.68, .2, walnut(False, 1), bev=.09)
    loop(resample([(-.66, -.66), (.66, -.66), (.66, .66), (-.66, .66)], 160), .02, .034, gold())
    for sx in (-1, 1):
        for sy in (-1, 1):
            rivet(sx*.84, sy*.84, -.14, .075)
            tube([(sx*.66, sy*.42, .03), (sx*.56, sy*.56, .03), (sx*.42, sy*.66, .03)], .028, goldL())
    base = GEM_OUT[i]()
    out = [(x*.46, y*.46) for x, y in base]
    prism([(x*1.32, y*1.32) for x, y in out], .14, gold(), bev=.05, z=-.04)
    loop([(x*1.3, y*1.3) for x, y in out], .1, .035, goldL())
    gemcut(out, [(1, .1), (.78, .26), (.48, .35)], 8 if i != 1 else 12, GEMC[i], glow=.55 if i != 3 else .42, seed=i+4)
    glint(-.17, .17, .55, .17)

def b_drawer0(): drawer(0)
def b_drawer1(): drawer(1)
def b_drawer2(): drawer(2)
def b_drawer3(): drawer(3)
def b_drawer4(): drawer(4)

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

# ---------------------------------------------------------------- scene, render
PIECES = {f.__name__: f for f in (
    g0, g1, g2, g3, g4, sp_arrowh, sp_arrowv, sp_prop, sp_bomb, sp_orb,
    b_crate1, b_crate2, b_crate3, b_vase2, b_vase1, b_ivy, b_drawer0, b_drawer1, b_drawer2, b_drawer3, b_drawer4, b_marble,
    bo_hammer, bo_glove, bo_rowblast, bo_shuffle,
    i_star, i_star0, i_coin, i_heart, i_moves, i_chest, i_chestopen, i_gift, i_settings, i_lock, i_check, i_hammerwork, i_map, i_book, i_trophy)}
DUST = ['b_dust1', 'b_dust2']
ALL = list(PIECES) + DUST
TILE = lambda n: n.startswith('b_')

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
    if TILE(name):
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
    cam.ortho_scale = max(hi.x - lo.x, hi.y - lo.y) / .94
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
    im = im.convert('RGBa').resize((200, 200), Image.LANCZOS).convert('RGBA')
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
    setup(200 if draft else 300, 32 if draft else 128)
    PIECES[name]()
    frame(name)
    tmp = '%s/%s.png' % (SCRATCH, name)
    bpy.context.scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    im = Image.open(tmp).convert('RGBA')
    if not TILE(name): im = outline(im)
    elif name == 'b_ivy': im = outline(im, .7)
    save(name, im)

def sheet(names, path):
    cols = 7; cw, ch = 270, 224
    rows = (len(names) + cols - 1)//cols
    S = Image.new('RGB', (cols*cw, rows*ch), (0x16, 0x29, 0x4a)); d = ImageDraw.Draw(S)
    for i, n in enumerate(names):
        p = OUT + '/%s.webp' % n
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGBA'); x, y = i % cols*cw, i//cols*ch
        S.paste(im, (x + 2, y + 2), im)
        sm = im.convert('RGBa').resize((44, 44), Image.LANCZOS).convert('RGBA')
        S.paste(sm, (x + 214, y + 150), sm)
        d.text((x + 6, y + 208), n, fill='white')
    S.save(path)

def mock(path, cell=46):
    random.seed(3)
    S = Image.new('RGBA', (cell*7*2 + 60, cell*7 + 40), (0x0e, 0x1b, 0x33, 255))
    def board(x0, extra):
        d = ImageDraw.Draw(S)
        d.rounded_rectangle((x0 - 8, 12, x0 + cell*7 + 8, 28 + cell*7), 12, fill=(0x16, 0x29, 0x4a), outline=(0xc9, 0xa2, 0x4b), width=2)
        def put(n, r, c, s):
            p = OUT + '/%s.webp' % n
            if not os.path.exists(p): return
            im = Image.open(p).convert('RGBA').convert('RGBa').resize((s, s), Image.LANCZOS).convert('RGBA')
            S.alpha_composite(im, (x0 + c*cell + (cell-s)//2, 20 + r*cell + (cell-s)//2))
        for r in range(7):
            for c in range(7):
                n = 'g%d' % random.randrange(5); under = over = None
                if extra:
                    if r == 0: n = ['b_crate1', 'b_crate2', 'b_crate3', 'b_vase2', 'b_vase1', 'b_marble', 'b_drawer0'][c]
                    if r == 1: n = ['b_drawer1', 'b_drawer2', 'b_drawer3', 'b_drawer4', 'sp_arrowh', 'sp_arrowv', 'sp_prop'][c]
                    if r == 2 and c < 2: n = ['sp_bomb', 'sp_orb'][c]
                    if r == 3: over = 'b_ivy'
                    if r == 4: under = 'b_dust1'
                    if r == 5: under = 'b_dust2'
                if under: put(under, r, c, cell)
                put(n, r, c, cell if n.startswith('b_') else cell - 3)
                if over: put(over, r, c, cell)
    board(14, False); board(cell*7 + 44, True)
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
