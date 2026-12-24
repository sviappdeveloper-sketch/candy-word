"""Lila, the candy princess. usage: python hero.py [--pose idle|happy|worry|head|all] [--res 1.0] [--samples 128] [--out DIR]"""
import bpy, bmesh, math, random, argparse, sys, os
from math import sin, cos, pi, radians as rad
from mathutils import Vector as V, noise
from mathutils.bvhtree import BVHTree

# ---------- shared helpers ----------
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c)+(1,)

_M={}
def mat(name,col,rough=0.4,metal=0.0,sss=0.0,coat=0.0,emit=0.0,spec=0.5):
    if name in _M: return _M[name]
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=lin(col); I['Roughness'].default_value=rough
    I['Metallic'].default_value=metal; I['Coat Weight'].default_value=coat
    I['Specular IOR Level'].default_value=spec
    if sss:
        I['Subsurface Weight'].default_value=1.0; I['Subsurface Scale'].default_value=sss
        I['Subsurface Radius'].default_value=(1.0,0.55,0.4)
    if emit: I['Emission Color'].default_value=lin(col); I['Emission Strength'].default_value=emit
    _M[name]=m; return m

def link(o):
    bpy.context.scene.collection.objects.link(o); return o

def mesh_obj(name,verts,faces,m=None,smooth=True,sub=0):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts],[],faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth=True
    o=link(bpy.data.objects.new(name,me))
    if m: me.materials.append(m)
    if sub:
        s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    return o

def ball(c,r,m=None,sc=(1,1,1),sub=3,rot=None):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub+1,radius=r)
    me=bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    o=link(bpy.data.objects.new('b',me)); o.location=c; o.scale=sc
    if rot: o.rotation_euler=rot
    if m: me.materials.append(m)
    return o

def catmull(pts,radii,n=10):
    P=[V(p) for p in pts]; P=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]
    R=[radii[0]]+list(radii)+[radii[-1]]
    out=[];rr=[]
    for i in range(1,len(P)-2):
        p0,p1,p2,p3=P[i-1:i+3]
        for k in range(n):
            t=k/n
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
            rr.append(R[i]*(1-t)+R[i+1]*t)
    out.append(P[-2]); rr.append(R[-2]); return out,rr

def tube(pts,radii,m,n=10,res=6,closed=False):
    if not isinstance(radii,(list,tuple)): radii=[radii]*len(pts)
    if closed:
        pts=list(pts)+list(pts[:3]); radii=list(radii)+list(radii[:3])
    p,r=catmull(pts,radii,n)
    if closed: p=p[n:-n]; r=r[n:-n]
    cu=bpy.data.curves.new('t','CURVE'); cu.dimensions='3D'; cu.bevel_depth=1.0; cu.bevel_resolution=res; cu.use_fill_caps=True
    s=cu.splines.new('POLY'); s.points.add(len(p)-1)
    for i,(q,w) in enumerate(zip(p,r)):
        s.points[i].co=(q.x,q.y,q.z,1); s.points[i].radius=w
    o=link(bpy.data.objects.new('t',cu)); cu.materials.append(m)
    if not closed:
        for i in (0,-1):
            if r[i]>0.004: ball(p[i],r[i],m,sub=2)
    return o

def blend(parts,voxel,m,smooth=6,name='blend'):
    """union of spheres [(centre,radius)] voxel-remeshed into one seamless skin"""
    bm=bmesh.new()
    for c,r in parts:
        t=bmesh.new(); bmesh.ops.create_icosphere(t,subdivisions=3,radius=r)
        bmesh.ops.translate(t,verts=t.verts,vec=V(c))
        me=bpy.data.meshes.new('tmp'); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=link(bpy.data.objects.new(name,me))
    md=o.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=voxel; md.use_smooth_shade=True
    if smooth:
        s=o.modifiers.new('sm','SMOOTH'); s.iterations=smooth; s.factor=0.7
    me.materials.append(m); return o

def chain(a,b,ra,rb,n=14):
    a=V(a);b=V(b); return [(a.lerp(b,i/n), ra+(rb-ra)*i/n) for i in range(n+1)]

def lathe(prof,m,seg=96,wave=None,th=(0,2*pi),sy=1.0,sub=1,thick=0.0):
    """prof: [(r,z)] ; wave(theta,i,n)->(radius multiplier, dz)"""
    full=abs(th[1]-th[0]-2*pi)<1e-6; ns=seg if full else seg+1
    vs=[];n=len(prof)
    for i,(r,z) in enumerate(prof):
        for j in range(ns):
            t=th[0]+(th[1]-th[0])*j/seg
            km,dz=wave(t,i,n) if wave else (1,0)
            vs.append((r*km*sin(t), -r*km*cos(t)*sy, z+dz))     # theta=0 faces the camera
    fs=[]
    for i in range(n-1):
        for j in range(seg):
            a=i*ns+j; b=i*ns+(j+1)%ns; fs.append((a,b,b+ns,a+ns))
    o=mesh_obj('lathe',vs,fs,m)
    if thick:
        s=o.modifiers.new('so','SOLIDIFY'); s.thickness=thick; s.offset=0
    if sub:
        s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    return o

def area(loc,target,energy,color,size):
    l=bpy.data.lights.new('a','AREA'); l.energy=energy; l.color=color; l.size=size; l.shape='DISK'
    o=link(bpy.data.objects.new('a',l)); o.location=loc
    o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o

def camera(loc,target,lens,w,h):
    c=bpy.data.cameras.new('c'); c.lens=lens; c.sensor_fit='VERTICAL'; c.sensor_height=36
    o=link(bpy.data.objects.new('c',c)); o.location=loc
    o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler()
    s=bpy.context.scene; s.camera=o; s.render.resolution_x=w; s.render.resolution_y=h; return o

def setup(samples,transparent,world,wstr):
    bpy.ops.wm.read_factory_settings(use_empty=True); _M.clear()
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=samples; s.cycles.use_denoising=True
    s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=0.02; s.cycles.max_bounces=6
    s.render.film_transparent=transparent; s.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True
    bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=lin(world); bg.inputs[1].default_value=wstr
    s.render.threads_mode='AUTO'
    return s

def render(path,q=90,alpha=True):
    s=bpy.context.scene; r=s.render
    r.image_settings.file_format='WEBP'; r.image_settings.color_mode='RGBA' if alpha else 'RGB'; r.image_settings.quality=q
    r.filepath=path; bpy.ops.render.render(write_still=True)

# ---------- face helpers ----------
HC=V((0,0,3.12))

def make_head(skin):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=6,radius=1.0)
    for v in bm.verts:
        x,y,z=v.co
        low=max(0,-z)
        kx=1.04-0.20*low**2.2
        ky=0.93-0.10*low**2
        kz=0.94
        cheek=0.075*math.exp(-((abs(x)-0.58)**2/0.08+(z+0.38)**2/0.07))*max(0,-y)
        p=V((x*kx*(1+cheek),y*ky-cheek,z*kz))
        if y<0:
            p.y-=0.10*math.exp(-(x*x/0.005+(z+0.29)**2/0.003))   # button nose
            p.y-=0.03*math.exp(-(x*x/0.04+(z+0.74)**2/0.02))        # chin
        v.co=p
    me=bpy.data.meshes.new('head'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    o=link(bpy.data.objects.new('head',me)); o.location=HC; me.materials.append(skin)
    bvh=BVHTree.FromPolygons([v.co+HC for v in me.vertices],[list(p.vertices) for p in me.polygons])
    # blush painted into vertex colours
    col=me.color_attributes.new('col','FLOAT_COLOR','POINT'); base=lin('ffdac0'); bl=lin('ff7f92')
    for i,v in enumerate(me.vertices):
        x,y,z=v.co
        k=math.exp(-(((abs(x)-0.62)/0.17)**2+((z+0.36)/0.11)**2))*(1 if y<0 else 0)*0.8
        k=max(k,0.45*math.exp(-(x*x/0.006+(z+0.30)**2/0.004))*(1 if y<0 else 0))
        col.data[i].color=[a*(1-k)+b*k for a,b in zip(base,bl)]
    nt=skin.node_tree; a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='col'
    nt.links.new(a.outputs['Color'],nt.nodes['Principled BSDF'].inputs['Base Color'])
    return o,bvh

def onface(bvh,x,z,off):
    hit=bvh.ray_cast(V((x,-5,z)),V((0,1,0)))[0]
    if hit is None: hit=V((x,-0.3,z))
    return V((x,hit.y-off,z))

def decal(bvh,cx,cz,outline,m,off=0.012,bulge=0.0,nr=18,na=96,tilt=0.0):
    """star-shaped patch hugging the face; outline(a)->(dx,dz). UV stores position in [-1,1] of bbox."""
    pts=[outline(2*pi*j/na) for j in range(na)]
    W=max(abs(p[0]) for p in pts); H=max(abs(p[1]) for p in pts)
    mx=sum(p[0] for p in pts)/na; mz=sum(p[1] for p in pts)/na
    vs=[];uv=[]
    for i in range(nr+1):
        r=i/nr
        for j in range(na):
            dx=mx+(pts[j][0]-mx)*r; dz=mz+(pts[j][1]-mz)*r
            rx=dx*cos(tilt)-dz*sin(tilt); rz=dx*sin(tilt)+dz*cos(tilt)
            vs.append(onface(bvh,cx+rx,cz+rz,off+bulge*(1-r*r))); uv.append((dx/W,dz/H))
    fs=[]
    for i in range(nr):
        for j in range(na):
            a=i*na+j;b=i*na+(j+1)%na; fs.append((a,a+na,b+na,b))
    o=mesh_obj('decal',vs,fs,m)
    l=o.data.uv_layers.new(name='uv')
    for p in o.data.polygons:
        for li in p.loop_indices:
            l.data[li].uv=uv[o.data.loops[li].vertex_index]
    return o

def painted(name,build,rough=0.15,w=128):
    """material from a python function (u,v)->sRGB hex-like tuple, baked into an image"""
    if name in _M: return _M[name]
    W=256; img=bpy.data.images.new(name,W,W,alpha=True); px=[0.0]*(W*W*4)
    for j in range(W):
        for i in range(W):
            acc=[0,0,0]
            for du,dv in ((.25,.25),(.75,.25),(.25,.75),(.75,.75)):
                c=build((i+du)/W*2-1,(j+dv)/W*2-1)
                for k in range(3): acc[k]+=c[k]/4
            px[(j*W+i)*4:(j*W+i)*4+4]=[acc[0]/255,acc[1]/255,acc[2]/255,1]
    img.pixels=px; img.pack()
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree
    b=nt.nodes['Principled BSDF']; t=nt.nodes.new('ShaderNodeTexImage'); t.image=img; t.extension='EXTEND'
    tc=nt.nodes.new('ShaderNodeUVMap'); mp=nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value=(.5,.5,0); mp.inputs['Scale'].default_value=(.5,.5,1)
    nt.links.new(tc.outputs['UV'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],t.inputs['Vector'])
    nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    nt.links.new(t.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=0.16
    b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=0.25
    _M[name]=m; return m

def mix(a,b,t):
    t=max(0,min(1,t)); return tuple(a[k]*(1-t)+b[k]*t for k in range(3))
def sm(e0,e1,x):
    t=max(0,min(1,(x-e0)/(e1-e0))); return t*t*(3-2*t)

EW,EH=0.235,0.285
def eye_paint(side,look=(0.0,0.0)):
    def f(u,v):
        c=(255,252,250)
        c=mix(c,(196,180,215),sm(0.2,0.95,v))            # lid shadow on sclera
        ix,iz=-side*0.07+look[0],-0.06+look[1]           # slightly converging gaze
        d=math.hypot((u-ix)/0.80,(v-iz)/0.80)
        iris=mix((110,52,160),(196,128,240),sm(0.35,-0.65,v-iz))
        iris=mix(iris,(255,170,225),sm(0.45,0.1,math.hypot((u-ix)/0.9,(v-iz+0.55)/0.45))*0.85)
        iris=mix(iris,(52,18,80),sm(0.80,0.98,d))
        iris=mix(iris,(45,14,70),sm(0.15,0.9,v-iz))
        iris=mix(iris,(24,6,36),sm(0.56,0.48,d))          # pupil
        c=mix(c,iris,sm(1.02,0.96,d))
        h1=math.hypot((u-ix+0.27)/0.23,(v-iz-0.34)/0.21)
        h2=math.hypot((u-ix-0.30)/0.11,(v-iz+0.30)/0.10)
        c=mix(c,(255,255,255),sm(1.1,0.9,h1)); c=mix(c,(255,255,255),sm(1.15,0.85,h2))
        return c
    return f

def eye_outline(a,w=EW,h=EH):
    c,s=cos(a),sin(a)
    e=2.3
    x=math.copysign(abs(c)**(2/e),c)*w
    z=math.copysign(abs(s)**(2/e),s)*h*(1.0 if s>0 else 0.95)
    return x,z

def face(bvh,pose):
    lash=mat('lash','3a1540',0.5,spec=0.2); brow=mat('brow','9a55a8',0.6,spec=0.2)
    lip=mat('lip','d8506e',0.35)
    ez=HC.z-0.085
    for side in (-1,1):
        ex=side*0.385
        if pose=='happy':
            pts=[onface(bvh,ex+dx,ez+dz,0.022) for dx,dz in ((-0.2,-0.05),(-0.11,0.06),(0,0.10),(0.11,0.06),(0.2,-0.05))]
            tube(pts,[0.012,0.034,0.04,0.034,0.012],lash)
            tube([pts[0 if side<0 else 4],onface(bvh,ex+side*0.25,ez-0.04,0.022)],[0.018,0.004],lash)
        else:
            look=(0,0.10) if pose=='worry' else (0,0)
            k=1.04 if pose=='worry' else 1.0
            decal(bvh,ex,ez,lambda a:eye_outline(a,EW*k,EH*k),painted('eye%s%d'%(pose,side),eye_paint(side,look),0.08),off=0.006,bulge=0.045)
            # upper lash line with outer flick
            pts=[];rads=[0.012,0.022,0.032,0.038,0.040,0.036,0.026]
            for i,aa in enumerate((165,140,115,90,65,42,20)):
                a=rad(aa if side>0 else 180-aa)
                x,z=eye_outline(a,EW*k*0.99,EH*k*0.975)
                pts.append(onface(bvh,ex+x,ez+z,0.035))
            tube(pts,rads,lash)
            for dz,L in ((0.0,0.10),(0.075,0.085)):
                x,z=eye_outline(rad(28 if side>0 else 152),EW*k,EH*k)
                p0=onface(bvh,ex+x,ez+z+dz*0.6,0.035)
                tube([p0,onface(bvh,ex+x+side*L*0.6,ez+z+dz*0.6+0.025,0.04),onface(bvh,ex+x+side*L,ez+z+dz*0.6+0.065,0.035)],[0.02,0.012,0.002],lash)
            low=[onface(bvh,ex+eye_outline(rad(a),EW*k,EH*k)[0],ez+eye_outline(rad(a),EW*k,EH*k)[1],0.014) for a in (235,255,270,285,305)]
            tube(low,[0.002,0.008,0.009,0.008,0.002],mat('lid','c9787e',0.6))
        # brows
        bz=ez+0.40
        if pose=='worry': seq=((-0.15,0.02),(0.0,-0.005),(0.14,-0.075))   # outer..inner, x in outward units
        elif pose=='happy': seq=((-0.14,0.07),(0.02,0.13),(0.16,0.08))
        else: seq=((-0.14,0.055),(0.02,0.075),(0.16,0.02))
        if pose=='worry':
            pts=[onface(bvh,ex+side*d,bz+h,0.10) for d,h in ((-0.15,0.10),(0.0,0.045),(0.15,-0.02))]
        else:
            pts=[onface(bvh,ex+side*d,bz+h,0.10) for d,h in seq]
        tube(pts,[0.019,0.026,0.012],brow)
    mz=HC.z-0.49
    mouthm=None
    def mp(u,v):
        c=mix((118,22,52),(160,40,70),sm(0.6,-0.6,v))
        t=math.hypot(u/0.72,(v+0.95)/0.75); c=mix(c,(255,112,132),sm(1.05,0.92,t))
        return c
    mouthm=painted('mouthp',mp,0.35)
    if pose=='worry':
        o=lambda a:(cos(a)*0.078,sin(a)*0.098)
        decal(bvh,0,mz-0.04,o,mouthm,off=0.010)
        tube([onface(bvh,cos(a)*0.08,mz-0.04+sin(a)*0.10,0.016) for a in [2*pi*i/16 for i in range(16)]],0.017,lip,closed=True)
    else:
        W,D=(0.25,0.235) if pose=='happy' else (0.21,0.15)
        def o(a):
            c,s=cos(a),sin(a)
            x=c*W
            top=0.035*(c*c)-0.012*(1-c*c)          # gently curved upper lip
            z=top+(s*0.012 if s>0 else s*D*(abs(s)**-0.15 if s else 1))
            return x,z
        decal(bvh,0,mz,o,mouthm,off=0.008,nr=24,na=120)
        # teeth
        def t(a):
            c,s=cos(a),sin(a); x=c*W*0.74
            top=0.035*(x/W)**2-0.012*(1-(x/W)**2)
            return x, top-0.012+(0 if s>0 else s*0.05*(abs(s)**-0.3 if s else 1))
        decal(bvh,0,mz,t,mat('teeth','fff8f2',0.25,emit=0.12),off=0.014,nr=8)
        edge=[onface(bvh,o(a)[0],mz+o(a)[1],0.014) for a in [2*pi*i/40 for i in range(40)]]
        tube(edge,0.011,lip,closed=True,n=4)
        for s in (-1,1):
            tube([onface(bvh,s*W*0.97,mz+0.028,0.015),onface(bvh,s*(W+0.035),mz+0.058,0.015)],[0.012,0.004],lip)

# ---------- hair ----------
def hairmats():
    return [mat('h1','c288f0',0.38,sss=0.03,coat=0.15),mat('h2','f58fd0',0.38,sss=0.03,coat=0.15),
            mat('h3','d9a6fa',0.36,sss=0.03,coat=0.15),mat('h4','ffb3e0',0.36,sss=0.03,coat=0.15)]

def lock(rel,radii,m):
    pts=[HC+V(p) for p in rel]
    tube(pts,radii,m,n=12,res=8)
    # fine strands riding on the lock so it reads as hair, not clay
    hl=mat('hstr','f6d2ff',0.32,coat=0.2)
    dk=mat('hstr2','b473e4',0.4)
    for ang,mm,w in ((-0.62,dk,0.12),(0.12,hl,0.085),(0.66,dk,0.085)):
        q=[];rr=[]
        for i,(pt,r) in enumerate(zip(pts,radii)):
            tan=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            out=(pt-HC).normalized()*0.4+V((0,-1,0.25)); out=(out-tan*out.dot(tan)).normalized()
            d=out*cos(ang)+tan.cross(out)*sin(ang)
            q.append(pt+d*r*0.93); rr.append(r*w if 0<i<len(pts)-1 else 0.003)
        tube(q,rr,mm,n=12,res=4)

def puff(c,r,facing,H,turns=2.1,spin=1,ph=0.0,thick=0.34):
    """a cotton-candy swirl: core ball wrapped with a tapering spiral strand"""
    c=HC+V(c); f=V(facing).normalized()
    ball(c,r*0.80,H[0],sub=3)
    a=f.orthogonal().normalized(); b=f.cross(a)
    for k,mm in enumerate((H[2],H[1],H[0])):
        pts=[];rr=[]
        for i in range(40):
            t=i/39
            phi=0.08+t*2.05                       # polar angle from facing axis
            th=ph+k*2*pi/3+spin*t*turns*pi*1.3
            d=f*cos(phi)+(a*cos(th)+b*sin(th))*sin(phi)
            pts.append(c+d*r*0.83)
            rr.append(r*thick*max(0.06,sin(pi*min(1,t*0.92+0.06)))**0.7)
        tube(pts,rr,mm,n=3,res=8)

def hair(pose):
    H=hairmats(); random.seed(7)
    # back mass behind head, falling to the shoulders (seamless)
    parts=[(HC+V((0,0.32,0.15)),1.08)]
    for s in (-1,1):
        parts+=[(HC+V((s*0.72,0.32,-0.25)),0.66),(HC+V((s*0.95,0.30,-0.78)),0.50),(HC+V((s*0.62,0.5,-0.95)),0.48),
                (HC+V((s*0.55,0.12,0.55)),0.62)]
    parts+=[(HC+V((0,0.55,-0.6)),0.75),(HC+V((0,0.1,0.72)),0.52)]
    blend(parts,0.04,H[0],smooth=10)
    # side swirls (big puffs) and lower curls
    for s in (-1,1):
        puff((s*1.12,0.12,0.28),0.50,(s*0.65,-0.75,0.1),H,spin=s,ph=0.4*s)
        puff((s*1.20,0.14,-0.42),0.40,(s*0.60,-0.8,-0.05),H,spin=-s,ph=2.0)
        puff((s*1.04,0.06,-0.98),0.34,(s*0.45,-0.88,-0.15),H,spin=s,ph=4.0)
        puff((s*0.66,0.16,0.88),0.38,(s*0.5,-0.7,0.55),H,spin=-s,ph=1.0)
        # face-framing strands
        lock([(s*0.70,-0.60,0.62),(s*0.99,-0.55,0.15),(s*0.96,-0.53,-0.38),(s*0.80,-0.50,-0.72),(s*0.93,-0.46,-0.95),(s*1.10,-0.40,-0.82)],
             [0.13,0.14,0.115,0.085,0.055,0.008],H[2])
        lock([(s*0.82,-0.42,0.55),(s*1.10,-0.34,0.0),(s*0.97,-0.30,-0.55),(s*1.12,-0.24,-1.12),(s*0.90,-0.2,-1.30)],
             [0.12,0.16,0.14,0.09,0.01],H[1])
    # bangs: swept strands from a side parting, hugging the forehead
    P=(-0.30,-0.50,0.90)
    def surf(x,z,off):
        q=max(0.02,1-(x/1.05)**2-(z/0.96)**2)
        return (x,-0.93*math.sqrt(q)-off,z)
    top=(-0.30,-0.40,0.93)
    for ends,m,r,off in [
        (((-0.02,0.84),(0.38,0.72),(0.70,0.45),(0.90,0.12),(1.00,0.02)),H[2],0.17,0.075),
        (((-0.05,0.74),(0.28,0.55),(0.58,0.40),(0.78,0.38),(0.90,0.46)),H[1],0.13,0.085),
        (((-0.38,0.76),(-0.60,0.58),(-0.78,0.35),(-0.90,0.08),(-1.00,0.02)),H[0],0.16,0.075),
        (((-0.30,0.72),(-0.40,0.56),(-0.56,0.45),(-0.72,0.40),(-0.82,0.48)),H[3],0.10,0.09)]:
        pts=[top]+[surf(x,z,off) for x,z in ends]
        lock(pts,[r*0.8,r,r*1.02,r*0.8,r*0.42,0.006],m)
    # crown-of-head strands giving flow over the top
    for i,x in enumerate((-0.75,-0.38,0.05,0.48,0.82)):
        m=H[(2,0,3,2,1)[i]]
        lock([(x*0.35-0.12,-0.45,0.90),(x*0.8,-0.30,1.00-0.14*x*x),(x*1.2,0.05,0.90-0.3*x*x),(x*1.35,0.35,0.50-0.2*x*x)],
             [0.09,0.19,0.18,0.05],m)

def crown():
    gold=mat('gold','ffc53d',0.22,metal=1.0)
    g=bpy.data.objects.new('crownroot',None); link(g)
    before=set(bpy.context.scene.collection.objects)
    R=0.33
    n=60; vs=[]; fs=[]
    for j in range(n):
        t=2*pi*j/n; tri=abs(((j/n*5+0.5)%1.0)-0.5)*2   # 0 at point centre
        h=0.19+0.23*(1-tri)**1.6
        for r,z in ((R,0.0),(R*1.04,0.10),(R*1.12,h)):
            vs.append((r*sin(t),-r*cos(t),z))
    for j in range(n):
        k=(j+1)%n
        for i in range(2): fs.append((j*3+i,k*3+i,k*3+i+1,j*3+i+1))
    o=mesh_obj('crown',vs,fs,gold)
    s=o.modifiers.new('so','SOLIDIFY'); s.thickness=0.045; s.offset=0
    b=o.modifiers.new('bv','BEVEL'); b.width=0.016; b.segments=3
    for z,r in ((0.01,R*1.01),(0.115,R*1.05)):
        tube([(r*sin(2*pi*j/24),-r*cos(2*pi*j/24),z) for j in range(24)],0.028,gold,closed=True)
    cols=['ff4fa0','58d8ff','8dec6a','ff9a3d','b06cff']
    for k in range(5):
        t=2*pi*k/5
        ball((R*1.13*sin(t),-R*1.13*cos(t),0.455),0.058,mat('g%d'%k,cols[k],0.08,coat=1,emit=0.12))
        ball((R*1.09*sin(t),-R*1.09*cos(t),0.215),0.062,mat('g%d'%((k+1)%5),cols[(k+1)%5],0.08,coat=1,emit=0.12),sc=(1,0.75,1.15))
    new=[o for o in bpy.context.scene.collection.objects if o not in before]
    for o in new: o.parent=g
    g.location=HC+V((0.14,-0.14,1.14)); g.rotation_euler=(rad(8),rad(9),0); g.scale=(1.08,)*3

# ---------- body ----------
def arm(sh,el,wr,hand_dir,palm_n,side,skin,open_=True):
    sh,el,wr=V(sh),V(el),V(wr); d=V(hand_dir).normalized(); n=V(palm_n)
    n=(n-d*n.dot(d)).normalized(); lat=d.cross(n).normalized()
    # thumb points to the body centre
    if lat.x*side>0: lat=-lat
    parts=chain(sh,el,0.14,0.11)+chain(el,wr,0.11,0.082)
    pc=wr+d*0.11
    parts+=chain(wr,pc,0.085,0.11,6)+[(pc+lat*0.04,0.10),(pc-lat*0.04,0.10)]
    if open_:
        for i,o in enumerate((-0.105,-0.036,0.036,0.102)):
            base=pc+lat*o*0.85+d*0.06
            L=(0.13,0.16,0.155,0.12)[i] if lat.dot(V((-side,0,0)))<0 else (0.12,0.155,0.16,0.13)[i]
            tip=base+(d+lat*o*1.6).normalized()*L
            parts+=chain(base,tip,0.043,0.034,8)
        parts+=chain(wr+d*0.06+lat*0.07,wr+d*0.15+lat*0.19,0.055,0.04,8)
    else:
        parts+=[(pc+d*0.05,0.12)]
        parts+=chain(pc+lat*0.09,pc+d*0.10+lat*0.02-n*0.09,0.055,0.042,8)
    blend(parts,0.016,skin,smooth=4)
    # puff sleeve and frilled cuff
    mint=mat('mint','7fe3c4',0.5,sss=0.02); cream=mat('cream','fff0d6',0.55,sss=0.02)
    u=(el-sh).normalized(); c=sh+u*0.10
    q=u.to_track_quat('Z','Y')
    o=ball(c,0.27,mint,sc=(1,1,0.95),sub=4); o.rotation_mode='QUATERNION'; o.rotation_quaternion=q
    for v in o.data.vertices:
        a=math.atan2(v.co.y,v.co.x); k=1+0.06*abs(sin(a*5))*(1-abs(v.co.z)/0.27); v.co.x*=k; v.co.y*=k
    e=sh+u*0.32
    a=u.orthogonal().normalized(); b=u.cross(a)
    ring=[e+(a*cos(t)+b*sin(t))*(0.155+0.022*cos(10*t)) for t in [2*pi*i/60 for i in range(60)]]
    tube(ring,0.040,cream,closed=True,n=3)

def scallop(k,amp):
    return lambda t,i,n:(1, amp*abs(sin(t*k/2)) if i==0 else 0)

def body(skin,pose):
    mint=mat('mint','7fe3c4',0.5,sss=0.02); cream=mat('cream','fff0d6',0.55,sss=0.02)
    pink=mat('pink','ff77b8',0.4,coat=0.2); gold=mat('gold','ffc53d',0.22,metal=1.0)
    blend(chain((0,0.02,1.85),(0,0.02,2.45),0.21,0.19),0.02,skin,smooth=2)
    def pleat(k,amp,sc=0,flounce=12):
        def w(t,i,n):
            f=max(0,1-i/(n-1))**1.2
            return (1+amp*f*cos(t*k), sc*abs(sin(t*flounce/2))*(1 if i<2 else 0))
        return w
    # bodice
    lathe([(0.34,1.45),(0.33,1.56),(0.37,1.72),(0.42,1.90),(0.40,2.02),(0.30,2.12),(0.22,2.22),(0.215,2.30)],mint,sy=0.82,sub=2)
    # underskirt (cream) and overskirt (mint)
    lathe([(1.14,0.20),(1.10,0.30),(0.95,0.52),(0.75,0.85),(0.5,1.2),(0.34,1.50)],cream,seg=144,wave=pleat(16,0.045,0.07,24),sy=0.88)
    lathe([(1.11,0.52),(1.07,0.60),(0.93,0.80),(0.72,1.05),(0.52,1.30),(0.345,1.53)],mint,seg=144,wave=pleat(12,0.075,0.14,12),sy=0.89,thick=0.02)
    # gold hem trims
    for r,z,amp,k,wk,wa,col in ((1.115,0.535,0.14,12,12,0.075,gold),(1.155,0.215,0.07,24,16,0.045,pink)):
        pts=[]
        for j in range(192):
            t=2*pi*j/192; rr=r*(1+wa*cos(t*wk))
            pts.append((rr*sin(t),-rr*cos(t)*(0.89 if z>0.4 else 0.88),z+amp*abs(sin(t*k/2))))
        tube(pts,0.026,col,closed=True,n=2)
    # pearls on each scallop
    for k in range(12):
        t=2*pi*(k+0.5)/12; rr=1.0
        rr=(1.01)*(1+0.075*cos(12*t))
        ball((rr*sin(t),-rr*cos(t)*0.89,0.76),0.045,pink)
    # apron
    def ap(t,i,n):
        u=t/rad(46)
        return (1, 0.17*abs(u)**2.6 if i==0 else (0.07*abs(u)**2.6 if i==1 else 0))
    prof=[(0.99,0.78),(0.94,0.85),(0.80,1.03),(0.62,1.25),(0.47,1.43),(0.375,1.55)]
    def apw(t,i,n):
        k,dz=ap(t,i,n); return (1.0+0.075*cos(12*t)*max(0,1-i/(n-1))**1.2+0.035, dz)
    lathe(prof,cream,seg=48,th=(-rad(44),rad(44)),wave=apw,sy=0.89,thick=0.025,sub=2)
    edge=[]
    def apt(t,i):
        k,dz=apw(t,i,len(prof)); r,z=prof[i]; return V((r*k*sin(t),-r*k*cos(t)*0.89-0.012,z+dz))
    edge=[apt(-rad(44),i) for i in (5,4,3,2,1)]+[apt(rad(a),0) for a in range(-44,45,8)]+[apt(rad(44),i) for i in (1,2,3,4,5)]
    tube(edge,0.033,pink,n=5)
    # candy heart pocket
    c=V((0,-0.875,1.10))
    for s in (-1,1):
        tube([c+V((0,-0.005,-0.09)),c+V((s*0.055,0.0,-0.015))],[0.02,0.062],pink)
    # belt and bow
    tube([(0.352*sin(t),-0.352*cos(t)*0.83,1.52) for t in [2*pi*i/32 for i in range(32)]],0.055,pink,closed=True)
    for s in (-1,1):
        tube([(0,-0.33,1.53),(s*0.19,-0.36,1.64),(s*0.27,-0.36,1.52),(s*0.17,-0.37,1.44),(0,-0.34,1.52)],[0.035,0.05,0.055,0.045,0.03],pink)
    ball((0,-0.37,1.53),0.075,gold)
    # collar (high neckline) with candy brooch
    for s in (-1,1):
        o=ball((s*0.155,-0.19,2.17),0.19,cream,sc=(1.05,0.75,0.42),sub=4,rot=(rad(38),rad(s*22),0))
    tube([(0.228*sin(t),-0.20*cos(t)+0.02,2.255+0.008*cos(14*t)) for t in [2*pi*i/56 for i in range(56)]],0.038,cream,closed=True,n=3)
    ball((0,-0.375,2.10),0.072,mat('gem','ff4fa0',0.06,coat=1,emit=0.15),sc=(1,0.7,1.1))
    tube([(0.078*sin(t),-0.385,2.10+0.085*cos(t)) for t in [2*pi*i/16 for i in range(16)]],0.016,gold,closed=True)
    # shoes
    for s in (-1,1):
        ball((s*0.30,-0.80,0.11),0.19,pink,sc=(0.95,1.45,0.62),sub=4)
        ball((s*0.30,-1.04,0.17),0.045,gold)

def lollipop(centre,handle_bottom,tilt=0.0):
    c=V(centre); hb=V(handle_bottom)
    d=(c-hb).normalized()
    tube([hb,c-d*0.42],0.042,mat('stick','fff6e8',0.3,coat=0.3),n=4)
    cols=[mat('lp%d'%i,h,0.12,coat=0.8,emit=0.06) for i,h in enumerate(('ff3f97','fff2f8','58d6ff','ffd23f'))]
    ball(c,0.44,cols[1],sc=(1,0.30,1),sub=4)
    for k in range(4):
        pts=[];rr=[]
        for i in range(44):
            t=i/43; r=0.015+0.43*t; th=k*pi/2+t*4.2
            pts.append(c+V((r*cos(th),-0.138*math.sqrt(max(0,1-(r/0.465)**2))-0.0,r*sin(th))))
            rr.append(0.012+0.050*sin(pi*min(1,t*0.93+0.02))**0.6 if t<0.97 else 0.02)
        tube(pts,rr,cols[k],n=2)
    tube([c+V((0.445*cos(t),0,0.445*sin(t))) for t in [2*pi*i/40 for i in range(40)]],0.052,cols[0],closed=True,n=3)
    # ribbon bow on stick
    p=c-d*0.52; pk=mat('pink','ff77b8',0.4,coat=0.2)
    for s in (-1,1):
        tube([p+V((0,-0.04,0)),p+V((s*0.16,-0.06,0.09)),p+V((s*0.19,-0.06,-0.05)),p+V((0,-0.05,-0.01))],[0.02,0.042,0.04,0.02],pk)
        tube([p+V((0,-0.05,0)),p+V((s*0.08,-0.07,-0.17)),p+V((s*0.15,-0.06,-0.27))],[0.02,0.035,0.012],pk)
    ball(p+V((0,-0.07,0)),0.055,pk)

def build(pose):
    skin=mat('skin','ffdac0',0.48,sss=0.09,spec=0.35)
    fskin=mat('faceskin','ffdac0',0.48,sss=0.09,spec=0.35)
    head,bvh=make_head(fskin)
    face(bvh,pose); hair(pose); crown(); body(skin,pose)
    Ls=(-0.43,0.0,1.99); Rs=(0.43,0.0,1.99)   # screen left / right shoulders
    if pose=='head':
        for sd,S in ((-1,Ls),(1,Rs)):
            arm(S,(sd*0.66,-0.08,1.62),(sd*0.72,-0.3,1.25),(sd*0.1,-0.2,-1),(-sd,0,0),sd,skin)
    elif pose=='idle':
        arm(Ls,(-0.92,-0.22,1.72),(-1.18,-0.55,2.02),(-0.25,-0.1,1),(0,-1,0),-1,skin)
        w=V((0.93,-0.74,1.62))
        arm(Rs,(0.82,-0.20,1.55),w,(-0.15,-0.6,0.35),(-1,0,0),1,skin,open_=False)
        lollipop((1.46,-0.80,2.56),(0.68,-0.87,1.20))
    elif pose=='happy':
        arm(Ls,(-1.02,-0.35,2.00),(-1.45,-0.66,2.50),(-0.5,-0.1,1),(0,-1,0),-1,skin)
        arm(Rs,(1.02,-0.35,2.00),(1.40,-0.72,2.42),(0.3,-0.2,1),(-1,-0.3,0),1,skin,open_=False)
        lollipop((1.66,-0.78,3.42),(1.38,-0.84,2.12))
    else:
        for s,S in ((-1,Ls),(1,Rs)):
            arm(S,(s*0.90,-0.55,1.72),(s*0.66,-1.02,2.28),(s*0.12,-0.02,1),(-s*0.5,1,0),s,skin)

def shoot(pose,out,res,samples):
    s=setup(samples,True,'ffd6e0',0.46)
    build(pose)
    warm=(1.0,0.90,0.80); cool=(0.72,0.82,1.0); pinkc=(1.0,0.45,0.82)
    area((-4.0,-5.5,6.2),(0,0,2.7),330,warm,3.5)
    area((5.0,-4.0,2.4),(0,0,2.4),95,cool,4.0)
    area((3.2,3.0,5.2),(0,0,3.0),330,pinkc,1.6)
    area((-3.5,2.6,3.6),(0,0,3.0),200,(0.75,0.6,1.0),1.6)
    area((0,-6,0.6),(0,0,2.5),35,(1.0,0.85,0.85),3)
    area((0.3,-7,4.2),(0,0,3.0),70,(1.0,0.93,0.88),2.5)
    for n in ('skin','faceskin'):
        b=bpy.data.materials[n].node_tree.nodes['Principled BSDF']
        b.inputs['Emission Color'].default_value=lin('ff9c80'); b.inputs['Emission Strength'].default_value=0.07
    s.view_settings.exposure=-0.05
    if pose=='head':
        camera((0,-16,3.55),(0.02,0,3.20),36*16/3.45,int(256*res),int(256*res))
    else:
        camera((0,-18,3.6),(0.05,0,2.50),36*18/5.42,int(640*res),int(800*res))
    render(os.path.join(out,'hero_%s.webp'%pose))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--pose',default='all'); ap.add_argument('--res',type=float,default=1.0)
    ap.add_argument('--samples',type=int,default=128)
    ap.add_argument('--out',default=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../app/src/main/assets/img'))
    a=ap.parse_args()
    for p in (['idle','happy','worry','head'] if a.pose=='all' else a.pose.split(',')):
        shoot(p,os.path.abspath(a.out),a.res,a.samples)
