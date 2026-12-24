"""Yuzbasi Salih (and Cavus Muaz). All geometry is generated here (SDF -> surface nets); no external assets.
usage: python characters.py --pose idle|happy|worry|head [--res 1] [--samples 128] [--out DIR] [--face]"""
import bpy, math, random, argparse, os, sys
from math import sin, cos, pi, radians as rad
from mathutils import Vector as V, noise
from bpy_extras.object_utils import world_to_camera_view
import numpy as np

ap=argparse.ArgumentParser()
ap.add_argument('--pose',default='idle'); ap.add_argument('--res',type=float,default=1.0)
ap.add_argument('--samples',type=int,default=128); ap.add_argument('--out',default=None); ap.add_argument('--face',action='store_true'); ap.add_argument('--who',default='salih')
A=ap.parse_args()
OUT=A.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','app','src','main','assets','img')
F=np.float32
MU=A.who=='muaz'

# ---------- SDF ----------
def norm(a): return np.sqrt((a*a).sum(-1))
def ell(P,c,r):
    q=(P-np.array(c,F))/np.array(r,F); k0=norm(q); k1=norm(q/np.array(r,F))
    return k0*(k0-1)/np.maximum(k1,1e-6)
def sph(P,c,r): return norm(P-np.array(c,F))-r
def cap(P,a,b,ra,rb=None):
    rb=ra if rb is None else rb; a=np.array(a,F); b=np.array(b,F); ab=b-a; pa=P-a
    t=np.clip((pa@ab)/(ab@ab),0,1); return norm(pa-t[...,None]*ab)-(ra+(rb-ra)*t)
def su(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def ssub(a,b,k): return -su(-a,b,k)          # a minus b
def chain(P,pts,rads,k=.02):
    d=None
    for i in range(len(pts)-1):
        c=cap(P,pts[i],pts[i+1],rads[i],rads[i+1]); d=c if d is None else su(d,c,k)
    return d

def surface_nets(D,origin,h):
    nx,ny,nz=D.shape; ins=D<0
    cnt=np.zeros((nx-1,ny-1,nz-1),np.int16); acc=np.zeros((nx-1,ny-1,nz-1,3),F)
    cross=[]
    for ax in range(3):
        s0=[slice(None)]*3; s1=[slice(None)]*3; s0[ax]=slice(0,-1); s1[ax]=slice(1,None)
        a=D[tuple(s0)]; b=D[tuple(s1)]; m=(a<0)!=(b<0)
        idx=np.argwhere(m); t=a[m]/(a[m]-b[m]); p=idx.astype(F); p[:,ax]+=t
        cross.append((ax,idx,ins[tuple(s0)][m]))
        o1,o2=[i for i in range(3) if i!=ax]
        for d1 in (0,-1):
            for d2 in (0,-1):
                c=idx.copy(); c[:,o1]+=d1; c[:,o2]+=d2
                ok=(c>=0).all(1)&(c<np.array(cnt.shape)).all(1)
                t_=tuple(c[ok].T); np.add.at(cnt,t_,1); np.add.at(acc,t_,p[ok])
    used=cnt>0; vid=np.full(cnt.shape,-1,np.int64); vid[used]=np.arange(used.sum())
    verts=acc[used]/cnt[used][:,None]*h+np.array(origin,F)
    quads=[]
    for ax,idx,flip in cross:
        o1,o2=(ax+1)%3,(ax+2)%3
        ok=(idx[:,o1]>0)&(idx[:,o2]>0)&(idx[:,o1]<cnt.shape[o1])&(idx[:,o2]<cnt.shape[o2])
        idx=idx[ok]; flip=flip[ok]; q=[]
        for d1,d2 in ((-1,-1),(0,-1),(0,0),(-1,0)):
            c=idx.copy(); c[:,o1]+=d1; c[:,o2]+=d2; q.append(vid[tuple(c.T)])
        q=np.stack(q,1); q[~flip]=q[~flip][:,::-1]; quads.append(q)
    return verts,np.concatenate(quads)

def sdf_mesh(fn,lo,hi,h,m,colfn=None,smooth_it=2,name='s'):
    ax=[np.arange(lo[i],hi[i]+h,h,dtype=F) for i in range(3)]
    D=np.empty((len(ax[0]),len(ax[1]),len(ax[2])),F)
    for k0 in range(0,len(ax[0]),24):
        P=np.stack(np.meshgrid(ax[0][k0:k0+24],ax[1],ax[2],indexing='ij'),-1).astype(F)
        D[k0:k0+24]=fn(P)
    v,q=surface_nets(D,lo,h)
    me=bpy.data.meshes.new(name); me.from_pydata(v.tolist(),[],q.tolist()); me.update()
    for p in me.polygons: p.use_smooth=True
    if colfn:
        c=colfn(v)
        if isinstance(c,tuple):
            c,ro=c
            a2=me.attributes.new('rough','FLOAT','POINT'); a2.data.foreach_set('value',ro.astype(F))
        at=me.color_attributes.new('col','FLOAT_COLOR','POINT')
        at.data.foreach_set('color',np.concatenate([c,np.ones((len(c),1))],1).astype(F).ravel())
    o=link(bpy.data.objects.new(name,me)); me.materials.append(m)
    if smooth_it:
        s=o.modifiers.new('sm','SMOOTH'); s.iterations=smooth_it; s.factor=.5
    return o

# ---------- blender ----------
def srgb2lin(c): c=np.asarray(c,F); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def lin3(h): return srgb2lin(np.array([int(h[i:i+2],16)/255 for i in (0,2,4)]))
def lin(h): return tuple(float(x) for x in lin3(h))+(1,)
def link(o): bpy.context.scene.collection.objects.link(o); return o
_M={}
def mat(name,col,rough=.5,metal=0,coat=0,sheen=0,sss=0,emit=0,spec=.5,attr=False,weave=0):
    if name in _M: return _M[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=lin(col); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal
    I['Coat Weight'].default_value=coat; I['Specular IOR Level'].default_value=spec
    if sheen: I['Sheen Weight'].default_value=sheen; I['Sheen Tint'].default_value=lin(col); I['Sheen Roughness'].default_value=.4
    if sss:
        I['Subsurface Weight'].default_value=1; I['Subsurface Scale'].default_value=sss; I['Subsurface Radius'].default_value=(1,.5,.3)
    if emit: I['Emission Color'].default_value=lin(col); I['Emission Strength'].default_value=emit
    if attr:
        a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='col'; nt.links.new(a.outputs['Color'],I['Base Color'])
    if weave:
        g=nt.nodes.new('ShaderNodeNewGeometry'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=weave
        nt.links.new(g.outputs['Position'],n.inputs['Vector'])
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25; bp.inputs['Distance'].default_value=.008
        nt.links.new(n.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs[0],I['Normal'])
    _M[name]=m; return m
def rough_attr(m):
    nt=m.node_tree; a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='rough'
    nt.links.new(a.outputs['Fac'],nt.nodes['Principled BSDF'].inputs['Roughness']); return m
def curves(strands,m,res=1,name='c'):
    """strands: list of (points, radii)"""
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=1; cu.bevel_resolution=res; cu.use_fill_caps=True
    for pts,r in strands:
        s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
        for i,p in enumerate(pts):
            s.points[i].co=(p[0],p[1],p[2],1); s.points[i].radius=r[i] if hasattr(r,'__len__') else r
    o=link(bpy.data.objects.new(name,cu)); cu.materials.append(m); return o
def smoothpath(pts,n=8):
    P=[V(p) for p in pts]; P=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; out=[]
    for i in range(1,len(P)-2):
        a,b,c,d=P[i-1:i+3]
        for k in range(n):
            t=k/n; out.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    out.append(P[-2]); return out


# ---------- head (local units: chin bottom z=0, crown z=1) ----------
EX,EY,EZ,ER=.134,-.261,.488,.082
MZ=.188                                   # mouth line
if MU: EX,ER=.135,.077
else: ER=.074
def mouth_par(pose):
    if MU: return {'idle':(.058,0.0,1.14),'happy':(.056,.040,1.20),'worry':(-.004,.009,.88)}[pose]
    return {'idle':(.047,0.0,1.08),'happy':(.054,.036,1.24),'worry':(-.012,0.0,.93)}[pose]   # corner lift, opening, width
def lid_h(pose):
    if MU: return {'idle':(.0325,.0185),'happy':(.0250,.0140),'worry':(.0335,.0230)}[pose]
    return {'idle':(.0295,.0170),'happy':(.0232,.0140),'worry':(.0290,.0200)}[pose]
def aperture(dx,dz,pose):
    w=.071; x=np.clip(dx/w,-1,1); dz=dz-dx*.10
    hu,hl=lid_h(pose); base=1-x*x
    return np.minimum(np.minimum(hu*base**.75-dz, dz+hl*base), w-np.abs(dx))

def lower(P,opn):
    """lofted lower face: clean jawline, square chin, jaw angle below the ear"""
    x,y,z=np.abs(P[...,0]),P[...,1],P[...,2]
    zz=z+opn*np.clip((.22-z)/.2,0,1)
    W=np.interp(zz,[-.05,.02,.07,.13,.18,.27,.37,.47],[.095,.140,.188,.243,.266,.280,.290,.295]).astype(F)
    Fr=np.interp(zz,[-.05,.02,.06,.11,.18,.27,.36,.47],[.300,.335,.355,.343,.345,.350,.345,.340]).astype(F)
    n=2.35
    k=((x/W)**n+(np.abs(y)/np.where(y<0,Fr,.16).astype(F))**n)**(1/n)
    if MU:
        n=2.05; W=W*np.interp(zz,[-.05,.05,.15,.25,.47],[1.10,1.14,1.12,1.07,1.0]).astype(F)
        k=((x/W)**n+(np.abs(y)/np.where(y<0,Fr,.16).astype(F))**n)**(1/n)
    else:
        n=2.2; W=W*np.interp(zz,[-.05,.05,.18,.30,.47],[.90,.91,.93,.96,.98]).astype(F)
        k=((x/W)**n+(np.abs(y)/np.where(y<0,Fr,.16).astype(F))**n)**(1/n)
    d=(k-1)*np.minimum(W,Fr)*.9
    zb=(np.interp(y,[-.36,-.30,-.20,-.08,.02,.10],[.022,.012,.040,.100,.175,.23])-opn).astype(F)
    zb=zb+np.clip(x-.10,0,1)*.12
    d=-su(-d,-(zb-z).astype(F),.045)
    return -su(-d,-(z-.46),.05)

def head_fn(pose):
    lift,opn,wm=mouth_par(pose)
    def fn(P):
        M=P.copy(); M[...,0]=np.abs(M[...,0])
        d=ell(P,(0,.04,.62),(.332,.388,.39))
        d=su(d,ell(P,(0,-.085,.42),(.282,.272,.31)),.10)
        d=su(d,lower(P,opn),.07)
        d=su(d,ell(M,(.180,-.195,.405),(.095,.100,.062)),.075)                       # cheekbone
        if pose=='happy': d=su(d,ell(M,(.150,-.262,.345),(.066,.056,.046)),.055)
        if pose=='idle': d=su(d,ell(M,(.150,-.256,.345),(.060,.050,.042)),.055)
        if MU: d=su(d,ell(M,(.155,-.218,.285),(.105,.100,.095)),.11)
        d=su(d,ell(P,(0,-.270,MZ-opn*.4),(.115,.082,.085)),.05)                     # muzzle
        d=su(d,ell(M,(.040,-.306,.070-opn),(.064,.048,.048)),.035)                  # chin
        d=su(d,chain(M,[(.0,-.338,.566),(.105,-.342,.578),(.215,-.288,.570)],[.027,.037,.026],.03),.055)
        d=ssub(d,ell(M,(EX,-.388,EZ+.002),(.100,.068,.063)),.045)
        q=M-np.array((EX,EY,EZ),F); r=norm(q)
        lid=np.maximum(np.abs(r-(ER+.0085))-.0092, q[...,1]+.012)
        lid=np.maximum(lid,aperture(q[...,0],q[...,2],pose))
        lid=np.maximum(lid,ell(q,(0,-.03,.002),(.097,.090,.068)))
        d=su(d,lid,.024)
        d=ssub(d,np.maximum(np.maximum(-aperture(q[...,0],q[...,2],pose),q[...,1]),r-.12),.004)
        d=np.maximum(d,-(r-ER*.985))
        # nose
        if MU:                                                                     # short, round, upturned
            n=chain(P,[(0,-.335,.505),(0,-.368,.435),(0,-.400,.365)],[.017,.020,.026],.02)
            n=su(n,sph(P,(0,-.404,.352),.040),.02)
            n=su(n,ell(M,(.045,-.370,.335),(.032,.030,.026)),.018)
        else:
            n=chain(P,[(0,-.340,.530),(0,-.381,.435),(0,-.420,.338)],[.018,.022,.025],.015)
            n=su(n,sph(P,(0,-.406,.327),.031),.02)
            n=su(n,ell(M,(.037,-.367,.313),(.029,.030,.023)),.018)
        d=su(d,n,.030)
        d=ssub(d,ell(M,(.022,-.388,.291),(.014,.022,.0085)),.008)
        # mouth
        M2=M.copy(); M2[...,0]=M[...,0]/wm; P2=P.copy(); P2[...,0]=P[...,0]/wm
        up=chain(M2,[(0,-.352,MZ+.017+opn*.25),(.026,-.351,MZ+.020+opn*.22),(.060,-.336,MZ+.010+lift*.5),(.098,-.309,MZ+lift)],[.0100,.0112,.0075,.003],.008)
        lo=chain(M2,[(0,-.342,MZ-.019-opn),(.036,-.337,MZ-.016-opn*.85),(.072,-.320,MZ-.006+lift*.5-opn*.35),(.098,-.309,MZ+lift)],[.0165,.0150,.0075,.003],.012)
        line=chain(M2,[(0,-.364,MZ-opn*.3),(.048,-.351,MZ+lift*.25-opn*.28),(.100,-.318,MZ+lift)],[.0055,.0047,.0032],.004)
        d=ssub(d,line,.0085)
        if opn: d=ssub(d,ell(P2,(0,-.33,MZ-opn*.38),(.078,.085,.006+opn*.50)),.008)
        lips=su(up,lo,.004)
        if opn: lips=ssub(lips,ell(P2,(0,-.345,MZ-opn*.38),(.084,.095,opn*.50)),.006)
        d=su(d,lips,.014)
        d=ssub(d,cap(P,(0,-.375,.262),(0,-.368,.215),.006,.009),.014)                 # philtrum
        # ears
        d=su(d,ell(M,(.324,.052,.425),(.028,.060,.096)),.016)
        d=ssub(d,ell(M,(.353,.038,.430),(.019,.030,.056)),.012)
        d=su(d,sph(M,(.309,-.012,.405),.018),.012)
        # neck: thick, with sternocleidomastoid and a hint of Adam's apple
        d=su(d,chain(P,[(0,.050,.27),(0,.050,.0),(0,.070,-.27)],[.146,.148,.156] if MU else [.140,.144,.152],.05),.045)
        d=su(d,chain(M,[(.175,.07,.27),(.085,-.045,-.05),(.033,-.060,-.24)],[.038,.040,.028],.03),.045)
        d=su(d,ell(P,(0,-.112,-.035),(.026,.030,.040)),.030)
        return d
    return fn

def g3(v,c,s):
    d=(np.abs(v[:,0])-c[0])**2/s[0]**2+(v[:,1]-c[1])**2/s[1]**2+(v[:,2]-c[2])**2/s[2]**2
    return np.exp(-d)
def sstep(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def skin_col(pose):
    lift,opn,wm=mouth_par(pose)
    def f(v):
        n=len(v); c=np.tile(lin3('c68a62' if MU else 'c58a64'),(n,1)); rough=np.full(n,.50,F)
        def paint(w,col):
            nonlocal c; w=np.clip(w,0,1)[:,None]; c=c*(1-w)+lin3(col)*w
        ax=np.abs(v[:,0]); y=v[:,1]; z=v[:,2]
        paint(g3(v,(.19,-.26,.37),(.09,.11,.065))*.28,'c4705c')
        paint(g3(v,(0,-.42,.325),(.045,.05,.038))*.35,'c0705a')
        paint(g3(v,(.34,.05,.43),(.05,.08,.1))*.55,'bb6a54')
        paint(g3(v,(0,-.33,.72),(.2,.2,.13))*.4,'d9a47e')
        paint(g3(v,(EX,-.34,EZ+.01),(.085,.08,.05))*.22,'8e5a48')
        rough-=.12*g3(v,(0,-.42,.38),(.024,.06,.08))+.05*g3(v,(0,-.34,.70),(.14,.16,.1))
        q=np.stack([ax-EX,y-EY,z-EZ],1); r=np.linalg.norm(q,axis=1)
        ap_=aperture(q[:,0],q[:,2],pose); front=(q[:,1]<-.02)&(r<ER+.032); up=q[:,2]-q[:,0]*.10>0
        paint(front*np.exp(-((ap_+.018)/.018)**2)*up*.35,'8a5038')
        paint(front*np.exp(-((ap_+.027)/.0045)**2)*up*.6,'6e3a28')
        paint(front*np.clip(1+ap_/.0085,0,1)*(ap_<.004)*up*.95,'1e0f09')
        paint(front*np.clip(1+ap_/.006,0,1)*(~up)*.35,'6e3e30')
        browz=np.interp(ax,[.04,.11,.17,.24],[.562,.580,.585,.562])+(.006 if MU else 0)
        paint(sstep(.026,.006,np.abs(z-browz))*sstep(.03,.06,ax)*sstep(.255,.22,ax)*(y<-.22)*.45,'6e4430')
        # lips: natural, barely darker than skin
        axm=ax/wm; x=np.clip(axm/.100,0,1)
        top=MZ+.031+opn*.25*(1-x*x)+lift*x*x-.031*x**2.2-.004*np.exp(-(axm/.012)**2)
        bot=MZ-.036-opn*(1-x*x)+lift*x*x+.036*x**2.4
        inside=np.minimum(np.minimum(top-z,z-bot),.100-axm)
        lip=np.clip(inside/.008+.4,0,1)*(y<-.29)
        mid=MZ-opn*.32+lift*x*x*.8
        paint(lip*.90,'aa5a50'); paint(lip*(z>mid)*.38,'8a4040')
        rough=rough*(1-lip)+.40*lip
        paint(lip*np.exp(-((z-mid)/.0046)**2)*.85,'5a241e')
        if opn: paint((np.abs(z-mid)<opn*.52+.004)*(axm<.080)*(y<-.22)*(y>-.352)*.95,'3a1012')
        # soft painted shading: under brows, beside the nose, under nose and lower lip
        paint(g3(v,(EX-.01,-.33,EZ+.045),(.085,.08,.022))*.30,'7a4232')
        paint(g3(v,(.040,-.37,.40),(.016,.07,.085))*.28,'8a4a36')
        paint(g3(v,(0,-.385,.278),(.040,.04,.014))*.42,'7a3a2a')
        paint(g3(v,(0,-.345,MZ-.050-opn),(.050,.05,.012))*.38,'7a4030')
        paint(g3(v,(0,-.42,.45),(.012,.07,.09))*.28,'e8b48e')
        fr=np.array([noise.noise(V((float(p[0]),float(p[1]),float(p[2])))*110) for p in v],F)
        paint(np.clip((fr-.38)*4,0,1)*g3(v,(.10,-.34,.37),(.11,.11,.055))*(.42 if MU else .22),'8a5232')
        # stubble mask
        front_=sstep(.07,-.08,y)
        beard=sstep(.29,.21,z)*front_*sstep(-.20,-.02,z)
        side=sstep(.22,.27,ax)*sstep(.44,.36,z)*sstep(.14,.02,y)
        must=np.exp(-((z-.248)/.030)**2)*sstep(.115,.075,ax)*sstep(-.30,-.34,y)
        soul=np.exp(-((z-.128)/.022)**2)*np.exp(-(ax/.035)**2)*(y<-.3)
        under=sstep(-.02,.04,z)
        stub=np.clip(np.maximum.reduce([beard*(.55+.45*under),side*.5,must*.8,soul*.6]),0,1)*(1-lip)
        mott=np.array([noise.noise(V((float(p[0]),float(p[1]),float(p[2])))*24) for p in v],F)
        fine=np.array([noise.noise(V((float(p[0]),float(p[1]),float(p[2])))*75) for p in v],F)
        c=c*(1+mott[:,None]*.09+fine[:,None]*.055); rough=rough+mott*.06
        paint(g3(v,(.11,-.33,.40),(.07,.09,.045))*.16,'b8644e')
        # hairline shadow
        edge=hairline_z(v[:,0],v[:,1])+np.array([noise.noise(V((float(p[0]),float(p[1]),float(p[2])))*48) for p in v],F)*.010
        dense=.34+.58*sstep(.0,.30,z-edge)
        dense=np.maximum(dense,sstep(.80,.90,z)*.92)
        paint(sstep(edge-.028,edge+.065,z)*dense,'2a180d')
        return c,np.clip(rough,.2,.62),stub.astype(F)
    return f

def skin_mat(name,attr=True):
    """skin with SSS, pore bump, roughness variation and (attr) speckled stubble"""
    m=mat(name,'c68a62' if MU else 'c58a64',.48,sss=.036 if attr else .014,attr=attr,spec=.42); nt=m.node_tree; L=nt.links.new
    b=nt.nodes['Principled BSDF']; N=nt.nodes.new
    tc=N('ShaderNodeTexCoord')
    def tex(scale,detail=2):
        n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail
        L(tc.outputs['Object'],n.inputs['Vector']); return n.outputs['Fac']
    def mr(src,a,bb,c,d):
        n=N('ShaderNodeMapRange'); L(src,n.inputs[0]); n.inputs[1].default_value=a; n.inputs[2].default_value=bb
        n.inputs[3].default_value=c; n.inputs[4].default_value=d; return n.outputs[0]
    def mul(a,bb):
        n=N('ShaderNodeMath'); n.operation='MULTIPLY'; L(a,n.inputs[0])
        if isinstance(bb,float): n.inputs[1].default_value=bb
        else: L(bb,n.inputs[1])
        return n.outputs[0]
    def add(a,bb):
        n=N('ShaderNodeMath'); n.operation='ADD'; L(a,n.inputs[0]); L(bb,n.inputs[1]); return n.outputs[0]
    bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.32; bp.inputs['Distance'].default_value=.0065
    L(tex(85,3),bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    if attr:
        def at(nm):
            a=N('ShaderNodeAttribute'); a.attribute_name=nm; return a
        colsrc=at('col').outputs['Color']; stub=at('stub').outputs['Fac']
        def mix(fac,a,col):
            n=N('ShaderNodeMix'); n.data_type='RGBA'; L(fac,n.inputs[0]); L(a,n.inputs[6]); n.inputs[7].default_value=lin(col); return n.outputs[2]
        base=mix(mul(stub,.15),colsrc,'6a5450')                              # soft shadow
        base=mix(mul(mul(stub,mr(tex(130,1),.55,.67,0.0,1.0)),.22),base,'3a2a24')   # speckle
        L(base,b.inputs['Base Color'])
        L(add(at('rough').outputs['Fac'],mr(tex(60,2),.3,.7,-.07,.07)),b.inputs['Roughness'])
    else:
        L(mr(tex(60,2),.3,.7,.40,.56),b.inputs['Roughness'])
    return m

def eyeball(s,pose,look):
    n_u,n_v=96,96
    ctr=np.array((s*EX,EY,EZ),F)
    axis=np.array((-s*.010+look[0],-1,look[1]),F); axis/=np.linalg.norm(axis)
    r_=np.cross(axis,(0,0,1)); r_/=np.linalg.norm(r_); u_=np.cross(r_,axis)
    verts=[]; cols=[]; R_IRIS=.555
    white,dark,iris,limb,pup=lin3('d6cdc5'),lin3('8c6c62'),lin3('6e401c' if MU else '462410'),lin3('231208'),lin3('080403')
    for i in range(n_v+1):
        th=pi*(i/n_v)**1.35
        for j in range(n_u):
            ph=2*pi*j/n_u
            d=axis*cos(th)+(r_*cos(ph)+u_*sin(ph))*sin(th)
            p=ctr+d*ER*(1+.035*math.exp(-(th/.36)**2)); verts.append(p.tolist())
            a=th/R_IRIS
            if a<.42: c=pup
            elif a<1:
                t=(a-.42)/.58; st=.75+.5*noise.noise(V((cos(ph)*9,sin(ph)*9,a*2)))
                c=iris*st*(1.0+1.1*max(0,-sin(ph))*math.exp(-((t-.5)/.33)**2)*1.5)
                k=max(0,(t-.72)/.28); c=c*(1-k)+limb*k
            else:
                c=white.copy(); k=min(1,max(0,(th-.6)/.75)); c=c*(1-k)+dark*k
                c=c*(1-min(.45,max(0,d[2]-.12)*1.4))
            cols.append(c)
    fs=[(i*n_u+j,(i+1)*n_u+j,(i+1)*n_u+(j+1)%n_u,i*n_u+(j+1)%n_u) for i in range(n_v) for j in range(n_u)]
    me=bpy.data.meshes.new('eye'); me.from_pydata(verts,[],fs); me.update()
    for p in me.polygons: p.use_smooth=True
    at=me.color_attributes.new('col','FLOAT_COLOR','POINT')
    at.data.foreach_set('color',np.array([[*c,1] for c in cols],F).ravel())
    o=link(bpy.data.objects.new('eye',me)); me.materials.append(mat('eyem','ffffff',.06,attr=True,spec=.6))
    for dx,dz,rr in ((-.19,.17,.0072),(.15,-.16,.0034)):
        cl=axis*.955+r_*dx+u_*dz; cl/=np.linalg.norm(cl)
        bpy_sphere(ctr+cl*ER*1.045,rr,mat('glint','ffffff',.3,emit=2.4))

def bpy_sphere(c,r,m,sc=(1,1,1)):
    import bmesh
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=r); me=bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    o=link(bpy.data.objects.new('s',me)); o.location=[float(x) for x in c]; o.scale=sc; me.materials.append(m); return o

def brows_lids(pose):
    r_=random.Random(2)
    lash=mat('lash','1c0e08',.5); strands=[]
    for s in (-1,1):
        def rim(t):
            dx=(t*2-1)*.071; base=max(0,1-(dx/.071)**2)
            dz=lid_h(pose)[0]*base**.75+dx*.10; rr=ER+.0105
            return V((s*(EX+dx),EY-math.sqrt(max(1e-4,rr*rr-dx*dx-dz*dz)),EZ+dz))
        strands.append(([rim(i/24) for i in range(25)],[.0018+.0028*sin(pi*min(1,i/24*.9+.05)) for i in range(25)]))
        for i in range(22):
            t=.35+.65*i/21; p=rim(t); d=V((s*(t-.45)*.8,-.8,.35)).normalized()
            strands.append(([p,p+d*.014],[.0010,.0002]))
    curves(strands,lash)
    br=mat('brow','3a2313' if MU else '140b06',.55); strands=[]
    inner,mid,outer={'idle':(.560,.585,.570),'happy':(.569,.596,.580),'worry':(.601,.584,.556)}[pose]
    fn=head_fn(pose)
    ys=np.linspace(-.48,-.15,330,dtype=F)
    def surf(x,z):
        P=np.stack([np.full(330,x,F),ys,np.full(330,z,F)],1); return float(ys[int(np.argmax(fn(P)<0))])
    for s in (-1,1):
        zz=(inner,mid,outer)
        if pose=='idle' and s==1: zz=(inner+.002,mid+.008,outer+.004)         # one brow a touch raised
        if MU: zz=(zz[0]+.004,zz[1]-.001,zz[2]+.002)
        x0_=.062 if MU else .040
        path=smoothpath([(s*x0_,0,zz[0]),(s*.105,0,(zz[0]+zz[1])/2+.007),(s*.170,0,zz[1]+.006),(s*.238,0,zz[2]-.006)],14)
        for k in range(620):
            t=r_.random(); i=min(len(path)-2,int(t*(len(path)-1))); p=path[i]; tg=(path[i+1]-path[i]).normalized()
            wid=(.0215 if MU else .027)*(1-max(0,t-.45)*1.3)
            x=p.x+r_.uniform(-.004,.004); z=p.z+r_.gauss(0,.34)*wid
            up=(1-t*3) if t<.33 else 0
            d=V((tg.x*(1-up*.55),0,tg.z+up*.85-.2*(t>.5))).normalized()
            L=r_.uniform(.017,.036); x2,z2=x+d.x*L,z+d.z*L
            strands.append(([V((x,surf(x,z)-.0022,z)),V(((x+x2)/2,surf((x+x2)/2,(z+z2)/2)-.0042,(z+z2)/2)),V((x2,surf(x2,z2)-.0025,z2))],[.00095,.0007,.00012]))
    curves(strands,br)

def stubble_hairs(pose):
    """a few hundred tiny real hairs on chin/jaw so the silhouette is not bare"""
    fn=head_fn(pose); r=random.Random(7); strands=[]
    pts=[]
    for _ in range(900):
        x=r.uniform(-.24,.24); z=r.uniform(-.0,.16)
        pts.append((x,z))
    ys=np.linspace(-.42,.0,170,dtype=F)
    P=np.zeros((len(pts),170,3),F); P[...,0]=np.array([p[0] for p in pts],F)[:,None]; P[...,1]=ys[None,:]; P[...,2]=np.array([p[1] for p in pts],F)[:,None]
    D=fn(P)
    for i,(x,z) in enumerate(pts):
        j=int(np.argmax(D[i]<0))
        if j==0: continue
        y=float(ys[j])
        if abs(z-MZ)<.045 and abs(x)<.11: continue
        strands.append(([V((x,y+.001,z)),V((x+r.uniform(-.002,.002),y-.0045,z-.003))],[.00075,.0002]))
    curves(strands,mat('stubh','2e1c12',.5),res=0)

def teeth():
    """one rounded upper row, set just behind the upper lip"""
    m=mat('tooth','f1e9dc',.25,sss=.006,emit=.04)
    lift,opn,wm=mouth_par('happy')
    pts=[]; rr=[]
    for i in range(-14,15):
        x=i*.0064; u=abs(x)/.095
        pts.append(V((x,-.355+.042*u*u,MZ-.0015+lift*.70*u*u))); rr.append(.0150*(1-.55*u**3))
    curves([(pts,rr)],m,res=4)
    gap=mat('toothgap','c3b4a4',.6)
    for x in (-.050,-.034,-.017,0,.017,.034,.050):
        u=abs(x)/.095; y=-.355+.042*u*u; z=MZ-.0015+lift*.70*u*u
        curves([([V((x,y-.0146,z-.010)),V((x,y-.0142,z+.008))],.00042)],gap,res=1)

# ---------- hair ----------
CC=np.array((0,.04,.62))
def skull_r(d): return 1/np.linalg.norm(d/np.array((.332,.388,.39)))
def on_skull(d,off):
    d=np.array(d,float); d=d/np.linalg.norm(d); return CC+d*(skull_r(d)+off)
def hairline_z(x,y):
    """lowest z where hair grows: clean front line, sideburns, clear around the ears, tapered nape"""
    x=np.asarray(x,float); y=np.asarray(y,float); ax=np.abs(x)
    front=np.interp(ax,[0,.12,.20,.25,.29],[.840,.844,.836,.778,.70])
    side=np.interp(y,[-.24,-.17,-.125,-.095,-.055,-.035,.085,.13,.19,.30,.42],[.74,.66,.58,.43,.43,.565,.56,.40,.29,.25,.24])
    t=np.clip((ax-.23)/.06,0,1)
    z=np.where(y<-.10,front*(1-t)+side*t,np.where(ax>.23,side,np.interp(y,[-.1,.1,.2,.3],[.55,.45,.29,.24])))
    return z

PART=-.150
def hair(pose):
    r=random.Random(23 if MU else 11)
    cols=['4a2a12','5c3618','6e4420','b07c3c'] if MU else ['180d06','231309','321d0e','50301a']
    ms=[mat('hair%d'%i,c,.34 if i<3 else .28,coat=.08,spec=.4) for i,c in enumerate(cols)]
    def topness(x,y,z):
        return float(sstep(.81,.92,z-.05*max(0,y-.1))*sstep(.32,.25,abs(x)))
    def capfn(P):
        d=ell(P,(0,.04,.622),(.337,.393,.392))
        x=P[...,0]; y=P[...,1]; z=P[...,2]
        d=su(d,ell(P,(.02,-.10,.925),(.225,.235,.082 if MU else .068)),.09)
        d=np.maximum(d,(np.where(y<.08,.875,.80).astype(F))-z)
        d=np.maximum(d,(hairline_z(x,y).astype(F)+.022)-z)
        return d
    sdf_mesh(lambda P: capfn(P)+.006,(-.42,-.47,.6),(.42,.48,1.12),.0085,mat('haircap','2e1a0c' if MU else '120a05',.6),smooth_it=4)
    def surf(d):
        d=np.array(d,float); d/=np.linalg.norm(d); ts=np.linspace(.62,.24,190,dtype=F)
        v=capfn((CC[None,:]+d[None,:]*ts[:,None]).astype(F)); i=int(np.argmax(v<0))
        return CC+d*(float(ts[i]) if v[i]<0 else skull_r(d)),d
    def rand_dir():
        d=np.array((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))); return d/np.linalg.norm(d)
    def tangent(c,n):
        c=np.array(c,float); c=c-n*np.dot(c,n); return c/max(np.linalg.norm(c),1e-6)
    bk=[[] for _ in cols]
    # clipped sides and nape
    cnt=0
    while cnt<14000:
        d=rand_dir(); p=CC+d*(skull_r(d)+.001); h=float(p[2]-hairline_z(p[0],p[1]))
        if h<0 or p[2]<.24 or topness(*p)>.75: continue
        cnt+=1; g=min(1,h/.24); L=.012+.028*g+.014*topness(*p)
        t=tangent((0,.45,-.9),d)
        bk[cnt%2].append(([V(tuple(p)),V(tuple(p+t*L*.5+d*(.002+.004*g))),V(tuple(p+t*L+d*(.002+.007*g)))],[.00035+.0006*g,.0003+.0004*g,.0001]))
    # top: clumps that flow forward and a little to the side
    nl=0
    while nl<430:
        d=rand_dir()
        if d[2]<.3: continue
        p,n=surf(CC*0+d)
        if topness(*p)<.5 or p[2]<float(hairline_z(p[0],p[1])): continue
        nl+=1; x,y,z=p
        L=r.uniform(.10,.16)
        if MU: c=(.20+1.3*noise.noise(V((float(x)*11,float(y)*11,float(z)*11))),-.9,-.05); L*=r.uniform(.75,1.2)
        else:  c=(.60+.8*noise.noise(V((float(x)*11,float(y)*11,float(z)*11))),-.75,0.0); L*=r.uniform(.8,1.2)
        if y>.14: c=(c[0]*.3,.8,-.5)
        path=[p]; q=p.copy(); nn=n
        for k in range(1,6):
            q2=q+tangent(c,nn)*(L/5); base,nn=surf(q2-CC); q=base
            path.append(base+nn*(.004+(.020 if MU else .016)*r.uniform(.2,1.7)*sin(pi*min(1,k/5*.85+.05))))
        ci=(1,0,2,1,2,0,1)[nl%7]
        side=np.cross(path[2]-path[0],n); side/=max(np.linalg.norm(side),1e-6)
        for m in range(15):
            a=r.gauss(0,.0115); b=r.uniform(-.004,.007)
            pts=[V(tuple(pp+side*a*(1-.6*i/5)+n*b*(1-.3*i/5))) for i,pp in enumerate(path[:6-r.choice([0,0,1])])]
            M_=len(pts); rr=[.00105*min(1,.55+i*.5)*min(1,.15+(M_-1-i)*.4) for i in range(M_)]
            c_=ci if r.random()<.8 else r.randrange(3)
            if MU and r.random()<.55:                                   # sun-lit tips
                bk[c_].append((pts[:M_-1],rr[:M_-1])); bk[3].append((pts[M_-2:],rr[M_-2:]))
            else: bk[c_].append((pts,rr))
    # short fringe over the forehead: straight for Salih, uneven tufts for Muaz
    def onfront(x,z,off):
        q=1-(x/.337)**2-((z-.62)/.392)**2
        return V((x,.04-math.sqrt(max(.02,q))*.393-off,z))
    # irregular soft fringe: separate pointed tufts of different length
    nt_=17 if MU else 19
    for k in range(nt_*2):
        x0=-.245+.49*(k+r.uniform(-.4,.4))/(nt_*2-1)
        z0=.925+r.uniform(-.015,.02)-.6*max(0,abs(x0)-.17)
        low=(.775 if k%2==0 else .822)-.40*max(0,abs(x0)-.17)+r.uniform(-.018,.020)
        lean=(.050 if not MU else .012)+r.uniform(-.035,.035)
        for m in range(17):
            jx=r.gauss(0,.0095); jz=r.uniform(-.01,.012)
            pts=[onfront(x0+jx*(1-.85*t)+lean*t*t,z0+(low+jz*t-z0)*t,.034+.016*sin(pi*t*.8)-.010*t) for t in (0,.25,.5,.75,1.0)]
            rr=[.00095,.00095,.0008,.0005,.0001]; c_=(1,0,2)[(k+m//6)%3]
            if MU and r.random()<.55: bk[c_].append((pts[:4],rr[:4])); bk[3].append((pts[3:],rr[3:]))
            else: bk[c_].append((pts,rr))
    for i,b in enumerate(bk): curves(b,ms[i],res=0,name='hair%d'%i)

def head(pose):
    sm=skin_mat('skin')
    fn=skin_col(pose); extra={}
    def colfn(v):
        c,ro,st=fn(v); extra['stub']=st; return c,ro
    o=sdf_mesh(head_fn(pose),(-.4,-.47,-.46),(.4,.46,1.03),.0054,sm,colfn,smooth_it=3,name='head')
    a=o.data.attributes.new('stub','FLOAT','POINT'); a.data.foreach_set('value',extra['stub'])
    look={'idle':(-.075,.0),'happy':(-.075,.0),'worry':(-.07,.035)}[pose]
    if MU: look=(.085,{'idle':0,'happy':.02,'worry':.08}[pose])
    for s in (-1,1): eyeball(s,pose,look)
    brows_lids(pose)
    if pose=='happy': teeth()
    hair(pose)

# ---------- body (world units; head is 1.2x its local size) ----------
def torso_d(P,grow=0.0):
    M=P.copy(); M[...,0]=np.abs(M[...,0])
    d=ell(P,(0,.12,-1.02),(.72,.33,.55))
    d=su(d,chain(M,[(.10,.13,-.33),(.40,.13,-.52),(.80,.12,-.68)],[.15,.165,.19],.08),.17)    # trapezius to shoulder
    d=su(d,ell(M,(.28,-.025,-.90),(.35,.20,.28)),.17)                                            # pectorals
    d=su(d,ell(M,(.40,.13,-1.18),(.21,.20,.45)),.2)                                             # lats
    d=su(d,ell(P,(0,.10,-1.55),(.55,.29,.62)),.22)
    d=su(d,ell(P,(0,.10,-2.05),(.53,.29,.45)),.18)
    d=su(d,ell(P,(0,.11,-2.60),(.50,.31,.45)),.18)
    return d-grow
def creases(P,c,axis,freq,amp,rad2,seed=0.0):
    c=np.array(c,F); a=np.array(axis,F); a=a/np.linalg.norm(a); q=P-c
    t=q@a; o=q-t[...,None]*a
    ph=t*freq+np.sin((o[...,0]+o[...,1]*1.7+o[...,2]*.8)*11+seed)*1.8
    w=np.exp(-(q*q).sum(-1)/rad2)
    return amp*w*(np.abs(np.sin(ph*.5))**.55*2-1.25)
def wrinkle(P,f,amp,seed):
    x,y,z=P[...,0],P[...,1],P[...,2]
    return amp*(np.sin(z*f+np.sin(x*5+seed)*2.2+y*4)*np.sin(x*f*.45+z*2+seed)+.5*np.sin((z+x*.8)*f*1.7+seed))
def vneck(P,top,bottom,half):
    x,y,z=P[...,0],P[...,1],P[...,2]
    t=np.clip((z-bottom)/(top-bottom),0,1.5)
    return np.where(y<.12, np.maximum(np.abs(x)-half*t, bottom-z), 1.0)
def cloth(name,col,rough,weave,sheen=.35,stripe=None,sc=1.0):
    """woven fabric: fine crossed threads in bump, slight tone variation, optional pinstripe"""
    m=mat(name,col,rough,sheen=sheen,spec=.3); nt=m.node_tree; N=nt.nodes.new; L=nt.links.new; b=nt.nodes['Principled BSDF']
    tc=N('ShaderNodeTexCoord'); sep=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sep.inputs[0])
    def math_(op,a,bb=None):
        n=N('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,bb)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L(v,n.inputs[i])
        return n.outputs[0]
    u=math_('ADD',sep.outputs['X'],math_('MULTIPLY',sep.outputs['Y'],.7))
    w1=math_('SINE',math_('MULTIPLY',u,weave)); w2=math_('SINE',math_('MULTIPLY',sep.outputs['Z'],weave))
    no=N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=38; L(tc.outputs['Object'],no.inputs['Vector'])
    h=math_('ADD',math_('MULTIPLY',math_('MULTIPLY',w1,w2),.5),math_('MULTIPLY',no.outputs['Fac'],1.2))
    bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.006*sc
    L(h,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    var=N('ShaderNodeTexNoise'); var.inputs['Scale'].default_value=70; L(tc.outputs['Object'],var.inputs['Vector'])
    def mix(fac,a,c2):
        n=N('ShaderNodeMix'); n.data_type='RGBA'; L(fac,n.inputs[0])
        if isinstance(a,tuple): n.inputs[6].default_value=a
        else: L(a,n.inputs[6])
        n.inputs[7].default_value=c2; return n.outputs[2]
    base=lin(col); dk=tuple(x*.72 for x in base[:3])+(1,)
    out=mix(math_('MULTIPLY',math_('GREATER_THAN',var.outputs['Fac'],.5),.6),base,dk)
    if stripe:
        st=math_('LESS_THAN',math_('PINGPONG',math_('ADD',u,3.0),.047),.0052)
        out=mix(math_('MULTIPLY',st,.75),out,lin(stripe))
    L(out,b.inputs['Base Color'])
    return m
def mesh_grid(vs,nu,nv,m,thick=.014,name='g'):
    fs=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs],[],fs); me.update()
    for p in me.polygons: p.use_smooth=True
    o=link(bpy.data.objects.new(name,me)); me.materials.append(m)
    if thick:
        so=o.modifiers.new('s','SOLIDIFY'); so.thickness=thick; so.offset=0
        bv=o.modifiers.new('b','BEVEL'); bv.width=.004; bv.segments=2
    return o

_ys=np.linspace(-.8,.15,800,dtype=F)
def front(fn,x,z):
    P=np.stack([np.full(800,x,F),_ys,np.full(800,z,F)],1); return float(_ys[int(np.argmax(fn(P)<0))])

CKX,CKY=(1.20,1.06) if MU else (1.14,1.04)
def band(rx,ry,zt,zb,a0,a1,m,thick=.022,N=56,flare=0.0):
    """ring around the neck; a is measured from the front (-y)"""
    rx,ry=rx*CKX,ry*CKY
    vs=[]
    for j in range(5):
        u=j/4
        for i in range(N+1):
            a=a0+(a1-a0)*i/N; f=(1+cos(a))*.5
            z=zt(f)*(1-u)+zb(f)*u; k=1+flare*u
            vs.append(V((rx*k*sin(a),.085-ry*k*cos(a),z)))
    return mesh_grid(vs,N,4,m,thick,'band')

def body(pose,arms):
    navy=cloth('navy','173f31' if MU else '22335c',.62,520,.3)
    wine=cloth('wine','6e1f2f',.5,520,.3)
    linen=cloth('linen','efe7d6',.6,560,.3)
    gold=mat('gold','c6cad2' if MU else 'd2a84e',.28,1); braid=mat('braid','c2c6ce' if MU else 'c9a24b',.38,.85); dk=mat('golddk','81858d' if MU else '8a6526',.35,1)
    pw=.62 if MU else 1.0
    skin=skin_mat('skin2',attr=False)
    def tunic(P):
        x,y,z=P[...,0],P[...,1],P[...,2]
        d=torso_d(P,.04)+wrinkle(P,6,.0035,1)
        for s_ in (-1,1):
            d=d+creases(P,(s_*.68,-.08,-1.10),(s_*.55,0,1),40,.012,.055,s_)
            sx=s_*np.interp(z,[-2.4,-1.85,-1.1,-.6],[.30,.27,.44,.58]).astype(F)     # princess seams
            d=d+.0065*np.exp(-((x-sx)/.0065)**2)*(y<0)
        d=d+creases(P,(0,-.12,-1.84),(.1,0,1),38,.006,.14,5)
        d=ssub(d,cap(P,(0,.085,.2),(0,.09,-.36),.235),.02)
        return np.maximum(d,-2.6-z)
    sdf_mesh(tunic,(-1.15,-.5,-2.6),(1.15,.6,-.2),.0092,navy,smooth_it=2)
    sdf_mesh(lambda P: torso_d(P,-.03),(-.4,-.3,-.75),(.4,.4,-.25),.012,skin,smooth_it=2)
    def yf(x,z,off=.0): return front(tunic,x,z)-off
    # double breasted: overlap edge, two rows of brass buttons
    edge=[(-.02,-.55),(-.02,-1.0),(-.02,-1.5),(-.02,-2.35)] if MU else [(-.315,-.66),(-.285,-.95),(-.245,-1.35),(-.215,-1.75),(-.215,-2.15),(-.215,-2.35)]
    path=[]
    for (x0,z0),(x1,z1) in zip(edge,edge[1:]):
        for k in range(8):
            t=k/8; x=x0+(x1-x0)*t; z=z0+(z1-z0)*t; path.append(V((x,yf(x,z,.006),z)))
    top=[V((x,yf(x,z,.006),z)) for x,z in ((-.04,-.50),(-.12,-.535),(-.22,-.59))]
    curves([(path if MU else top+path,.0115*pw)],braid,res=3)
    for z,x in ((-.72,.07),(-1.0,.07),(-1.28,.07),(-1.56,.07),(-1.80,.07)) if MU else ((-.80,.245),(-1.12,.22),(-1.44,.19),(-1.73,.17)):
        for s_ in ((1,) if MU else (-1,1)):
            xx=.055 if MU else s_*x; y=yf(xx,z)
            bpy_sphere((xx,y-.004,z),.047,gold,(1,.42,1))
            curves([([V((xx+.033*cos(t*pi/10),y-.020,z+.033*sin(t*pi/10))) for t in range(21)],.0042)],braid,res=2)
            bpy_sphere((xx,y-.022,z),.015,dk,(1,.35,1))
    # shoulder straps: plain burgundy with gold piping, no rank marks
    zs=np.linspace(.1,-1.0,560,dtype=F)
    for s_ in (-1,1):
        p0=V((s_*.29,.075,0)); p1=V((s_*.80,.10,0))
        def top_z(x,y):
            P=np.stack([np.full(560,x,F),np.full(560,y,F),zs],1); return float(zs[int(np.argmax(tunic(P)<0))])
        def pt(t,w):
            p=p0.lerp(p1,t); y=p.y+w; return V((p.x,y,top_z(p.x,y)+.018))
        mesh_grid([pt(i/20,-.075+.15*j/6) for j in range(7) for i in range(21)],20,6,wine,.022,'strap') if not MU else mesh_grid([pt(i/20,-.055+.11*j/6) for j in range(7) for i in range(21)],20,6,navy,.020,'strap')
        for w in ((-.056,.056) if MU else (-.078,.078)):
            curves([([pt(i/20,w)+V((0,0,.012)) for i in range(21)],.0095)],braid,res=2)
        curves([([pt(1,(-.056+.112*j/6 if MU else -.078+.156*j/6))+V((0,0,.012)) for j in range(7)],.0095)],braid,res=2)
        q=pt(.12,0); bpy_sphere((q.x,q.y,q.z+.022),.030,gold,(1,1,.5))
    # stand collar: white shirt edge, burgundy band, gold piping
    zt=lambda f:-.215-.085*f**3
    zb=(lambda f:-.37-.085*f) if MU else (lambda f:-.43-.085*f)
    band(.228,.220,lambda f:zt(f)+.024,zb,.12,2*pi-.12,linen,.024,flare=.16)
    band(.247,.238,zt,zb,.17,2*pi-.17,wine,.024,flare=.16)
    def ring(zfun,k):
        out=[]
        for i in range(81):
            a=.17+(2*pi-.34)*i/80; f=(1+cos(a))*.5
            out.append(V((.247*CKX*k*sin(a),.085-.238*CKY*k*cos(a),zfun(f))))
        return out
    curves([(ring(zt,1.035),.0115*pw),(ring(zb,1.19),.0115*pw)],braid,res=3)
    for sg in (-1,1):
        a=sg*.17
        curves([([V((.247*CKX*(1+.16*u)*sin(a),.085-.238*CKY*(1+.16*u)*cos(a),zt(1)*(1-u)+zb(1)*u)) for u in (0,.25,.5,.75,1)],.0105)],braid,res=2)
    # leather belt with a plain brass buckle
    leather=mat('leather','5a3418' if MU else '4a2a15',.38,coat=.35,weave=70)
    def belt(P):
        d=torso_d(P,.068); z=P[...,2]
        return np.maximum(np.maximum(d,z+1.88),-2.07-z)
    sdf_mesh(belt,(-.75,-.45,-2.12),(.75,.55,-1.84),.0085,leather,smooth_it=1)
    by=front(belt,0,-1.975)
    def rect(w,h,rr,off):
        curves([([V((x,by-off,-1.975+z)) for x,z in ((-w,-h),(w,-h),(w,h),(-w,h),(-w,-h),(w,-h))],rr)],gold,res=3)
    rect(.135,.100,.020,.022); rect(.078,.048,.008,.020)
    bpy_sphere((0,by-.012,-1.975),.035,gold,(1.2,.4,.9))
    stitch=mat('stitch','9a6b3c',.6)
    for z in (-1.905,-2.045):
        for x0,x1 in ((-.5,-.16),(.16,.5)):
            curves([([V((x,front(belt,x,z)-.002,z)) for x in np.linspace(x0,x1,21)],.0035)],stitch,res=1)
    for s_,a in arms.items(): arm(s_,a,navy,wine,braid,skin)

def arm(s,a,navy,wine,braid,skin):
    sh=V((s*.82,.12,-.74)); el=V(a['el']); wr=V(a['wr'])
    d1=(el-sh).normalized(); d2=(wr-el).normalized(); fl=(wr-el).length
    end=el+d2*(fl-.07); c0=el+d2*(fl-(.22 if MU else .30))
    def sleeve(P):
        d=chain(P,[tuple(sh),tuple(sh.lerp(el,.32)),tuple(sh.lerp(el,.68)),tuple(el),tuple(el.lerp(end,.35)),tuple(end)],[.215,.188,.162,.160,.155,.112],.06)
        d=d+creases(P,tuple(el),tuple(d1+d2),46,.016,.07,s*2)+creases(P,tuple(sh.lerp(el,.22)),tuple(d1+V((s*.7,0,.2))),34,.010,.09,s)+creases(P,tuple(sh.lerp(el,.68)),tuple(d1),40,.008,.05,s+1)+wrinkle(P,8,.0035,s)
        n=np.array(d2,F); qc=P-np.array(end,F); return np.where(norm(qc)<.30,np.maximum(d,qc@n),d)
    pad=.32
    lo=[min(sh[i],el[i],end[i])-pad for i in range(3)]; hi=[max(sh[i],el[i],end[i])+pad for i in range(3)]
    sdf_mesh(sleeve,lo,hi,.0092,navy,smooth_it=2,name='sleeve')
    def cuff(P):
        d=cap(P,tuple(c0-d2*.05),tuple(end+d2*.05),.163,.126)
        n=np.array(d2,F)
        return np.maximum.reduce([d,(P-np.array(end+d2*.012,F))@n,-((P-np.array(c0,F))@n)])
    sdf_mesh(cuff,lo,hi,.0075,wine,smooth_it=1,name='cuff')
    u=d2.orthogonal().normalized(); w=d2.cross(u)
    def ring(c,R): return [c+(u*cos(t*pi/20)+w*sin(t*pi/20))*R for t in range(41)]
    def rad_at(p):
        t=(p-(c0-d2*.05)).dot(d2)/((end-c0).length+.10); return .163-.037*t
    for off in ((.004,) if MU else (.004,.045)): p=c0+d2*off; curves([(ring(p,rad_at(p)+.004),.0085)],braid,res=2)
    p=end+d2*.004; curves([(ring(p,rad_at(p)-.004),.009)],braid,res=2)
    hand(s,el,wr,a,skin)

def hand(s,el,wr,a,skin):
    grip=a.get('grip')
    if grip:
        gc,ga,gr=V(grip[0]),V(grip[1]).normalized(),grip[2]
        u=wr-gc; u-=ga*u.dot(ga); u.normalize(); v=ga.cross(u)
        if v.y>0: v=-v
        def ring(th,h,R): return gc+ga*h+(u*cos(th)+v*sin(th))*R
        upa=ga if ga.z>0 else -ga
        d=(ring(.55,0,gr+.062)-wr).normalized()
    else:
        d=V(a['dir']).normalized()
    fa=(wr-el); fl=fa.length; fa.normalize()
    n0=V(a.get('nrm',(0,-1,0)))
    nn=(n0-d*n0.dot(d)).normalized(); lat=d.cross(nn)*s
    # wrist: broad and flat, the rest of the forearm is inside the sleeve
    parts=[([el+fa*(fl-.20),el+fa*(fl-.08),wr],[.082,.076,.072])]
    fing=[]; knob=[]
    if grip:
        h0=(wr-gc).dot(ga)
        hs=[.095,.030,-.035,-.095]
        sgn=1 if ga.z>0 else -1
        for i,h in enumerate(hs):
            hh=h*sgn; R=gr+.036-(.004 if i==3 else 0)
            k=ring(.62,hh,R+.022)
            pts=[k,ring(1.30,hh*1.02,R+.012),ring(2.05,hh*1.05,R),ring(2.75-(.25 if i==3 else 0),hh*1.05,R-.004)]
            fing.append((pts,[.041,.036,.032,.026])); knob.append((k,.044))
            parts.append(([wr,wr.lerp(k,.55),k],[.068,.058,.042]))
        th=[wr+(ring(.2,sgn*.10,gr+.05)-wr)*.45,ring(.05,sgn*.14,gr+.05),ring(-.55,sgn*.17,gr+.040),ring(-1.15,sgn*.18,gr+.032)]
        fing.append(([wr]+th,[.07,.062,.048,.040,.030]))
    else:
        curl=a.get('curl',[.3,.4,.5,.6]); knl=[]
        for i,(off,L,rr) in enumerate(((.098,.29,.045),(.032,.32,.046),(-.033,.30,.044),(-.095,.24,.039))):
            k=wr+d*(.255-.012*abs(i-1))+lat*off
            knl.append(k); p=k; ang=0; pts=[k]
            for j,fr in enumerate((.46,.32,.25)):
                ang+=curl[i]*(1.0 if j else .85)
                p=p+(d*cos(ang)-nn*sin(ang))*L*fr*(1.0 if a.get('fist') is None else .9)+lat*off*.04
                pts.append(p)
            fing.append((pts,[rr,rr*.87,rr*.80,rr*.62])); knob.append((k+nn*.012,rr*1.04))
            parts.append(([wr,wr.lerp(k,.55)+lat*off*.1,k],[.070,.060,.046]))
        if a.get('fist'):
            th=[wr+d*.02+lat*.04,wr+d*.11+lat*.125-nn*.04,wr+d*.20+lat*.14-nn*.11,wr+d*.235+lat*.085-nn*.170,wr+d*.245+lat*.015-nn*.178]
            fing.append((th,[.07,.064,.050,.043,.034]))
        else:
            th=[wr+d*.02+lat*.04,wr+d*.09+lat*.13-nn*.03,wr+d*.19+lat*.18-nn*.06,wr+d*.27+lat*.19-nn*.08]
            fing.append((th,[.07,.060,.044,.032]))
    def fn(P):
        base=None
        for pts,r in parts:
            c=chain(P,[tuple(p) for p in pts],r,.012)
            base=c if base is None else su(base,c,.030)
        fg=None
        for pts,r in fing:
            c=chain(P,[tuple(p) for p in pts],r,.006)
            fg=c if fg is None else su(fg,c,.004)          # tiny blend keeps fingers separate
        for p,r in knob: fg=su(fg,sph(P,tuple(p),r),.006)
        return su(base,fg,.018)
    allp=[p for pts,_ in parts+fing for p in pts]
    lo=[min(p[i] for p in allp)-.17 for i in range(3)]; hi=[max(p[i] for p in allp)+.17 for i in range(3)]
    sdf_mesh(fn,lo,hi,.0068,skin,smooth_it=2,name='hand')

# ---------- props ----------
TUBE_A=V((-.40,-.60,-2.35)); TUBE_B=V((-1.05,-.46,-.95)); TUBE_R=.098
def blueprint():
    paper=mat('bp','2b5f94',.72,weave=200); back=mat('bpb','e4e9ea',.7); line=mat('bpl','c4daee',.6); leather=mat('leather','5a3018',.42,coat=.25,weave=60)
    a=TUBE_A; b=TUBE_B; ax=(b-a).normalized(); u=ax.orthogonal().normalized(); w=ax.cross(u); L=(b-a).length; r=TUBE_R
    def ring(rr,t,th): return a+ax*L*t+(u*cos(th)+w*sin(th))*rr
    def shell(rr,t0,t1,m,turn=2*pi,nm=44):
        vs=[ring(rr*(1+.09*i/nm if turn>6.4 else 1),t,turn*i/nm) for t in (t0,t1) for i in range(nm+1)]
        mesh_grid(vs,nm,1,m,.009,'bp')
    shell(r,0,1,paper,2*pi+.6,60); shell(r*.72,-.010,1.010,back); shell(r*.46,-.018,1.018,back); shell(r*.22,-.022,1.022,back)
    for t in (.84,.90,.955): curves([([ring(r*1.10,t,th*pi/20) for th in range(41)],.0042)],line)
    for t in (.70,.735): curves([([ring(r*1.11,t,th*pi/20) for th in range(41)],.011)],leather)

# ---------- poses ----------
def _grip(t):
    ax=(TUBE_B-TUBE_A).normalized(); return (tuple(TUBE_A.lerp(TUBE_B,t)),tuple(ax),TUBE_R)
ARMS={
 'idle':{ -1:{'el':(-1.17,.00,-1.66),'wr':(-.93,-.47,-1.57),'grip':_grip(.47),'nrm':(-.5,-1,0)},
           1:{'el':(1.19,.14,-1.60),'wr':(.72,-.16,-2.38),'dir':(-.4,-.1,-1),'nrm':(.3,-1,0),'curl':[.3,.4,.5,.6]}},
 'happy':{-1:{'el':(-1.10,.04,-1.68),'wr':(-.98,-.16,-2.55),'dir':(0,-.1,-1),'nrm':(-1,-.2,0),'curl':[.3,.4,.5,.6]},
           1:{'el':(1.10,-.34,-1.52),'wr':(.90,-.66,-.90),'dir':(-.10,-.02,1),'nrm':(.45,.85,0),'curl':[1.45,1.55,1.55,1.6],'fist':True}},
 'worry':{-1:{'el':(-1.10,.04,-1.68),'wr':(-.98,-.16,-2.55),'dir':(0,-.1,-1),'nrm':(-1,-.2,0),'curl':[.3,.4,.5,.6]},
           1:{'el':(1.03,-.56,-.98),'wr':(.52,.16,-.24),'dir':(-.7,.45,.55),'nrm':(.2,.6,.6),'curl':[.5,.6,.7,.8]}},
}
def tea(c,r_):
    c=V(c); K=1.35
    def ring(R,z): return [c+V((K*R*cos(t*pi/20),K*R*sin(t*pi/20),K*z)) for t in range(41)]
    glass=mat('glass','ffffff',.02); I=glass.node_tree.nodes['Principled BSDF'].inputs; I['Transmission Weight'].default_value=1; I['IOR'].default_value=1.2
    liq=mat('teal','8a2708',.08,emit=.12)
    prof=[(-.15,.068),(-.10,.082),(-.035,.058),(.03,.062),(.10,.084),(.135,.092)]
    def lathe(pr,m,th,scale=1.0):
        vs=[c+V((K*R*scale*cos(t*pi/20),K*R*scale*sin(t*pi/20),K*z)) for z,R in pr for t in range(41)]
        mesh_grid(vs,40,len(pr)-1,m,th,'tea')
    lathe([(z,R) for z,R in prof if z<.09]+[(.09,.080)],liq,0,.94)
    lathe(prof,glass,.008)
    curves([(ring(.093,.137),.0055)],mat('gold','d2a84e',.26,1),res=2)
    curves([(ring(.135,-.165),.014),(ring(.095,-.170),.022),(ring(.05,-.172),.03)],mat('saucer','e8e2d6',.2,coat=.6),res=2)

TEA=(-.40,-.66,-1.22)
if MU:
    ARMS={
     'idle':{-1:{'el':(-1.02,-.08,-1.58),'wr':(-.66,-.56,-1.32),'grip':(TEA,(0,0,1),.064),'nrm':(-.5,-1,0)},
              1:{'el':(.98,.04,-1.66),'wr':(.90,-.14,-2.50),'dir':(0,-.1,-1),'nrm':(1,-.2,0),'curl':[.3,.4,.5,.6]}},
     'happy':{-1:{'el':(-1.07,-.30,-1.38),'wr':(-.98,-.62,-.74),'dir':(-.22,-.02,1),'nrm':(.05,1,0),'curl':[.12,.14,.2,.26]},
              1:{'el':(1.00,-.34,-1.50),'wr':(.72,-.64,-1.02),'dir':(-.1,-.02,1),'nrm':(.45,.85,0),'curl':[1.45,1.55,1.55,1.6],'fist':True}},
     'worry':{-1:{'el':(-1.12,-.44,-.82),'wr':(-.76,-.24,.18),'dir':(.45,.2,1),'nrm':(-1,-.3,.3),'curl':[.55,.7,.85,.95]},
              1:{'el':(.98,.04,-1.66),'wr':(.90,-.14,-2.50),'dir':(0,-.1,-1),'nrm':(1,-.2,0),'curl':[.3,.4,.5,.6]}},
    }

HEAD_ROT={'idle':(0,rad(4),rad(5)),'happy':(rad(-2),rad(-2),rad(5)),'worry':(rad(3),rad(4),rad(4))}
HS=1.344; PIV=V((0,.07,.0))

def area(loc,target,energy,color,size):
    l=bpy.data.lights.new('a','AREA'); l.energy=energy; l.color=lin(color)[:3]; l.size=size; l.shape='DISK'
    o=link(bpy.data.objects.new('a',l)); o.location=loc
    o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o

HEADOBJ=[]
def build(pose):
    bpy.ops.wm.read_factory_settings(use_empty=True); _M.clear()
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.use_denoising=True; c.use_adaptive_sampling=True
    c.adaptive_threshold=.015; c.max_bounces=6; c.samples=A.samples; c.sample_clamp_indirect=4
    s.render.film_transparent=True; s.view_settings.view_transform='Standard'; s.view_settings.exposure=.12
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True
    bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=lin('8d8fa8'); bg.inputs[1].default_value=.38
    def group(before,piv,scale,shift,rot,name):
        e=link(bpy.data.objects.new(name,None)); e.location=piv
        bpy.context.view_layer.update()
        new=set(s.objects)-before-{e}
        for o in new:
            o.parent=e; o.matrix_parent_inverse.translation=-piv
        e.location=(piv.x+shift[0],piv.y+shift[1],piv.z+shift[2]); e.scale=scale if hasattr(scale,'__len__') else (scale,scale,scale); e.rotation_euler=rot
        return new
    before=set(s.objects)
    head(pose)
    rot=HEAD_ROT[pose]
    if MU: rot={'idle':(0,rad(-4),rad(-13)),'happy':(rad(-2),rad(1),rad(-12)),'worry':(rad(3),rad(-5),rad(-12))}[pose]
    HEADOBJ[:]=group(before,V((0,.06,0)),(HS*1.04,HS,HS*.93) if MU else (HS*1.035,HS,HS*.975),(0,.0,-.171),rot,'neckpivot')
    before=set(s.objects)
    body(pose,{} if A.face else ARMS[pose])
    if pose=='idle' and not A.face: (tea(V(TEA)+V((0,-.02,.175)),0) if MU else blueprint())
    group(before,V((0,.10,-.6)),(.80,.91,1.0) if MU else (.86,.94,1.0),(0,0,0),(0,0,rad(-15 if MU else 17)),'torso')
    area((-3.4,-4.4,2.4),(0,0,-.3),300,'ffd9b4',2.2)    # warm key, upper left
    area((3.8,-4.4,-.3),(0,0,-.7),44,'ccd2ff',4.0)      # soft fill
    area((2.2,3.0,1.7),(0,0,.1),125,'ffcc80',.8)        # thin gold rim
    area((-2.3,3.0,1.1),(0,0,-.3),90,'ffd088',.8)
    area((-.4,-5,-.6),(0,0,.3),30,'fff0e6',1.5)

def cam(cx,cz,height,wpx,hpx,dist=18):
    c=bpy.data.cameras.new('c'); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.lens=36*dist/height
    o=link(bpy.data.objects.new('c',c)); o.location=(cx,-dist,cz); o.rotation_euler=(rad(90),0,0)
    s=bpy.context.scene; s.camera=o; s.render.resolution_x=int(wpx*A.res); s.render.resolution_y=int(hpx*A.res)

def report():
    s=bpy.context.scene; bpy.context.view_layer.update(); W,H=s.render.resolution_x,s.render.resolution_y
    def px(p):
        q=world_to_camera_view(s,s.camera,p); return q.x*W,(1-q.y)*H
    pts=[]; face=None
    for o in HEADOBJ:
        if o.type=='MESH' and o.name.startswith('head'):
            co=[o.matrix_world@v.co for v in o.data.vertices if v.co.z>-.02]; pts+=co[::7]
            face=o.matrix_world@V((0,-.36,.40))
        elif o.type=='CURVE' and o.name.startswith('hair'):
            for sp in o.data.splines:
                pts+=[o.matrix_world@V(p.co[:3]) for p in list(sp.points)[::6]]
    xy=[px(p) for p in pts]; xs=[p[0] for p in xy]; ys=[p[1] for p in xy]
    f=px(face)
    print('BOX %s face=(%.0f,%.0f) head_box=(x %.0f-%.0f, y %.0f-%.0f) of %dx%d'%(A.pose,f[0],f[1],min(xs),max(xs),min(ys),max(ys),W,H),flush=True)

def render(name):
    s=bpy.context.scene; r=s.render; os.makedirs(OUT,exist_ok=True)
    r.image_settings.file_format='WEBP'; r.image_settings.color_mode='RGBA'; r.image_settings.quality=90
    r.filepath=os.path.join(OUT,name+'.webp'); report(); bpy.ops.render.render(write_still=True)

pose='idle' if A.pose=='head' else A.pose
build(pose)
if A.face: cam(0,.50,1.95,600,700); render('face_'+A.who+'_'+pose)
elif A.pose=='head': cam(0,.47,1.68,300,300); render(A.who+'_head')
else:
    cam(-.0,-.33,3.62,800,1000); render(A.who+'_'+pose)
