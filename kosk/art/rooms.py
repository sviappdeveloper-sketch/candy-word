"""Bogaz Kosku environments. usage: python rooms.py --what room0..room5|map [--res 1.0] [--samples 80] [--out DIR]
Raw PNG renders go to --out; post-processing (grading, bloom, webp) is `--what post` (no Blender render)."""
import bpy, bmesh, math, random, argparse, os, sys
from math import sin, cos, pi, radians as rad
from mathutils import Vector as V, noise
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops

ap=argparse.ArgumentParser()
ap.add_argument('--what',default='room5'); ap.add_argument('--res',type=float,default=0.8333)
ap.add_argument('--samples',type=int,default=80); ap.add_argument('--out',default='/home/claude/w/k4')
A=ap.parse_args()
OUT=A.out; TEX=OUT+'/tex'; os.makedirs(TEX,exist_ok=True)
IMG=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','app','src','main','assets','img')

# ================= painted textures (numpy/PIL) =================
def rgb(h): return tuple(int(h[i:i+2],16) for i in (0,2,4))
def vnoise(w,h,cell,seed):
    r=np.random.default_rng(seed)
    a=r.integers(0,256,(max(2,h//cell),max(2,w//cell))).astype(np.uint8)
    return Image.fromarray(a).resize((w,h),Image.BICUBIC)

def tex_damask(path):
    S=512; base=Image.new('RGB',(S,S),rgb('5c2230'))
    m=Image.new('L',(S*2,S*2),0); d=ImageDraw.Draw(m)
    def motif(cx,cy,s):
        def leaf(a,r0,r1,wd):
            pts=[]
            for i in range(21):
                t=i/20; r=r0+(r1-r0)*t; off=sin(t*pi)*wd
                pts.append((cx+(r*cos(a)-off*sin(a))*s,cy+(r*sin(a)+off*cos(a))*s))
            for i in range(20,-1,-1):
                t=i/20; r=r0+(r1-r0)*t; off=-sin(t*pi)*wd
                pts.append((cx+(r*cos(a)-off*sin(a))*s,cy+(r*sin(a)+off*cos(a))*s))
            d.polygon(pts,fill=255)
        for k in range(8): leaf(k*pi/4,22,112 if k%2==0 else 78,22 if k%2==0 else 13)
        d.ellipse([cx-15*s,cy-15*s,cx+15*s,cy+15*s],fill=255)
        for k in range(16):
            a=k*pi/8+pi/16; x=cx+128*s*cos(a); y=cy+140*s*sin(a); d.ellipse([x-6*s,y-6*s,x+6*s,y+6*s],fill=255)
        for sx in (-1,1):
            for sy in (-1,1):
                d.arc([cx+sx*40*s-60*s,cy+sy*130*s-50*s,cx+sx*40*s+60*s,cy+sy*130*s+50*s],0,360,fill=255,width=int(7*s))
    for x,y in ((0,0),(1,0),(0,1),(1,1),(.5,.5)): motif(x*S*2,y*S*2,1.6)
    m=m.resize((S,S),Image.LANCZOS)
    base.paste(Image.new('RGB',(S,S),rgb('7c3540')),(0,0),m)
    base.save(path)

def tex_rug(path):
    W,H=900,1200; im=Image.new('RGB',(W,H),rgb('641c2a')); d=ImageDraw.Draw(im)
    navy,ivory,gold,teal,red=rgb('152142'),rgb('d8c7a2'),rgb('b98e3e'),rgb('2a6d73'),rgb('8a2a33')
    def frame(i,w,c): d.rectangle([i,i,W-i,H-i],outline=c,width=w)
    frame(0,30,navy); frame(30,8,gold); frame(38,70,navy); frame(108,8,gold); frame(116,10,ivory); frame(126,6,navy)
    def flower(x,y,r,c1,c2,n=8):
        for k in range(n):
            a=2*pi*k/n; d.ellipse([x+r*cos(a)-r*.48,y+r*sin(a)-r*.48,x+r*cos(a)+r*.48,y+r*sin(a)+r*.48],fill=c1)
        d.ellipse([x-r*.6,y-r*.6,x+r*.6,y+r*.6],fill=c2)
    for x in range(73,W,84):
        for y in (73,H-73): flower(x,y,19,red,gold); flower(x+42,y,9,teal,ivory,6)
    for y in range(157,H-100,84):
        for x in (73,W-73): flower(x,y,19,red,gold); flower(x,y+42,9,teal,ivory,6)
    r=random.Random(4)
    for y in range(175,H-150,62):
        for x in range(175,W-150,62):
            flower(x+(31 if (y//62)%2 else 0),y,9,rgb('8d3a36'),gold if r.random()<.5 else teal,6)
    def diamond(rx,ry,c,n=14,am=.09):
        pts=[]
        for i in range(400):
            t=2*pi*i/400; k=1+am*abs(sin(n*t))
            cx,sy=cos(t),sin(t)
            pts.append((W/2+rx*k*math.copysign(abs(cx)**1.3,cx),H/2+ry*k*math.copysign(abs(sy)**1.3,sy)))
        d.polygon(pts,fill=c)
    for rx,ry,c in ((290,430,gold),(276,412,navy),(215,320,ivory),(196,296,red),(140,215,gold),(128,200,navy),(70,108,ivory),(52,82,teal)):
        diamond(rx,ry,c)
    flower(W/2,H/2,34,ivory,red,12); flower(W/2,H/2,15,gold,navy)
    for sx in (135,W-135):
        for sy in (135,H-135):
            for rr,c in ((120,navy),(96,gold),(84,teal),(40,ivory)):
                d.pieslice([sx-rr,sy-rr,sx+rr,sy+rr],{(True,True):0,(False,True):90,(False,False):180,(True,False):270}[(sx<W/2,sy<H/2)],
                    {(True,True):90,(False,True):180,(False,False):270,(True,False):360}[(sx<W/2,sy<H/2)],fill=c)
    n=np.asarray(vnoise(W,H,3,9),np.float32)/255*.28+.86
    a=(np.asarray(im,np.float32)*n[...,None]).clip(0,255).astype(np.uint8)
    Image.fromarray(a).save(path)

def tex_sky(path,W=1600,H=1600,hz=0.66,seed=3):
    """Bosphorus at dusk: sky, far shore hills with a mosque-free skyline, water. hz = horizon (from top)"""
    r=random.Random(seed); h=int(H*hz)
    stops=[(0,'131d45'),(.35,'333a72'),(.6,'7c5a8c'),(.78,'d97f74'),(.9,'f6ab6a'),(1,'ffd394')]
    col=Image.new('RGB',(1,H))
    for y in range(h):
        t=y/h
        for (a,c1),(b,c2) in zip(stops,stops[1:]):
            if a<=t<=b:
                u=(t-a)/(b-a); col.putpixel((0,y),tuple(int(p+(q-p)*u) for p,q in zip(rgb(c1),rgb(c2))))
    im=col.resize((W,H))
    cl=Image.new('L',(W,h),0); d=ImageDraw.Draw(cl)
    for _ in range(46):
        x=r.uniform(-200,W); y=r.uniform(h*.25,h*.88); w=r.uniform(150,520); t=r.uniform(8,30)
        d.ellipse([x,y,x+w,y+t],fill=r.randint(70,190))
    cl=cl.filter(ImageFilter.GaussianBlur(10))
    cc=col.crop((0,0,1,h)).resize((W,h)); cc=Image.blend(cc,Image.new('RGB',(W,h),rgb('ffb48c')),.55)
    im.paste(cc,(0,0),cl)
    d=ImageDraw.Draw(im,'RGBA')
    for _ in range(110):
        x=r.uniform(0,W); y=r.uniform(0,h*.3); d.ellipse([x,y,x+2.4,y+2.4],fill=(255,245,230,r.randint(60,200)))
    def ridge(base,amp,color,s,lights):
        pts=[(0,h)]
        ys=[]
        for x in range(0,W+9,8):
            y=h-base-amp*(noise.noise((x*.0042,s,0))*.8+noise.noise((x*.017,s*3,0))*.25+.55)
            pts.append((x,y)); ys.append(y)
        pts.append((W,h)); d.polygon(pts,fill=rgb(color))
        for _ in range(lights):
            x=r.randrange(0,W); top=ys[x//8]; y=h-(h-top)*r.random()**2.2*.85-3
            c=r.choice(('ffd58a','ffc36b','fff0c8','ff9f5c'))
            d.ellipse([x-4,y-4,x+4,y+4],fill=rgb(c)+(50,)); d.rectangle([x-1,y-1,x+2,y+1],fill=rgb(c))
    ridge(50,150,'59476f',1.3,160); ridge(8,85,'2c2747',7.7,520)
    # water
    top=np.asarray(im.crop((0,h-(H-h) if 2*h>H else 0,W,h)).resize((W,H-h)),np.float32)[::-1]
    water=Image.fromarray((top*.45+np.array([14,24,52],np.float32)*.55).astype(np.uint8))
    im.paste(water,(0,h)); d=ImageDraw.Draw(im,'RGBA')
    for _ in range(2600):
        t=r.random()**1.6; y=h+t*(H-h); w=8+t*90*r.random(); x=r.uniform(-40,W)
        warm=r.random()<.5-t*.3
        c=rgb(r.choice(('ffb774','ff9d70','ffd9a0'))) if warm else rgb(r.choice(('10183a','27336a','6a5d93')))
        d.line([(x,y),(x+w,y)],fill=c+(r.randint(45,150),),width=1+int(t*4))
    for _ in range(90):
        x=r.uniform(0,W); L=r.uniform(20,130)
        for k in range(int(L/7)):
            y=h+4+k*7; d.line([(x-3+r.uniform(-4,4),y),(x+4+r.uniform(-4,4),y)],fill=(255,200,120,int(170*(1-k*7/L))),width=2)
    im.save(path)

# ================= blender helpers =================
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c)+(1,)
_M={}
def mat(col,rough=.45,metal=0,emit=0,coat=0,name=None,ecol=None):
    k=name or (col,rough,metal,emit,coat,ecol)
    if k in _M: return _M[k]
    m=bpy.data.materials.new(str(k)); m.use_nodes=True; I=m.node_tree.nodes['Principled BSDF'].inputs
    I['Base Color'].default_value=lin(col); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal
    I['Coat Weight'].default_value=coat
    if emit: I['Emission Color'].default_value=lin(ecol or col); I['Emission Strength'].default_value=emit
    _M[k]=m; return m
def nd(m,t,**kw):
    n=m.node_tree.nodes.new(t)
    for k,v in kw.items(): setattr(n,k,v)
    return n
def ln(m,a,b): m.node_tree.links.new(a,b)
def bsdf(m): return m.node_tree.nodes['Principled BSDF']
def position(m,sc=(1,1,1),rot=(0,0,0)):
    g=nd(m,'ShaderNodeNewGeometry'); mp=nd(m,'ShaderNodeMapping')
    mp.inputs['Scale'].default_value=sc; mp.inputs['Rotation'].default_value=rot
    ln(m,g.outputs['Position'],mp.inputs['Vector']); return mp.outputs[0]
def noisen(m,vec,scale,detail=5,rough=.6,dist=0):
    n=nd(m,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail
    n.inputs['Roughness'].default_value=rough; n.inputs['Distortion'].default_value=dist
    ln(m,vec,n.inputs['Vector']); return n.outputs['Fac']
def ramp(m,fac,stops):
    r=nd(m,'ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for el,(p,c) in zip(e,stops): el.position=p; el.color=lin(c) if isinstance(c,str) else (c,c,c,1)
    ln(m,fac,r.inputs['Fac']); return r.outputs['Color']
def mix(m,fac,a,b):
    x=nd(m,'ShaderNodeMix',data_type='RGBA')
    if isinstance(fac,(int,float)): x.inputs[0].default_value=fac
    else: ln(m,fac,x.inputs[0])
    for i,v in ((6,a),(7,b)):
        if isinstance(v,str): x.inputs[i].default_value=lin(v)
        else: ln(m,v,x.inputs[i])
    return x.outputs[2]
def bump(m,h,strength,dist=.02):
    b=nd(m,'ShaderNodeBump'); b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=dist
    ln(m,h,b.inputs['Height']); ln(m,b.outputs[0],bsdf(m).inputs['Normal'])

def wood(dark=False,axis='z',dirty=False):
    k=('wood',dark,axis,dirty)
    if k in _M: return _M[k]
    m=mat('4a2c1d',.33,coat=.25,name=k)
    sc={'z':(9,9,.7),'x':(.7,9,9),'y':(9,.7,9)}[axis]
    v=position(m,sc); f=noisen(m,v,1.6,6,.62,1.6)
    c=ramp(m,f,[(.32,'1f0e08'),(.47,'4a2716'),(.56,'6e3e22'),(.68,'331a0e')] if not dark else [(.32,'120805'),(.5,'2d170d'),(.66,'462415')])
    if dirty:
        d=ramp(m,noisen(m,position(m),1.7,7,.7),[(.42,0.0),(.62,1.0)])
        c=mix(m,d,c,'6b5f55'); bsdf(m).inputs['Roughness'].default_value=.75; bsdf(m).inputs['Coat Weight'].default_value=0
    ln(m,c,bsdf(m).inputs['Base Color']); bump(m,f,.35,.01); return m

def marble(c1,c2,c3,rough=.12,scale=1.3,name=None,dirty=0):
    k=name or ('marble',c1,c2,c3,dirty)
    if k in _M: return _M[k]
    m=mat(c1,rough,name=k)
    v=position(m); f=noisen(m,v,scale,8,.62,1.4)
    c=ramp(m,f,[(.40,c1),(.485,c2),(.50,c3),(.515,c2),(.62,c1)])
    if dirty:
        d=ramp(m,noisen(m,v,1.1,9,.72),[(.38,0.0),(.60,1.0)])
        c=mix(m,d,c,'54493c'); bsdf(m).inputs['Roughness'].default_value=.8
        bump(m,noisen(m,v,14,3),.5,.01)
    ln(m,c,bsdf(m).inputs['Base Color']); return m

def wallpaper(state):
    k=('wall',state==0)
    if k in _M: return _M[k]
    m=mat('5c2230',.6,name=k)
    g=nd(m,'ShaderNodeNewGeometry'); s=nd(m,'ShaderNodeSeparateXYZ'); ln(m,g.outputs['Position'],s.inputs[0])
    add=nd(m,'ShaderNodeMath',operation='ADD'); ln(m,s.outputs[0],add.inputs[0]); ln(m,s.outputs[1],add.inputs[1])
    c=nd(m,'ShaderNodeCombineXYZ'); ln(m,add.outputs[0],c.inputs[0]); ln(m,s.outputs[2],c.inputs[1])
    mp=nd(m,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.55,1.35,1); ln(m,c.outputs[0],mp.inputs[0])
    t=nd(m,'ShaderNodeTexImage'); t.image=bpy.data.images.load(TEX+'/damask.png'); ln(m,mp.outputs[0],t.inputs[0])
    col=t.outputs['Color']
    if state==0:
        v=position(m)
        faded=mix(m,.55,col,'7d766c')
        faded=mix(m,ramp(m,noisen(m,position(m,(3,3,.35)),1.4,6,.65),[(.45,0.0),(.66,1.0)]),faded,'302a26')
        plaster=ramp(m,noisen(m,v,3,8,.7),[(.35,'6f675d'),(.65,'aa9f8e')])
        br=nd(m,'ShaderNodeTexBrick'); br.inputs['Color1'].default_value=lin('6d382a'); br.inputs['Color2'].default_value=lin('8a4c36')
        br.inputs['Mortar'].default_value=lin('8d8478'); br.inputs['Scale'].default_value=2.2; br.inputs['Mortar Size'].default_value=.03
        ln(m,c.outputs[0],br.inputs['Vector'])
        n=noisen(m,v,.85,9,.66)
        p=ramp(m,n,[(.485,0.0),(.497,1.0)]); q=ramp(m,n,[(.575,0.0),(.585,1.0)])
        col=mix(m,q,mix(m,p,faded,plaster),br.outputs['Color'])
        bsdf(m).inputs['Roughness'].default_value=.95; bump(m,n,.8,.06)
    ln(m,col,bsdf(m).inputs['Base Color']); return m

def imgmat(path,emit=0,rough=.8,name=None,uv=True,tint=None,dirty=False):
    m=mat('000000' if emit else 'ffffff',1 if emit else rough,name=name or ('img',path,emit,dirty))
    t=nd(m,'ShaderNodeTexImage'); t.image=bpy.data.images.load(path); t.extension='EXTEND'
    c=t.outputs['Color']
    if dirty: c=mix(m,ramp(m,noisen(m,position(m),2.4,8,.7),[(.4,.15),(.62,.92)]),c,'575049')
    if emit: ln(m,c,bsdf(m).inputs['Emission Color']); bsdf(m).inputs['Emission Strength'].default_value=emit; bsdf(m).inputs['Specular IOR Level'].default_value=0
    else: ln(m,c,bsdf(m).inputs['Base Color'])
    return m

def link(o): bpy.context.scene.collection.objects.link(o); return o
def mesh(verts,faces,m,smooth=False,bev=0,seg=2,uvs=None):
    me=bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in verts],[],faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth=True
    if uvs:
        l=me.uv_layers.new()
        for p in me.polygons:
            for li in p.loop_indices: l.data[li].uv=uvs[me.loops[li].vertex_index]
    o=link(bpy.data.objects.new('m',me)); me.materials.append(m)
    if bev:
        b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='ANGLE'
    return o
def box(x0,x1,y0,y1,z0,z1,m,bev=.012,rot=None):
    cx,cy,cz=(x0+x1)/2,(y0+y1)/2,(z0+z1)/2; a,b,c=(x1-x0)/2,(y1-y0)/2,(z1-z0)/2
    vs=[(sx*a,sy*b,sz*c) for sx in (-1,1) for sy in (-1,1) for sz in (-1,1)]
    fs=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=mesh(vs,fs,m,bev=bev); o.location=(cx,cy,cz)
    if rot: o.rotation_euler=rot
    return o
def prism(pts,y0,y1,m,bev=0):
    """polygon in XZ extruded along y"""
    n=len(pts); vs=[(x,y0,z) for x,z in pts]+[(x,y1,z) for x,z in pts]
    fs=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    return mesh(vs,fs,m,bev=bev)
def tube(pts,r,m,closed=False,res=4,taper=None):
    cu=bpy.data.curves.new('t','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=res; cu.use_fill_caps=True
    s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for i,p in enumerate(pts):
        s.points[i].co=(p[0],p[1],p[2],1)
        if taper: s.points[i].radius=taper[i]
    s.use_cyclic_u=closed
    o=link(bpy.data.objects.new('t',cu)); cu.materials.append(m); return o
def lathe(prof,c,m,seg=40,sq=1.0,wave=None):
    vs=[];n=len(prof)
    for i,(r,z) in enumerate(prof):
        for j in range(seg):
            t=2*pi*j/seg; k=wave(t,i) if wave else 1
            vs.append((c[0]+r*k*cos(t),c[1]+r*k*sin(t)*sq,c[2]+z))
    fs=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(n-1) for j in range(seg)]
    return mesh(vs,fs,m,smooth=True)
_ico={}
def ball(c,r,m,sc=(1,1,1),sub=2):
    k=(sub,m.name)
    if k not in _ico:
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
        me=bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth=True
        me.materials.append(m); _ico[k]=me
    o=link(bpy.data.objects.new('s',_ico[k])); o.location=c; o.scale=(r*sc[0],r*sc[1],r*sc[2]); return o
def light(kind,loc,energy,color,size=.1,target=None,shadow=True):
    l=bpy.data.lights.new('l',kind); l.energy=energy; l.color=lin(color)[:3]
    if kind=='AREA': l.size=size; l.shape='DISK'
    elif kind=='POINT': l.shadow_soft_size=size
    elif kind=='SUN': l.angle=size
    o=link(bpy.data.objects.new('l',l)); o.location=loc
    if target: o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler()
    o.visible_camera=False
    return o
def arc(cx,cz,r,a0,a1,n=32,y=0):
    return [(cx+r*cos(a0+(a1-a0)*i/n),y,cz+r*sin(a0+(a1-a0)*i/n)) for i in range(n+1)]

def scene(w,h,samples):
    bpy.ops.wm.read_factory_settings(use_empty=True); _M.clear(); _ico.clear()
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.samples=samples; c.use_denoising=True
    c.use_adaptive_sampling=True; c.adaptive_threshold=.04; c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=2
    c.sample_clamp_indirect=6; c.caustics_reflective=False; c.caustics_refractive=False
    s.render.resolution_x=w; s.render.resolution_y=h
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    wd=bpy.data.worlds.new('w'); s.world=wd; wd.use_nodes=True
    return s,wd.node_tree.nodes['Background']
def camera(loc,lens,shift):
    c=bpy.data.cameras.new('c'); c.lens=lens; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.shift_y=shift
    o=link(bpy.data.objects.new('c',c)); o.location=loc; o.rotation_euler=(rad(90),0,0); bpy.context.scene.camera=o
def render(path):
    s=bpy.context.scene; s.render.image_settings.file_format='PNG'; s.render.filepath=path
    bpy.ops.render.render(write_still=True)

# ================= salon =================
HW=3.0          # half width of the salon
TOP=6.1         # wall height
WX,WW,WS,WSP=1.93,.74,.62,3.85   # window centre x, half width, sill, spring height

def gold(st,dull=False):
    return mat('6d5a34',.6,.8,name='goldd') if dull else mat('d6ac55',.27,1,name='gold')

def cobweb(c,u,v,R,m,seed):
    r=random.Random(seed); c=V(c);u=V(u).normalized();v=V(v).normalized()
    dirs=[u.lerp(v,i/6).normalized() for i in range(7)]; L=[R*r.uniform(.7,1.15) for _ in dirs]
    for d,l in zip(dirs,L): tube([c,c+d*l],.0022,m,res=1)
    for k in (.25,.42,.6,.78,.92):
        pts=[]
        for i,(d,l) in enumerate(zip(dirs,L)):
            pts.append(c+d*l*k)
            if i<6: pts.append(c+(d*l+dirs[i+1]*L[i+1])*.5*k*.86+V((0,0,-.02)))
        tube(pts,.0018,m,res=1)

def rubble(cx,cy,n,spread,seed):
    r=random.Random(seed)
    ms=[mat('80756a',.95),mat('6d382a',.9),wood(True,'x',True),mat('a59a8b',.95)]
    for i in range(n):
        x=cx+r.gauss(0,spread); y=cy+r.gauss(0,spread*.5); s=r.uniform(.03,.15)*(1.6 if i<5 else 1)
        k=r.randrange(4)
        if k==2: box(x-s*3.5,x+s*3.5,y-s*.45,y+s*.45,0,s*.35,ms[2],.008,(r.uniform(-.25,.25),r.uniform(-.2,.2),r.uniform(0,pi)))
        else: box(x-s,x+s,y-s*.7,y+s*.7,0,s*r.uniform(.5,1.1),ms[k],.015,(r.uniform(-.4,.4),r.uniform(-.4,.4),r.uniform(0,pi)))

def floor(st):
    D=st==0
    a=marble('e6ddcb','b8ab95','7d6f5c',name='fa%d'%D,dirty=1 if D else 0)
    b=marble('33201f','5a3a36','b99b78',name='fb%d'%D,dirty=1 if D else 0)
    navy=marble('13203c','2b3d63','9aa7c4',name='fn%d'%D,dirty=1 if D else 0)
    g=gold(st,D); r=random.Random(11)
    box(-4.5,4.5,-13,.3,-.3,-.035,mat('231a15',1),0)
    S=.82
    k=S*.5*2**.5*2**0
    k=S/2**.5
    if True:
        for i in range(-7,8):
            for j in range(-31,2):
                if (i+j)%2: continue
                y=j*k; cx=i*k; h=S*.5-.004; m=a if i%2==0 else b
                if D and r.random()<.13: continue
                tz=r.uniform(-.012,.008) if D else 0
                o=box(-h,h,-h,h,-.04,0,m,.006,(r.uniform(-.03,.03) if D else 0,r.uniform(-.03,.03) if D else 0,rad(45)))
                o.location=(cx,y,-.02+tz)
    if not D:
        for x in (-2.62,2.62): box(x-.09,x+.09,-13,0,-.01,.003,navy,0); box(x-.115,x-.095,-13,0,-.01,.004,g,0); box(x+.095,x+.115,-13,0,-.01,.004,g,0)

def panel(x0,x1,z0,z1,y,st,D,knock=False):
    """raised walnut panel with bevelled moulding on the back wall (face at y)"""
    w=wood(False,'z',D); dk=wood(True,'z',D)
    box(x0,x1,y-.03,y,z0,z1,dk,.006)
    f=.07
    rot=(0,rad(9),0) if knock else None
    o=box(x0+f*1.5,x1-f*1.5,y-.075,y-.02,z0+f*1.5,z1-f*1.5,w,.035,rot)
    for (a,b,c,d) in ((x0,x1,z0,z0+f),(x0,x1,z1-f,z1),(x0,x0+f,z0,z1),(x1-f,x1,z0,z1)):
        box(a,b,y-.065,y-.02,c,d,w,.018)
    if st>=1:
        tube([(x0+f*1.25,y-.072,z0+f*1.25),(x1-f*1.25,y-.072,z0+f*1.25),(x1-f*1.25,y-.072,z1-f*1.25),(x0+f*1.25,y-.072,z1-f*1.25)],.008,gold(st),True)

def walls(st):
    D=st==0; wp=wallpaper(st); w=wood(False,'x',D); wz=wood(False,'z',D); g=gold(st,D)
    ivory=mat('e8dcc4',.6) if not D else mat('857d70',.95)
    x0,x1=WX-WW,WX+WW
    # back wall pieces (front face y=0)
    prism([(-x0,0),(x0,0),(x0,TOP),(-x0,TOP)],0,.28,wp)
    for s in (-1,1):
        o0,o1=sorted((s*x0,s*x1)); e0,e1=sorted((s*x1,s*(HW+.6)))
        prism([(e0,0),(e1,0),(e1,TOP),(e0,TOP)],0,.28,wp)
        prism([(o0,0),(o1,0),(o1,WS),(o0,WS)],0,.28,wp)
        top=[(p[0],p[2]) for p in arc(s*WX,WSP,WW,pi,0)]
        prism(top+[(o1,TOP),(o0,TOP)],0,.28,wp)
    # side walls
    for s in (-1,1):
        box(s*HW-.01 if s>0 else s*HW-.2,s*HW+.2 if s>0 else s*HW+.01,-13,0,0,TOP,wp,0)
        for k in range(8):
            yy=-.25-k*1.35
            box(s*(HW-.06)-.04,s*(HW-.06)+.04,yy-1.2,yy,.18,1.0,wz,.02)
        box(s*(HW-.09)-.05,s*(HW-.09)+.05,-13,0,1.06,1.2,w,.03)
        box(s*(HW-.09)-.05,s*(HW-.09)+.05,-13,0,0,.16,wood(True,'y',D),.02)
    # dado on back wall
    for a,b in ((-HW,-x1-.1),(-x0+.1,-1.13),(1.13,x0-.1),(x1+.1,HW)):
        if b-a>.1: panel(a,b,.2,1.04,0,st,D)
    for s in (-1,1): panel(*sorted((s*x0,s*x1)),.16,WS-.04,0,st,D)
    for a,b in ((-HW,-x1-.08),(-x0+.08,x0-.08),(x1+.08,HW)):
        box(a,b,-.11,0,1.06,1.19,w,.035); box(a,b,-.09,0,0,.16,wood(True,'x',D),.02)
    # pilasters
    for x in (-2.86,-1.0,1.0,2.86):
        box(x-.085,x+.085,-.09,0,1.19,4.95,wz,.02)
        for k in (-.04,.0,.04): box(x+k-.008,x+k+.008,-.108,-.08,1.45,4.6,wood(True,'z',D),.006)
        box(x-.12,x+.12,-.13,0,1.19,1.38,wz,.03)
        lathe([(.085,0),(.10,.05),(.09,.09),(.15,.19),(.155,.22),(.0,.22)],(x,-.02,4.82),g,24,.7)
    # entablature + cornice
    box(-HW,HW,-.13,0,5.04,5.24,w,.03)
    box(-HW,HW,-.11,0,5.24,5.62,ivory,.01)
    if not D:
        for i in range(-12,13):
            x=i*.245
            tube([(x+.09*cos(t)*(1-t/9),-.115,5.43+.09*sin(t)*(1-t/9)) for t in [k*.3 for k in range(24)]],.012,g,res=2)
            ball((x+.122,-.12,5.43),.022,g)
    for y0,z0,z1,m in ((-.2,5.62,5.72,w),(-.30,5.72,5.80,g),(-.34,5.80,5.95,ivory),(-.46,5.95,6.03,ivory),(-.55,6.03,6.12,w)):
        box(-HW,HW,y0,0,z0,z1,m,.03)
        for s in (-1,1): box(*sorted((s*HW,s*(HW+y0))),-13,0,z0,z1,m,.03)
    if not D:
        for i in range(-22,23): box(i*.133-.038,i*.133+.038,-.40,-.3,5.85,5.945,ivory,.012)
    # ceiling: coffers
    ceil=mat('1c2748',.7) if not D else mat('6b655b',.95)
    box(-4,4,-13,.3,6.12,6.3,ceil,0)
    for i in range(-3,4):
        if D and i in (1,): continue
        box(i*1.1-.07,i*1.1+.07,-13,0,6.02,6.14,w,.025)
    for j in range(0,10):
        box(-HW,HW,-.55-j*1.25-.07,-.55-j*1.25+.07,6.0,6.14,w,.025)
    if not D:
        for i in range(-3,3):
            for j in range(0,5):
                cx=i*1.1+.55; cy=-1.17-j*1.25
                lathe([(0,0),(.06,0),(.09,.03),(.13,.02),(.16,.05)],(cx,cy,6.07),g,16)
    if D:
        for k,(x,y,a) in enumerate(((1.2,-1.6,.5),(1.0,-2.2,-.35),(1.4,-.9,.9))):
            box(x-.06,x+.06,y-.7,y+.7,5.45+k*.2,5.52+k*.2,wood(True,'y',True),.01,(a*.6,a,.3*a))

def windows(st):
    D=st==0; clean=st>=2; g=gold(st,D)
    frame=mat('e9dfca',.4,coat=.3) if clean else mat('5d544a',.85)
    for s in (-1,1):
        cx=s*WX
        out=[(p[0],p[2]) for p in arc(cx,WSP,WW,pi,0)]
        # reveal / casing
        path=[(cx-WW,-.04,WS)]+arc(cx,WSP,WW,pi,0,y=-.04)+[(cx+WW,-.04,WS)]
        tube(path,.085,wood(False,'z',D),res=3)
        tube([(cx+(p[0]-cx)*1.12,-.06,p[2]+ (.09 if p[2]>=WSP else 0)) for p in path],.022,g)
        box(cx-WW-.16,cx+WW+.16,-.2,.05,WS-.11,WS+.02,marble('e6ddcb','b8ab95','7d6f5c',dirty=1 if D else 0),.03)
        if st>=1:
            box(cx-.1,cx+.1,-.14,0,WSP+WW-.02,WSP+WW+.3,g,.04)
        inner=WW-.05
        for xx in (-inner,-inner/3,inner/3,inner):
            h=WSP+math.sqrt(max(0,WW*WW-xx*xx))-.04
            if D and xx==inner/3: tube([(cx+xx,.13,WS),(cx+xx+.04,.1,1.7),(cx+xx+.19,.02,2.3)],.022,frame); continue
            tube([(cx+xx,.13,WS),(cx+xx,.13,h if abs(xx)>.5 else WSP)],.026 if abs(xx)>.5 else .018,frame,res=2)
        for z in (WS+.04,1.45,2.3,3.15,WSP):
            if D and z==2.3 and s<0: continue
            tube([(cx-inner,.13,z),(cx+inner,.13,z-(.09 if D and z==3.15 else 0))],.02 if z<WSP else .035,frame,res=2)
        tube(arc(cx,WSP,WW*.52,pi,0,y=.13),.018,frame,res=2)
        for k in range(1,6):
            a=pi*k/6
            tube([(cx+WW*.52*cos(a),.13,WSP+WW*.52*sin(a)),(cx+inner*cos(a),.13,WSP+inner*sin(a))],.016,frame,res=1)
        if not clean:
            r=random.Random(5+s)
            gm=bpy.data.materials.new('grime%d'%s); gm.use_nodes=True; nt=gm.node_tree
            I=bsdf(gm).inputs; I['Base Color'].default_value=lin('6d675c'); I['Roughness'].default_value=.9
            f=ramp(gm,noisen(gm,position(gm,(1,1,.6)),2.3,9,.72),[(.36,.12 if st else .25),(.62,.93 if D else .8)])
            ln(gm,f,I['Alpha'])
            prism([(cx-WW,WS),(cx+WW,WS)]+out[::-1],.17,.172,gm)
            if D:
                # jagged holes: dark shards and nailed boards
                sh=mat('9fb0bc',.08,.6)
                for _ in range(9):
                    x=cx+r.uniform(-.6,.6); z=r.uniform(.8,3.8)
                    prism([(x,z),(x+r.uniform(.08,.28),z+r.uniform(-.05,.1)),(x+r.uniform(-.05,.1),z+r.uniform(.12,.42))],.1,.104,sh)
                for z,a in ((1.15,.2),(1.75,-.13)) if s<0 else ((2.55,-.3),):
                    box(cx-.95,cx+.95,-.19,-.13,z-.1,z+.1,wood(False,'x',True),.012,(0,a,0))
                    for nx in (-.8,.8): ball((cx+nx,-.2,z-nx*sin(a)),.022,mat('222222',.5,1))
        if st>=2: curtains(cx,s,st)

def cloth(path_fn,nu,nv,m,thick=.012):
    vs=[path_fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]
    fs=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
    o=mesh(vs,fs,m,smooth=True)
    so=o.modifiers.new('s','SOLIDIFY'); so.thickness=thick; return o

def curtains(cx,s,st):
    g=gold(st)
    vel=mat('6e1f2f',.82,name='velvet'); I=bsdf(vel).inputs; I['Sheen Weight'].default_value=.55; I['Sheen Tint'].default_value=lin('e06a78'); I['Sheen Roughness'].default_value=.35
    for side in (-1,1):
        outer=cx+side*(WW+.2)
        def fn(u,v,outer=outer,side=side):
            z=4.42-v*4.38
            tie=math.exp(-((z-1.75)/.55)**2)
            w=(.62 if z>1.75 else .5)-tie*.34
            if z>1.75: w=.62*(1-.55*(1-min(1,(z-1.75)/2.7))**1.5)
            x=outer-side*u*w
            fold=sin(u*5*2*pi)*.055+sin(u*11*2*pi+v*7)*.012
            return (x,-.22+fold,z)
        cloth(fn,70,50,vel)
        tube([(outer+side*.04,-.3,1.82),(outer-side*.14,-.34,1.7),(outer-side*.33,-.28,1.8)],.028,g)
        lathe([(0,0),(.045,.02),(.03,.1),(.012,.14),(.0,.15)],(outer-side*.12,-.35,1.52),g,12)
    # swag + valance
    def sw(u,v):
        x=cx-(WW+.22)+u*(2*WW+.44); sag=sin(u*pi)
        z=4.62-v*(.2+.42*sag)-.0
        return (x,-.27-sin(v*pi*4)*.035*sag,z)
    cloth(sw,40,24,vel)
    tube([sw(i/40,1.0) for i in range(41)],.018,g)
    for i in range(0,41,2):
        p=sw(i/40,1.0); tube([p,(p[0],p[1],p[2]-.09)],.007,g,res=2); ball((p[0],p[1],p[2]-.1),.016,g)
    tube([(cx-WW-.34,-.3,4.66),(cx+WW+.34,-.3,4.66)],.04,g)
    for e in (-1,1): ball((cx+e*(WW+.38),-.3,4.66),.075,g)

def candle(c,m_g,lit,h=.16,power=0):
    x,y,z=c
    lathe([(0,0),(.018,0),(.018,h),(0,h)],c,mat('efe6d0',.5),10)
    if lit:
        ball((x,y,z+h+.045),.022,mat('ffb04a',.5,emit=22,name='flame'),sc=(.7,.7,1.9))
        if power: light('POINT',(x,y-.05,z+h+.09),power,'ffb765',.05)

def chandelier(st):
    D=st==0; lit=st>=3; g=gold(st,st<3)
    cr=bpy.data.materials.new('crystal'); cr.use_nodes=True; I=bsdf(cr).inputs
    I['Base Color'].default_value=lin('f4f7ff' if lit else 'aeb0ae'); I['Roughness'].default_value=.04 if lit else .45
    I['Metallic'].default_value=.55
    if lit: I['Emission Color'].default_value=lin('ffd9a0'); I['Emission Strength'].default_value=.5
    before=set(bpy.context.scene.objects)
    C=V((0,-1.9,4.95)) 
    tube([(C.x,C.y,6.1),(C.x,C.y,C.z+.55)],.014,g)
    for k in range(8): tube([(C.x+.03*cos(i/12*2*pi)*(k%2),C.y+.03*cos(i/12*2*pi)*(1-k%2),6.0-k*.07+.04*sin(i/12*2*pi)) for i in range(12)],.008,g,True,2)
    lathe([(0,-.42),(.05,-.38),(.03,-.3),(.11,-.18),(.15,-.08),(.06,.0),(.035,.12),(.09,.25),(.04,.35),(.03,.5),(.11,.56),(0,.6)],C,g,28)
    ball((C.x,C.y,C.z-.52),.085,cr,sub=3)
    r=random.Random(8)
    for tier,(n,R,dz) in enumerate(((10,.74,-.08),(6,.43,.28))):
        for k in range(n):
            a=2*pi*(k+.5*tier)/n
            if D and tier==0 and k in (1,2,7): continue
            P=lambda t:(C.x+R*t*cos(a),C.y+R*t*sin(a),C.z+dz-.18*sin(t*pi)+.02+ (.04*t))
            tube([P(i/14) for i in range(15)],.016,g,res=3)
            tip=P(1)
            lathe([(0,0),(.055,.015),(.07,.04),(.0,.03)],(tip[0],tip[1],tip[2]),g,14)
            candle((tip[0],tip[1],tip[2]+.035),g,lit,.13)
            for j in range(3):
                zz=tip[2]-.06-j*.055; ball((tip[0],tip[1],zz),.02 if j<2 else .032,cr,sc=(1,1,1.4 if j<2 else 1.9),sub=1)
            a2=2*pi*(k+1+.5*tier)/n
            Q=(C.x+R*cos(a2),C.y+R*sin(a2),tip[2])
            if not (D and r.random()<.6):
                for j in range(1,10):
                    t=j/10; ball((tip[0]+(Q[0]-tip[0])*t,tip[1]+(Q[1]-tip[1])*t,tip[2]-.05-sin(t*pi)*.17),.017,cr,sub=1)
            for j in range(1,12):
                t=j/12; ball((C.x+(tip[0]-C.x)*t,C.y+(tip[1]-C.y)*t,C.z+.52+(tip[2]-C.z-.52)*t-sin(t*pi)*.09),.012,cr,sub=1)
    for k in range(16):
        a=2*pi*k/16
        for j in range(4): ball((C.x+(.2-j*.04)*cos(a),C.y+(.2-j*.04)*sin(a),C.z-.22-j*.07),.019,cr,sc=(1,1,1.6),sub=1)
    if lit:
        light('POINT',(C.x,C.y,C.z+.02),95,'ffbe73',.35)
        light('POINT',(C.x,C.y-.6,C.z-.75),70,'ffc88a',.3)
    if D:
        e=bpy.data.objects.new('tilt',None); link(e); e.location=(C.x,C.y,6.1)
        bpy.context.view_layer.update()
        for o in set(bpy.context.scene.objects)-before-{e}:
            o.parent=e; o.matrix_parent_inverse.translation=-e.location
        e.rotation_euler=(0,rad(17),0)

def sconces(st):
    if st<1: return
    g=gold(st,st<3)
    for x in (-1.0,1.0):
        lathe([(0,-.2),(.04,-.16),(.02,-.06),(.07,0),(.03,.08),(0,.1)],(x,-.12,2.75),g,16,.5)
        for s in (-1,1):
            tube([(x,-.13,2.72),(x+s*.09,-.2,2.62),(x+s*.19,-.22,2.68),(x+s*.2,-.22,2.79)],.012,g)
            lathe([(0,0),(.04,.02),(0,.02)],(x+s*.2,-.22,2.79),g,10)
            candle((x+s*.2,-.22,2.81),g,st>=3,.13,5 if st>=3 else 0)

def fireplace(st):
    D=st==0; fine=st>=4; g=gold(st,not fine)
    wm=marble('eee7d8','c4b7a4','8c7b68') if fine else marble('cfc6b4','a89c89','6a5d4e',name='fpd%d'%st,dirty=1)
    gm=marble('1c3a3a','2f6a66','c9d8c8') if fine else marble('22302e','3b4c48','6d786f',name='fpg%d'%st,dirty=1)
    soot=mat('0c0908',.95)
    box(-.56,.56,-.06,0,.1,1.2,soot,0)
    for s in (-1,1):
        if not (D and s>0): 
            box(*sorted((s*.55,s*.9)),-.34,0,0,1.24,wm,.03)
            box(*sorted((s*.62,s*.83)),-.37,-.33,.24,1.0,gm,.02)
            lathe([(.02,0),(.075,.05),(.05,.14),(.085,.22),(0,.25)],(s*.725,-.37,.99),g,16,.4)
        else:
            box(.55,.9,-.34,0,0,.55,wm,.03); box(.62,1.05,-.75,-.45,0,.18,wm,.03,(0,rad(12),rad(30)))
    top=[(-.56,1.24),(.56,1.24)]+[(.56-1.12*i/20,.9+.2*sin(pi*i/20)) for i in range(21)]
    prism([(-.56,1.24)]+[(-.56+1.12*i/20,.92+.2*sin(pi*i/20)) for i in range(21)]+[(.56,1.24)],-.33,0,wm,.02)
    box(-.92,.92,-.38,0,1.24,1.34,wm,.03)
    box(-1.04,1.04,-.48,0,1.34,1.44,wm,.035,(0,rad(3) if D else 0,0))
    box(-1.0,1.0,-.62,0,0,.09,gm,.02)
    if fine:
        lathe([(0,-.02),(.11,0),(.085,.03),(0,.04)],(0,-.36,1.17),g,24,.5)
        for s in (-1,1):
            tube([(s*(.1+.42*t),-.345,1.17+.05*sin(t*9)*(1-t)) for t in [i/20 for i in range(21)]],.012,g)
        # grate, logs, fire
        for x in (-.4,-.2,0,.2,.4): tube([(x,-.3,.09),(x,-.3,.34)],.014,mat('1a1a1a',.35,1)); ball((x,-.3,.36),.028,g)
        tube([(-.45,-.3,.3),(.45,-.3,.3)],.016,mat('1a1a1a',.35,1))
        for k,(a,b) in enumerate((((-.4,.12),(.35,.2)),((-.3,.24),(.4,.13)),((-.2,.13),(.22,.3)))):
            tube([(a[0],-.17-k*.02,a[1]),(b[0],-.17-k*.02,b[1])],.055,mat('2a150c',.9,emit=1.2,ecol='ff4a10',name='log'))
        r=random.Random(3)
        for i in range(34):
            x=r.gauss(0,.15); h=max(.08,r.uniform(.12,.52)*(1-abs(x)*1.7)); z=.2
            m=mat('ff7a1e',.5,emit=5 if i%3 else 9,ecol='ff7a1e' if i%3 else 'ffc85a',name='fl%d'%(i%3))
            tube([(x+.035*sin(j*1.3+i)*j/6,-.14-r.random()*.08,z+h*j/6) for j in range(7)],.035,m,taper=[.7,1,.82,.6,.4,.22,.03])
        light('POINT',(0,-.55,.45),45,'ff7a2a',.18)
    else:
        for x in (-.3,.05,.3): box(x-.14,x+.14,-.3,-.16,.09,.16,wood(True,'x',True),.02,(0,.2,x*3))
    # mirror
    path=[(-.68,-.06,1.56)]+arc(0,3.3,.68,pi,0,y=-.06)+[(.68,-.06,1.56)]
    if fine:
        mm=mat('c4bcae',.09,1,name='mirror')
        prism([(p[0],p[2]) for p in path],-.045,-.02,mm)
        tube(path,.085,g,True,6)
        tube([(p[0]*1.17,-.05,p[2]+ (.11 if p[2]>2 else -.09)) for p in path],.03,g,True)
        tube([(p[0]*.885,-.085,p[2]-(.07 if p[2]>2 else -.07)) for p in path],.015,g,True)
        for p in path[1:-1:3]: ball((p[0]*1.09,-.09,p[2]+(p[2]-3.3)*.09),.04,g,sc=(1,.6,1))
        for i,(x,z) in enumerate(((0,4.18),(-.17,4.11),(.17,4.11),(-.31,4.0),(.31,4.0))):
            ball((x,-.09,z),.1-i*.012,g,sc=(1,.5,1))
        for s in (-1,1):
            tube([(s*(.14+.33*t),-.09,4.14-.14*t+.1*sin(t*7)*(1-t)) for t in [i/24 for i in range(25)]],.02,g)
        # mantel: clock, candelabra, vases
        box(-.17,.17,-.34,-.2,1.44,1.5,g,.015)
        prism([(-.13,1.5),(.13,1.5),(.13,1.66)]+[(.13*cos(t),1.66+.13*sin(t)) for t in [i*pi/16 for i in range(17)]],-.32,-.22,g,.012)
        lathe([(0,0),(.085,0),(0,.001)],(0,-.335,1.65),mat('f4ebdc',.3),24,.01)
        o=prism([(.085*cos(t),1.65+.085*sin(t)) for t in [i*pi/16 for i in range(32)]],-.335,-.32,mat('f4ebdc',.25))
        tube([(0,-.345,1.65),(0,-.345,1.715)],.006,mat('111111',.4)); tube([(0,-.345,1.65),(.045,-.345,1.63)],.006,mat('111111',.4))
        for s in (-1,1):
            x=s*.55
            lathe([(0,0),(.08,0),(.03,.05),(.02,.2),(.04,.24),(.015,.3),(.0,.3)],(x,-.28,1.44),g,16)
            for k in (-1,0,1):
                tube([(x,-.28,1.66),(x+k*.07,-.28,1.69),(x+k*.12,-.28,1.78+(.05 if k==0 else 0))],.009,g)
                candle((x+k*.12,-.28,1.78+(.05 if k==0 else 0)),g,True,.11)
            light('POINT',(x,-.45,2.05),5,'ffb765',.05)
    else:
        tilt=rad(8) if D else 0
        box(-.66,.66,-.05,-.02,1.56,3.55,mat('453c38' if D else '4c2b2e',.9),.0,(0,tilt,0))
        r=random.Random(9)
        fr=[(-.7,1.55),(.7,1.55),(.7,3.55),(-.7,3.55)]
        if D: fr=[(-.82,1.5),(.58,1.72),(.3,3.65),(-1.02,3.45)]
        for i in range(4):
            a,b=fr[i],fr[(i+1)%4]
            if D and i==2: b=((a[0]+b[0])/2,(a[1]+b[1])/2)
            tube([(a[0],-.08,a[1]),(b[0],-.08,b[1])],.055,mat('5f4c2c',.6,.7))
        if D:
            for _ in range(6):
                x=r.uniform(-.55,.4); z=r.uniform(1.7,3.0)
                prism([(x,z),(x+r.uniform(.1,.35),z+r.uniform(0,.2)),(x+r.uniform(0,.15),z+r.uniform(.2,.6))],-.07,-.064,mat('8b9598',.1,.8))

def rbox(c,size,m,rot=0,bev=.08,seg=4):
    o=box(-size[0]/2,size[0]/2,-size[1]/2,size[1]/2,-size[2]/2,size[2]/2,m,0); 
    b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg
    for p in o.data.polygons: p.use_smooth=True
    o.location=c; o.rotation_euler=(0,0,rot); return o

def sofa(st):
    g=gold(st); vel=_M['velvet']; w=wood(True,'x')
    ang=rad(58); ca,sa=cos(ang),sin(ang)
    O=V((-1.72,-2.45,0))
    P=lambda x,y,z: (O.x+x*ca-y*sa,O.y+x*sa+y*ca,z)
    rbox(P(0,0,.36),(2.0,.78,.2),vel,ang,.07)
    for k in (-.5,.5): rbox(P(k*.95,-.05,.51),(.93,.68,.17),vel,ang,.085)
    # curved back
    top=lambda x:1.08+.2*math.exp(-(x/.42)**2)+.05*cos(x*5)
    N=48
    for i in range(N):
        pass
    pts=[(-1.0,.42)]+[(-1.0+2*i/N,top(-1+2*i/N)) for i in range(N+1)]+[(1.0,.42)]
    o=prism(pts,-.09,.09,vel,0); o.location=P(0,.34,0); o.rotation_euler=(0,0,ang)
    b=o.modifiers.new('b','BEVEL'); b.width=.06; b.segments=4
    for p in o.data.polygons: p.use_smooth=False
    tube([P(x,.24,z+.012) for x,z in pts[1:-1]],.028,w)
    tube([P(x,.23,z-.03) for x,z in pts[1:-1]],.009,g)
    for zz,xs in ((.72,(-.75,-.45,-.15,.15,.45,.75)),(.91,(-.6,-.3,0,.3,.6))):
        for x in xs: ball(P(x,.245,zz),.024,g)
    for s in (-1,1):
        tube([P(s*1.02,-.34,.68),P(s*1.02,.34,.7)],.12,vel,res=8)
        rbox(P(s*1.02,0,.46),(.2,.74,.34),vel,ang,.05)
        ball(P(s*1.02,-.36,.68),.125,w,sc=(1,.35,1)); ball(P(s*1.02,-.405,.68),.045,g)
        for y in (-.34,.32):
            tube([P(s*.98,y,.28),P(s*1.03,y-.03,.17),P(s*.99,y-.01,.07),P(s*1.01,y-.04,.02)],.045,w,taper=[1.2,.85,.55,.8])
    tube([P(-.98,-.39,.29),P(0,-.41,.26),P(.98,-.39,.29)],.032,w); tube([P(-.96,-.415,.3),P(0,-.44,.27),P(.96,-.415,.3)],.008,g)
    cus=mat('1f5a62',.8); iv=mat('d9c9a5',.8)
    for x,m,a in ((-.68,cus,.25),(.68,iv,-.3)):
        o=rbox(P(x,.13,.77),(.42,.15,.4),m,ang+a*.3,.07); o.rotation_euler=(rad(-12),a,ang)

def iznik(c,s,seed):
    """ceramic pot with painted tulips/carnations in cobalt, turquoise, coral"""
    W,H=512,256; path=TEX+'/iznik.png'
    if not os.path.exists(path):
        im=Image.new('RGB',(W,H),rgb('ece6d6')); d=ImageDraw.Draw(im)
        for i in range(4):
            x=64+i*128
            for dx in (-1,1):
                d.line([(x,215),(x+dx*26,160),(x+dx*44,105)],fill=rgb('1f6f5e'),width=7)
                d.ellipse([x+dx*44-18,72,x+dx*44+18,112],fill=rgb('1f8a96')); d.ellipse([x+dx*44-8,86,x+dx*44+8,104],fill=rgb('17357e'))
                d.polygon([(x,210),(x+dx*50,190),(x+dx*14,175)],fill=rgb('1f6f5e'))
            d.line([(x,215),(x,110)],fill=rgb('1f6f5e'),width=7)
            d.polygon([(x-26,62),(x-14,88),(x,56),(x+14,88),(x+26,62),(x+22,104),(x,124),(x-22,104)],fill=rgb('b8432f'))
            d.ellipse([x+50,130,x+78,158],fill=rgb('17357e')); d.ellipse([x+58,138,x+70,150],fill=rgb('b8432f'))
        for y,cc in ((12,'17357e'),(34,'1f8a96'),(226,'17357e'),(245,'1f8a96')): d.rectangle([0,y,W,y+9],fill=rgb(cc))
        for x in range(0,W,32): d.ellipse([x+4,18,x+20,34],fill=rgb('17357e')); d.ellipse([x+4,229,x+20,245],fill=rgb('b8432f'))
        im.save(path)
    m=imgmat(path,rough=.12,name='iznik')
    prof=[(0,0),(.55,0),(.62,.08),(.85,.3),(1.0,.62),(.95,.95),(.7,1.18),(.66,1.3),(.82,1.42),(.72,1.45),(0,1.4)]
    seg=48
    vs=[(c[0]+s*r*cos(2*pi*j/seg),c[1]+s*r*sin(2*pi*j/seg),c[2]+s*z) for r,z in prof for j in range(seg+1)]
    fs=[(i*(seg+1)+j,i*(seg+1)+j+1,(i+1)*(seg+1)+j+1,(i+1)*(seg+1)+j) for i in range(len(prof)-1) for j in range(seg)]
    uv=[((j/seg*2+.13*seed)%2.0001 if False else j/seg*2,z/1.45) for r,z in prof for j in range(seg+1)]
    t=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE'][0]; t.extension='REPEAT'
    mesh(vs,fs,m,smooth=True,uvs=uv)
    tube([(c[0]+s*.82*cos(t/32*2*pi),c[1]+s*.82*sin(t/32*2*pi),c[2]+s*1.43) for t in range(32)],.025*s*3,gold(5),True)

def frond(base,dirv,L,m,m2,seed):
    r=random.Random(seed); b=V(base); d=V(dirv).normalized()
    pts=[]
    for i in range(17):
        t=i/16; pts.append(b+d*L*t+V((0,0,-.55*L*t*t)))
    tube(pts,.008,m2,res=2,taper=[1-.8*i/16 for i in range(17)])
    for i in range(2,17):
        p=pts[i]; tg=(pts[i]-pts[i-1]).normalized(); side=tg.cross(V((0,0,1))).normalized()
        ll=L*.27*sin(pi*(i/18))**.6
        for s in (-1,1):
            tip=p+side*s*ll*.8+tg*ll*.65+V((0,0,-ll*.3))
            mid=p.lerp(tip,.5)+V((0,0,.02)); w=tg*.026
            mesh([p,mid+w,tip,mid-w],[(0,1,2),(0,2,3)],m,True)

def palm(c,s,n,seed):
    r=random.Random(seed)
    ms=[mat('1f4a2c',.45),mat('2d6038',.45)]; st_=mat('3f4a22',.6)
    for i in range(n):
        a=2*pi*i/n+r.uniform(-.3,.3); el=r.uniform(.6,2.2)
        frond((c[0],c[1],c[2]+r.uniform(0,.15*s)),(cos(a),sin(a)*.6,el),s*r.uniform(.8,1.25),ms[i%2],st_,i)

def furnish(st):
    g=gold(st)
    # rug
    m=imgmat(TEX+'/rug.png',rough=.95,name='rug')
    x0,x1,y0,y1=-1.6,1.75,-5.3,-.95
    mesh([(x0,y0,.008),(x1,y0,.008),(x1,y1,.008),(x0,y1,.008)],[(0,1,2,3)],m,uvs=[(0,0),(1,0),(1,1),(0,1)])
    for i in range(80):
        x=x0+(x1-x0)*i/79
        for y,d in ((y0,-.11),(y1,.11)): tube([(x,y,.008),(x+.004,y+d,.004)],.005,mat('cdbd97',.9),res=1)
    sofa(st)
    # right side: carved table with vase, palm in Iznik pot
    iznik((1.95,-1.5,0),.38,1); palm((1.95,-1.5,.5),1.15,15,2)
    tx,ty=1.82,-3.4
    lathe([(0,0),(.25,0),(.26,.04),(.07,.1),(.045,.45),(.09,.62),(.04,.7),(.4,.72),(.42,.75),(.4,.78),(0,.78)],(tx,ty,0),wood(False,'z'),40)
    tube([(tx+.42*cos(t/40*2*pi),ty+.42*sin(t/40*2*pi),.755) for t in range(40)],.012,g,True)
    iznik((tx-.06,ty+.05,.78),.17,2)
    r=random.Random(4)
    for i in range(14):
        a=r.uniform(0,2*pi); rr=r.uniform(0,.2); tip=(tx-.06+rr*cos(a),ty+.05+rr*sin(a)*.7,1.22+r.uniform(0,.2))
        tube([(tx-.06,ty+.05,.98),tip],.006,mat('2d5a32',.6))
        col=r.choice(('b32b3e','e9dcc6','c2475a'))
        ball(tip,.055,mat(col,.55),sc=(1,1,.85),sub=3)
        for k in range(5):
            b=2*pi*k/5; ball((tip[0]+.042*cos(b),tip[1]+.042*sin(b),tip[2]-.012),.038,mat(col,.55),sc=(1,1,.55))
    # books + tray
    for k,c in enumerate(('16294a','6e1f2f','2e7f86')): box(tx+.08,tx+.34,ty-.22,ty-.04,.78+k*.045,.82+k*.045,mat(c,.5),.008,(0,0,.2*k))
    iznik((-2.12,-.62,0),.3,3); palm((-2.12,-.62,.38),.8,10,7)

def derelict_stuff(st):
    web=mat('b8bcc4',.9,emit=.04)
    if st==0:
        rubble(-1.7,-1.0,70,.45,1); rubble(1.75,-2.0,55,.4,2); rubble(.4,-.75,30,.35,3); rubble(.2,-4.2,28,1.1,6)
        cobweb((-2.95,-.14,5.02),(1,0,0),(0,0,-1),1.25,web,1); cobweb((2.95,-.14,5.02),(-1,0,0),(0,0,-1),1.0,web,2)
        cobweb((-1.03,-.14,1.19),(1,0,.0),(0,0,1),.55,web,3); cobweb((1.0,-.14,4.3),(-1,0,0),(0,0,-1),.7,web,4)
        cobweb((2.67,-.2,.62),(-1,0,0),(0,0,1),.6,web,5); cobweb((-2.67,-.2,.62),(1,0,0),(0,0,1),.45,web,6)
        cobweb((0,-1.9,5.5),(-1,0,0),(-.2,0,-1),.75,web,7); cobweb((0,-1.9,5.5),(1,0,.1),(.2,0,-1),.55,web,8)
        # torn wallpaper flaps
        r=random.Random(12); fm=mat('8a7468',.95); fb=mat('5a3438',.95)
        for x,z,L,wd in ((-.82,4.75,.9,.2),(.62,4.9,.55,.25),(2.82,3.4,.7,.14),(-2.76,3.9,1.1,.15),(.35,4.85,.35,.14)):
            cloth(lambda u,v,x=x,z=z,L=L,wd=wd:(x+(u-.5)*wd*(1-.55*v)+.07*v*v,-.02-.3*v**2*L,z-L*v+.22*L*v**3),6,14,fm if x<0 else fb,.006)
    if st<5:
        # toppled chair + trestle of things under a dust sheet
        dirty=wood(False,'z',st<1)
        if st==0:
            def chair(x,y,a,b):
                e=bpy.data.objects.new('ch',None); link(e)
                parts=[box(-.28,.28,-.28,.28,.44,.52,dirty,.02)]
                for dx in (-.24,.24):
                    for dy in (-.24,.24):
                        if not (dx>0 and dy<0): parts.append(tube([(dx,dy,.0),(dx,dy,.46)],.032,dirty))
                    parts.append(tube([(dx,.25,.46),(dx*1.05,.3,1.12)],.032,dirty))
                parts+= [tube([(-.26,.3,1.1),(0,.31,1.2),(.26,.3,1.1)],.04,dirty), box(-.07,.07,.265,.3,.5,1.12,dirty,.01)]
                for p in parts: p.parent=e
                e.location=(x,y,.3); e.rotation_euler=(a,b,.7)
            chair(1.35,-2.9,rad(-10),rad(78))
        sh=mat('8d877a' if st==0 else 'bdb6a8',.98)
        def sheet(cx,cy,rx,ry,h,seed):
            def fn(u,v):
                a=u*2*pi; k=1+.2*sin(a*7+seed)*v*v+.1*sin(a*13+seed)*v+.06*sin(a*23)*v
                if v<.45: rr=v/.45; z=h-.12*rr**3
                else: rr=1+(v-.45)*.45; z=(h-.12)*(1-(v-.45)/.55)**.8
                return (cx+rx*rr*cos(a)*k,cy+ry*rr*sin(a)*k,max(.005,z+.05*sin(a*5+v*9+seed)+.035*sin(a*11-v*14)*sin(v*pi)))
            cloth(fn,80,24,sh,.01)
        if st>=1: sheet(-1.75,-1.9,.55,.45,.85,1); sheet(1.8,-1.4,.3,.3,1.05,4)
        else: sheet(-1.7,-2.3,.5,.4,.7,2)
    if st in (1,2,3,4):
        # restoration materials waiting
        if st<=2:
            for k in range(3): box(1.45-.02*k,2.15,-2.7,-2.42,k*.09,k*.09+.075,wood(False,'x'),.012,(0,0,.12*k))
        lathe([(0,0),(.17,0),(.2,.3),(.19,.31),(0,.29)],(1.25 if st>2 else 1.3,-2.0,0),mat('6a7078',.35,.9),24)

def salon(st):
    w,h=int(1080*A.res),int(1920*A.res)
    for p,f in ((TEX+'/damask.png',tex_damask),(TEX+'/rug.png',tex_rug),(TEX+'/sky.png',tex_sky)):
        if not os.path.exists(p): f(p)
    s,bg=scene(w,h,A.samples)
    camera((0,-11.0,2.55),36,-.05)
    bg.inputs[0].default_value=lin(('7f91a8','8d93a6','9a8d94','6a4a44','6a4a44','6a4a44')[st]); bg.inputs[1].default_value=(.45,.45,.4,.3,.3,.33)[st]
    # view outside
    sm=imgmat(TEX+'/sky.png',emit=(.5,.62,1.0,.95,.95,1.0)[st],name='skym')
    mesh([(-6,2.2,-1.2),(6,2.2,-1.2),(6,2.2,8.3),(-6,2.2,8.3)],[(0,1,2,3)],sm,uvs=[(0,0),(1,0),(1,1),(0,1)])
    box(-6,6,.35,2.1,.2,.3,mat('1a2038',.8),0)
    floor(st); walls(st); windows(st); fireplace(st); chandelier(st); sconces(st)
    if st>=5: furnish(st)
    derelict_stuff(st)
    # lights
    sky=('a9c4e4','bcc8dc','ffae82','ffa878','ffa878','ffa878')[st]
    for sg in (-1,1): light('AREA',(sg*WX,.6,2.6),(95,70,85,55,55,55)[st],sky,1.2,(sg*WX*.3,-4,.4))
    # soft key from the front
    key=(('b8c6dc',75),('e8dcd2',120),('ffdcc0',125),('ffd2a4',95),('ffd2a4',85),('ffd8ae',110))[st]
    light('AREA',(-2.0,-8.0,4.4),key[1]*1.6,key[0],3.0,(0,-.8,1.4))
    light('AREA',(2.4,-6.0,2.6),key[1]*.55,key[0],2.0,(0,-1,1.2))
    if st==0: light('AREA',(.9,-1.6,5.9),60,'c8dcf8',.6,(-.2,-1.2,0))
    if st>=3:
        light('AREA',(0,-3.0,5.7),60,'ffc487',2.5,(0,-1.0,1.0))
        for sg in (-1,1): light('POINT',(sg*2.55,-2.9,3.4),14,'ffb670',.3)
    # something for the mirror to reflect
    box(-6,6,-13.4,-13.2,0,7,mat('8a4a48',.8,emit=.12 if st>=3 else 0),0)
    for x in (-3,-1,1,3): box(x-.62,x+.62,-13.2,-13.1,.9,4.9,mat('c9a06a',.6,emit=1.1 if st>=3 else .05),0)
    s.view_settings.exposure=(.5,.3,.3,.25,.28,.34)[st]
    render(OUT+'/room1_%d.png'%st)

# ================= exterior (map) =================
def yali_map():
    w,h=int(1080*A.res),int(1920*A.res)
    tex_sky(TEX+'/sky_map.png',1350,2400,.50,8)
    s,bg=scene(w,h,A.samples)
    camera((0,-30,5.0),50,-.07)
    bg.inputs[0].default_value=lin('57558a'); bg.inputs[1].default_value=.75
    # view: height at d=64 = 46; horizon at image centre
    sm=imgmat(TEX+'/sky_map.png',emit=1.0,name='skym')
    mesh([(-13,34,-18),(13,34,-18),(13,34,28),(-13,34,28)],[(0,1,2,3)],sm,uvs=[(0,0),(1,0),(1,1),(0,1)])
    water=mat('0e1b33',.09,name='water'); v=position(water,(1,2.6,1))
    bump(water,noisen(water,v,1.6,3,.55),.55,.14)
    mesh([(-40,-40,0),(40,-40,0),(40,33.9,0),(-40,33.9,0)],[(0,1,2,3)],water)
    # the yali, sits in the upper half, leaving the water below for the level path
    Y=8.0; g=gold(5)
    wallm=mat('b8735c',.7); trim=mat('f1e6d2',.55); roof=mat('33202a',.6); dk=wood(True,'z')
    glow=[mat('ffbf6a',.4,emit=e,ecol='ffb456',name='g%d'%i) for i,e in enumerate((1.4,2.3,3.3))]
    stone=mat('7c7480',.85)
    box(-5.2,5.2,Y-.6,Y+3,-.2,.55,stone,.06); box(-5.35,5.35,Y-.75,Y+3,.45,.62,trim,.05)
    r=random.Random(6)
    def win(x,z,ww,hh,y,arch=True):
        pts=[(x-ww,z),(x+ww,z)]+([(x+ww*cos(t),z+hh+ww*sin(t)) for t in [i*pi/12 for i in range(13)]] if arch else [(x+ww,z+hh),(x-ww,z+hh)])
        prism(pts,y-.02,y,glow[r.choice((0,1,1,2))])
        tube([(p[0],y-.06,p[1]) for p in pts],.05,trim,True,2)
        tube([(x,y-.05,z),(x,y-.05,z+hh+(ww if arch else 0))],.022,dk,res=1)
        for k in (.33,.66): tube([(x-ww,y-.05,z+hh*k),(x+ww,y-.05,z+hh*k)],.018,dk,res=1)
        box(x-ww-.07,x+ww+.07,y-.14,y,z-.1,z-.02,trim,.015)
    def block(x0,x1,y,z0,z1,nw,arch,ww=.24,hh=.9):
        box(x0,x1,y,Y+2.5,z0,z1,wallm,.03)
        for i in range(int((x1-x0)/.14)):
            xx=x0+.07+i*.14; box(xx-.008,xx+.008,y-.012,y,z0,z1,mat('9c5c4a',.75),0)
        step=(x1-x0)/nw
        for i in range(nw): win(x0+step*(i+.5),z0+.45,ww,hh,y-.015,arch)
        for x in [x0+step*i for i in range(nw+1)]: box(x-.07,x+.07,y-.09,y,z0,z1,trim,.025)
        box(x0-.1,x1+.1,y-.16,Y+2.6,z1-.12,z1+.08,trim,.03); box(x0-.06,x1+.06,y-.1,Y+2.5,z0,z0+.14,trim,.02)
    def hip(x0,x1,y0,y1,z,hh,over=.55):
        x0-=over;x1+=over;y0-=over;y1+=over
        vs=[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z),(x0+(x1-x0)*.24,(y0+y1)/2,z+hh),(x1-(x1-x0)*.24,(y0+y1)/2,z+hh)]
        mesh(vs,[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4),(0,3,2,1)],roof)
        box(x0,x1,y0,y1,z-.13,z+.02,trim,.02)
        for e in ((0,4),(1,5),(4,5)): tube([vs[e[0]],vs[e[1]]],.055,mat('4a303a',.5),res=2)
    block(-4.9,-1.9,Y,0.62,2.7,4,False,.22,1.05); block(1.9,4.9,Y,0.62,2.7,4,False,.22,1.05)
    block(-4.9,-1.9,Y+.1,2.7,4.9,4,True,.22,.95); block(1.9,4.9,Y+.1,2.7,4.9,4,True,.22,.95)
    block(-1.9,1.9,Y-.35,0.62,2.7,3,True,.34,1.0)
    block(-2.15,2.15,Y-1.0,2.95,5.55,5,True,.26,1.25)
    for x in (-1.85,-1.1,-.37,.37,1.1,1.85):
        tube([(x,Y-.35,2.2),(x,Y-.7,2.5),(x,Y-.98,2.95)],.07,dk)
    hip(-4.9,-1.9,Y+.1,Y+2.5,4.98,1.05); hip(1.9,4.9,Y+.1,Y+2.5,4.98,1.05); hip(-2.15,2.15,Y-1.0,Y+2.5,5.64,1.5,.7)
    box(-2.2,2.2,Y-1.25,Y-1.0,2.86,3.0,trim,.02)
    for i in range(-21,22):
        x=i*.1; tube([(x,Y-1.22,3.0),(x,Y-1.22,3.5)],.015,trim,res=1)
    tube([(-2.2,Y-1.22,3.52),(2.2,Y-1.22,3.52)],.035,g)
    for x in (-3.6,3.6): box(x-.14,x+.14,Y+.9,Y+1.2,5.4,6.4,mat('8a4c3c',.8),.02)
    # jetty with lamps
    box(-1.1,1.1,Y-1.9,Y-.6,.12,.3,wood(False,'x'),.02)
    for x in (-1.0,0,1.0): tube([(x,Y-1.85,-.3),(x,Y-1.85,.2)],.08,dk)
    for x in (-4.95,-1.05,1.05,4.95):
        tube([(x,Y-.72 if abs(x)>2 else Y-1.8,.3),(x,Y-.72 if abs(x)>2 else Y-1.8,1.25)],.03,mat('1a1a22',.4,1))
        p=(x,Y-.72 if abs(x)>2 else Y-1.8,1.38); ball(p,.11,glow[2]); light('POINT',(p[0],p[1]-.2,p[2]),25,'ffb060',.1)
    # trees: cypresses and pines on both sides
    def cypress(x,y,hh):
        lathe([(0.01,0),(.3*hh/4,.3),(.42*hh/4,hh*.3),(.33*hh/4,hh*.62),(.14*hh/4,hh*.86),(0,hh)],(x,y,.3),mat('10281f',.9),28,1,
              lambda t,i:1+.13*sin(t*7+i*2.1)+.07*sin(t*13+i*5))
    for x,y,hh in ((-5.55,8.6,5.2),(-6.2,9.5,4.2),(5.6,8.8,5.7),(6.3,9.8,4.0),(-5.0,11,5.5),(4.6,11,6.2)): cypress(x,y,hh)
    for k in range(90):
        x=r.choice((-1,1))*r.uniform(5.0,9); ball((x,r.uniform(9.5,13),r.uniform(.4,1.7)),r.uniform(.35,.8),mat('15301f',.95),sub=3)
    box(-12,-5.2,Y+.5,Y+6,-.2,.45,stone,.05); box(5.2,12,Y+.5,Y+6,-.2,.45,stone,.05)
    # rowing boat (kayik) near the jetty
    def hull(cx,cy,L,a):
        vs=[];fs=[];n=24
        for i in range(n+1):
            t=i/n*2-1; wd=.3*(1-t*t)**.7+.004; z=.1+.28*abs(t)**3
            for x,zz in ((t*L/2,z+.16),(t*L/2,z)):
                pass
            for k in range(7):
                b=pi*k/6; vs.append((cx+t*L/2*cos(a)-wd*cos(b)*sin(a), cy+t*L/2*sin(a)+wd*cos(b)*cos(a), z+.2-.26*sin(b)))
        for i in range(n):
            for k in range(6): q=i*7+k; fs.append((q,q+1,q+8,q+7))
        mesh(vs,fs,wood(False,'x'),True)
        for k in (0,6): tube([vs[i*7+k] for i in range(n+1)],.03,g)
    hull(2.6,5.4,2.6,.18)
    light('SUN',(0,0,10),1.2,'ff9a70',rad(4),(6,8,4))
    light('AREA',(-8,-4,7),900,'8fa4e8',6,(0,8,2))
    light('AREA',(0,4.0,1.0),90,'ffb060',5,(0,8,2.5))
    render(OUT+'/map.png')

# ================= post =================
def load(p): return np.asarray(Image.open(p).convert('RGB').resize((1080,1920),Image.LANCZOS),np.float32)/255
def bloom(a,th,strength,radius):
    im=Image.fromarray((np.clip((a-th)/(1-th),0,1)*255).astype(np.uint8)).resize((270,480))
    out=0
    for r,k in ((radius/3,.5),(radius,.5)):
        out=out+np.asarray(im.filter(ImageFilter.GaussianBlur(r)).resize((1080,1920),Image.BILINEAR),np.float32)/255*k
    return 1-(1-a)*(1-np.clip(out*strength,0,1))
def overlay_light(a,draw,color,blur,strength):
    m=Image.new('L',(270,480),0); draw(ImageDraw.Draw(m))
    m=np.asarray(m.filter(ImageFilter.GaussianBlur(blur)).resize((1080,1920),Image.BILINEAR),np.float32)[...,None]/255*strength
    return 1-(1-a)*(1-m*np.array(color,np.float32)/255)
def vignette(a,k=.35):
    y,x=np.mgrid[0:1920,0:1080].astype(np.float32); x=(x-540)/540; y=(y-960)/960
    v=1-k*np.clip((x*x*.55+y*y*.8)-.25,0,1)
    return a*v[...,None]
def save(a,name,maxkb=218):
    im=Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8))
    im=im.filter(ImageFilter.UnsharpMask(1.6,45,2))
    for q in (84,81,78,74,70,66,62):
        im.save(os.path.join(IMG,name),'WEBP',quality=q,method=6)
        if os.path.getsize(os.path.join(IMG,name))<maxkb*1024: break
    print(name,q,os.path.getsize(os.path.join(IMG,name))//1024,'KB')

def post():
    os.makedirs(IMG,exist_ok=True)
    for st in range(6):
        p=OUT+'/room1_%d.png'%st
        if not os.path.exists(p): continue
        a=load(p)
        # light shafts through the windows
        def shafts(d):
            for x0,x1,dx in ((30,85,35),(185,240,-35)):
                d.polygon([(x0,130),(x1,130),(x1+dx+18,390),(x0+dx-18,390)],fill=255)
        a=overlay_light(a,shafts,((150,185,230),(190,195,220),(255,180,130),(255,185,130),(255,185,130),(255,190,130))[st],9,(.17,.09,.12,.06,.06,.08)[st])
        a=bloom(a,.72,(.25,.3,.45,.75,.8,.85)[st],10)
        g=a.mean(2,keepdims=True)
        sat=(.55,.9,1.0,1.05,1.08,1.14)[st]; a=g+(a-g)*sat
        a=a*np.array(((.90,.98,1.08),(.97,.99,1.02),(1.0,.99,1.0),(1.0,1.0,.99),(.99,1.0,.99),(1.0,1.01,.99))[st],np.float32)
        if st==0:
            r=np.random.default_rng(2)
            def motes(d):
                for _ in range(260):
                    x=r.integers(20,250); y=r.integers(100,400); d.point((x,y),fill=int(r.integers(80,255)))
            a=overlay_light(a,motes,(225,230,240),.6,.55)
            a=a*.93+.018
        a=vignette(a,(.55,.45,.4,.38,.36,.34)[st])
        save(a,'room1_%d.webp'%st)
    if os.path.exists(OUT+'/room1_5.png'):
        im=Image.open(os.path.join(IMG,'room1_5.webp')).convert('RGB')
        b=im.crop((60,110,1020,1817)).resize((270,480),Image.LANCZOS).filter(ImageFilter.GaussianBlur(4.2)).resize((1080,1920),Image.BICUBIC)
        a=np.asarray(b,np.float32)/255
        g=a.mean(2,keepdims=True); a=g+(a-g)*.55
        navy=np.array(rgb('0e1b33'),np.float32)/255
        a=navy*.66+a*.34
        a=vignette(a,.45)
        a=a+(np.random.default_rng(1).random((1920,1080,1),dtype=np.float32)-.5)*.008
        save(a,'bg_board.webp',120)
    if os.path.exists(OUT+'/map.png'):
        a=load(OUT+'/map.png'); a=bloom(a,.66,.75,11)
        a=vignette(a,.4); save(a,'bg_map.webp')
    plate()

def plate():
    """brushed-gold rim, navy enamel field, fine inner lines; drawn at 2x with a height-field bevel"""
    W,H=2000,840
    def shape(inset):
        m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
        x0,y0,x1,y1=30+inset,70+inset,W-30-inset,H-70-inset; R=max(20,120-inset*.5)
        d.rectangle([x0,y0,x1,y1],fill=255)
        for cx,cy in ((x0,y0),(x1,y0),(x0,y1),(x1,y1)): d.ellipse([cx-R,cy-R,cx+R,cy+R],fill=0)
        for cy,sg in ((y0,-1),(y1,1)):
            rr=max(5,62-inset*.62)
            d.ellipse([W/2-rr*2.6,cy-rr,W/2+rr*2.6,cy+rr],fill=255)
        return m
    def mk(m,blur): return np.asarray(m.filter(ImageFilter.GaussianBlur(blur)),np.float32)/255
    outer=shape(0); inner=shape(46)
    o=mk(outer,1); i=mk(inner,1)
    height=mk(outer,11)-.85*mk(inner,7)
    gy,gx=np.gradient(height)
    lit=np.clip((-gy*.9-gx*.45)*22,-1,1)
    r=np.random.default_rng(3)
    brush=np.asarray(Image.fromarray(r.integers(0,256,(H,W//60)).astype(np.uint8)).resize((W,H),Image.BICUBIC),np.float32)/255-.5
    yy=np.linspace(0,1,H,dtype=np.float32)[:,None]; xx=np.linspace(0,1,W,dtype=np.float32)[None,:]
    def col(h): return np.array(rgb(h),np.float32)/255
    t=np.clip(.5+.32*np.sin(xx*7+yy*4)+.4*lit+brush*.28,0,1)[...,None]
    gold=np.where(t<.5,col('7a5620')+(col('c9a24b')-col('7a5620'))*t*2,col('c9a24b')+(col('fbe7ae')-col('c9a24b'))*(t*2-1))
    d2=((xx-.5)**2*1.3+(yy-.38)**2*2.2)[...,None]
    navy=col('1d3360')+(col('0a1328')-col('1d3360'))*np.clip(d2*2.2,0,1)
    sh=np.clip(mk(inner,3)-mk(ImageChops.offset(shape(70),0,22),22),0,1)[...,None]
    navy=navy*(1-sh*.55)
    navy=navy+(np.clip(1-((yy-.2)*4.2)**2,0,1)*.07)[...,None]
    navy=navy+(r.random((H,W,1),dtype=np.float32)-.5)*.012
    img=gold*(1-i[...,None])+navy*i[...,None]
    for inset,wd,a in ((78,7,1.0),(100,3,.75),(8,3,.5)):
        line=np.clip(mk(shape(inset),.8)-mk(shape(inset+wd),.8),0,1)[...,None]*a
        img=img*(1-line)+col('e8c97e')*line*(1 if inset>40 else .8)
    im=Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).convert('RGBA')
    d=ImageDraw.Draw(im)
    for cx in (175,W-175):
        cy=H//2
        for k,(s,c) in enumerate(((30,'e8c97e'),(18,'16294a'),(9,'fbe7ae'))):
            d.polygon([(cx-s,cy),(cx,cy-s*1.6),(cx+s,cy),(cx,cy+s*1.6)],fill=rgb(c))
    im.putalpha(Image.fromarray((o*255).astype(np.uint8)))
    out=Image.new('RGBA',(W,H),(0,0,0,0))
    shd=Image.new('RGBA',(W,H),(0,0,0,0)); shd.putalpha(ImageChops.offset(outer,0,22).filter(ImageFilter.GaussianBlur(20)).point(lambda v:int(v*.5)))
    out.alpha_composite(shd); out.alpha_composite(im)
    out.resize((1000,420),Image.LANCZOS).save(os.path.join(IMG,'logo_plate.webp'),'WEBP',quality=92,method=6)

if A.what=='post': post()
elif A.what=='plate': os.makedirs(IMG,exist_ok=True); plate()
elif A.what=='map': yali_map()
else: salon(int(A.what[-1]))
