"""Bogaz Kosku rooms 2-5 (library, kitchen & dining, winter garden, quay & facade), states 0..4.
usage: python rooms2.py ROOM STATES [--res .6667] [--samples 32] [--post] [--out DIR]
  e.g. python rooms2.py 2 0,4            (res < .6 = preview: stays in --out, nothing written to img/)
Materials, mesh helpers, lights and grading come from rooms.py (executed without its command line)."""
import os, sys, math, random, argparse

ap=argparse.ArgumentParser()
ap.add_argument('room',type=int); ap.add_argument('states'); ap.add_argument('--res',type=float,default=.6667)
ap.add_argument('--samples',type=int,default=24); ap.add_argument('--post',action='store_true')
ap.add_argument('--out',default='/home/claude/w/v4')
ARG=ap.parse_args()

_here=os.path.dirname(os.path.abspath(__file__))
_src=open(os.path.join(_here,'rooms.py'),encoding='utf-8').read().split("\nif A.what=='post'")[0]
_argv=sys.argv; sys.argv=['rooms','--out',ARG.out]
__file__=os.path.join(_here,'rooms.py')
exec(compile(_src,'rooms.py','exec'),globals())
sys.argv=_argv

if not os.path.exists(TEX+'/damask.png'): tex_damask(TEX+'/damask.png')

# ================= shared helpers =================
def camera2(loc,lens,shift,yaw=0):
    c=bpy.data.cameras.new('c'); c.lens=lens; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.shift_y=shift
    o=link(bpy.data.objects.new('c',c)); o.location=loc; o.rotation_euler=(rad(90),0,rad(yaw)); bpy.context.scene.camera=o

class group:
    """everything created inside is placed in a local frame (position + rotation about z)"""
    def __init__(s,loc,ang=0): s.loc,s.ang=loc,ang
    def __enter__(s): s.before=set(bpy.context.scene.collection.objects); return s
    def __exit__(s,*a):
        new=set(bpy.context.scene.collection.objects)-s.before
        e=link(bpy.data.objects.new('g',None)); e.location=s.loc; e.rotation_euler=(0,0,s.ang)
        for o in new:
            if o.parent is None: o.parent=e

_cube={}
def ibox(x0,x1,y0,y1,z0,z1,m,rot=None):
    """instanced cube: cheap for books, tiles, planks"""
    if m.name not in _cube:
        vs=[(sx*.5,sy*.5,sz*.5) for sx in (-1,1) for sy in (-1,1) for sz in (-1,1)]
        fs=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        me=bpy.data.meshes.new('c'); me.from_pydata(vs,[],fs); me.materials.append(m); _cube[m.name]=me
    o=link(bpy.data.objects.new('i',_cube[m.name])); o.location=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)
    o.scale=(x1-x0,y1-y0,z1-z0)
    if rot: o.rotation_euler=rot
    return o

_leaf={}
def leaf(p,L,m,rot):
    if m.name not in _leaf:
        vs=[(0,0,0),(.3,.2,.05),(.72,.16,.02),(1,0,-.08),(.72,-.16,.02),(.3,-.2,.05),(.35,0,0),(.72,0,-.02)]
        fs=[(0,1,6),(1,2,7,6),(2,3,7),(3,4,7),(4,5,6,7),(5,0,6)]
        me=bpy.data.meshes.new('lf'); me.from_pydata(vs,[],fs); me.materials.append(m)
        for q in me.polygons: q.use_smooth=True
        _leaf[m.name]=me
    o=link(bpy.data.objects.new('lf',_leaf[m.name])); o.location=p; o.scale=(L,L,L); o.rotation_euler=rot; return o

def leaves(c,rx,ry,rz,n,L,ms,seed,shell=.6):
    r=random.Random(seed)
    for i in range(n):
        while True:
            a,b,d=r.uniform(-1,1),r.uniform(-1,1),r.uniform(-1,1)
            if shell<=a*a+b*b+d*d<=1: break
        leaf((c[0]+a*rx,c[1]+b*ry,c[2]+d*rz),L*r.uniform(.7,1.2),ms[i%len(ms)],(r.uniform(-.8,.8),r.uniform(-.4,.9),r.uniform(0,2*pi)))

def bez(a,b,c,n=16):
    return [tuple((1-t)**2*a[i]+2*t*(1-t)*b[i]+t*t*c[i] for i in range(3)) for t in [k/n for k in range(n+1)]]

def quad(x0,x1,z0,z1,y,m):
    return mesh([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],[(0,1,2,3)],m,uvs=[(0,0),(1,0),(1,1),(0,1)])

def brass(dull=False):
    return mat('6d5a34',.6,.8,name='brassd') if dull else mat('d2a24e',.28,1,name='brass')
def copper(): return mat('c8713f',.24,1,name='copper')
def iron(): return mat('16161a',.4,.9,name='iron')

def debris(st,spots,seed=1):
    for k,(x,y,n,sp) in enumerate(spots): rubble(x,y,n,sp,seed+k)

def web(c,u,v,R,seed): cobweb(c,u,v,R,mat('b8bcc4',.9,emit=.05,name='web'),seed)

def boards(x0,x1,z0,z1,y,n,seed):
    r=random.Random(seed); w=wood(False,'x',True)
    for i in range(n):
        z=z0+(z1-z0)*(i+.5)/n+r.uniform(-.15,.15); a=r.uniform(-.22,.22)
        box(x0-.15,x1+.15,y-.06,y,z-.11,z+.11,w,.012,(0,a,0))

def floor_boards(st,x0,x1,y0,y1,m1,m2,size=.34,seed=2,herring=True):
    D=st==0; r=random.Random(seed)
    box(x0,x1,y0,y1,-.3,-.05,mat('120c09',1),0)
    ms=[wood(True,'y',D),wood(False,'y',D)] if m1 is None else [m1,m2]
    L=size*4; W=size*.55
    nx=int((x1-x0)/(W*1.02))+1; ny=int((y1-y0)/L)+1
    for i in range(nx):
        off=r.random()*L
        for j in range(-1,ny+1):
            if D and r.random()<.12: continue
            ya=y0+j*L+off; yb=min(y1,ya+L-.012); ya=max(y0,ya)
            if yb<=ya: continue
            x=x0+i*W*1.02
            tz=r.uniform(-.025,.012) if D else 0
            ibox(x,x+W,ya,yb,-.05,tz,ms[(i+j+(r.random()<.3))%2],
                 (r.uniform(-.04,.04),r.uniform(-.06,.06),r.uniform(-.02,.02)) if D else None)

def persian(x0,x1,y0,y1,name,tint):
    """rug from the salon painter, hue-shifted for the room"""
    p=TEX+'/rug.png'
    if not os.path.exists(p): tex_rug(p)
    q=TEX+'/%s.png'%name
    if not os.path.exists(q):
        a=np.asarray(Image.open(p).convert('RGB'),np.float32)
        a=a[...,list(tint[0])]*np.array(tint[1],np.float32)
        Image.fromarray(a.clip(0,255).astype(np.uint8)).save(q)
    mesh([(x0,y0,.01),(x1,y0,.01),(x1,y1,.01),(x0,y1,.01)],[(0,1,2,3)],imgmat(q,rough=.95,name=name),uvs=[(0,0),(1,0),(1,1),(0,1)])
    fr=mat('cdbd97',.9,name='fringe')
    for i in range(50):
        x=x0+(x1-x0)*i/49
        for y,d in ((y0,-.09),(y1,.09)): tube([(x,y,.01),(x+.004,y+d,.006)],.006,fr,res=1)

# ================= painted textures =================
def tex_view(path,kind,seed=5):
    """daylight views: 'day' (morning blue) or 'gold' (golden afternoon with garden trees)"""
    W=H=1200; r=random.Random(seed)
    stops={'day':[(0,'6f9fd0'),(.45,'a9cbe6'),(.62,'dceaf2')],'gold':[(0,'7ea4bd'),(.35,'d9d3b0'),(.62,'ffd596')]}[kind]
    hz=.62; col=Image.new('RGB',(1,H))
    for y in range(H):
        t=min(y/H,hz)
        for (a,c1),(b,c2) in zip(stops,stops[1:]):
            if a<=t<=b:
                u=(t-a)/(b-a); col.putpixel((0,y),tuple(int(p+(q-p)*u) for p,q in zip(rgb(c1),rgb(c2))))
    im=col.resize((W,H)); d=ImageDraw.Draw(im,'RGBA')
    def ridge(base,amp,c,s):
        pts=[(0,H)]+[(x,base-amp*(noise.noise((x*.004,s,0))*.9+noise.noise((x*.02,s*2,0))*.25+.5)) for x in range(0,W+9,8)]+[(W,H)]
        d.polygon(pts,fill=rgb(c))
    ridge(int(H*hz),120,'8fa9bd' if kind=='day' else 'a9a488',1.7)
    ridge(int(H*hz)+25,60,'65859a' if kind=='day' else '7c8456',6.1)
    d.rectangle([0,int(H*.66),W,H],fill=rgb('4f86ad' if kind=='day' else '9aa08a'))
    for _ in range(900):
        x=r.uniform(0,W); y=r.uniform(H*.67,H*.86); d.line([(x,y),(x+r.uniform(8,50),y)],fill=(255,240,200,r.randint(50,160)),width=2)
    if kind=='gold':
        for c,base,n in (('5d7a34',.80,110),('3f5f2a',.88,130),('2c4a22',.97,150)):
            for _ in range(n):
                x=r.uniform(-50,W+50); y=H*base+r.uniform(-60,90); s=r.uniform(30,85)
                d.ellipse([x-s,y-s*.8,x+s,y+s*.8],fill=rgb(c))
            d.rectangle([0,min(H-1,int(H*base)+60),W,H],fill=rgb(c))
        for _ in range(26):
            x=r.uniform(0,W); h=r.uniform(140,330); y=H*.8
            d.polygon([(x-24,y),(x-20,y-h*.6),(x,y-h),(x+20,y-h*.6),(x+24,y)],fill=rgb('33552b'))
    im.filter(ImageFilter.GaussianBlur(3)).save(path)

def tex_tile(path):
    """2x2 Iznik-inspired tiles: tulips and carnations in cobalt/turquoise on white"""
    S=512; im=Image.new('RGB',(S,S),rgb('efece2')); d=ImageDraw.Draw(im)
    cob,tur,red=rgb('1b3f8f'),rgb('1f8d9c'),rgb('b1442f')
    def petal(cx,cy,a,L,w,c):
        pts=[]
        for sg in (1,-1):
            for i in (range(13) if sg==1 else range(12,-1,-1)):
                t=i/12; off=sg*sin(t*pi)*w
                pts.append((cx+L*t*cos(a)-off*sin(a),cy+L*t*sin(a)+off*cos(a)))
        d.polygon(pts,fill=c)
    for tx in (0,256):
        for ty in (0,256):
            cx,cy=tx+128,ty+128
            for k in range(4):
                a=k*pi/2+pi/4
                petal(cx,cy,a,118,14,tur); petal(cx+62*cos(a),cy+62*sin(a),a-.9,46,11,cob); petal(cx+62*cos(a),cy+62*sin(a),a+.9,46,11,cob)
            for k in range(4):
                a=k*pi/2
                for j in (-.42,0,.42): petal(cx+26*cos(a),cy+26*sin(a),a+j,76 if j==0 else 62,15,cob)
                petal(cx+50*cos(a),cy+50*sin(a),a,36,7,red)
            d.ellipse([cx-30,cy-30,cx+30,cy+30],fill=cob); d.ellipse([cx-20,cy-20,cx+20,cy+20],fill=rgb('efece2'))
            d.ellipse([cx-11,cy-11,cx+11,cy+11],fill=red)
    for tx in (0,256,512):
        for ty in (0,256,512):
            d.ellipse([tx-44,ty-44,tx+44,ty+44],fill=cob); d.ellipse([tx-30,ty-30,tx+30,ty+30],fill=rgb('efece2'))
            d.ellipse([tx-16,ty-16,tx+16,ty+16],fill=tur)
    for v in (0,255,511): d.line([(v,0),(v,S)],fill=rgb('b9b4a4'),width=5); d.line([(0,v),(S,v)],fill=rgb('b9b4a4'),width=5)
    im.save(path)

def tex_night(path,seed=12):
    W,H=1600,1150; r=random.Random(seed)
    stops=[(0,'070b22'),(.45,'132152'),(.75,'2a3f7c'),(.9,'55608f'),(1,'7a6f8e')]
    col=Image.new('RGB',(1,H))
    for y in range(H):
        t=y/(H-1)
        for (a,c1),(b,c2) in zip(stops,stops[1:]):
            if a<=t<=b:
                u=(t-a)/(b-a); col.putpixel((0,y),tuple(int(p+(q-p)*u) for p,q in zip(rgb(c1),rgb(c2))))
    im=col.resize((W,H)); d=ImageDraw.Draw(im,'RGBA')
    for _ in range(420):
        x=r.uniform(0,W); y=r.uniform(0,H*.72); s=1.2 if r.random()<.92 else 2.6
        d.ellipse([x-s,y-s,x+s,y+s],fill=(235,240,255,r.randint(50,200)))
    def ridge(base,amp,c,s,n):
        ys=[base-amp*(noise.noise((x*.004,s,0))*.9+noise.noise((x*.018,s*2,0))*.3+.6) for x in range(0,W+9,8)]
        d.polygon([(0,H)]+[(i*8,y) for i,y in enumerate(ys)]+[(W,H)],fill=rgb(c))
        for _ in range(n):
            x=r.randrange(0,W); top=ys[x//8]; y=H-(H-top)*r.random()**2*.9-3
            c2=r.choice(('ffd58a','ffc36b','fff0c8','ff9f5c'))
            d.ellipse([x-5,y-5,x+5,y+5],fill=rgb(c2)+(45,)); d.rectangle([x-1,y-1,x+1,y+1],fill=rgb(c2))
    ridge(H-55,120,'1b2452',2.2,260); ridge(H-5,75,'0d1330',8.4,500)
    im.save(path)

# ================= 2: library =================
def bookshelf(w,h,st,seed,z0=0,hole=0):
    """local frame: shelf spans x 0..w, back at y=0, front toward -y. hole = height of fireplace gap in the middle"""
    r=random.Random(seed); wz=wood(False,'z'); wx=wood(False,'x'); g=brass()
    cols=[mat(c,.42,coat=.2,name='bk'+c) for c in ('6e1f2f','1d5a46','16294a','8a5a2a','3b1a12','a8763a','4c1420','d8c8a0','2e5a66')]
    gl=mat('e3b965',.3,1,name='bkgold')
    D=.34
    a,b=(w*.17,w*.83) if hole else (w,w)
    def inhole(x,z): return hole and a-.06<x<b+.06 and z<hole
    for x in (0,w/2,w) if not hole else (0,a-.07,b+.07,w):
        box(x-.045,x+.045,-D-.04,0,z0,h,wz,.012)
        box(x-.018,x+.018,-D-.055,-D-.04,z0+.3,h-.3,wood(True,'z'),.008)
    nz=8; dz=(h-z0-.55)/nz
    for k in range(nz+1):
        z=z0+.5+k*dz
        if hole and z<hole: spans=((0,a-.07),(b+.07,w))
        else: spans=((0,w),)
        for s0,s1 in spans: box(s0,s1,-D,0,z-.04,z,wx,.008)
        if k==nz: break
        x=.06
        while x<w-.1:
            bw=r.uniform(.035,.085)
            if inhole(x,z) or inhole(x+bw,z) or (not hole and abs(x+bw/2-w/2)<.09): x+=bw+.004; continue
            if r.random()<.05: x+=r.uniform(.08,.16); continue
            bh=dz*r.uniform(.62,.86); bd=r.uniform(.22,.29); m=r.choice(cols)
            ibox(x,x+bw,-bd-.02,-.02,z,z+bh,m)
            for q in ((.16,),(.78,.86),(.82,))[r.randrange(3)]:
                ibox(x+.006,x+bw-.006,-bd-.027,-bd-.018,z+bh*q,z+bh*q+.016,gl)
            x+=bw+.004
    for s0,s1 in (((0,a-.07),(b+.07,w)) if hole else ((0,w),)):
        box(s0,s1,-D-.05,0,z0,z0+.46,wx,.02)
        n=max(1,int((s1-s0)/.55))
        for i in range(n):
            u0=s0+(s1-s0)*i/n+.07; u1=s0+(s1-s0)*(i+1)/n-.07
            box(u0,u1,-D-.075,-D-.04,z0+.08,z0+.38,wood(True,'x'),.02); ball(((u0+u1)/2,-D-.09,z0+.23),.022,g)
    box(-.08,w+.08,-D-.12,0,h,h+.16,wx,.04); box(-.04,w+.04,-D-.06,0,h+.16,h+.34,wood(True,'x'),.03)
    box(-.1,w+.1,-D-.15,0,h+.34,h+.42,wx,.03)
    tube([(0,-D-.13,h+.02),(w,-D-.13,h+.02)],.014,g)

def ladder(x,h):
    w=wood(False,'z'); g=brass()
    tube([(-.0,-.47,h),(3.3,-.47,h)],.022,g)
    for dx in (0,.46): tube([(x+dx,-1.22,.06),(x+dx,-.49,h+.03)],.032,w)
    for i in range(1,13):
        t=i/13; y=-1.22+.73*t; z=.06+(h-.03)*t
        box(x,x+.46,y-.07,y+.07,z-.018,z+.018,w,.008)
    for dx in (0,.46):
        ball((x+dx,-1.23,.055),.055,g)
        tube([(x+dx,-.49,h-.02),(x+dx,-.43,h+.09),(x+dx,-.47,h+.06)],.018,g)


def green_wall(st,w,h,y0=0):
    D=st==0
    if D:
        prism([(0,0),(w,0),(w,h),(0,h)],y0,y0+.2,wallpaper(0))
    else:
        box(0,w,y0,y0+.2,0,h,mat('163c31',.62,name='green'),0)
        for z,t in ((1.05,.06),(5.25,.07),(h-.1,.1)):
            box(0,w,y0-.06-t*.4,y0,z-t,z+t,wood(False,'x'),.02)

def desk(st):
    w=wood(False,'x'); g=brass()
    box(-.95,.95,-.48,.48,.86,.96,w,.03); box(-.86,.86,-.4,.4,.96,.968,mat('1f4f3a',.55),.004)
    tube([(-.95,-.49,.9),(.95,-.49,.9)],.012,g)
    for x in (-.68,.68):
        box(x-.24,x+.24,-.4,.4,.1,.86,w,.025)
        for k in range(3):
            box(x-.19,x+.19,-.43,-.39,.17+k*.23,.35+k*.23,wood(True,'x'),.015); ball((x,-.45,.26+k*.23),.024,g)
    box(-.46,.46,-.4,-.36,.68,.86,w,.01); ball((0,-.42,.77),.026,g)
    # open book, inkwell, stacked books
    for s in (-1,1): box(s*.02,s*.3,-.3,.05,.97,.995,mat('efe4c8',.7),.006,(0,s*rad(-4),0))
    lathe([(0,0),(.05,0),(.06,.05),(.02,.09),(.025,.11),(0,.11)],(.45,-.15,.968),mat('101820',.1),16)
    tube([(.45,-.15,1.05),(.52,-.13,1.25),(.56,-.11,1.32)],.012,mat('e9e2d0',.7),taper=[.3,1.4,.2])
    for k,c in enumerate(('6e1f2f','16294a','8a5a2a')): box(.52,.84,.02,.26,.97+k*.055,1.02+k*.055,mat(c,.45),.008,(0,0,.18*k-.2))

def desk_lamp(c,lit):
    g=brass(); x,y,z=c
    lathe([(0,0),(.14,0),(.15,.03),(.05,.07),(.025,.12),(.03,.4),(.02,.5),(0,.5)],c,g,28)
    lathe([(.25,.45),(.2,.6),(.08,.7),(0,.71)],c,mat('2a7a58',.2,emit=1.1 if lit else 0,name='shade%d'%lit),32)
    tube([(x+.25*cos(t/32*2*pi),y+.25*sin(t/32*2*pi),z+.45) for t in range(32)],.014,g,True,2)
    if lit: light('POINT',(x,y,z+.4),22,'ffb866',.07)

def globe(c):
    g=brass(); x,y,z=c; w=wood(False,'z')
    for k in range(3):
        a=2*pi*k/3+.4
        tube([(x+.34*cos(a),y+.34*sin(a),.02),(x+.16*cos(a),y+.16*sin(a),.3),(x,y,.48)],.035,w)
    lathe([(0,.46),(.09,.5),(.05,.6),(0,.62)],(x,y,0),g,16)
    p=TEX+'/globe.png'
    if not os.path.exists(p):
        W,H=512,256; im=Image.new('RGB',(W,H),rgb('1f5f70')); d=ImageDraw.Draw(im); r=random.Random(7)
        for _ in range(17):
            cx,cy=r.uniform(0,W),r.uniform(40,H-40); n=28; R=r.uniform(20,55)
            d.polygon([(cx+R*cos(2*pi*i/n)*r.uniform(.5,1.4),cy+R*.8*sin(2*pi*i/n)*r.uniform(.5,1.3)) for i in range(n)],fill=rgb(r.choice(('d2b274','c49a5a','a8a060'))))
        for k in range(1,8): d.line([(k*64,0),(k*64,H)],fill=rgb('d9c89a'))
        for k in range(1,6): d.line([(0,k*43),(W,k*43)],fill=rgb('d9c89a'))
        im.save(p)
    R=.34; C=(x,y,.98); seg=40; nl=20
    vs=[(C[0]+R*sin(pi*i/nl)*cos(2*pi*j/seg),C[1]+R*sin(pi*i/nl)*sin(2*pi*j/seg),C[2]+R*cos(pi*i/nl)) for i in range(nl+1) for j in range(seg+1)]
    fs=[(i*(seg+1)+j,(i+1)*(seg+1)+j,(i+1)*(seg+1)+j+1,i*(seg+1)+j+1) for i in range(nl) for j in range(seg)]
    mesh(vs,fs,imgmat(p,rough=.2,name='globe'),True,uvs=[(j/seg,1-i/nl) for i in range(nl+1) for j in range(seg+1)])
    tube([(x+.38*cos(t),y,C[2]+.38*sin(t)) for t in [-pi/2+i*1.6*pi/32 for i in range(33)]],.016,g)




# ================= 3: kitchen & dining =================
def tilewall(D):
    k=('tilew',D)
    if k in _M: return _M[k]
    p=TEX+'/tile.png'
    if not os.path.exists(p): tex_tile(p)
    m=mat('ffffff',.14 if not D else .7,name=k)
    g=nd(m,'ShaderNodeNewGeometry'); s=nd(m,'ShaderNodeSeparateXYZ'); ln(m,g.outputs['Position'],s.inputs[0])
    add=nd(m,'ShaderNodeMath',operation='ADD'); ln(m,s.outputs[0],add.inputs[0]); ln(m,s.outputs[1],add.inputs[1])
    c=nd(m,'ShaderNodeCombineXYZ'); ln(m,add.outputs[0],c.inputs[0]); ln(m,s.outputs[2],c.inputs[1])
    mp=nd(m,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.25,1.25,1); mp.inputs['Location'].default_value=(.5,0,0); ln(m,c.outputs[0],mp.inputs[0])
    t=nd(m,'ShaderNodeTexImage'); t.image=bpy.data.images.load(p); ln(m,mp.outputs[0],t.inputs[0])
    col=t.outputs['Color']
    if D:
        v=position(m)
        col=mix(m,.55,col,'6e6a5e')
        col=mix(m,ramp(m,noisen(m,position(m,(2.5,2.5,.4)),1.3,7,.68),[(.44,0.0),(.64,1.0)]),col,'3a332a')
        n=noisen(m,v,.8,9,.68)
        col=mix(m,ramp(m,n,[(.50,0.0),(.508,1.0)]),col,ramp(m,noisen(m,v,3,8,.7),[(.35,'54483a'),(.65,'8f8474')]))
        bump(m,n,.8,.05)
    ln(m,col,bsdf(m).inputs['Base Color']); return m

def window_day(x,z0,z1,w,st,view):
    """opening in front of the wall showing an emissive view (local back wall at y=0)"""
    D=st==0
    vm=imgmat(view,emit=1.05 if not D else .5,name='view')
    pts=[(x-w,z0),(x+w,z0)]+[(x+w*cos(t),z1+w*sin(t)) for t in [i*pi/16 for i in range(17)]]
    H=z1+w-z0
    mesh([(p[0],-.015,p[1]) for p in pts],[tuple(range(len(pts)))],vm,uvs=[(.15+.7*(p[0]-x+w)/(2*w),.12+.6*(p[1]-z0)/H) for p in pts])
    fr=mat('5d544a',.85) if D else mat('e9e4d6',.35,coat=.3,name='wframe')
    path=[(x-w,-.05,z0)]+arc(x,z1,w,pi,0,y=-.05)+[(x+w,-.05,z0)]
    tube(path,.07,fr,res=3)
    for xx in (x-w/3,x+w/3): tube([(xx,-.04,z0),(xx,-.04,z1+w*.92)],.022,fr,res=1)
    for k in (.0,.5,1.0): tube([(x-w,-.04,z0+(z1-z0)*k),(x+w,-.04,z0+(z1-z0)*k)],.022,fr,res=1)
    box(x-w-.12,x+w+.12,-.22,0,z0-.1,z0,marble('e6ddcb','b8ab95','7d6f5c',dirty=1 if D else 0),.03)
    if D: boards(x-w,x+w,z0+.3,z1,-.14,2,int(x*7)+20)
    else: light('AREA',(x,-.4,(z0+z1)/2+.2),30,'dcecff',1.0,(x*.3,-4,.5))

def cabinet_run(x0,x1,st):
    blue=mat('173a78',.3,coat=.4,name='cabblue'); g=brass(); mb=marble('ece8de','c9c4b8','8f8a80',name='counter')
    box(x0,x1,-.62,0,.12,.98,blue,.02); box(x0+.03,x1-.03,-.55,0,0,.12,mat('101a30',.8),0)
    box(x0-.03,x1+.03,-.7,0,.98,1.07,mb,.02)
    n=max(1,round((x1-x0)/.6))
    for i in range(n):
        a=x0+(x1-x0)*i/n+.05; b=x0+(x1-x0)*(i+1)/n-.05
        box(a,b,-.655,-.61,.2,.66,blue,.02); box(a+.07,b-.07,-.665,-.645,.27,.59,mat('1d478f',.3,coat=.4,name='cabb2'),.012)
        box(a,b,-.655,-.61,.72,.93,blue,.02)
        for z in (.825,.56): tube([((a+b)/2-.07,-.69,z),((a+b)/2+.07,-.69,z)],.014,g)

def pan(x,z,r,handle=.3):
    c=copper()
    tube([(x,-.19,z+r+handle),(x,-.19,z+r*.8)],.022,c)
    ball((x,-.16,z),r,c,sc=(1,.32,1),sub=4)
    tube([(x+r*.98*cos(t/32*2*pi),-.19,z+r*.98*sin(t/32*2*pi)) for t in range(32)],.022,c,True,3)
    ball((x,-.19,z+r+handle),.028,iron())

def stove(st):
    mb=marble('ece8de','c9c4b8','8f8a80',name='counter'); g=brass(); c=copper(); e=mat('121216',.25,.6,name='enamel')
    box(-.9,.9,-.82,0,.1,1.02,e,.04)
    for x in (-.82,.82):
        for y in (-.74,-.1): tube([(x,y,.0),(x,y,.12)],.06,g)
    box(-.96,.96,-.9,0,1.02,1.1,mat('2a2a30',.3,.9),.02)
    tube([(-.92,-.93,.98),(.92,-.93,.98)],.024,g)
    for x in (-.45,.45):
        box(x-.34,x+.34,-.86,-.8,.22,.76,mat('1c1c22',.2,.7),.03)
        tube([(x-.22,-.9,.68),(x+.22,-.9,.68)],.018,g)
        tube([(x-.28,-.87,.28),(x+.28,-.87,.28),(x+.28,-.87,.6),(x-.28,-.87,.6)],.01,g,True,2)
    for x in (-.66,-.33,0,.33,.66): lathe([(0,0),(.04,0),(.03,.035),(0,.04)],(x,-.9,.82),g,14); ball((x,-.87,.86),.035,g)
    for x in (-.55,.0,.55): tube([(x+.19*cos(t/24*2*pi),-.45+.19*sin(t/24*2*pi),1.12) for t in range(24)],.022,iron(),True,2)
    # copper pot and kettle
    lathe([(0,0),(.22,0),(.24,.04),(.24,.28),(.26,.3),(.22,.32),(.08,.38),(0,.39)],(-.52,-.45,1.13),c,32); ball((-.52,-.45,1.55),.04,g)
    lathe([(0,0),(.17,0),(.21,.1),(.16,.22),(.06,.28),(.04,.32),(0,.33)],(.52,-.45,1.13),c,32)
    tube([(.68,-.45,1.22),(.8,-.45,1.32),(.86,-.45,1.45)],.028,c,taper=[1.3,1,.7]); tube([(.38,-.45,1.36),(.52,-.45,1.62),(.66,-.45,1.36)],.018,iron())
    # hood
    def frustum(z0,z1,w0,w1,d0,d1,m):
        vs=[(-w0,-d0,z0),(w0,-d0,z0),(w0,0,z0),(-w0,0,z0),(-w1,-d1,z1),(w1,-d1,z1),(w1,0,z1),(-w1,0,z1)]
        mesh(vs,[(0,1,5,4),(1,2,6,5),(3,0,4,7),(4,5,6,7),(0,3,2,1)],m,bev=.015)
    hm=mat('b8673a',.34,1,name='hood')
    frustum(2.55,3.45,1.12,.46,.86,.42,hm); frustum(3.45,5.6,.46,.4,.42,.36,hm)
    box(-1.18,1.18,-.93,0,2.42,2.6,c,.04); tube([(-1.18,-.95,2.51),(1.18,-.95,2.51)],.022,g)
    for z,w,d in ((3.47,.5,.45),(4.4,.47,.42)): box(-w,w,-d,0,z-.04,z+.04,g,.012)
    for i in range(17): ball((-1.04+i*.13,-.945,2.45),.014,g)
    for i in (-2,-1,0,1,2): tube([(i*.42,-.87,2.62),(i*.19,-.43,3.42)],.01,g,res=2)
    light('AREA',(0,-.5,2.38),18,'ffc98a',1.0,(0,-.4,0))

def plate_at(p,r=.17):
    lathe([(0,0),(r*.62,0),(r*.7,.012),(r,.032),(r*.98,.04),(r*.68,.022),(0,.018)],p,mat('f4f2ec',.08,name='porc'),32)
    for rr,z in ((r*.95,.042),(r*.55,.024)):
        tube([(p[0]+rr*cos(t/28*2*pi),p[1]+rr*sin(t/28*2*pi),p[2]+z) for t in range(28)],.007,mat('17357e',.15,name='cob'),True,2)


def vase(c,s,seed=1): iznik(c,s,seed)

def chair(st):
    """high-backed walnut dining chair with blue seat, local: back on -x, faces +x"""
    w=wood(False,'z'); seat=mat('1d3f80',.85,name='seat')
    box(-.26,.26,-.25,.25,.5,.57,w,.015); rbox((.01,0,.6),(.46,.44,.08),seat,0,.035)
    for y in (-.21,.21):
        tube([(.21,y,.53),(.23,y,.0)],.032,w,taper=[1.1,.7])
        tube([(-.25,y,.0),(-.22,y,.55),(-.27,y,1.05),(-.34,y,1.5)],.035,w)
    for z,x in ((1.46,-.335),(1.3,-.305),(.82,-.245)): tube([(x,-.21,z),(x-.03,0,z+.05),(x,.21,z)],.033,w)
    for y in (-.09,0,.09): tube([(-.255,y,.86),(-.33,y,1.45)],.02,w)
    for y in (-.21,.21): ball((-.345,y,1.53),.042,brass())



def pendant(x,y,z):
    g=brass(); c=copper()
    tube([(x,y,6.3),(x,y,z+.3)],.01,iron())
    lathe([(.3,0),(.27,.09),(.17,.2),(.06,.27),(.04,.34),(0,.35)],(x,y,z),c,32)
    lathe([(.285,.005),(.25,.09),(.15,.185),(0,.22)],(x,y,z),mat('fff0d0',.6,emit=2.2,ecol='ffd9a0',name='pin'),32)
    tube([(x+.3*cos(t/32*2*pi),y+.3*sin(t/32*2*pi),z) for t in range(32)],.014,g,True,2)
    ball((x,y,z+.04),.07,mat('fff2d8',.5,emit=12,name='bulb'))
    light('POINT',(x,y,z-.12),22,'ffc580',.1)


# ================= 4: winter garden =================




def pot(c,s,m=None):
    m=m or mat('b4603a',.65,name='terra')
    lathe([(0,0),(.55,0),(.6,.06),(.82,.75),(.96,.8),(.96,.98),(.82,.98),(.8,.9),(0,.88)],c,mat('b4603a',.65,name='terra') if m is None else m,28) if False else \
    lathe([(0,0),(.55*s,0),(.6*s,.06*s),(.82*s,.75*s),(.96*s,.8*s),(.96*s,.98*s),(.82*s,.98*s),(.8*s,.9*s),(0,.88*s)],c,m,28)


def big_palm(x,y,s,h,seed):
    r=random.Random(seed)
    pot((x,y,0),.42*s,marble('e8e0d0','c6bca8','938977',.3,name='urn'))
    trunk=mat('6a5030',.9,name='ptrunk')
    for i in range(12):
        z=.38*s+h*i/12; lathe([(.085*s,0),(.11*s,h/12*.8),(.07*s,h/12)],(x,y,z),trunk,12)
    top=(x,y,.38*s+h)
    ms=[mat('26602c',.4,name='pm1'),mat('46862f',.4,name='pm2')]; st_=mat('57661f',.6,name='pst')
    for i in range(15):
        a=2*pi*i/15+r.uniform(-.3,.3); el=r.uniform(.3,2.0)
        frond(top,(cos(a),sin(a)*.6,el),s*r.uniform(1.0,1.45),ms[i%2],st_,seed+i)

def vine(pts,seed,n=5,flower=None):
    r=random.Random(seed)
    ms=[mat('2c6228',.45,name='v1'),mat('4f8b30',.45,name='v2')]
    path=[]
    for i in range(len(pts)-1):
        for k in range(4):
            t=k/4; path.append(tuple(pts[i][j]*(1-t)+pts[i+1][j]*t+r.gauss(0,.04) for j in range(3)))
    tube(path,.012,mat('46512a',.8,name='vst'),res=1)
    for p in path:
        for _ in range(n):
            q=(p[0]+r.gauss(0,.08),p[1]+r.gauss(0,.08),p[2]+r.gauss(0,.09))
            leaf(q,r.uniform(.07,.13),ms[r.randrange(2)],(r.uniform(-1,1),r.uniform(-.3,1.2),r.uniform(0,2*pi)))
        if flower and r.random()<.3:
            for _ in range(8): ball((p[0]+r.gauss(0,.05),p[1]-.07+r.gauss(0,.03),p[2]+r.gauss(0,.06)),.022,mat(flower,.6,name='vf'+flower),sc=(1,1,.7),sub=1)



def lantern(x,y,z,hang=None,s=1.0):
    g=brass(); glow=mat('ffd591',.5,emit=3.4,ecol='ffb45a',name='lg')
    if hang: tube([(x,y,hang),(x,y,z+.5*s)],.008,iron(),res=1)
    lathe([(0,0),(.12*s,0),(.12*s,.04*s),(0,.04*s)],(x,y,z),g,6)
    lathe([(.085*s,.05*s),(.11*s,.3*s),(0,.3*s)],(x,y,z),glow,6)
    for k in range(6):
        a=2*pi*k/6; tube([(x+.09*s*cos(a),y+.09*s*sin(a),z+.04*s),(x+.115*s*cos(a),y+.115*s*sin(a),z+.31*s)],.01*s,g,res=1)
    lathe([(.14*s,.3*s),(.05*s,.4*s),(.02*s,.42*s),(0,.47*s)],(x,y,z),g,6)
    tube([(x+.04*s*cos(t),y,z+.5*s+.04*s*sin(t)) for t in [i*pi/8 for i in range(16)]],.008,g,True,1)
    light('POINT',(x,y-.2,z+.18*s),7*s,'ffa850',.12)

def weeds(x,y,n,seed,h=.7):
    r=random.Random(seed); ms=[mat('5a5a2c',.9,name='dry'),mat('3f4a24',.9,name='dry2'),mat('6a4a26',.9,name='dry3')]
    for i in range(n):
        bx=x+r.gauss(0,.28); by=y+r.gauss(0,.18); hh=r.uniform(.2,h)
        tube(bez((bx,by,0),(bx+r.gauss(0,.1),by,hh),(bx+r.gauss(0,.3),by+r.gauss(0,.2),hh*r.uniform(.6,1)),6),.007,ms[i%3],res=1,taper=[1,1,.8,.7,.5,.3,.1])
        for _ in range(3): leaf((bx+r.gauss(0,.1),by+r.gauss(0,.08),r.uniform(.03,hh*.6)),r.uniform(.08,.16),ms[r.randrange(3)],(r.uniform(-1,1),r.uniform(-1,1),r.uniform(0,6)))


# ================= 5: quay and facade =================



def cypress(x,y,h,w):
    ms=[mat('12342a',.85,name='cy1'),mat('1f4a36',.85,name='cy2')]
    lathe([(0,0),(w*.55,h*.1),(w*.72,h*.32),(w*.5,h*.68),(w*.16,h*.9),(0,h)],(x,y,.4),ms[0],20)
    r=random.Random(int(x*31+h*7)&1023)
    for i in range(650):
        t=r.random(); rr=np.interp(t,(0,.1,.32,.68,.9,1),(0,.6,.8,.56,.2,0))*w; a=r.uniform(pi,2*pi)
        leaf((x+rr*cos(a),y+rr*sin(a),.4+h*t),.16,ms[i%2],(r.uniform(-.5,.5),-1.2+r.uniform(-.4,.4),a))


def hull(L,W,H):
    """kayik: slender clinker hull, local x along length"""
    n=40; K=9; vs=[]
    for i in range(n+1):
        t=i/n*2-1; wd=W*(1-abs(t)**2.4)**.8+.012; sheer=H*.55+H*.75*abs(t)**3
        for k in range(K):
            b=pi*k/(K-1); vs.append((t*L/2,-wd*cos(b),sheer-(sheer+.06)*sin(b)**.65))
    fs=[(i*K+k,i*K+k+1,(i+1)*K+k+1,(i+1)*K+k) for i in range(n) for k in range(K-1)]
    mesh(vs,fs,mat('5a2a12',.22,coat=.7,name='hullw'),True)
    g=brass(); ivory=mat('efe3cb',.35,name='bi')
    def line(k,dz,r_,m,out=1.0): tube([(vs[i*K+k][0],vs[i*K+k][1]*out,vs[i*K+k][2]+dz) for i in range(n+1)],r_,m,res=3)
    for k in (0,K-1):
        line(k,.02,.034,g); line(k,-.07,.02,ivory,1.02)
    for k in (1,K-2): line(k,0,.012,wood(True,'x'),1.02)
    for i in (10,17,24,31):
        a=vs[i*K]; box(a[0]-.07,a[0]+.07,a[1]+.04,-a[1]-.04,H*.3,H*.36,wood(False,'x'),.012)
    rbox((-L*.24,0,H*.44),(L*.14,W*1.2,.1),mat('7a1f30',.8,name='bcush'),0,.04)
    for e in (-1,1):
        a=vs[0] if e<0 else vs[n*K]
        tube(bez((a[0],0,a[2]),(a[0]+e*.22,0,a[2]+.08),(a[0]+e*.16,0,a[2]+.34),10),.026,g,taper=[1.3-i*.08 for i in range(11)])
    for s_ in (-1,1):
        tube([(.3,s_*W*.3,H*.5),(.9,s_*W*1.7,H*.62),(1.35,s_*W*2.2,H*.2)],.022,wood(False,'x'),taper=[.8,1,2.4])


def lamp_post(x,y,z,lit):
    g=brass()
    tube([(x,y,z),(x,y,z+1.25)],.028,iron()); lathe([(0,0),(.1,0),(.04,.08),(0,.08)],(x,y,z),iron(),16)
    lathe([(.07,0),(.11,.22),(0,.22)],(x,y,z+1.25),mat('ffd591',.5,emit=5,ecol='ffb45a',name='lp') if lit else mat('28324a',.1,.5,name='lpd'),6)
    lathe([(.14,.22),(.04,.32),(0,.38)],(x,y,z+1.25),g,6)
    if lit: light('POINT',(x,y-.2,z+1.36),18,'ffa850',.1)

def string_lanterns(a,b,sag,n):
    mid=((a[0]+b[0])/2,(a[1]+b[1])/2,min(a[2],b[2])-sag)
    pts=bez(a,mid,b,n*3)
    tube(pts,.007,iron(),res=1)
    cols=('ffb04a','ffd27a','ff8a4a')
    for k,p in enumerate(pts[2::3]):
        c=cols[k%3]
        ball((p[0],p[1],p[2]-.1),.075,mat(c,.5,emit=3.6,name='sl'+c),sc=(1,1,1.2),sub=3)
        for dz in (-.01,-.19): lathe([(0,0),(.035,0),(0,.02)],(p[0],p[1],p[2]+dz),brass(),10)



# =====================================================================
#                     BOGAZ KISLASI : places 2..9 + map
# =====================================================================
def ashlar(D,c1='b9a282',c2='a58c6c',mortar='8c7a62',sc=1.0,name='st'):
    """coursed stone / brick in world space; D = derelict (stains, fallen render)"""
    k=('ash',name,D)
    if k in _M: return _M[k]
    m=mat(c1,.85 if not D else .95,name=k)
    g=nd(m,'ShaderNodeNewGeometry'); s=nd(m,'ShaderNodeSeparateXYZ'); ln(m,g.outputs['Position'],s.inputs[0])
    add=nd(m,'ShaderNodeMath',operation='ADD'); ln(m,s.outputs[0],add.inputs[0]); ln(m,s.outputs[1],add.inputs[1])
    c=nd(m,'ShaderNodeCombineXYZ'); ln(m,add.outputs[0],c.inputs[0]); ln(m,s.outputs[2],c.inputs[1])
    br=nd(m,'ShaderNodeTexBrick'); br.inputs['Color1'].default_value=lin(c1); br.inputs['Color2'].default_value=lin(c2)
    br.inputs['Mortar'].default_value=lin(mortar); br.inputs['Scale'].default_value=1.4*sc; br.inputs['Mortar Size'].default_value=.012
    ln(m,c.outputs[0],br.inputs['Vector']); col=br.outputs['Color']; v=position(m)
    col=mix(m,ramp(m,noisen(m,v,1.3,6,.65),[(.42,0.0),(.75,.55)]),col,c2)
    if D:
        col=mix(m,.4,col,'5c5a50')
        col=mix(m,ramp(m,noisen(m,position(m,(2.5,2.5,.4)),1.2,7,.68),[(.44,0.0),(.63,1.0)]),col,'2a2620')
        n=noisen(m,v,.75,9,.68)
        col=mix(m,ramp(m,n,[(.53,0.0),(.54,1.0)]),col,'6d3f30'); bump(m,n,1.0,.09)
    else: bump(m,br.outputs['Fac'],-.35,.02)
    ln(m,col,bsdf(m).inputs['Base Color']); return m

def plaster(D,col,name):
    k=('pl',name,D)
    if k in _M: return _M[k]
    if not D: return mat(col,.8,name=k)
    m=mat(col,.95,name=k); v=position(m)
    c=mix(m,.45,col,'6a675c')
    c=mix(m,ramp(m,noisen(m,position(m,(2.5,2.5,.4)),1.2,7,.68),[(.44,0.0),(.63,1.0)]),c,'332d26')
    n=noisen(m,v,.8,9,.68); c=mix(m,ramp(m,n,[(.52,0.0),(.53,1.0)]),c,'70402f'); bump(m,n,1.0,.08)
    ln(m,c,bsdf(m).inputs['Base Color']); return m

def setup(st,loc,lens,shift,yaw=0,world=('8a94a6','4a4038'),wstr=(.45,.4)):
    s,bg=scene(int(1080*ARG.res),int(1920*ARG.res),ARG.samples)
    s.cycles.adaptive_threshold=.15; s.cycles.use_light_tree=True; s.cycles.max_bounces=3
    camera2(loc,lens,shift,yaw)
    bg.inputs[0].default_value=lin(world[0] if st==0 else world[1]); bg.inputs[1].default_value=wstr[0 if st==0 else 1]
    return s

def view(kind):
    p=TEX+'/%s.png'%kind
    if not os.path.exists(p): tex_view(p,kind)
    return p

def vault(half,spring,rise,y0,y1,m,D=False,seed=1,ribs=(),rm=None,cx=0):
    """barrel vault along y; D leaves holes"""
    r=random.Random(seed); n=18
    if D:
        dk=mat('0c0908',.95,name='attic')
        for i in range(n):
            t0=pi-pi*i/n; t1=pi-pi*(i+1)/n; R,S=half+.5,rise+.5
            mesh([(cx+R*cos(t0),y0,spring+S*sin(t0)),(cx+R*cos(t1),y0,spring+S*sin(t1)),(cx+R*cos(t1),y1,spring+S*sin(t1)),(cx+R*cos(t0),y1,spring+S*sin(t0))],[(0,1,2,3)],dk)
    ny=int((y1-y0)/.9)+1
    for j in range(ny):
        a=y0+(y1-y0)*j/ny; b=y0+(y1-y0)*(j+1)/ny
        for i in range(n):
            if D and r.random()<.07 and 3<i<n-3: continue
            t0=pi-pi*i/n; t1=pi-pi*(i+1)/n
            p0=(cx+half*cos(t0),spring+rise*sin(t0)); p1=(cx+half*cos(t1),spring+rise*sin(t1))
            mesh([(p0[0],a,p0[1]),(p1[0],a,p1[1]),(p1[0],b,p1[1]),(p0[0],b,p0[1])],[(0,1,2,3)],m)
    for y in ribs:
        pts=[(cx+(half-.1)*cos(pi-pi*i/28),y,spring+(rise-.1)*sin(pi-pi*i/28)) for i in range(29)]
        if D and r.random()<.5: pts=pts[:r.randrange(10,20)]
        tube(pts,.13,rm or m,res=2)

def arch_fill(half,spring,rise,y,m,cx=0):
    """end wall filling a vault"""
    pts=[(cx-half,0),(cx+half,0)]+[(cx+half*cos(pi*i/24),spring+rise*sin(pi*i/24)) for i in range(25)]
    prism(pts,y,y+.2,m)

def pennant(x,y,z,h=1.6,w=.55,D=False):
    """plain burgundy-gold swallowtail banner hanging from a rod"""
    red=mat('6e1f2f' if not D else '3a2a2c',.85,name='pen%d'%D); g=brass(D)
    n=8
    pts=lambda u,v:(x-w/2+w*u,y-.03*sin(u*pi*3)*(v+.2),z-v*(h-(.28*h)*(1-abs(u*2-1))*(1 if v>0 else 0)))
    cloth(pts,12,8,red,.008)
    tube([(x-w/2-.08,y,z+.02),(x+w/2+.08,y,z+.02)],.022,g)
    for s in (-1,1): ball((x+s*(w/2+.1),y,z+.02),.04,g)
    if not D:
        for u in (.08,.92): tube([pts(u,v/8) for v in range(9)],.014,g,res=2)
        lathe([(0,-.001),(w*.2,0),(0,.001)],(x,y-.06,z-h*.33),g,4,.05) if False else None
        c=(x,y-.06,z-h*.34); d=w*.2
        prism([(c[0]-d,c[2]),(c[0],c[2]-d*1.3),(c[0]+d,c[2]),(c[0],c[2]+d*1.3)],y-.06,y-.045,g)

def bunting(a,b,sag,n):
    mid=((a[0]+b[0])/2,(a[1]+b[1])/2,min(a[2],b[2])-sag); pts=bez(a,mid,b,n*3)
    tube(pts,.008,mat('3a2a1c',.8,name='cord'),res=1)
    ms=[mat('7a1f30',.8,name='bu0'),mat('d2a24e',.45,.6,name='bu1'),mat('e9dfc8',.8,name='bu2')]
    for k,i in enumerate(range(1,len(pts)-2,3)):
        p,q=pts[i],pts[i+2]
        mesh([p,q,((p[0]+q[0])/2,p[1]-.02,min(p[2],q[2])-.24)],[(0,1,2)],ms[k%3])

def derelict(spots,webs=(),planks=(),seed=1):
    debris(0,spots,seed)
    r=random.Random(seed+7)
    for x,y,n in planks:
        for i in range(n):
            box(x-.7,x+.7,y-.07,y+.07,0,.06,wood(True,'x',True),.008,(r.uniform(-.2,.2),r.uniform(-.25,.25),r.uniform(0,pi)))
            o=bpy.context.scene.collection.objects[-1]; o.location=(x+r.gauss(0,.4),y+r.gauss(0,.3),.08+i*.03)
    for k,(c,u,v,R) in enumerate(webs): web(c,u,v,R,seed+k)

def materials_pile(x,y):
    for k in range(5): box(x,x+1.4,y+k*.17,y+k*.17+.13,0,.09,wood(False,'x'),.012,(0,0,.06*k))
    for k in range(4): box(x+.1+k*.02,x+.5,y-.45,y-.2,k*.12,k*.12+.11,ashlar(False),.015)
    lathe([(0,0),(.17,0),(.2,.3),(.19,.31),(0,.29)],(x+1.2,y-.3,0),mat('6a7078',.35,.9),24)

def lamp_hang(x,y,z,top,power,s=1.0):
    g=brass()
    tube([(x,y,top),(x,y,z+.3*s)],.012,iron(),res=1)
    lathe([(.3*s,0),(.2*s,.14*s),(.06*s,.22*s),(0,.3*s)],(x,y,z),g,24)
    ball((x,y,z-.04*s),.12*s,mat('ffe2b0',.5,emit=7,ecol='ffc070',name='globelamp'),sc=(1,1,1.15),sub=3)
    tube([(x+.3*s*cos(t/24*2*pi),y+.3*s*sin(t/24*2*pi),z) for t in range(24)],.016,g,True,2)
    light('POINT',(x,y,z-.22*s),power,'ffbc74',.14)

# ================= 2: kogus (dormitory) =================
def iron_bed(st,made=True):
    """local: head at +x (against wall), foot toward -x, length 1.9, width .9"""
    D=st==0; fr=mat('4a2f22',.8,.5,name='rbed') if D else mat('20242c',.35,.9,name='bedfr'); g=brass(D)
    for x,h in ((-.95,.82),(.95,1.25)):
        for y in (-.45,.45):
            tube([(x,y,0),(x,y,h)],.035,fr); ball((x,y,h+.04),.055,g,sub=3)
        for z in (h-.04,h*.55): tube([(x,-.45,z),(x,.45,z)],.022,fr)
        for k in range(1,5): tube([(x,-.45+k*.18,h*.55),(x,-.45+k*.18,h-.04)],.012,fr,res=1)
    for y in (-.45,.45): tube([(-.95,y,.36),(.95,y,.36)],.03,fr)
    if D or not made:
        for k in range(8): tube([(-.9+k*.25,-.45,.36),(-.9+k*.25,.45,.36)],.01,fr,res=1)
        return
    rbox((0,0,.45),(1.86,.88,.17),mat('e6dfcf',.9,name='matt'),0,.06)
    bl=mat('1f3158',.93,name='blanket')
    rbox((-.28,0,.56),(1.33,.93,.09),bl,0,.04)
    for y in (-.468,.468): box(-.94,.38,y-.004,y+.004,.53,.555,mat('8a2638',.8,name='stripe'),0)
    for x in (-.68,-.55): box(x,x+.07,-.47,.47,.603,.61,mat('8a2638',.8,name='stripe'),.002)
    box(.33,.52,-.47,.47,.54,.62,mat('f2ecdd',.9,name='sheet'),.025)
    rbox((.72,0,.6),(.36,.68,.13),mat('f2ecdd',.9,name='sheet'),0,.06)

def footlocker():
    w=wood(False,'y'); g=brass()
    box(-.2,.2,-.34,.34,0,.34,w,.02); box(-.215,.215,-.355,.355,.34,.41,wood(True,'y'),.025)
    for y in (-.24,.24): box(-.222,.222,y-.025,y+.025,0,.415,g,.004)
    box(-.232,-.215,-.05,.05,.27,.37,g,.004)

def boots(x,y):
    m=mat('17100c',.22,coat=.4,name='boot'); s=mat('3a2416',.7,name='sole')
    for dy in (-.09,.09):
        lathe([(.0,.04),(.07,.04),(.062,.18),(.078,.36),(.07,.37),(0,.34)],(x,y+dy,0),m,14)
        ball((x-.07,y+dy,.065),.07,m,sc=(1.5,.85,.8),sub=3)
        box(x-.18,x+.07,y+dy-.062,y+dy+.062,0,.025,s,.008)

def tall_locker(st):
    """local: front toward -y"""
    w=wood(False,'z'); g=brass()
    box(-.42,.42,-.42,0,.08,2.05,w,.02); box(-.47,.47,-.47,0,2.05,2.14,wood(True,'x'),.025)
    for x in (-.2,.2):
        box(x-.17,x+.17,-.45,-.41,.18,1.95,wood(True,'z'),.018); box(x-.12,x+.12,-.465,-.44,.28,1.85,w,.02)
        ball((x+(.11 if x<0 else -.11),-.49,1.1),.028,g)
    for x in (-.36,.36): box(x-.05,x+.05,-.4,-.05,0,.09,wood(True,'z'),.008)

def cast_stove(st):
    ir=iron(); g=brass()
    box(-.55,.55,-.55,.55,0,.07,mat('6a3a2c',.8,name='tilebase'),.02)
    for x in (-.26,.26):
        for y in (-.26,.26): tube([(x,y,.05),(x*.7,y*.7,.3)],.05,ir)
    lathe([(0,.26),(.36,.27),(.4,.34),(.33,.42),(.34,1.12),(.4,1.18),(.4,1.24),(.24,1.34),(.12,1.4),(0,1.4)],(0,0,0),ir,32)
    for z in (.45,1.1): tube([(.345*cos(t/32*2*pi),.345*sin(t/32*2*pi),z) for t in range(32)],.02,g,True,2)
    tube([(0,0,1.36),(0,0,3.3),(0,.35,3.7),(0,2.0,3.9)],.085,ir)
    box(-.14,.14,-.36,-.31,.56,.84,mat('ff7a20',.5,emit=6 if st>=4 else 0,name='door%d'%(st>=4)) if st>=4 else ir,.02)
    for x in (-.08,0,.08): tube([(x,-.375,.57),(x,-.375,.83)],.01,ir,res=1)
    if st>=4: light('POINT',(0,-.65,.65),14,'ff7a2a',.1)
    lathe([(0,0),(.11,0),(.13,.12),(.08,.2),(0,.22)],(.12,.05,1.38),copper(),20)

def kogus(st):
    D=st==0; H=3.2
    s=setup(st,(0,-11.0,3.25),30,-.05)
    wm=plaster(D,'e8dcc0','kg'); dado=plaster(D,'7a2e32' ,'kgd'); stn=ashlar(D)
    vm=view('day')
    # floor: long boards
    floor_boards(st,-H-.2,H+.2,-12,3.0,None,None,.3)
    vault(H,3.5,2.0,-9.5,3.0,plaster(D,'efe6d0','kgv'),D,3,ribs=(2.9,.9,-1.1,-3.1,-5.1),rm=stn)
    arch_fill(H,3.5,2.0,3.0,wm)
    # back wall: tall window
    with group((0,3.0,0)):
        window_day(0,1.25,3.6,.85,st,vm)
        tube([(-1.05,-.1,1.15)]+arc(0,3.6,1.05,pi,0,y=-.1)+[(1.05,-.1,1.15)],.12,stn,res=2)
        for x in (-2.25,2.25):
            box(x-.75,x+.75,-.06,0,0,1.15,dado,.02)
    for sg in (-1,1):
        with group((sg*H,3.0,0),-sg*pi/2):
            # local: x = toward camera for the right wall (mirrored on the left), front -y
            ln_=12.0; x0,x1=(0,ln_) if sg>0 else (-ln_,0)
            box(x0,x1,0,.25,0,3.5,wm,0)
            box(x0,x1,-.04,0,0,1.15,dado,0); box(x0,x1,-.08,0,1.15,1.24,wood(False,'x',D),.02)
            box(x0,x1,-.14,0,3.45,3.6,stn,.03)
            for k in range(5):
                x=sg*(1.1+k*2.05)
                window_day(x,1.75,2.7,.45,st,vm)
                tube([(x-.58,-.08,1.65)]+arc(x,2.7,.58,pi,0,y=-.08)+[(x+.58,-.08,1.65)],.08,stn,res=2)
    if D:
        derelict(((-1.8,-2.5,55,.5),(1.7,-1.0,55,.5),(.2,1.6,30,.6),(-.3,-4.2,25,.8)),
          webs=(((-H,2.9,3.4),(1,0,0),(0,0,-1),1.2),((H,2.9,3.4),(-1,0,0),(0,0,-1),1.0),((-H+.05,-1,3.4),(0,1,0),(0,0,-1),1.1),((.0,2.8,5.4),(1,0,-.1),(0,0,-1),.9)),
          planks=((1.0,-2.8,5),(-.9,.4,4)))
        for x,y,a,b in ((-2.0,-1.0,.0,.5),(2.1,-3.0,.3,-.4)):
            with group((x,y,.1),(pi if x<0 else 0)+a):
                iron_bed(0)
        for k,(x,y,z,a) in enumerate(((-1.1,.5,3.6,.6),(1.4,-1.5,4.3,-.5))):
            box(x-.08,x+.08,y-.9,y+.9,z,z+.09,wood(True,'y',True),.01,(a*.7,a,a*.3))
    if st==1: materials_pile(-2.4,-2.4); materials_pile(1.0,.2)
    ys=(-4.55,-2.45,-.35,1.75)
    if st>=2:
        for sg in (-1,1):
            for i,y in enumerate(ys):
                with group((sg*2.2,y,0),0 if sg>0 else pi): iron_bed(st)
                with group((sg*1.0,y,0),0 if sg>0 else pi): footlocker()
    if st>=3:
        with group((0,.9,0)): cast_stove(st)
        for sg in (-1,1):
            with group((sg*2.3,2.75,0),0): tall_locker(st)
            for y in ys[:3]: boots(sg*.92,y+.66)
            for i,y in enumerate((-3.5,-1.4,.7)):
                box(*sorted((sg*(H-.02),sg*(H-.42))),y-.3,y+.3,.9,.97,wood(False,'y'),.012)
                lantern(sg*(H-.24),y,.97,None,.85) if st>=4 else lathe([(0,0),(.1,0),(.08,.1),(.03,.2),(0,.22)],(sg*(H-.24),y,.97),copper(),16)
    if st>=4:
        persian_runner(-.62,.62,-7.0,.2)
        for y,z in ((-3.1,4.3),(-.4,4.3),(1.9,4.3)): lamp_hang(0,y,z,5.4,48)
        for sg in (-1,1): pennant(sg*1.9,2.9,4.3,2.0,.7)
        # flowers on the window sill
        for x in (-.55,.55): iznik((x,2.82,1.25),.13,2); leaves((x,2.82,1.58),.2,.15,.18,90,.11,[mat('3f7a30',.5,name='sh2')],int(x*7)&99,.1)
    # lights
    if D:
        light('AREA',(.6,-1.0,5.0),130,'b8cce8',1.0,(-.4,0,0))
        light('AREA',(-1.5,-8.5,4.5),280,'aab8d0',3,(0,-1,1))
    else:
        light('SUN',(0,0,10),2.2,'ffd9a0',rad(3),(5,-1,4))
        light('AREA',(-1.5,-8.5,4.8),(0,210,190,170,100)[st],'ffe8cc',3,(0,-1,1))
        light('AREA',(0,-2.0,4.9),(0,90,80,70,35)[st],'fff0da',2,(0,-1.5,0))
        light('AREA',(0,2.4,3.2),(0,70,60,50,30)[st],'dcecff',1.4,(0,-3,1))
    s.view_settings.exposure=(.45,.15,.12,.1,.12)[st]

def persian_runner(x0,x1,y0,y1):
    red=mat('6e1f2f',.95,name='runred'); g=mat('c9a04c',.8,name='rungold')
    box(x0,x1,y0,y1,.0,.012,red,.003)
    for x in (x0+.09,x1-.09,x0+.17,x1-.17): box(x-.014,x+.014,y0,y1,.012,.015,g,0)
    y=y0+.5
    while y<y1-.3:
        o=box(-.14,.14,-.14,.14,.012,.015,g,0,(0,0,pi/4)); o.location=((x0+x1)/2,y,.013)
        o=box(-.07,.07,-.07,.07,.014,.018,red,0,(0,0,pi/4)); o.location=((x0+x1)/2,y,.017)
        y+=.75

def blossoms(c,s,seed,cols=('f4f0ea','e9d6dc','2b4ea0')):
    r=random.Random(seed); st_=mat('3a4a26',.7,name='stem'); ms=[mat('2f5a2a',.5,name='lf1'),mat('41702f',.5,name='lf2')]
    for i in range(13):
        a=r.uniform(0,2*pi); rr=r.uniform(.12,.55)*s
        tip=(c[0]+rr*cos(a),c[1]+rr*sin(a)*.6,c[2]+s*r.uniform(.3,.8))
        path=bez(c,(c[0]+(tip[0]-c[0])*.2,c[1]+(tip[1]-c[1])*.2,tip[2]),tip,8)
        tube(path,.006*s+.002,st_,res=1)
        for p in path[3::2]: leaf(p,.13*s,ms[r.randrange(2)],(r.uniform(-.6,.6),r.uniform(-.7,.3),r.uniform(0,2*pi)))
        col=cols[0] if r.random()<.6 else cols[r.randrange(1,len(cols))]
        for j in range(9):
            q=(tip[0]+r.gauss(0,.04*s),tip[1]+r.gauss(0,.04*s),tip[2]+r.gauss(0,.04*s))
            for k in range(5):
                leaf(q,.05*s,mat(col,.55,name='pet'+col),(r.uniform(-.2,.2),-.45,k*2*pi/5+j))
            ball(q,.01*s,mat('d8a832',.5,name='pollen'))

def yemekhane(st):
    D=st==0
    s,bg=scene(int(1080*ARG.res),int(1920*ARG.res),ARG.samples)
    camera2((0,-11.3,4.7),38,-.305)
    bg.inputs[0].default_value=lin('9aa6b4' if D else 'b8c4d4'); bg.inputs[1].default_value=.42
    view=TEX+'/day.png'
    if not os.path.exists(view): tex_view(view,'day')
    # floor: cream and cobalt stone, diamonds
    box(-5,5,-12,.3,-.3,-.04,mat('2a2620',1),0)
    a=marble('e4ddcc','c2b9a4','8d846f',.2,name='kfa%d'%D,dirty=1 if D else 0)
    b=marble('24407a','3c5c99','b9c6e0',.2,name='kfb%d'%D,dirty=1 if D else 0)
    r=random.Random(11); k=.5/2**.5
    for i in range(-14,15):
        for j in range(-30,2):
            if (i+j)%2 or (D and r.random()<.14): continue
            small=(i%4==0 and j%4==0)
            o=box(-.247,.247,-.247,.247,-.04,0,b if small else a,.006,(r.uniform(-.05,.05) if D else 0,r.uniform(-.05,.05) if D else 0,rad(45)))
            o.location=(i*k,j*k,-.02+(r.uniform(-.02,.01) if D else 0))
    # walls: tiled, with white plaster and a walnut beam above
    tw=tilewall(D)
    box(-3.4,3.4,0,.3,0,4.6,tw,0)
    plaster=mat('6f675a' if D else 'e6e0d2',.9)
    box(-3.4,3.4,0,.3,4.6,6.6,plaster,0)
    box(-3.4,3.4,-.1,0,4.55,4.72,wood(False,'x',D),.03)
    for sg in (-1,1):
        box(*sorted((sg*3.0,sg*3.3)),-9,0,0,4.6,tw,0); box(*sorted((sg*3.0,sg*3.3)),-9,0,4.6,6.6,plaster,0)
        box(*sorted((sg*2.93,sg*3.0)),-9,0,4.55,4.72,wood(False,'y',D),.02)
    box(-4,4,-12,.3,6.4,6.6,mat('5a5348' if D else 'd8d0c0',.95),0)
    for y in (-.3,-1.7,-3.1,-4.5):
        if D and y==-1.7: box(-3,1.2,y-.1,y+.1,5.3,5.5,wood(True,'x',True),.03,(0,rad(14),0)); continue
        box(-3.1,3.1,y-.11,y+.11,6.15,6.42,wood(False,'x',D),.03)
    for x in (-1.98,1.98): window_day(x,2.35,3.5,.5,st,view)
    if st>=2:
        cabinet_run(-3.0,-.99,st); cabinet_run(.99,3.0,st)
        stove(st)
        for x,r_ in ((-.02,.34),):
            lathe([(0,0),(r_*.7,0),(r_,.12),(r_,.34),(r_*1.08,.36),(r_*.9,.4),(r_*.4,.52),(0,.54)],(x,-.4,1.13),copper(),36); ball((x,-.4,1.7),.05,brass())
        g=brass()
        for sg in (-1,1):
            tube([(sg*1.3,-.19,2.2),(sg*2.7,-.19,2.2)],.022,g)
            for x in (1.3,2.7): tube([(sg*x,0,2.2),(sg*x,-.19,2.2)],.022,g)
            for i,(x,rr,h) in enumerate(((1.45,.13,.28),(1.82,.2,.14),(2.27,.17,.2),(2.62,.11,.3))):
                pan(sg*x,2.2-rr-h,rr,h*.95)
        # counter objects
        for x,sc in ((-2.55,.2),(-2.1,.15),(2.55,.18)): vase((x,-.3,1.07),sc,1)
        for x in (1.35,1.6,1.85): lathe([(0,0),(.09,0),(.1,.2),(.07,.24),(.08,.27),(0,.3)],(x,-.3,1.07),copper(),24)
        box(-1.75,-1.3,-.5,-.15,1.07,1.12,wood(False,'x'),.015); ball((-1.52,-.32,1.2),.13,mat('b9783a',.75),sc=(1.3,1,.65),sub=3)
    elif st==1:
        for i,(x,h) in enumerate(((-2.0,.5),(2.1,.9))):
            for k in range(3): box(x-.45+.05*k,x+.45,-.5,-.1,k*.12,k*.12+.1,wood(False,'x'),.012)
        lathe([(0,0),(.17,0),(.2,.3),(0,.29)],(.8,-1.2,0),mat('6a7078',.35,.9),24)
    else:
        debris(st,((-1.8,-1.0,55,.45),(1.7,-1.4,50,.45),(0,-.5,40,.5),(.1,-3.0,30,.8)))
        box(-.9,.9,-.5,0,0,1.6,mat('0d0b09',.98),.0)
        for x in (-1.05,1.05): box(x-.14,x+.14,-.55,0,0,1.75,mat('5c5044',.95),.04)
        box(-1.2,1.2,-.6,0,1.6,1.8,mat('5c5044',.95),.04,(0,rad(5),0))
        box(-.6,.7,-2.6,-1.9,.3,.4,wood(False,'x',True),.02,(rad(8),rad(17),rad(30)))
        web((-3,-.1,4.55),(1,0,0),(0,0,-1),1.2,1); web((3,-.1,4.55),(-1,0,0),(0,0,-1),1.0,2); web((-1.2,-.6,1.6),(-1,0,0),(0,0,-1),.7,3)
        web((0,-.15,4.55),(1,0,0),(0,0,-1),.8,4); web((0,-.15,4.55),(-1,0,0),(0,0,-1),.6,5)
    if st>=2: mess_tables(st)
    if st>=3:
        for x,z0 in ((-.5,1.12),(.5,1.12)): pass
        for x in (-2.6,2.6):
            lathe([(0,0),(.3,0),(.36,.1),(.38,.45),(.34,.48),(0,.46)],(x,-1.05,0),copper(),32)
            tube([(x+.38*cos(t/32*2*pi),-1.05+.38*sin(t/32*2*pi),.45) for t in range(32)],.022,copper(),True,2)
            ball((x,-1.05,.45),.3,mat('8a5a2c',.6,name='stew'),sc=(1,1,.25),sub=3)
        mess_setting(st)
    if st>=4:
        persian_runner(-.34,.34,-4.6,-1.05)
        for y in (-3.2,-1.9): pendant(0,y,3.35)
        for x in (-1.98,1.98): vase((x,-.14,2.35),.11,3); blossoms((x,-.14,2.48),.42,int(x)+9)
        for x in (-2.82,2.82): pennant(x,-.2,4.45,1.5,.45)
        bunting((-3.0,-1.7,5.0),(3.0,-1.7,5.0),.45,26)
    # lights: cool morning from the left, soft front fill
    light('SUN',(0,0,8),(.6,1.6,1.6,1.6,1.3)[st],'fff0dc',rad(8),(-3,4,0)) if False else None
    light('AREA',(-2.8,-4.2,5.2),(110,190,180,170,120)[st],'e8f0ff' if st<4 else 'ffe6c4',2.0,(0,-1.6,.8))
    light('AREA',(2.6,-7,4.6),(70,110,110,100,80)[st],'fff0e0',3.0,(0,-1.5,1))
    if D: light('AREA',(1.0,-1.8,5.9),50,'c8dcf8',.6,(0,-1,0))
    s.view_settings.exposure=(.3,.2,.18,.15,.12)[st]


def mess_tables(st):
    w=wood(False,'y'); dk=wood(True,'y')
    for sg in (-1,1):
        x=sg*1.3
        box(x-.42,x+.42,-4.0,-1.25,.84,.93,w,.03)
        for y in (-3.75,-1.5):
            box(x-.3,x+.3,y-.06,y+.06,.0,.09,dk,.02); box(x-.07,x+.07,y-.06,y+.06,.05,.84,dk,.02); box(x-.33,x+.33,y-.05,y+.05,.76,.84,dk,.015)
        box(x-.035,x+.035,-3.75,-1.5,.3,.4,dk,.012)
        for bx in (x-.68,x+.68):
            box(bx-.15,bx+.15,-4.0,-1.25,.46,.53,w,.02)
            for y in (-3.75,-1.5): box(bx-.11,bx+.11,y-.05,y+.05,0,.46,dk,.015)

def mess_setting(st):
    tin=mat('c8ccd0',.28,.9,name='tin'); br=mat('b9783a',.75,name='bread')
    for sg in (-1,1):
        x=sg*1.3
        for y in (-3.6,-2.9,-2.2,-1.55):
            for dx in (-.22,.22):
                plate_at((x+dx,y,.932),.14)
                lathe([(0,0),(.045,0),(.052,.09),(.046,.09),(.04,.02),(0,.015)],(x+dx+.02,y+.22,.93),copper(),14)
                tube([(x+dx+.17,y-.09,.936),(x+dx+.17,y+.1,.936)],.008,tin,res=1)
        for y in (-3.25,-1.87):
            box(x-.14,x+.14,y-.11,y+.11,.93,.96,wood(False,'x'),.01)
            ball((x-.04,y,1.02),.085,br,sc=(1.35,1,.7),sub=3); ball((x+.09,y+.04,1.0),.055,br,sc=(1.2,1,.7),sub=3)
        lathe([(0,0),(.08,0),(.12,.1),(.11,.2),(.05,.28),(.07,.34),(0,.33)],(x,-2.55,.93),copper(),24)
        if st>=4:
            for y in (-3.0,-2.1):
                lathe([(0,0),(.07,0),(.02,.03),(.015,.12),(.035,.15),(0,.15)],(x,y,.93),brass(),14); candle((x,y,1.08),brass(),True,.16,5)

# ================= 4: talim avlusu =================
def arcade(x0,x1,z0,h,n,st,D,depth=.5,y=0,windows=False):
    """local wall facing -y with n round arches"""
    stn=ashlar(D); trim=ashlar(D,'e0d0b0','d2bf9c','a8987c',.7,name='trim')
    w=(x1-x0)/n; r=w*.36; spring=z0+h-r-.45
    for i in range(n+1):
        x=x0+i*w; a=max(x0,x-(w/2-r)); b=min(x1,x+(w/2-r))
        box(a,b,y,y+depth,z0,spring,stn,.02)
        box(a-.05,b+.05,y-.08,y+depth,spring-.14,spring,trim,.02); box(a-.04,b+.04,y-.06,y+depth,z0,z0+.22,trim,.02)
    for i in range(n):
        cx=x0+w*(i+.5); ctop=z0+h
        pts=[(cx-w/2,spring),(cx-r,spring)]+[(cx+r*cos(a),spring+r*sin(a)) for a in [pi-pi*k/16 for k in range(17)]]+[(cx+r,spring),(cx+w/2,spring),(cx+w/2,ctop),(cx-w/2,ctop)]
        prism(pts,y,y+depth,stn)
        if not (D and i%3==1): tube(arc(cx,spring,r+.04,pi,0,y=y-.02),.06,trim,res=2)
    box(x0-.1,x1+.1,y-.14,y+depth,z0+h-.08,z0+h+.1,trim,.03)

def tree(x,y,s,D,seed):
    r=random.Random(seed); tr=mat('4a3524',.9,name='trunk')
    tube([(x,y,0),(x+.08*s,y,1.1*s),(x-.03*s,y,1.9*s)],.13*s,tr,taper=[1.4,1,.7])
    for k in range(6):
        a=k*1.1; tube(bez((x,y,1.4*s),(x+.3*s*cos(a),y+.2*s*sin(a),2.1*s),(x+.85*s*cos(a),y+.5*s*sin(a),2.3*s+.35*s*sin(k*2.2)),8),.04*s,tr,res=2,taper=[1.4-i*.13 for i in range(9)])
    if not D:
        ms=[mat('2f6a2c',.6,name='tl1'),mat('4c8a32',.6,name='tl2'),mat('6da23c',.6,name='tl3')]
        leaves((x,y,2.6*s),1.05*s,.8*s,.85*s,1500,.2*s,ms,seed,.25)

def bench(st):
    w=wood(False,'x'); ir=iron()
    for k in range(3): box(-.7,.7,-.24+k*.17,-.1+k*.17,.45,.5,w,.012)
    for k in range(2): box(-.7,.7,.27,.31,.65+k*.19,.79+k*.19,w,.012)
    for x in (-.6,.6):
        tube([(x,-.24,0),(x,-.2,.46),(x,.24,.46),(x,.28,0)],.03,ir); tube([(x,.24,.46),(x,.32,1.05)],.03,ir)
        tube([(x,-.22,.47),(x,-.26,.68),(x,.24,.7)],.022,ir)

def course(st):
    """training course: balance beam, rope frame, hurdles"""
    w=wood(False,'z'); rp=mat('c2a470',.9,name='rope'); g=brass()
    # rope frame
    for x in (-1.45,1.45):
        box(x-.09,x+.09,-.09,.09,0,2.7,w,.025); tube([(x,0,1.9),(x+(.55 if x<0 else -.55),0,2.7)],.05,w)
    box(-1.65,1.65,-.1,.1,2.7,2.88,wood(False,'x'),.03)
    for x in (-.9,-.3):
        pts=[(x,-.05,2.7-i*.12) for i in range(22)]; tube(pts,.035,rp)
        for i in range(2,22,4): ball(pts[i],.055,rp,sc=(1,1,.7))
    for i in range(6):
        tube([(.2+i*.2,-.03,2.7),(.2+i*.2,-.03,.35)],.014,rp,res=2)
    for k in range(6): tube([(.2,-.03,.45+k*.42),(1.2,-.03,.45+k*.42)],.014,rp,res=2)
    # balance beam and hurdles
    box(-1.5,.1,-1.35,-1.17,.46,.58,wood(False,'x'),.025)
    for x in (-1.35,-.05): box(x-.09,x+.09,-1.4,-1.12,0,.46,w,.02)
    for k,y in enumerate((-.75,-1.55)):
        for x in (.45,1.35): box(x-.05,x+.05,y-.05,y+.05,0,.55,w,.012)
        box(.4,1.4,y-.035,y+.035,.46,.56,mat('e9dfc8',.6,name='hurdle'),.012)
        for x in (.62,.9,1.18): box(x-.07,x+.07,y-.04,y+.04,.455,.565,mat('7a1f30',.6,name='hurdler'),.006)

def paving(st,x0,x1,y0,y1,S=.55,cols=('cbb895','b9a47f','a9946f'),seed=5):
    D=st==0; r=random.Random(seed)
    box(x0,x1,y0,y1,-.3,-.05,mat('3a3022' if D else '7a6a50',1,name='earth'),0)
    ms=[mat(c,.8,name='pav'+c) for c in (('8a8272','6e685a','7a705c') if D else cols)]
    j=0; y=y0
    while y<y1:
        x=x0+(j%2)*S*.5
        while x<x1:
            if not (D and r.random()<.22):
                ibox(x+.012,x+S-.012,y+.012,y+S*.8-.012,-.08,(r.uniform(-.03,.025) if D else 0),ms[r.randrange(3)],
                     (r.uniform(-.06,.06),r.uniform(-.06,.06),r.uniform(-.04,.04)) if D else None)
            x+=S
        y+=S*.8; j+=1

def avlu(st):
    D=st==0
    s=setup(st,(0,-13.5,4.6),36,-.11,world=('a8b4c4','a8c8ee'),wstr=(.5,.75))
    quad(-16,16,-3,20,9.0,imgmat(view('day'),emit=.62 if D else 1.3,name='sky'))
    paving(st,-6,6,-13,2.0)
    with group((0,1.0,0)):
        arcade(-4.5,4.5,0,3.0,5,st,D)
        arcade(-4.5,4.5,3.1,2.2,7,st,D,.45,.05)
        box(-4.5,4.5,.55,.8,0,5.3,mat('2a241e' if D else '9a7a55',.95,name='dark%d'%D),0)
        roof=mat('3a2a28' if D else '9a4432',.7,name='roof%d'%D)
        r=random.Random(2)
        for i in range(60):
            if D and r.random()<.3: continue
            x=-4.6+i*.155; tube([(x,-.3,5.38),(x,.9,6.05)],.075,roof,res=2)
    for sg in (-1,1):
        with group((sg*4.0,1.0,0),-sg*pi/2):
            x0,x1=(0,9) if sg>0 else (-9,0)
            arcade(x0,x1,0,3.0,5,st,D,.4,-.05)
            box(x0,x1,.35,.6,0,3.0,mat('2a241e' if D else '9a7a55',.95,name='dark%d'%D),0)
    if D:
        derelict(((-2.2,-1.5,60,.55),(2.1,-2.5,55,.55),(.3,.2,45,.8),(-.6,-4.2,30,.8)),
          webs=(((-3.2,.9,2.3),(1,0,0),(0,0,-1),.8),((3.2,.9,2.3),(-1,0,0),(0,0,-1),.7)),planks=((.8,-2.4,5),(-1.6,-3.4,3)))
        for i,(x,y,n) in enumerate(((-2.9,.4,90),(2.8,.3,80),(-1.0,.5,45),(1.2,-1.0,30),(-2.4,-3.6,35),(2.6,-4.0,40))): weeds(x,y,n,20+i,.9)
    if st==1: materials_pile(-2.6,-2.6); materials_pile(1.2,-.6)
    if st>=2:
        for sg in (-1,1):
            tree(sg*2.75,-.55,1.05,False,3+sg)
            lathe([(.55,0),(.62,.28),(.52,.3),(0,.22)],(sg*2.75,-.55,0),ashlar(False,'e0d0b0','d2bf9c','a8987c',.7,name='trim'),28)
            with group((sg*2.45,-2.9,0),-sg*pi/2): bench(st)
    if st>=3:
        with group((0,-.9,0)): course(st)
        for x in (-2.7,-.9,.9,2.7): pennant(x,.78,5.05,1.65,.55)
    if st>=4:
        for x,y in ((-2.3,-4.5),(2.3,-4.5),(-1.9,.5),(1.9,.5)):
            lamp_post(x,y,0,False); lantern(x,y,1.62,None,1.0)
        bunting((-4.0,-1.2,4.7),(4.0,-1.2,4.7),.7,30); bunting((-4.0,-3.4,5.3),(4.0,-3.4,5.3),.8,30)
        for sg in (-1,1):
            for y in (-1.8,-4.0):
                lathe([(0,0),(.2,0),(.3,.34),(.33,.38),(0,.36)],(sg*3.1,y,0),mat('b4603a',.65,name='terra'),24)
                leaves((sg*3.1,y,.55),.34,.3,.26,220,.13,[mat('2f6a2c',.6,name='tl1'),mat('4c8a32',.6,name='tl2')],int(y*7)&63,.15)
                for i in range(26):
                    a=i*2.4; rr=.3*math.sqrt(i/26)
                    ball((sg*3.1+rr*cos(a),y+rr*sin(a),.82-rr*.5),.05,mat(('c22a48','e8a21c','f1e6d2')[i%3],.55,name='fl%d'%(i%3)))
        # stone fountain basin in the foreground centre
        lathe([(0,0),(.75,0),(.82,.3),(.9,.36),(.74,.37),(.7,.2),(0,.2)],(0,-4.0,0),marble('f0ebe0','cfc6b6','9a9080',.2,name='fmar'),32)
        lathe([(0,.32),(.72,.32)],(0,-4.0,0),mat('4f9a9c',.04,.5,name='water'),40)
        lathe([(0,.2),(.12,.22),(.07,.6),(.26,.72),(.28,.76),(0,.74)],(0,-4.0,0),marble('f0ebe0','cfc6b6','9a9080',.2,name='fmar'),24)
    if D:
        light('AREA',(-2,-6,7),230,'b0c0d8',3,(0,-1,0))
    else:
        warm=st>=4
        light('SUN',(0,0,10),3.6 if warm else 3.0,'ffc874' if warm else 'fff0d8',rad(2),(3.5,6,4.5))
        light('AREA',(3,-9,5),120,'dce8ff',4,(0,-1,1))
    s.view_settings.exposure=(.25,.1,.12,.15,.2)[st]

# ================= 6: demirhane ve silahhane =================
def anvil():
    w=wood(True,'z'); ir=mat('2a2c32',.32,.95,name='anvil')
    lathe([(0,0),(.3,0),(.26,.5),(0,.5)],(0,0,0),w,14)
    box(-.22,.22,-.15,.15,.5,.6,ir,.02); box(-.12,.12,-.1,.1,.6,.72,ir,.03); box(-.3,.32,-.16,.16,.72,.9,ir,.025)
    tube([(-.3,0,.83),(-.45,0,.83),(-.6,0,.85)],.09,ir,taper=[1,.6,.08])
    tube([(.0,-.05,.93),(.34,-.25,.93)],.025,wood(False,'x')); box(-.07,.07,-.12,.05,.9,1.0,ir,.012)

def forge_hearth(st,lit):
    """local back at y=0"""
    D=st==0; br=ashlar(D,'8a4632','73382a','a89880',1.9,name='brick'); ir=iron(); c=copper()
    box(-1.15,1.15,-1.0,0,0,.9,br,.03); box(-1.22,1.22,-1.07,0,.9,1.0,ashlar(D,'6e665c','5c554c','3a342c',.8,name='slab'),.03)
    prism([(-.5,.2),(.5,.2),(.5,.55)]+[(.5*cos(t),.55+.2*sin(t)) for t in [i*pi/12 for i in range(13)]]+[(-.5,.55)],-1.02,-1.0,mat('0a0605',.95,name='soot'))
    def frus(z0,z1,w0,w1,d0,d1,m):
        vs=[(-w0,-d0,z0),(w0,-d0,z0),(w0,0,z0),(-w0,0,z0),(-w1,-d1,z1),(w1,-d1,z1),(w1,0,z1),(-w1,0,z1)]
        mesh(vs,[(0,1,5,4),(1,2,6,5),(3,0,4,7),(4,5,6,7),(0,3,2,1)],m,bev=.015)
    for x in (-1.08,1.08): box(x-.08,x+.08,-.3,0,1.0,2.15,br,.015)
    frus(2.15,3.1,1.25,.45,1.05,.45,br); frus(3.1,5.6,.45,.4,.45,.4,br)
    box(-1.3,1.3,-1.1,0,2.05,2.2,ashlar(D,'6e665c','5c554c','3a342c',.8,name='slab'),.03)
    if not D: tube([(-1.3,-1.12,2.12),(1.3,-1.12,2.12)],.025,brass())
    r=random.Random(9)
    for i in range(70):
        hot=lit and i%3!=0
        m=mat('ff6a14',.6,emit=(3.5 if i%2 else 7),name='coal%d'%(i%2)) if hot else mat('15100e',.8,name='coal')
        x=r.gauss(0,.3); ball((x,-.55+r.gauss(0,.15),1.02+max(0,.16-abs(x)*.2)*r.random()),r.uniform(.035,.07),m,sub=1)
    if lit:
        for i in range(16):
            x=r.gauss(0,.18); h=r.uniform(.2,.6)*(1-abs(x))
            tube([(x+.04*sin(j*1.3+i)*j/6,-.55,1.05+h*j/6) for j in range(7)],.04,mat('ff8a1e',.5,emit=4 if i%3 else 8,name='fl%d'%(i%3)),taper=[.8,1,.8,.6,.4,.2,.03])
        light('POINT',(0,-1.15,1.45),120,'ff7a22',.25)
    # bellows
    w=wood(False,'x'); l=mat('5a3018',.6,name='leather6')
    with group((-1.65,-.55,.75)):
        prism([(-.55,.0),(.4,-.2),(.4,.22)],-.3,.3,l); box(-.6,.45,-.32,.32,-.26,-.2,w,.02); box(-.58,.43,-.32,.32,.2,.26,w,.02,(0,rad(-6),0))
        tube([(.4,0,0),(.75,0,.05)],.045,ir); tube([(-.55,0,.24),(-.8,0,.5)],.028,w)
        for x in (-.4,.2): box(x-.04,x+.04,-.2,.2,-.75,-.26,wood(True,'z'),.012)

def sword(x,y,z,L=1.2):
    st_=mat('cdd4dc',.18,1,name='steel'); g=brass()
    prism([(x-.032,z),(x+.032,z),(x+.026,z-L*.66),(x,z-L*.74),(x-.026,z-L*.66)],y,y+.018,st_,.004)
    box(x-.13,x+.13,y-.01,y+.03,z-.005,z+.04,g,.012); tube([(x,y+.01,z+.03),(x,y+.01,z+.22)],.026,mat('3a1c10',.6,name='grip'))
    ball((x,y+.01,z+.25),.04,g,sub=3)
    tube(bez((x-.12,y-.02,z+.01),(x-.17,y-.04,z+.2),(x-.02,y,z+.24),8),.011,g)

def musket(x,y):
    """antique flintlock standing in a rack"""
    w=wood(False,'z'); ir=mat('555a62',.3,.95,name='barrel'); g=brass()
    prism([(x-.09,0),(x+.09,0),(x+.05,.45),(x+.025,.62),(x-.035,.62),(x-.02,.35)],y-.03,y+.03,w,.012)
    box(x-.035,x+.03,y-.03,y+.03,.6,1.35,w,.012); tube([(x,y-.02,.62),(x,y-.02,1.75)],.022,ir)
    for z in (.85,1.3): box(x-.042,x+.038,y-.05,y+.035,z,z+.035,g,.006)
    box(x+.02,x+.07,y-.045,y-.02,.58,.66,g,.006)
    box(x-.09,x+.09,y-.035,y+.035,0,.02,g,.004)

def musket_rack(n=6):
    w=wood(True,'x'); W=n*.22
    box(-W/2-.1,W/2+.1,-.2,.14,0,.12,w,.02); box(-W/2-.1,W/2+.1,-.02,.14,1.1,1.2,w,.02)
    for x in (-W/2-.08,W/2+.08): box(x-.05,x+.05,.02,.14,0,1.4,w,.015)
    for i in range(n): musket(-W/2+.22*(i+.5),-.06)

def armour(x,y):
    st_=mat('b8c0ca',.22,1,name='armour'); g=brass(); w=wood(True,'z')
    lathe([(0,0),(.26,0),(.24,.05),(.05,.08),(.035,1.0),(0,1.0)],(x,y,0),w,16)
    lathe([(0,.85),(.2,.86),(.18,1.02),(.26,1.3),(.27,1.45),(.13,1.55),(.08,1.62),(0,1.62)],(x,y,0),st_,28,.65)
    for z,rr in ((.87,.2),(1.53,.14)): tube([(x+rr*cos(t/28*2*pi),y+rr*.65*sin(t/28*2*pi),z) for t in range(28)],.016,g,True,2)
    for s_ in (-1,1): ball((x+s_*.29,y,1.43),.11,st_,sc=(1,.9,.8),sub=3)
    tube([(x,y,1.6),(x,y,1.72)],.04,w)
    lathe([(.19,0),(.165,.05),(.15,.13),(.09,.21),(0,.24)],(x,y,1.72),st_,28)
    tube([(x+.19*cos(t/28*2*pi),y+.19*sin(t/28*2*pi),1.725) for t in range(28)],.016,g,True,2)
    tube(bez((x,y-.1,1.9),(x,y,2.14),(x,y+.16,1.88),10),.022,mat('7a1f30',.8,name='plume'),taper=[.5+sin(i/10*pi) for i in range(11)])

def forge(st):
    D=st==0; lit=st>=4
    s=setup(st,(1.15,-9.4,3.0),34,-.055,yaw=7,world=('8a94a6','2a1a14'))
    br=ashlar(D,'9a5238','84422e','b8a890',1.6,name='brickw'); stn=ashlar(D)
    paving(st,-6,5,-13,.6,.6,('6a6058','5a524a','766a5c'),9)
    # back wall with two arched windows; side walls
    box(-4.2,3.6,.4,.65,0,7,br,0)
    for x in (-2.5,2.25):
        with group((0,.4,0)):
            window_day(x,2.5,3.7,.55,st,view('day'))
            tube([(x-.7,-.08,2.4)]+arc(x,3.7,.7,pi,0,y=-.08)+[(x+.7,-.08,2.4)],.1,stn,res=2)
    with group((-3.4,.4,0),pi/2):
        box(-11,0,0,.25,0,7,br,0)
    with group((3.6,.4,0),-pi/2):
        box(0,11,0,.25,0,7,br,0)
    beam=wood(False,'x',D)
    box(-4,4,-12,.6,5.6,5.85,wood(True,'y',D),0)
    for k,y in enumerate((0,-1.8,-3.6,-5.4)):
        if D and k==1: box(-3.4,.8,y-.12,y+.12,4.6,4.85,beam,.03,(0,rad(13),0)); continue
        box(-3.4,3.6,y-.12,y+.12,5.3,5.6,beam,.03)
    if D:
        derelict(((-1.9,-1.2,55,.5),(1.7,-1.6,55,.45),(.2,-.3,40,.6),(.3,-3.6,26,.9)),
          webs=(((-3.35,.3,5.3),(1,0,0),(0,0,-1),1.1),((3.5,.3,5.3),(-1,0,0),(0,0,-1),1.0),((-.9,.3,2.2),(1,0,0),(0,0,-1),.7),((1.0,.3,2.2),(-1,0,0),(0,0,-1),.6)),
          planks=((1.0,-2.6,5),(-1.6,-3.0,4)))
        box(-.8,.8,-.1,.4,0,1.3,mat('0c0908',.98,name='soot'),0)
    if st==1:
        materials_pile(-2.4,-2.2); materials_pile(.8,-1.0)
    if st>=1: box(-1.3,1.3,.1,.42,0,.25,stn,.02)
    if st>=2:
        with group((0,.4,0)): forge_hearth(st,lit)
        before=set(bpy.context.scene.collection.objects)
        with group((-.6,-2.35,0),rad(8)):
            anvil()
        for o in set(bpy.context.scene.collection.objects)-before:
            if o.type=='EMPTY': o.scale=(1.3,1.3,1.25)
        lathe([(0,0),(.36,0),(.42,.3),(.36,.6),(.32,.58),(0,.52)],(.8,-1.6,0),wood(False,'z'),20)
        lathe([(0,.54),(.32,.54)],(.8,-1.6,0),mat('22404a',.05,.6,name='quench'),24)
        for z in (.1,.48): tube([(.8+.4*cos(t/28*2*pi),-1.6+.4*sin(t/28*2*pi),z) for t in range(28)],.022,iron(),True,2)
        for x in (-1.45,-1.25,1.25,1.45):   # tongs and hammers on the hood piers
            tube([(x*.82,-.75,1.95),(x*.82,-.75,1.35)],.018,iron()); box(x*.82-.08,x*.82+.08,-.81,-.69,1.28,1.4,iron(),.012)
    if st>=3:
        # sword wall (left), musket racks (right), armour stands
        with group((-3.4,.4,0),pi/2):
            for z in (2.55,3.95): box(-4.6,-.9,-.1,0,z,z+.14,wood(False,'x'),.025)
            for k in range(8): sword(-4.3+k*.45,-.15,2.5,1.5)
        with group((2.35,-.05,0),0): musket_rack(7)
        with group((3.25,-2.3,0),-pi/2+rad(18)): musket_rack(6)
        armour(-2.0,-.55); armour(1.9,-1.7)
        for sg in (-1,1):
            box(*sorted((sg*1.35,sg*1.85)),.3,.4,3.72,3.84,wood(False,'x'),.015)
            for k in range(3): sword(sg*(1.43+k*.17),.24,3.8,1.35)
        with group((-1.75,-2.0,0),rad(22)): musket_rack(5)
        for x,y in ((1.95,-3.25),(2.35,-3.85)):
            box(x-.3,x+.3,y-.25,y+.25,0,.34,wood(False,'x'),.02)
            for k in range(5): tube([(x-.26+k*.13,y-.2,.38),(x-.2+k*.13,y+.2,.42)],.022,mat('cdd4dc',.18,1,name='steel'))
        for a in (-.6,.6):
            before=set(bpy.context.scene.collection.objects)
            sword(0,0,.55,1.45)
            e=link(bpy.data.objects.new('g',None)); e.location=(0,-.95,2.95); e.rotation_euler=(0,a,0)
            for o in set(bpy.context.scene.collection.objects)-before-{e}: o.parent=e
    if st>=4:
        persian_runner(-.6,.6,-6.6,-2.8)
        for x,y in ((-1.9,-2.0),(1.6,-2.6)): lamp_hang(x,y,3.9,5.5,40)
        for x in (-1.55,1.45): pennant(x,.2,5.0,1.5,.55)
        r=random.Random(4)
        for i in range(26):
            a=r.uniform(.3,2.8); d=r.uniform(.25,.7)
            p=(-.5+d*cos(a),-2.15+r.uniform(-.2,.2),.95+d*sin(a)*.8)
            tube([p,(p[0]+.05*cos(a),p[1],p[2]+.05*sin(a))],.006,mat('ffa030',.5,emit=6,name='spark'),res=1)
        light('POINT',(-.5,-2.2,1.2),12,'ffa040',.05)
    if D:
        light('AREA',(.5,-2,5.0),140,'b0c4e0',1.0,(-.3,-1,0))
        light('AREA',(-1,-8,4),260,'a8b4c8',3,(0,-1,1))
    else:
        light('AREA',(-1.5,-7.5,4.6),(0,210,180,160,75)[st],'ffe4c8',3,(0,-1,1))
        light('AREA',(2.2,-4,4.6),(0,140,140,140,90)[st],'ffe0c0',2,(0,-1,.8))
        light('AREA',(-2.4,-.5,3.8),(0,70,50,45,20)[st],'d8e8ff',1,(0,-3,0))
    s.view_settings.exposure=(.75,.65,.65,.68,.65)[st]

def quay(st):
    D=st==0; r=random.Random(4)
    st1=mat('6a665e',.95,name='qd') if D else mat('a89f94',.8,name='qs')
    cap=mat('77716a',.95,name='qcd') if D else mat('d8cfbf',.6,name='qc')
    box(-9,9,-3.9,8,-1,.25,mat('2c2a2c' if D else '3a3438',.9),0)
    for row in range(3):
        x=-7+row*.23
        while x<7:
            w=r.uniform(.45,.75)
            if not (D and r.random()<.22):
                box(x,x+w-.02,-4.02-(r.uniform(0,.06) if D else 0),-3.85,-.2+row*.2,-.02+row*.2,st1,.03,(0,r.uniform(-.1,.1),0) if D else None)
            x+=w
    x=-7
    while x<7:
        if not (D and r.random()<.3):
            box(x,x+.88,-4.1,-3.6,.38,.5,cap,.03,(rad(r.uniform(-8,4)),rad(r.uniform(-5,5)),0) if D else None)
        x+=.9
    # terrace paving
    a=mat('8a8276',.7,name='pa'); b=mat('6c655c',.7,name='pb')
    for i in range(-12,13):
        for j in range(8):
            if D and r.random()<.2: continue
            x=i*.5+(j%2)*.25; y=-3.6+j*.45
            ibox(x-.245,x+.245,y,y+.43,.2,.42+(r.uniform(-.05,.04) if D else 0),a if (i+j)%2 else b,(r.uniform(-.07,.07),r.uniform(-.07,.07),0) if D else None)

def balustrade(x0,x1,y=-3.62,z=.5):
    m=mat('e4dccb',.55,name='bal')
    box(x0,x1,y-.1,y+.1,z,z+.08,m,.02); box(x0-.03,x1+.03,y-.12,y+.12,z+.55,z+.66,m,.035)
    n=max(1,int((x1-x0)/.22))
    for i in range(n):
        lathe([(.05,0),(.035,.05),(.075,.14),(.03,.34),(.04,.42),(.055,.47),(0,.47)],(x0+(x1-x0)*(i+.5)/n,y,z+.08),m,12)
    for x in (x0,x1):
        box(x-.1,x+.1,y-.12,y+.12,z,z+.72,m,.03); ball((x,y,z+.83),.11,m,sub=3)

def jetty_boat(st):
    w=wood(False,'y'); dk=wood(True,'z'); g=brass(); r=random.Random(8)
    for i in range(10):
        y=-4.05-i*.24
        box(-2.42,-1.55,y-.22,y-.015,.27,.34,w,.008,(0,0,r.uniform(-.015,.015)))
    for y in (-4.3,-5.35,-6.35):
        for x in (-2.44,-1.53):
            tube([(x,y,-.3),(x,y,.62)],.065,dk); ball((x,y,.66),.07,g)
    with group((.55,-5.45,.02),rad(10)): hull(3.0,.46,.5)
    tube(bez((-1.55,-5.35,.55),(-1.2,-5.55,.1),(-.95,-5.71,.52),12),.012,mat('cbb894',.9,name='rope'),res=2)


# ================= 9: nizamiye ve saat kulesi  (+ map) =================
def tex_dawn(path,kind,seed=21):
    """sky + far shore of the Bosphorus: 'dawn' or 'dusk' (map)"""
    W,H=1600,1150; r=random.Random(seed)
    stops={'dawn':[(0,'3a5a96'),(.45,'7f93c4'),(.72,'e8b0a8'),(.9,'ffd0a0'),(1,'ffe8c0')],
           'dusk':[(0,'10183c'),(.4,'2f3670'),(.68,'80588a'),(.86,'e08670'),(1,'ffc888')]}[kind]
    col=Image.new('RGB',(1,H))
    for y in range(H):
        t=y/(H-1)
        for (a,c1),(b,c2) in zip(stops,stops[1:]):
            if a<=t<=b:
                u=(t-a)/(b-a); col.putpixel((0,y),tuple(int(p+(q-p)*u) for p,q in zip(rgb(c1),rgb(c2))))
    im=col.resize((W,H))
    cl=Image.new('L',(W,H),0); d=ImageDraw.Draw(cl)
    for _ in range(60):
        x=r.uniform(-200,W); y=r.uniform(H*.3,H*.9); w=r.uniform(150,480); t=r.uniform(8,28)
        d.ellipse([x,y,x+w,y+t],fill=r.randint(60,170))
    cl=cl.filter(ImageFilter.GaussianBlur(10))
    im.paste(Image.new('RGB',(W,H),rgb('ffd8c0' if kind=='dawn' else 'ff9c88')),(0,0),cl)
    d=ImageDraw.Draw(im,'RGBA')
    def ridge(base,amp,c,s,n):
        ys=[base-amp*(noise.noise((x*.004,s,0))*.9+noise.noise((x*.018,s*2,0))*.3+.6) for x in range(0,W+9,8)]
        d.polygon([(0,H)]+[(i*8,y) for i,y in enumerate(ys)]+[(W,H)],fill=rgb(c))
        for _ in range(n):
            x=r.randrange(0,W); top=ys[x//8]; y=H-(H-top)*r.random()**2*.9-3
            d.rectangle([x-1,y-1,x+1,y+1],fill=rgb(r.choice(('ffd58a','ffc36b','fff0c8'))))
    ridge(H-60,130,'8d7ca0' if kind=='dawn' else '54446c',2.2,60 if kind=='dawn' else 220)
    ridge(H-5,80,'555a7c' if kind=='dawn' else '26223e',8.4,120 if kind=='dawn' else 480)
    im.save(path)

def water_plane(col='0b1634',rough=.07,strength=.4):
    water=mat(col,rough,name='sea'); v=position(water,(1,2.4,1))
    bump(water,noisen(water,v,1.7,3,.55),strength,.12)
    mesh([(-60,-60,0),(60,-60,0),(60,29.9,0),(-60,29.9,0)],[(0,1,2,3)],water)

def barracks(st,full=False):
    """long stone facade with gate and clock tower; front plane at y=0"""
    D=st==0; r=random.Random(6); lit=st>=4 or full
    wm=ashlar(D,'e3c795','d4b47e','b8a078',1.5,name='facade'); tr=ashlar(D,'f4ead2','e8dabc','c8b898',.8,name='ftrim')
    roof=mat('33242a' if D else '8e3f30',.65,name='broof%d'%D); lead=mat('2a3038' if D else '3f5f68',.4,.6,name='lead%d'%D)
    g=brass(D)
    if lit: glow=[mat('ffc070',.4,emit=e,ecol='ffae4c',name='g%d'%i) for i,e in enumerate((1.8,2.6,3.6))]
    else: glow=[mat('2a3858' if not D else '07080c',.1 if not D else .8,.5 if not D else 0,name='pane%d'%i) for i in range(3)]
    def win(x,z,w,h,y):
        pts=[(x-w,z),(x+w,z)]+[(x+w*cos(t),z+h+w*sin(t)) for t in [i*pi/10 for i in range(11)]]
        prism(pts,y-.02,y,glow[r.randrange(3)])
        tube([(p[0],y-.05,p[1]) for p in pts],.045,tr,True,2)
        if not (D and r.random()<.4):
            tube([(x,y-.05,z),(x,y-.05,z+h+w)],.014,tr,res=1); tube([(x-w,y-.05,z+h*.6),(x+w,y-.05,z+h*.6)],.014,tr,res=1)
        box(x-w-.05,x+w+.05,y-.11,y,z-.08,z-.01,tr,.012)
        if D and r.random()<.55: boards(x-w,x+w,z+.1,z+h,y-.09,2,int(x*13+z*7)&255)
    def tiles(x0,x1,z,h,y0,y1):
        vs=[(x0,y0,z),(x1,y0,z),(x1,y1,z+h),(x0,y1,z+h)]
        mesh(vs,[(0,1,2,3)],roof)
        x=x0+.08
        while x<x1:
            if not (D and r.random()<.25): tube([(x,y0-.02,z),(x,y1,z+h+.02)],.05,roof,res=1)
            x+=.19
        tube([(x0,y1,z+h),(x1,y1,z+h)],.07,roof,res=2)
    for sg in (-1,1):
        a,b=sorted((sg*1.25,sg*3.95))
        box(a,b,0,1.6,.55,3.7,wm,.02)
        box(a-.02,b+.02,-.1,1.6,2.15,2.27,tr,.02); box(a-.06,b+.06,-.18,1.7,3.62,3.8,tr,.03)
        for i in range(5):
            x=a+(b-a)*(i+.5)/5; win(x,.95,.16,.7,0); win(x,2.55,.16,.62,0)
        for i in range(6): box(a+(b-a)*i/5-.045,a+(b-a)*i/5+.045,-.07,0,.55,3.62,tr,.015)
        tiles(a-.05,b+.05,3.8,.75,-.2,1.0)
        # corner towers
        x=sg*4.4
        box(x-.52,x+.52,-.3,1.4,.55,4.55,wm,.03)
        for z in (2.2,3.7,4.5): box(x-.6,x+.6,-.38,1.45,z-.07,z+.07,tr,.02)
        for z,h in ((.95,.7),(2.55,.62),(3.95,.22)): win(x,z,.18,h,-.3)
        lathe([(.74,0),(.5,.35),(.16,1.05),(.0,1.35)],(x,.5,4.55),lead,8)
        ball((x,.5,5.95),.07,g); tube([(x,.5,5.85),(x,.5,6.35)],.016,g)
        if st>=4 or full:
            prism([(x,6.33),(x+sg*.55,6.24),(x+sg*.4,6.16),(x+sg*.55,6.06),(x,6.08)],.49,.51,mat('7a1f30',.7,name='flag'))
    # gate block + clock tower
    box(-1.25,1.25,-.45,1.6,.55,4.2,wm,.03)
    for x in (-1.15,-.78,.78,1.15):
        lathe([(.13,0),(.1,.1),(.085,2.2),(.13,2.34),(0,2.34)],(x,-.52,.62),tr,14)
    box(-1.35,1.35,-.68,1.65,2.96,3.14,tr,.03)
    prism([(-1.35,4.2),(1.35,4.2),(0,4.85)],-.55,-.4,tr,.02)
    path=[(-.6,-.47,.6)]+arc(0,2.05,.6,pi,0,y=-.47)+[(.6,-.47,.6)]
    prism([(p[0],p[2]) for p in path],-.465,-.45,mat('120c08',.9,name='gatein') if st<1 else wood(True,'z'))
    tube(path,.1,tr,res=3)
    if st>=1:
        tube([(0,-.48,.6),(0,-.48,2.62)],.018,g)
        for x in (-.4,-.2,.2,.4):
            for z in (1.0,1.5,2.0): ball((x,-.49,z),.025,g)
    else: boards(-.6,.6,.8,2.2,-.55,4,3)
    for x in (-.75,0,.75): win(x,3.35,.17,.35,-.45)
    # tower
    box(-.78,.78,.1,1.5,4.2,6.75,wm,.03)
    for z in (4.95,6.7): box(-.9,.9,0,1.6,z-.08,z+.08,tr,.03)
    for x in (-.7,.7): box(x-.09,x+.09,.04,.1,4.95,6.7,tr,.015)
    face=mat('fff2d4' if not D else '6a665c',.4,emit=1.4 if lit else 0,name='face%d%d'%(lit,D))
    cz=5.82
    prism([(.52*cos(t),cz+.52*sin(t)) for t in [i*pi/20 for i in range(40)]],.03,.1,face)
    tube([(.56*cos(t),.02,cz+.56*sin(t)) for t in [i*pi/20 for i in range(40)]],.055,g,True,3)
    ir=iron()
    for k in range(12):
        a=k*pi/6; tube([(.4*cos(a),.01,cz+.4*sin(a)),(.48*cos(a),.01,cz+.48*sin(a))],.016,ir,res=1)
    if not D:
        tube([(0,0,cz),(-.22,0,cz+.13)],.03,ir); tube([(0,0,cz),(.2,0,cz+.34)],.02,ir); ball((0,0,cz),.05,g)
    else: tube([(0,0,cz),(-.05,-.03,cz-.3)],.03,ir)
    # belfry and spire
    for x in (-.6,-.2,.2,.6): box(x-.055,x+.055,.15,.27,6.78,7.45,tr,.012)
    box(-.6,.6,.6,1.3,6.78,7.45,mat('120e0a',.9,name='belin'),0)
    ball((0,.35,7.1),.19,mat('b8863a',.35,1,name='bell'),sc=(1,1,1.1),sub=3)
    box(-.85,.85,.02,1.55,7.45,7.62,tr,.03)
    if D:
        lathe([(.92,0),(.62,.3),(.4,.62),(.34,.7)],(0,.78,7.6),lead,8)
        tube([(.1,.7,8.3),(.6,.6,8.9)],.03,wood(True,'z',True))
    else:
        lathe([(.95,0),(.6,.3),(.28,.9),(.1,1.55),(0,1.75)],(0,.78,7.6),lead,16)
        ball((0,.78,9.42),.09,g); tube([(0,.78,9.3),(0,.78,9.95)],.018,g)
        prism([(0,9.94),(.7,9.82),(.52,9.72),(.7,9.6),(0,9.66)],.77,.79,mat('7a1f30',.7,name='flag'))
    if st>=1 or full:
        for k in range(3): box(-1.0-.15*(2-k),1.0+.15*(2-k),-.75-.25*(3-k),-.45,.35+k*.1,.46+k*.1,tr,.02)
    else:
        web((-1.2,-.6,2.9),(1,0,0),(0,0,-1),.8,1); web((1.2,-.6,2.9),(-1,0,0),(0,0,-1),.7,2)
    if lit:
        for x in (-3.1,-1.9,1.9,3.1): light('AREA',(x,-.5,1.8),20,'ffac55',1.0,(x,-4,.3))
        light('AREA',(0,-1.1,2.7),24,'ffac55',.8,(0,-3,0))
        light('POINT',(0,-.5,5.8),10,'ffd090',.2)

def shore_garden(st,full=False):
    for sg in (-1,1):
        balustrade(*sorted((sg*1.0,sg*5.0)))
        for x,h,w in ((2.0,2.3,.34),(3.55,2.0,.3),(5.4,3.6,.5),(6.5,3.0,.45)): cypress(sg*x,-.9,h,w)
        hm=[mat('2a5a30',.7,name='hg1'),mat('47803a',.7,name='hg2')]
        for x in (2.75,):
            leaves((sg*x,-2.0,.72),.7,.3,.26,380,.13,hm,int(x*9)+sg,.1)
            for i in range(34):
                rr=random.Random(i*7+sg); p=(sg*x+rr.uniform(-.65,.65),-2.3+rr.uniform(-.05,.1),.75+rr.uniform(-.1,.22))
                ball(p,.04,mat(('c22a48','f1dccb','e8a21c')[i%3],.55,name='rose%d'%(i%3)),sub=2)

def exterior_common(st,kind,emit,sunpos):
    p=TEX+'/sky_%s.png'%kind
    if not os.path.exists(p): tex_dawn(p,kind)
    quad(-24,24,-.3,30,30,imgmat(p,emit=emit,name='sky'))
    water_plane('20384e' if kind=='dawn' else '0e1b33')
    r=random.Random(12)
    for sg in (-1,1):
        box(*sorted((sg*7,sg*16)),2,9,-.2,.5,mat('5a5450',.9,name='bank'),.05)
        for k in range(14):
            x=sg*r.uniform(7.2,13); y=r.uniform(3,8)
            if k%3==0: cypress(x,y,r.uniform(2.6,4.6),.55)
            else: ball((x,y,r.uniform(.6,1.2)),r.uniform(.5,1.0),mat('1f3f2c',.95,name='tree%s'%kind),sub=3)

def nizamiye(st):
    D=st==0
    s=setup(st,(0,-20.0,4.0),39.5,-.075,world=('6a7488','a8b0d8'),wstr=(.5,.6))
    exterior_common(st,'dawn',.55 if D else 1.0,None)
    quay(st); barracks(st)
    if D:
        debris(st,((-2.4,-1.8,40,.6),(1.6,-2.4,35,.6)),5)
        for i,(x,y,n) in enumerate(((-3.6,-1.0,80),(3.1,-1.2,70),(-1.8,-3.0,35),(2.6,-3.0,40),(.4,-1.8,20))):
            with group((0,0,.4)): weeds(x,y,n,80+i,1.0)
        for x in (-1.9,-1.3,-.7): tube([(x,-4.3,-.3),(x+.1,-4.4,.35)],.07,wood(True,'z',True))
    if st>=2: shore_garden(st)
    if st>=3:
        jetty_boat(st)
        for x,y,z in ((-1.3,-3.0,.42),(1.3,-3.0,.42),(-4.2,-3.0,.42),(4.2,-3.0,.42),(-2.44,-6.35,.66)): lamp_post(x,y,z,st>=4)
    if st>=4:
        bunting((-4.4,-.4,4.4),(-.9,-.8,4.5),.35,14); bunting((.9,-.8,4.5),(4.4,-.4,4.4),.35,14)
        for x in (-2.5,2.5): pennant(x,-.25,3.55,1.5,.5)
        string_lanterns((-4.2,-3.0,2.5),(-1.3,-3.0,2.5),.3,7); string_lanterns((1.3,-3.0,2.5),(4.2,-3.0,2.5),.3,7)
    light('SUN',(0,0,10),(1.8,2.6,2.6,2.8,3.0)[st],'b8c4e0' if D else 'ffc890',rad(2),(3.5,7,5.5))
    light('AREA',(-6,-13,8),(800,380,360,330,300)[st],'a8b8e8' if st<4 else 'c0b0e0',5,(0,0,2))
    s.view_settings.exposure=(.65,.05,.05,.05,.05)[st]

def harbour_map(st):
    s=setup(4,(0,-33.0,5.6),50,-.19,world=('57558a','57558a'),wstr=(.7,.7))
    exterior_common(4,'dusk',1.0,None)
    quay(4); barracks(4,True); shore_garden(4,True); jetty_boat(4)
    for x in (-4.2,-1.3,1.3,4.2): lamp_post(x,-3.0,.42,True)
    light('SUN',(0,0,10),1.3,'ff9a70',rad(3),(5,7,4))
    light('AREA',(-9,-10,9),700,'8fa4e8',6,(0,2,2))
    s.view_settings.exposure=.1


# ================= 5: harita odasi =================
def tex_wallmap(path):
    W,H=1024,768; r=random.Random(31)
    im=Image.new('RGB',(W,H),rgb('d9c493')); d=ImageDraw.Draw(im)
    n=np.asarray(vnoise(W,H,40,4),np.float32)/255*.25+.86
    for k in range(9):
        cx,cy,R=r.uniform(80,W-80),r.uniform(80,H-80),r.uniform(60,170)
        pts=[]
        for i in range(60):
            a=2*pi*i/60; rr=R*(1+.45*noise.noise((3*cos(a),3*sin(a),k*3.7))+.2*noise.noise((9*cos(a),9*sin(a),k)))
            pts.append((cx+rr*cos(a),cy+rr*.75*sin(a)))
        d.polygon(pts,fill=rgb(r.choice(('a9a86a','c39a5c','b8865a','92a078'))),outline=rgb('5a3a22'))
    for x in range(0,W,128): d.line([(x,0),(x,H)],fill=rgb('9a7c50'),width=2)
    for y in range(0,H,128): d.line([(0,y),(W,y)],fill=rgb('9a7c50'),width=2)
    for k in range(3):
        pts=[(r.uniform(60,W-60),r.uniform(60,H-60)) for _ in range(4)]
        for a,b in zip(pts,pts[1:]):
            for i in range(0,30,2):
                d.line([(a[0]+(b[0]-a[0])*i/30,a[1]+(b[1]-a[1])*i/30),(a[0]+(b[0]-a[0])*(i+1)/30,a[1]+(b[1]-a[1])*(i+1)/30)],fill=rgb('8a2a30'),width=6)
    cx,cy=W-130,H-130
    for k in range(8):
        a=k*pi/4; L=100 if k%2==0 else 55
        d.polygon([(cx+L*cos(a),cy+L*sin(a)),(cx+14*cos(a+pi/2),cy+14*sin(a+pi/2)),(cx+14*cos(a-pi/2),cy+14*sin(a-pi/2))],fill=rgb('6e1f2f' if k%2==0 else '1f3158'))
    for i in (8,22): d.rectangle([i,i,W-i,H-i],outline=rgb('5a3a22'),width=5)
    Image.fromarray((np.asarray(im,np.float32)*n[...,None]).clip(0,255).astype(np.uint8)).save(path)

def mapmat(st):
    p=TEX+'/wallmap.png'
    if not os.path.exists(p): tex_wallmap(p)
    return imgmat(p,rough=.85,name='wmap%d'%(st==0),dirty=st==0)

def chart_rack(w,h,st,seed):
    """pigeonholes full of rolled charts, local back at y=0"""
    r=random.Random(seed); wz=wood(False,'z'); g=brass()
    cols=[mat(c,.7,name='roll'+c) for c in ('e8d9b0','d9c28e','f0e6cc','c9a878')]
    box(0,w,-.04,0,0,h,wood(True,'z'),.006)
    nx=max(2,int(w/.42)); nz=int((h-.9)/.42)
    for i in range(nx+1): x=w*i/nx; box(x-.03,x+.03,-.36,0,.9,h,wz,.008)
    for k in range(nz+1):
        z=.9+(h-.9)*k/nz; box(0,w,-.36,0,z-.03,z+.03,wz,.008)
    cw=w/nx; ch=(h-.9)/nz
    for i in range(nx):
        for k in range(nz):
            for j in range(r.randrange(2,6)):
                x=w*i/nx+.09+(cw-.18)*((j%3)/2); z=.9+ch*k+.09+.11*(j//3); rr=r.uniform(.045,.065)
                m=r.choice(cols); y1=-.34-r.random()*.12
                tube([(x,-.04,z),(x,y1,z)],rr,m,res=2)
                ball((x,y1-.004,z),rr*.45,wood(True,'z'),sc=(1,.3,1))
                if r.random()<.4: tube([(x+(rr+.004)*cos(t/12*2*pi),y1+.08,z+(rr+.004)*sin(t/12*2*pi)) for t in range(12)],.007,mat('7a1f30',.6,name='tie'),True,1)
    box(-.05,w+.05,-.46,0,0,.9,wood(False,'x'),.02)
    for i in range(nx):
        box(w*i/nx+.05,w*(i+1)/nx-.05,-.49,-.45,.12,.75,wood(True,'x'),.015); ball((w*(i+.5)/nx,-.51,.45),.025,g)
    box(-.09,w+.09,-.45,0,h,h+.18,wood(False,'x'),.03)

def map_table(st):
    w=wood(False,'x'); g=brass()
    box(-1.05,1.05,-.65,.65,.84,.94,w,.03); box(-.95,.95,-.55,.55,.7,.84,wood(True,'x'),.02)
    for x in (-.88,.88):
        for y in (-.48,.48): lathe([(.05,0),(.085,.08),(.045,.18),(.06,.45),(.095,.62),(.07,.72),(0,.72)],(x,y,0),w,14)
    mesh([(-.92,-.55,.945),(.92,-.55,.945),(.92,.55,.945),(-.92,.55,.945)],[(0,1,2,3)],mapmat(st),uvs=[(0,0),(1,0),(1,1),(0,1)])
    if st>=3:
        for x,y,c in ((-.5,.1,'7a1f30'),(.1,-.2,'1f3158'),(.45,.25,'7a1f30'),(-.15,.3,'1f3158')):
            lathe([(.035,0),(.012,.02),(.008,.14),(0,.15)],(x,y,.945),g,10); prism([(x,1.02),(x+.11,1.055),(x,1.09)],y-.004,y+.004,mat(c,.6,name='pin'+c))
        tube([(.55+.14*cos(t/28*2*pi),-.3+.14*sin(t/28*2*pi),.975) for t in range(28)],.02,g,True,3)
        ball((.55,-.3,.97),.12,mat('cfe4ea',.05,.6,name='lens'),sc=(1,1,.15),sub=3); tube([(.65,-.4,.975),(.82,-.52,.975)],.026,wood(True,'x'))
        for x,y,a in ((-.8,-.4,.3),(.75,.4,-.5)):
            tube([(x-.25*cos(a),y-.25*sin(a),1.0),(x+.25*cos(a),y+.25*sin(a),1.0)],.055,mat('e8d9b0',.7,name='rolle8d9b0'))

def telegraph():
    w=wood(False,'x'); g=brass()
    box(-.5,.5,-.32,.32,.72,.82,w,.02)
    for x in (-.42,.42):
        for y in (-.25,.25): tube([(x,y,0),(x,y,.74)],.035,w)
    box(-.36,.04,-.16,.16,.82,.9,wood(True,'x'),.015)
    for x in (-.3,-.16): lathe([(.05,0),(.05,.12),(0,.14)],(x,0,.9),copper(),16)
    tube([(-.3,-.12,1.07),(.02,-.12,1.04)],.02,g); ball((.04,-.12,1.04),.04,mat('17100c',.3,name='knob'))
    box(.14,.4,-.14,.14,.82,1.14,wood(False,'z'),.025); ball((.27,-.15,1.0),.075,g,sc=(1,.3,1),sub=3)
    for x in (.2,.34): ball((x,0,1.18),.055,g)
    tube(bez((.4,0,.95),(.62,0,.9),(.55,-.2,.4),10),.008,iron(),res=1)

def harita(st):
    D=st==0; lit=st>=4
    s=setup(st,(-.9,-10.0,3.0),34,-.065,yaw=-5,world=('8894a8','1c241e'),wstr=(.45,.45))
    g=brass(D)
    floor_boards(st,-4.6,4.6,-11,.4,None,None,seed=8)
    BW=1.32; DX,DY=2.0,2.7; L=math.hypot(DX,DY); ang=math.atan2(DY,DX)
    with group((-BW,0,0)): green_wall(st,2*BW,6.4)
    # wall map (centre) and tall window above it
    if st>=3:
        quad(-1.12,1.12,1.6,3.3,-.09,mapmat(st))
        for z in (1.55,3.35): box(-1.22,1.22,-.13,-.02,z-.06,z+.06,wood(False,'x'),.02)
        for x in (-1.18,1.18): box(x-.05,x+.05,-.12,-.02,1.55,3.35,wood(False,'z'),.02)
    with group((0,0,0)):
        window_day(0,3.75,4.55,.55,st,view('day'))
        tube([(-.68,-.09,3.65)]+arc(0,4.55,.68,pi,0,y=-.09)+[(.68,-.09,3.65)],.09,wood(False,'z',D),res=2)
    for side,org,a in ((-1,(-BW-DX,-DY,0),ang),(1,(BW,0,0),-ang)):
        with group(org,a):
            green_wall(st,L,6.4)
            if st>=2:
                with group((.12,0,0)):
                    if side<0: chart_rack(L-.3,4.6,st,5); ladder(1.6,3.9)
                    else: bookshelf(L-.3,4.6,st,33)
            elif st==1:
                for px in (.2,1.2,2.2):
                    for z0,z1 in ((1.3,3.0),(3.25,5.0)):
                        tube([(px,-.03,z0),(px+.85,-.03,z0),(px+.85,-.03,z1),(px,-.03,z1)],.028,wood(False,'z'),True)
            else:
                r=random.Random(5+side)
                for k in range(5):
                    if r.random()<.7:
                        x0=r.uniform(.1,.6); box(x0,x0+r.uniform(1.2,2.4),-.3,0,.6+k*.85,.66+k*.85,wood(False,'x',True),.01,(0,r.uniform(-.25,.25),0))
    box(-4.5,4.5,-11,.5,5.95,6.2,mat('6b655b' if D else '123027',.85),0)
    for k in range(-3,4):
        if D and k in (-1,2): continue
        tube([(k*.42,0,5.9),(k*1.5,-6,5.9)],.085,wood(False,'y',D),res=2)
    for y,half in ((-.05,1.4),(-1.9,2.8),(-3.9,4.0)): box(-half,half,y-.08,y+.08,5.78,5.95,wood(False,'x',D),.03)
    if D:
        derelict(((-1.4,-1.2,60,.4),(1.5,-1.6,45,.35),(.1,-.6,30,.4),(.2,-3.4,26,.9)),
          webs=(((-1.3,-.12,5.3),(1,0,0),(0,0,-1),1.0),((1.3,-.12,5.2),(-1,0,0),(0,0,-1),.9),((.2,-.2,3.2),(1,0,0),(0,0,1),.7)),planks=((-.8,-2.4,5),(1.0,-3.4,4)))
        with group((.2,-.1,0)):
            quad(-.8,.5,1.5,2.6,-.1,mapmat(0))
    if st==1: materials_pile(-1.6,-2.2); materials_pile(.2,-1.0)
    if st>=2:
        with group((0,-2.0,0)): map_table(st)
    if st>=3:
        globe((1.55,-2.75,0))
        with group((-1.65,-2.5,0),rad(32)): telegraph()
        desk_lamp((-.72,-1.55,.945),lit)
        with group((1.35,-.85,0),rad(-30)):
            tube([(0,0,1.35),(0,-.0,0)],.03,wood(False,'z'))
            for a in (0,2.1,4.2): tube([(0,0,.9),(.35*cos(a),.35*sin(a),0)],.028,wood(False,'z'))
            tube([(-.45,0,1.35),(.4,0,1.62)],.085,brass(),taper=[.7,1.15])
    if st>=4:
        persian(-1.7,1.7,-4.9,-.9,'rug_map',((0,1,2),(.8,.72,.6)))
        lamp_hang(0,-1.9,4.3,5.9,95,1.35)
        desk_lamp((.75,-2.3,.945),True)
        for x in (-1.2,1.2): pennant(x,-.16,5.6,1.5,.42)
        for x in (-1.3,1.3):
            tube([(x,-.06,3.6),(x,-.25,3.52),(x,-.27,3.72)],.014,g); lathe([(.07,0),(.1,.18),(0,.2)],(x,-.27,3.7),mat('ffe0a8',.6,emit=4,name='sh'),20)
            light('POINT',(x,-.5,3.8),9,'ffb060',.08)
    if D:
        light('AREA',(.8,-2.0,5.6),190,'b8cce8',.8,(-.4,-1,0))
        light('AREA',(-2,-8,4),330,'aab8d0',3,(0,-1,1.5))
    else:
        light('AREA',(-2.2,-7.5,4.6),(0,170,160,150,90)[st],'f4dcc4',3,(0,-1,1.6))
        light('AREA',(2.3,-5.5,3.0),(0,70,65,60,35)[st],'e8e0d8',2,(0,-1,1.6))
        light('AREA',(0,-2.6,5.6),(0,55,55,55,30)[st],'ffd9a8',1.6,(0,-1.2,0))
    s.view_settings.exposure=(.55,.4,.4,.4,.4)[st]

# ================= 7: ahir =================
def hay(x,y,z,a=0,s=1.0):
    m=mat('c9a045',.95,name='hay'); m2=mat('e0bd66',.95,name='hay2')
    r=random.Random(int(x*91+y*37+z*13)&4095)
    with group((x,y,z),a):
        rbox((0,0,.24*s),(.9*s,.55*s,.46*s),m,0,.07)
        for i in range(130):
            px=r.uniform(-.46,.46)*s; py=r.uniform(-.29,.29)*s; pz=r.uniform(.02,.5)*s
            if r.random()<.5: py=-.285*s
            else: pz=.47*s
            tube([(px,py,pz),(px+r.uniform(-.14,.14)*s,py+r.uniform(-.04,.01),pz+r.uniform(-.04,.08))],.006,m2 if i%2 else m,res=1)
        for px in (-.22,.22):
            box((px-.015)*s,(px+.015)*s,-.29*s,.29*s,.0,.48*s,mat('6a3a20',.7,name='twine'),.004)

def saddle(x,y,z):
    l=mat('6d2c14',.3,coat=.35,name='sadl'); d=mat('3a1608',.4,name='sadl2'); g=brass(); w=wood(False,'y')
    box(x-.09,x+.09,y-.4,y+.4,z-.12,z,w,.02)
    ball((x,y,z+.02),.3,l,sc=(.8,1.3,.42),sub=3)
    ball((x,y-.36,z+.16),.1,d,sc=(1,.8,1.4),sub=3); ball((x,y+.36,z+.14),.15,d,sc=(1.2,.7,1.1),sub=3)
    for s_ in (-1,1):
        ball((x+s_*.2,y,z-.14),.19,d,sc=(.25,1.1,1.25),sub=3)
        tube([(x+s_*.25,y-.05,z-.2),(x+s_*.29,y-.08,z-.55)],.012,d)
        tube([(x+s_*.29,y-.08+.08*cos(t/16*2*pi),z-.62+.08*sin(t/16*2*pi)) for t in range(16)],.016,g,True,2)
    ball((x,y-.38,z+.31),.04,g)

def bridle(x,y,z):
    l=mat('3a1608',.4,name='sadl2'); g=brass()
    ball((x,y,z),.035,iron())
    for w,h in ((.16,.55),(.1,.42)):
        tube([(x+w*sin(t/24*2*pi),y-.02,z-h/2+h/2*cos(t/24*2*pi)) for t in range(24)],.014,l,True,1)
    for sx in (-.13,.13): tube([(x+sx+.05*cos(t/12*2*pi),y-.04,z-.45+.05*sin(t/12*2*pi)) for t in range(12)],.012,g,True,1)

def stall_side(st,L):
    """local: runs along x 0..L, stall fronts facing -y, depth toward +y"""
    D=st==0; w=wood(False,'z',D); wx=wood(False,'x',D); ir=iron(); g=brass(D)
    r=random.Random(int(L*10))
    n=4; sw=L/n
    for i in range(n+1):
        x=i*sw
        box(x-.11,x+.11,-.11,.11,0,2.55,wood(True,'z',D),.025); ball((x,0,2.66),.13,g if not D else wx,sub=3)
    for i in range(n):
        a=i*sw+.12; b=(i+1)*sw-.12
        if D and i%2: 
            box(a,b,-.5,-.38,.05,.17,wx,.02,(0,.15,.3)); box(a+.3,b,-.02,.04,.3,.45,wx,.015,(0,-.3,0))
        else:
            for k in range(int((b-a)/.19)):
                if D and r.random()<.3: continue
                box(a+k*.19,a+k*.19+.17,-.05,.05,.12,1.25,w,.014)
            box(a,b,-.08,.08,1.22,1.36,wx,.02); box(a,b,-.08,.08,.08,.2,wx,.02)
            for k in range(1,int((b-a)/.17)):
                if D and r.random()<.35: continue
                tube([(a+k*.17,0,1.34),(a+k*.17,0,2.1)],.018,ir,res=2)
            tube([(a,0,2.1),(b,0,2.1)],.03,ir)

def horse_head(x,y,z,col,mane,flip):
    """head and neck over a stall door, built in the x-z plane facing the aisle"""
    m=mat(col,.55,name='horse'+col); mn=mat(mane,.7,name='mane'+mane); ey=mat('0a0605',.1,name='eye')
    P=lambda a,b,c=0: (x+flip*a,y+c,z+b)
    def limb(pts,radii):
        tube([P(*p) for p in pts],1.0,m,res=8,taper=radii)
        for p,rr in zip(pts,radii): ball(P(*p),rr*.99,m,sub=3)
    limb([(-.25,-.35),(-.02,.02),(.14,.36),(.24,.6)],[.36,.27,.19,.16])
    limb([(.24,.62),(.42,.52),(.6,.3),(.72,.14)],[.18,.15,.1,.085])
    ball(P(.73,.12),.1,m,sc=(1,.9,.9),sub=3)
    for c in (-.09,.09):
        tube([P(.2,.74,c),P(.17,.9,c*1.3),P(.15,1.02,c*1.4)],1.0,m,res=4,taper=[.065,.045,.004])
        ball(P(.37,.62,c*1.65),.028,ey,sub=2); ball(P(.76,.14,c*.85),.022,ey,sub=2)
    r=random.Random(int(x*50)&255)
    for i in range(34):
        t=i/33; a=(-.3+.5*t,.0+.82*t)
        tube([P(a[0],a[1],r.uniform(-.06,.06)),P(a[0]-.16,a[1]+.02,r.uniform(-.1,-.02)),P(a[0]-.2-r.random()*.05,a[1]-.2,-.14)],.022,mn,res=2,taper=[1,.8,.2])
    for i in range(7):
        tube([P(.22,.79,r.uniform(-.05,.05)),P(.34,.76,-.12),P(.36+r.random()*.08,.62,-.17)],.014,mn,res=1,taper=[1,.7,.2])
    strap=mat('5a1a20',.5,name='halter')
    for a,b,rr in ((.6,.3,.108),(.3,.6,.183)):
        tube([P(a+rr*.7*cos(t/20*2*pi),b+rr*.72*cos(t/20*2*pi),rr*sin(t/20*2*pi)) for t in range(20)],.015,strap,True,1)
    tube([P(.58,.33,-.11),P(.3,.6,-.185)],.015,strap,res=1)

def ahir(st):
    D=st==0; lit=st>=4; H=3.3
    s=setup(st,(.0,-10.6,2.7),31,-.02,world=('8a94a6','3a2616'),wstr=(.45,.5))
    br=ashlar(D,'a8603c','8e4c30','c0ac90',1.7,name='abrick'); stn=ashlar(D)
    paving(st,-H-.2,H+.2,-13,3.2,.5,('7a6a54','6a5a46','86745c'),14)
    vault(H,3.0,2.1,-9.5,3.0,br,D,5,ribs=(2.9,.6,-1.7,-4.0,-6.3),rm=stn)
    arch_fill(H,3.0,2.1,3.0,br)
    for sg in (-1,1): box(*sorted((sg*H,sg*(H+.25))),-12,3,0,3.05,br,0)
    # great end door onto the meadow
    with group((0,3.0,0)):
        W,SP=1.15,2.4
        vm=imgmat(view('gold' if not D else 'day'),emit=1.1 if not D else .5,name='meadow')
        pts=[(-W,0),(W,0)]+[(W*cos(t),SP+W*sin(t)) for t in [i*pi/20 for i in range(21)]]
        mesh([(p[0],-.02,p[1]) for p in pts],[tuple(range(len(pts)))],vm,uvs=[((p[0]+W)/(2*W),.05+.75*p[1]/(SP+W)) for p in pts])
        tube([(-W,-.08,0)]+arc(0,SP,W,pi,0,y=-.08)+[(W,-.08,0)],.14,stn,res=3)
        for sg in (-1,1):
            with group((sg*W,-.1,0),(0 if sg>0 else pi)+(-sg*rad(62) if not D else -sg*rad(14))):
                pass
            box(*sorted((sg*(W+.05),sg*(W+.95))),-.2,-.1,.05,3.0,wood(False,'z',D),.02)
            for z in (.6,2.4): box(*sorted((sg*(W+.08),sg*(W+.9))),-.23,-.2,z-.05,z+.05,iron(),.008)
        if D: boards(-W,W,.4,2.6,-.2,5,9)
        else: light('AREA',(0,-.5,2.0),90,'ffe0a0',2.0,(0,-5,0))
    if st>=2:
        for sg in (-1,1):
            with group((sg*2.05,1.9,0),-sg*pi/2):
                L=7.6
                with group((0 if sg>0 else -L,0,0)): stall_side(st,L)
    if D:
        derelict(((-1.6,-2.5,50,.5),(1.7,-1.0,55,.5),(.2,1.4,30,.6),(-.3,-4.0,25,.8)),
          webs=(((-H,2.9,3.0),(1,0,0),(0,0,-1),1.2),((H,2.9,3.0),(-1,0,0),(0,0,-1),1.0),((-H+.1,-1,3.0),(0,1,0),(0,0,-1),1.1),((0,2.8,5.0),(1,0,-.1),(0,0,-1),.9)),
          planks=((-1.5,-1.4,5),(1.4,-3.0,5)))
        for x,y in ((-2.2,.6),(2.3,-2.4),(2.2,1.6)):
            for i in range(120):
                rr=random.Random(i+int(x*10)); px=x+rr.gauss(0,.35); py=y+rr.gauss(0,.3)
                tube([(px,py,.02),(px+rr.uniform(-.2,.2),py+rr.uniform(-.2,.2),.05)],.008,mat('6a5a30',.95,name='oldhay'),res=1)
    if st==1: materials_pile(-1.9,-2.6); materials_pile(.5,-.4)
    if st>=2:
        for y in (-3.6,-1.7,.2):   # feeding buckets
            for sg in (-1,1):
                lathe([(0,0),(.17,0),(.22,.32),(.2,.33),(0,.28)],(sg*1.8,y+.6,0),wood(False,'z'),18)
    if st>=3:
        hay(-1.55,-3.6,0,.25,1.15); hay(-1.7,-2.55,0,-.1); hay(-1.6,-3.1,.5,.1,.95); hay(1.65,-.2,0,.5); hay(1.6,-.25,.46,-.2,.85)
        saddle(1.62,-3.55,1.02); tube([(1.62,-3.55,0),(1.62,-3.55,.9)],.06,wood(True,'z'))
        box(1.3,1.95,-3.7,-3.4,0,.07,wood(True,'x'),.02)
        for sg in (-1,1):
            for y in (-2.85,-.95): bridle(sg*1.9,y,2.0)
        box(-1.0,-.0,1.6,2.1,.0,.45,wood(False,'x'),.03); box(-.95,-.05,1.65,2.05,.4,.46,mat('3f7a8a',.04,.6,name='trough'),0)
    if st>=4:
        for y,sg,col,mn in ((-1.0,-1,'7a4222','1c100a'),(-.4,1,'b9b2a6','e8e2d4')):
            horse_head(sg*2.2,y,1.45,col,mn,-sg)
        for y,z in ((-3.6,3.6),(-1.2,3.6),(1.4,3.6)): lantern(0,y,z,5.1,1.6)
        for sg in (-1,1):
            for y in (-2.1,.3): lantern(sg*1.98,y,2.72,None,1.0)
        for sg in (-1,1): pennant(sg*2.0,2.82,3.9,1.6,.6)
        persian_runner(-.5,.5,-7.0,.9)
    if D:
        light('AREA',(.6,-1.0,4.7),140,'b8cce8',1.0,(-.4,0,0))
        light('AREA',(-1.5,-8.5,4.0),300,'aab8d0',3,(0,-1,1))
    else:
        light('AREA',(-1.5,-8.5,4.4),(0,220,200,180,110)[st],'ffdcb0',3,(0,-1,1))
        light('AREA',(0,-2.0,4.6),(0,110,100,90,50)[st],'ffe0b8',2,(0,-1.5,0))
        light('SUN',(0,0,10),0,'ffd9a0',.05)
    s.view_settings.exposure=(.55,.3,.3,.3,.3)[st]

# ================= 8: tophane =================
def bronze(dull=False): return mat('b8803c',.3,1,name='bronze') if not dull else mat('5a4a30',.7,.8,name='bronzed')

def lathe_x(prof,c,m,seg=24,rot=(0,pi/2,0)):
    o=lathe(prof,(0,0,0),m,seg); o.location=c; o.rotation_euler=rot; return o

def barrel(c,rot,L=1.5,s=1.0):
    bz=bronze()
    prof=[(0,-.14),(.07,-.11),(.03,-.04),(.19,0),(.2,.08),(.17,.1),(.165,L*.34),(.19,L*.36),(.155,L*.38),(.145,L*.64),(.165,L*.66),(.13,L*.68),(.115,L*.9),(.16,L*.95),(.155,L),(.075,L),(.065,L-.2),(0,L-.2)]
    o=lathe_x([(r*s,z*s) for r,z in prof],c,bz,28,rot); return o

def wheel(R,m):
    """in local xz plane"""
    ir=iron()
    tube([(R*cos(t/36*2*pi),0,R*sin(t/36*2*pi)) for t in range(36)],.055,m,True,3)
    tube([((R+.055)*cos(t/36*2*pi),0,(R+.055)*sin(t/36*2*pi)) for t in range(36)],.022,ir,True,2)
    for k in range(10):
        a=2*pi*k/10; tube([(0,0,0),(R*cos(a),0,R*sin(a))],.03,m,res=2)
    ball((0,0,0),.1,brass(),sc=(1,1.2,1),sub=3)

def cannon(st,barrel_on=True):
    """local: muzzle toward +x"""
    w=mat('5a1f22',.45,coat=.2,name='carriage'); ir=iron()
    for y in (-.36,.36):
        with group((0,y,.46)): wheel(.4,w)
        prism([(-.95,.02),(-.7,.0),(.38,.42),(.34,.68),(.05,.68),(-.95,.2)],y*.5-.045,y*.5+.045,w,.015)
        for x,z in ((.2,.6),(-.45,.3)): ball((x,y*.5+(.06 if y>0 else -.06),z),.035,ir)
    tube([(0,-.45,.46),(0,.45,.46)],.04,ir); box(-.6,-.4,-.17,.17,.2,.3,w,.02)
    if barrel_on: barrel((-.45,0,.73),(0,rad(83),0),1.55)

def furnace(st,lit):
    D=st==0; br=ashlar(D,'6a3a2c','56302a','8a7a6a',2.0,name='fbrick'); ir=iron()
    lathe([(1.15,0),(1.12,.9),(.95,1.9),(.62,2.6),(.4,3.0),(.36,5.8),(0,5.8)],(0,0,0),br,28)
    for z in (.95,1.95,3.05,4.2): 
        rr={.95:1.13,1.95:.95,3.05:.4,4.2:.39}[z]
        tube([(rr*cos(t/36*2*pi),rr*sin(t/36*2*pi),z) for t in range(36)],.035,ir,True,2)
    prism([(-.45,.35),(.45,.35),(.45,.9)]+[(.45*cos(t),.9+.4*sin(t)) for t in [i*pi/14 for i in range(15)]]+[(-.45,.9)],-1.17,-1.05,mat('ff6a14',.6,emit=4.5,name='maw') if lit else mat('0a0605',.95,name='soot'))
    tube([(-.53,-1.19,.3)]+arc(0,.9,.53,pi,0,y=-1.19)+[(.53,-1.19,.3)],.07,ir,res=3)
    if lit:
        for x in (-.22,0,.22): tube([(x,-1.22,.36),(x,-1.22,1.3-abs(x)*.6)],.022,ir,res=1)
        light('POINT',(0,-1.55,.9),120,'ff7018',.3)

def tophane(st):
    D=st==0; lit=st>=4
    s=setup(st,(-1.4,-9.8,4.6),34,-.185,yaw=-8,world=('8a94a6','141820'),wstr=(.45,.5))
    stn=ashlar(D,'7c746a','686058','4a443c',1.2,name='dstone'); br=ashlar(D,'8a4634','743a2c','9a8a78',1.7,name='tbrick')
    paving(st,-6,6,-13,.8,.66,('5a5450','4a4642','665e56'),19)
    box(-4.5,5,.6,.9,0,8,stn,0)
    with group((-3.45,.6,0),pi/2): box(-12,0,0,.25,0,8,br,0)
    with group((3.5,.6,0),-pi/2): box(0,12,0,.25,0,8,br,0)
    for x in (-1.15,1.3):
        with group((x,.6,0)):
            window_day(0,2.9,4.0,.6,st,view('day'))
            tube([(-.75,-.09,2.8)]+arc(0,4.0,.75,pi,0,y=-.09)+[(.75,-.09,2.8)],.11,br,res=2)
    for x in (-3.3,-.05,3.35):
        box(x-.18,x+.18,.35,.6,0,5.2,br,.03)
    box(-3.6,3.7,.3,.65,5.2,5.45,wood(False,'x',D),.03)
    if D:
        derelict(((-1.9,-1.2,55,.5),(1.7,-1.6,55,.45),(.2,-.3,40,.6),(.3,-3.4,26,.9)),
          webs=(((-3.3,.5,5.2),(1,0,0),(0,0,-1),1.2),((3.4,.5,5.2),(-1,0,0),(0,0,-1),1.0),((0,.3,5.2),(1,0,0),(0,0,-1),.8)),
          planks=((.4,-2.2,5),(-1.6,-3.0,4)))
        with group((1.0,-1.6,.1),.4):
            for y in (-.3,.3): wheel_o=None
        lathe([(1.15,0),(1.1,.6),(.95,1.1),(.8,1.0),(0,.9)],(-2.0,-.5,0),ashlar(True,'6a3a2c','56302a','8a7a6a',2.0,name='fbrick'),14)
        barrel((.2,-1.7,.2),(0,rad(88),rad(25)),1.5) if False else None
    if st==1:
        materials_pile(-2.2,-2.0); materials_pile(.9,-.8)
        lathe([(1.15,0),(1.12,.5),(1.08,.55),(0,.5)],(-2.0,-.55,0),br,28)
    if st>=2:
        with group((-2.05,-.6,0),rad(12)): furnace(st,lit)
        # moulding pit and crucible
        for k in range(3):
            x=.1+k*.55
            lathe([(.22,0),(.2,.9),(.17,1.5),(.1,1.52),(.09,1.4),(0,1.4)],(x,0,0),mat('b08a62',.95,name='mould'),20)
            for z in (.2,.7,1.2): tube([(x+(.235-z*.035)*cos(t/24*2*pi),(.235-z*.035)*sin(t/24*2*pi),z) for t in range(24)],.018,iron(),True,1)
        # wooden jib crane
        w=wood(True,'z'); box(2.6,2.85,-.4,-.15,0,4.6,w,.03); tube([(2.72,-.28,4.3),(1.0,-1.2,4.4)],.09,wood(False,'x')); tube([(2.72,-.28,3.0),(1.75,-.8,4.3)],.07,w)
    if st>=3:
        with group((-.75,-2.85,0),rad(-24)): cannon(st)
        with group((1.0,-1.55,0),rad(-140)): cannon(st)
        # barrel hanging in the crane sling
        barrel((.2,-1.2,2.75),(0,rad(90),rad(-27)),1.4)
        for dx,dy in ((-.3,.15),(.3,-.15)): tube([(1.1,-1.15,4.4),(1.13+dx,-1.48-dy*.0+dy,2.95)],.016,mat('a88c58',.9,name='rope'),res=1)
        for i,(x,y) in enumerate(((1.55,-3.3),(1.93,-3.3),(1.74,-2.98),(1.74,-3.62))): ball((x,y,.19),.19,iron(),sub=4)
        ball((1.74,-3.3,.47),.19,iron(),sub=4)
        for k in range(3): tube([(-2.6,-3.0+k*.1,0),(-2.95,-2.6+k*.12,2.0)],.025,wood(False,'z'))
    if st>=4:
        # molten bronze pouring from the furnace into the first mould
        molt=mat('ffb030',.4,emit=9,name='molten')
        tube([(-1.75,-1.75,1.05),(-.9,-1.0,1.75),(.1,-.05,1.66)],.075,iron())
        tube([(-1.75,-1.75,1.11),(-.9,-1.0,1.81),(.08,-.07,1.72)],.035,molt)
        light('POINT',(.1,-.4,1.9),18,'ffa030',.1)
        r=random.Random(4)
        for i in range(22):
            a=r.uniform(.2,2.9); d=r.uniform(.15,.55); p=(.1+d*cos(a),-.1,1.6+d*sin(a))
            tube([p,(p[0]+.05*cos(a),p[1],p[2]+.05*sin(a))],.007,molt,res=1)
        for x,y in ((-2.9,-2.0),(3.1,-1.6)): lantern(x,y,2.6,5.2,1.7)
        lantern(.2,-1.5,4.55,5.6,1.8)
        for x in (-.05,2.55): pennant(x,.3,4.9,1.9,.6)
        persian_runner(-.2,.55,-6.8,-3.7)
    if D:
        light('AREA',(.5,-2,6.0),160,'b0c4e0',1.0,(-.3,-1,0))
        light('AREA',(-1,-8,5),300,'a8b4c8',3,(0,-1,1))
    else:
        light('AREA',(-1.5,-7.5,5.6),(0,300,270,240,120)[st],'e0e8ff' if st<4 else 'ffdcc0',3,(0,-1,1))
        light('AREA',(2.8,-4,5.5),(0,150,140,130,80)[st],'ffe0c0',2,(0,-1,.8))
    s.view_settings.exposure=(.65,.4,.4,.45,.4)[st]

# ================= 10: liman ve tersane =================
def canvas_mat(D): return mat('5a5650' if D else 'f2e6c8',.9,name='sail%d'%D)

def ship(st,L=5.0,sails=True):
    """local: bow toward +x, waterline z=0"""
    D=st==0; n=36; K=9; H=1.0; W=.75; vs=[]
    for i in range(n+1):
        t=i/n*2-1; wd=W*(1-abs(t)**2.6)**.7+.03; sheer=H*.75+H*.55*abs(t)**3+(.25 if t<-.55 else 0)
        for k in range(K):
            b=pi*k/(K-1); vs.append((t*L/2,-wd*cos(b),sheer-(sheer+.15)*sin(b)**.55))
    fs=[(i*K+k,i*K+k+1,(i+1)*K+k+1,(i+1)*K+k) for i in range(n) for k in range(K-1)]
    mesh(vs,fs,mat('3a332e' if D else '6a2c18',.9 if D else .35,name='shull%d'%D),True)
    g=brass(D); trim=mat('5a544a' if D else 'efe0bc',.5,name='strim%d'%D)
    for k in (0,K-1):
        tube([(vs[i*K+k][0],vs[i*K+k][1],vs[i*K+k][2]+.02) for i in range(n+1)],.045,g,res=2)
        tube([(vs[i*K+k][0],vs[i*K+k][1]*1.02,vs[i*K+k][2]-.24) for i in range(n+1)],.04,trim,res=2)
    box(-L*.45,L*.45,-W*.7,W*.7,.6,.7,wood(False,'x',D),.01)
    tube([(L*.47,0,1.2),(L*.72,0,1.75)],.045,wood(True,'z',D))
    w=wood(False,'z',D); sm=canvas_mat(D); rope=mat('2a2018',.9,name='rig')
    for mx,mh in ((-L*.26,3.4),(L*.03,4.2),(L*.3,3.3)):
        if D and mx>0: tube([(mx,0,.6),(mx+.3,0,1.9)],.07,w); continue
        tube([(mx,0,.6),(mx,0,mh)],.06,w,taper=[1.2,.7])
        for z0,z1,wd in ((1.35,2.35,.62),(2.5,mh-.25,.46)):
            tube([(mx-wd-.08,0,z1),(mx+wd+.08,0,z1)],.03,w)
            if sails:
                cloth(lambda u,v,mx=mx,z0=z0,z1=z1,wd=wd:(mx+(u-.5)*2*wd*(1-.1*(1-v)),-.06-.28*sin(u*pi)*sin(v*pi*.85+.2),z1-v*(z1-z0)),10,8,sm,.008)
            else:
                tube([(mx-wd,-.04,z1-.07),(mx+wd,-.04,z1-.07)],.06,sm)
        for e in (-.62,.62): tube([(mx,0,mh),(mx+e,-.5,.9)],.007,rope,res=1)
        if not D: prism([(mx,mh),(mx+.5,mh-.1),(mx,mh-.22)],-.01,.01,mat('7a1f30',.7,name='flag'))
    tube([(-L*.26,0,3.4),(L*.03,0,4.2),(L*.3,0,3.3),(L*.72,0,1.75)],.007,rope,res=1)

def warehouse(x,w,h,col,st,y=0):
    D=st==0; lit=st>=4; r=random.Random(int(x*13)&255)
    wm=ashlar(D,col,col,'a8987c',1.6,name='wh'+col); tr=ashlar(D,'f0e4ca','e0d0b0','b8a888',.8,name='whtrim')
    roof=mat('2a2022' if D else '8a3a2c',.7,name='whroof%d'%D)
    box(x-w/2,x+w/2,y,y+1.6,.45,h,wm,.02)
    prism([(x-w/2-.15,h),(x+w/2+.15,h),(x,h+w*.36)],y-.14,y+1.6,roof,.02)
    prism([(x-w/2,h+.02),(x+w/2,h+.02),(x,h+w*.3)],y-.17,y-.13,wm)
    for sg in (-1,1): tube([(x+sg*(w/2+.15),y-.18,h),(x,y-.18,h+w*.36)],.05,tr,res=2)
    glow=mat('ffc070',.4,emit=2.6,ecol='ffae4c',name='whg') if lit else mat('07080c' if D else '2a3858',.3,name='whp%d'%D)
    nx=max(2,int(w/.6))
    for i in range(nx):
        for z in (1.75,2.55):
            if z+.5>h: continue
            px=x-w/2+w*(i+.5)/nx
            box(px-.14,px+.14,y-.03,y,z,z+.42,glow,.005); box(px-.18,px+.18,y-.07,y,z-.07,z,tr,.008)
            if D and r.random()<.6: boards(px-.14,px+.14,z,z+.4,y-.06,2,i+int(z*7))
    path=[(x-.42,y-.04,.45)]+arc(x,1.05,.42,pi,0,y=y-.04)+[(x+.42,y-.04,.45)]
    prism([(p[0],p[2]) for p in path],y-.03,y-.01,mat('0c0806',.95,name='whdoor') if D else wood(False,'z'))
    tube(path,.06,tr,res=2)

def crane(x,y,st):
    D=st==0; w=wood(True,'z',D); rope=mat('a88c58',.9,name='rope')
    box(x-.55,x+.55,y-.5,y+.5,.45,.75,ashlar(D),.03)
    with group((x,y,.75)):
        for a in (-.4,.4): tube([(a,-.2,0),(0,0,2.4)],.09,w); tube([(a,.3,0),(0,0,2.4)],.08,w)
        box(-.3,.3,-.3,.3,.3,.9,wood(False,'x',D),.04)
        tube([(.1,0,.6),(-1.55,-.4,3.1)],.08,wood(False,'x',D))
        tube([(0,0,2.4),(-1.55,-.4,3.1)],.014,rope,res=1)
        if not D:
            tube([(-1.55,-.4,3.1),(-1.55,-.4,1.7)],.014,rope,res=1)
            box(-1.83,-1.27,-.68,-.12,1.15,1.7,wood(False,'x'),.03)
            for z in (1.3,1.55): box(-1.85,-1.25,-.7,-.1,z-.03,z+.03,iron(),.004)

def cargo(x,y,n,seed):
    r=random.Random(seed); g=iron()
    for i in range(n):
        px=x+r.uniform(-.5,.5); py=y+r.uniform(-.2,.2)
        if i%2:
            lathe([(0,0),(.15,0),(.19,.2),(.15,.4),(0,.4)],(px,py,.45),wood(False,'z'),18)
            for z in (.55,.75): tube([(px+.18*cos(t/20*2*pi),py+.18*sin(t/20*2*pi),z) for t in range(20)],.012,g,True,1)
        else:
            s=r.uniform(.15,.24); box(px-s,px+s,py-s,py+s,.45,.45+s*1.8,wood(False,'x'),.02)

def lighthouse(x,y,st):
    D=st==0; lit=st>=3
    wm=mat('6a665e' if D else 'f2ead8',.7,name='lh%d'%D); red=mat('4a2a28' if D else '8a2a2a',.6,name='lhr%d'%D)
    lathe([(.95,0),(.85,.4),(.7,.5),(0,.5)],(x,y,0),ashlar(D),16)
    for i in range(5):
        z0=.5+i*.7; r0=.55-i*.045; lathe([(r0,0),(r0-.045,.7)],(x,y,z0),red if i%2 else wm,28)
    lathe([(.45,0),(.48,.1),(0,.1)],(x,y,4.0),wm,28)
    lathe([(.26,.1),(.26,.6),(0,.6)],(x,y,4.0),mat('ffe6a8',.3,emit=9,name='lamp') if lit else mat('2a3848',.1,.6,name='lampoff'),12)
    for k in range(8):
        a=2*pi*k/8; tube([(x+.28*cos(a),y+.28*sin(a),4.1),(x+.28*cos(a),y+.28*sin(a),4.62)],.022,iron(),res=1)
        tube([(x+.45*cos(a),y+.45*sin(a),4.1),(x+.45*cos(a),y+.45*sin(a),4.36)],.012,iron(),res=1)
    tube([(x+.45*cos(t/28*2*pi),y+.45*sin(t/28*2*pi),4.36) for t in range(28)],.016,iron(),True,1)
    if D: tube([(x-.2,y,4.6),(x+.25,y,5.1)],.04,iron())
    else: lathe([(.4,0),(.22,.22),(.05,.42),(0,.46)],(x,y,4.62),red,20); ball((x,y,5.12),.06,brass())
    if lit: light('POINT',(x,y-.6,4.4),40,'ffe0a0',.2)

def liman(st):
    D=st==0
    s=setup(st,(-1.35,-19.0,7.0),41,-.305,yaw=-4,world=('6a7488','90b8c8'),wstr=(.5,.65))
    p=TEX+'/sky_dawn.png'
    if not os.path.exists(p): tex_dawn(p,'dawn')
    quad(-24,24,-.3,26,30,imgmat(p,emit=.55 if D else 1.0,name='sky'))
    water_plane('1c4652')
    r=random.Random(4)
    stone=mat('55514a',.95,name='lq%d'%D) if D else mat('9a9084',.8,name='lq1')
    def quayblock(x0,x1,y0,y1):
        box(x0,x1,y0+.12,y1,-.5,.34,mat('2c2a2c',.9,name='qbase'),0)
        for row in range(2):
            x=x0+row*.2
            while x<x1:
                w=min(x1-x,r.uniform(.45,.8))
                if not (D and r.random()<.25): box(x,x+w-.02,y0,y0+.16,row*.22-.05,row*.22+.16,stone,.025)
                x+=w
        x=x0
        while x<x1-.05:
            y=y0
            while y<y1-.05:
                if not (D and r.random()<.2):
                    ibox(x+.01,min(x1,x+.6)-.01,y+.01,min(y1,y+.5)-.01,.33,.46+(r.uniform(-.05,.04) if D else 0),stone)
                y+=.5
            x+=.6
    quayblock(-8,8,-.9,4.5)          # back quay with warehouses
    quayblock(-5.6,-2.7,-6.2,-.9)    # left pier with slipway
    quayblock(1.9,4.4,-4.2,-.9)      # lighthouse mole
    for x,w,h,c in ((-3.7,2.0,3.2,'c98a5a'),(-1.55,2.1,3.7,'dcc08a'),(.7,2.0,3.0,'b86a4c'),(2.75,1.9,3.4,'c9a878'),(-5.9,2.2,2.9,'a87050'),(5.0,2.2,3.0,'d0b080')):
        warehouse(x,w,h,c,st,.9)
    if D:
        for i,(x,y,n) in enumerate(((-3.6,-.3,70),(1.5,-.2,60),(-4.4,-3.5,40),(3.9,-2.6,40))):
            with group((0,0,.45)): weeds(x,y,n,60+i,.9)
        debris(st,((-.8,-.2,30,.8),),5)
        with group((.4,-4.6,-.55),rad(12)): ship(0,4.2,False)
        for i in range(24):
            x=r.uniform(-2.4,2.6); y=r.uniform(-4,-1.2)
            tube([(x,y,-.3),(x+r.uniform(-.1,.1),y,r.uniform(.05,.45))],.06,wood(True,'z',True))
    if st==1:
        materials_pile(-1.8,-.7) if False else None
        with group((0,0,.45)): materials_pile(-.4,-.3); materials_pile(-4.9,-3.4)
    if st>=2:
        crane(-3.35,-2.0,st); crane(1.95,-.35,st)
        cargo(-.9,-.2,9,3); cargo(.9,-.3,7,4); cargo(-4.6,-1.3,8,5)
        # ship on the slip, under construction / refit
        with group((-4.35,-4.3,.95),rad(64)): ship(st,2.9,False)
        for y in (-5.3,-4.4,-3.5):
            for sg in (-1,1): tube([(-4.35+sg*1.0,y,.45),(-4.35+sg*.45,y,1.35)],.06,wood(False,'z'))
    if st>=3:
        lighthouse(2.75,-3.1,st)
        with group((-.65,-4.3,.02),rad(-9)): ship(st,4.4,True)
        with group((2.2,-1.9,0),rad(6)): hull(1.6,.3,.34)
        for y in (-6.0,-4.6,-3.2):
            for x in (-2.75,): lathe([(0,0),(.1,0),(.08,.25),(.12,.3),(0,.34)],(x,y,.45),iron(),12)
    else:
        lathe([(.95,0),(.85,.4),(.7,.5),(0,.5)],(2.75,-3.1,0),ashlar(D),16)
    if st>=4:
        for x in (-2.6,-.45,1.7,3.6): lamp_post(x,-.7,.46,True)
        lamp_post(-2.9,-5.8,.46,True)
        bunting((-4.7,.6,3.6),(-1.55,.6,4.3),.45,16); bunting((-1.55,.6,4.3),(2.75,.6,4.0),.6,22)
        for x in (-1.55,.7): pennant(x,.72,3.0,.9,.4)
        with group((-1.6,-7.0,.02),rad(14)): hull(1.9,.34,.38)
        for i in range(9):
            x=r.uniform(-3,6); z=r.uniform(8,11); 
            tube([(x-.14,12,z),(x,12,z-.07),(x+.14,12,z)],.022,mat('2a2a38',.8,name='gull'),res=1)
    light('SUN',(0,0,10),(1.8,2.8,2.8,3.0,3.2)[st],'b8c4e0' if D else ('ffe0b8' if st<4 else 'ffc080'),rad(2),(4,6,5))
    light('AREA',(-6,-12,9),(700,420,400,380,340)[st],'a8c8e8',5,(0,0,1))
    s.view_settings.exposure=(.6,.05,.05,.05,.08)[st]

# ================= grading and export =================
ROOMS={1:harbour_map,2:kogus,3:yemekhane,4:avlu,5:harita,6:forge,7:ahir,8:tophane,9:nizamiye,10:liman}
def GR(sat=(.55,.98,1.02,1.05,1.1),tint=((.95,.99,1.05),(1,1,1),(1,1,1),(1.01,1,.99),(1.02,1,.97)),bloom_=(.2,.25,.3,.35,.65),vig=(.45,.3,.3,.3,.3)):
    return dict(sat=sat,tint=tint,bloom=bloom_,vig=vig)
GRADE={R:GR() for R in range(2,11)}
GRADE[1]=GR(bloom_=(.7,)*5,vig=(.38,)*5)

LIFT={5:.78,6:.82,7:.8,8:.8}   # brighten the dim interiors on phone screens

def finish(R,st,raw,final):
    a=load(raw); G=GRADE[R]
    a=bloom(a,.72,G['bloom'][st],10)
    g=a.mean(2,keepdims=True); a=g+(a-g)*G['sat'][st]
    a=a*np.array(G['tint'][st],np.float32)
    if st==0:
        r=np.random.default_rng(2+R)
        if R not in (4,9,10):
            def motes(d):
                for _ in range(230):
                    x=r.integers(20,250); y=r.integers(90,390); d.point((x,y),fill=int(r.integers(80,255)))
            a=overlay_light(a,motes,(225,230,240),.6,.5)
        a=a*.93+.018
    if st>0 and R in LIFT: a=np.clip(a,0,1)**LIFT[R]
    a=vignette(a,G['vig'][st])
    im=Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.6,50,2))
    if not final: im.save(raw.replace('.png','_g.png')); return
    for q in (84,81,78,74,70,66,62,58):
        im.save(final,'WEBP',quality=q,method=6)
        if os.path.getsize(final)<225*1024: break
    print(os.path.basename(final),q,os.path.getsize(final)//1024,'KB')

import time
for _st in [int(x) for x in ARG.states.split(',')]:
    _final=ARG.res>=.6
    _raw='%s/%s%d_%d.png'%(ARG.out,'room' if _final else 'pre',ARG.room,_st)
    if not ARG.post:
        _t=time.time()
        ROOMS[ARG.room](_st)
        for _o in bpy.context.scene.collection.objects:
            if _o.type=='LIGHT' and _o.data.type=='AREA': _o.visible_glossy=False
        render(_raw); _cube.clear(); _leaf.clear()
        print('rendered',ARG.room,_st,int(time.time()-_t),'s',flush=True)
    finish(ARG.room,_st,_raw,os.path.join(IMG,'bg_map.webp' if ARG.room==1 else 'room%d_%d.webp'%(ARG.room,_st)) if _final else None)
