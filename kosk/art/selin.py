"""Selin, architect. All geometry is generated here (SDF -> surface nets); no external assets.
usage: python selin.py --pose idle|happy|worry|head [--res 1] [--samples 64] [--out DIR] [--face]"""
import bpy, math, random, argparse, os, sys
from math import sin, cos, pi, radians as rad
from mathutils import Vector as V, noise
import numpy as np

ap=argparse.ArgumentParser()
ap.add_argument('--pose',default='idle'); ap.add_argument('--res',type=float,default=1.0)
ap.add_argument('--samples',type=int,default=64); ap.add_argument('--out',default=None); ap.add_argument('--face',action='store_true')
A=ap.parse_args()
OUT=A.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','app','src','main','assets','img')
F=np.float32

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

# ---------- head ----------
EX,EY,EZ,ER=.143,-.256,.476,.0845
def mouth_curve(pose):
    lift={'idle':.041,'happy':.066,'worry':-.004}[pose]; opn={'idle':0,'happy':.022,'worry':0}[pose]
    return lift,opn

def lid_h(pose):
    return {'idle':(.047,.027),'happy':(.040,.020),'worry':(.052,.033)}[pose]
def aperture(dx,dz,s,pose):
    """>0 inside the eye opening"""
    w=.087; x=np.clip(dx/w,-1,1); dz=dz-s*dx*.11
    hu,hl=lid_h(pose); base=1-x*x
    return np.minimum(np.minimum(hu*base**.8-dz, dz+hl*base), w-np.abs(dx))

def head_fn(pose):
    lift,opn=mouth_curve(pose)
    def fn(P):
        M=P.copy(); M[...,0]=np.abs(M[...,0])      # mirrored
        d=ell(P,(0,.035,.60),(.335,.39,.405))
        d=su(d,ell(P,(0,-.055,.385),(.285,.29,.315)),.12)
        d=su(d,chain(M,[(.19,.0,.30),(.11,-.15,.16),(.030,-.250,.09)],[.085,.058,.050],.06),.125)
        d=su(d,ell(M,(.125,-.19,.25),(.095,.10,.10)),.11)
        d=su(d,ell(P,(0,-.268,.075-opn*.5),(.062,.058,.052)),.06)
        d=su(d,ell(M,(.182,-.222,.375),(.085,.078,.062)),.06)
        if pose!='worry': d=su(d,ell(M,(.135,-.268,.325),(.062,.05,.048)),.06)
        d=su(d,ell(P,(0,-.268,.19),(.115,.076,.095)),.055)
        d=su(d,chain(M,[(.0,-.335,.585),(.12,-.325,.598),(.23,-.262,.572)],[.04,.036,.03]),.06)
        d=ssub(d,ell(M,(EX+.004,-.366,EZ+.006),(.104,.070,.070)),.05)
        # lids: thin shell around the eyeball with an almond opening
        q=M-np.array((EX,EY,EZ),F); r=norm(q)
        low=np.clip(.5-(q[...,2]-q[...,0]*.11)/.03,0,1)
        lid=np.maximum(np.abs(r-(ER+.0085-.004*low))-(.0095-.004*low), q[...,1]+.012)
        lid=np.maximum(lid, aperture(q[...,0],q[...,2],1,pose))
        lid=np.maximum(lid, ell(q,(0,-.03,.004),(.108,.102,.078)))
        d=su(d,lid,.026)
        d=ssub(d,np.maximum(r-(ER+.002),-aperture(q[...,0],q[...,2],1,pose)+0*r) if False else np.maximum(np.maximum(-aperture(q[...,0],q[...,2],1,pose),q[...,1]+.0),r-.14),.004)
        d=np.maximum(d,-(r-ER*.985))
        # nose
        n=chain(P,[(0,-.328,.512),(0,-.362,.41),(0,-.385,.327)],[.015,.016,.020],.02)
        n=su(n,sph(P,(0,-.378,.312),.027),.02)
        n=su(n,ell(M,(.027,-.350,.301),(.020,.022,.017)),.018)
        d=su(d,n,.035)
        d=ssub(d,ell(M,(.016,-.364,.283),(.009,.016,.0055)),.008)
        # mouth
        cz=.172; wm=1.16 if pose=='happy' else 1.0
        M2=M.copy(); M2[...,0]=M[...,0]/wm; P2=P.copy(); P2[...,0]=P[...,0]/wm
        up=chain(M2,[(0,-.352,cz+.020+opn*.4),(.022,-.351,cz+.025+opn*.35),(.055,-.335,cz+.012+lift*.5),(.094,-.306,cz+lift)],[.0125,.015,.010,.004],.008)
        lo=chain(M2,[(0,-.345,cz-.022-opn),(.038,-.338,cz-.017-opn*.85),(.072,-.320,cz-.004+lift*.5-opn*.35),(.094,-.306,cz+lift)],[.022,.019,.010,.004],.012)
        line=chain(M2,[(0,-.372,cz+.003-opn*.35),(.045,-.355,cz+.004+lift*.3-opn*.3),(.095,-.318,cz+lift)],[.0055,.0048,.0035],.004)
        d=ssub(d,line,.006)
        if opn: d=ssub(d,ell(P2,(0,-.335,cz-opn*.35+.006),(.07,.075,.008+opn*.55)),.008)
        lips=su(up,lo,.004)
        if opn: lips=ssub(lips,ell(P2,(0,-.35,cz-opn*.35+.006),(.076,.09,opn*.52)),.006)
        d=su(d,lips,.012)
        d=su(d,ell(M,(.335,.075,.43),(.026,.058,.095)),.018)
        d=ssub(d,ell(M,(.362,.06,.43),(.02,.03,.05)),.012)
        d=su(d,chain(P,[(0,.035,.24),(0,.075,-.02),(0,.10,-.46)],[.112,.102,.125],.05),.05)
        return d
    return fn

def g3(v,c,s):
    d=(np.abs(v[:,0])-c[0])**2/s[0]**2+(v[:,1]-c[1])**2/s[1]**2+(v[:,2]-c[2])**2/s[2]**2
    return np.exp(-d)

def hair_edge(x):
    ax=np.abs(x+.04)
    return .845-.55*np.maximum(0,ax-.06)**1.0*ax/.25-2.0*np.maximum(0,ax-.22)

def skin_col(pose):
    lift,opn=mouth_curve(pose)
    def f(v):
        n=len(v); c=np.tile(lin3('d9a382'),(n,1)); rough=np.full(n,.50,F)
        def paint(w,col): 
            nonlocal c; w=np.clip(w,0,1)[:,None]; c=c*(1-w)+lin3(col)*w
        paint(g3(v,(.19,-.27,.345),(.085,.11,.058))*.72,'d26a62')
        paint(g3(v,(0,-.40,.31),(.04,.05,.035))*.35,'cc7862')
        paint(g3(v,(.34,.07,.43),(.05,.08,.1))*.5,'c87260')
        paint(g3(v,(0,-.33,.72),(.2,.2,.13))*.5,'e6b290')
        paint(g3(v,(.19,-.27,.40),(.07,.1,.035))*.35,'eebc9a')
        rough-=.15*g3(v,(0,-.40,.37),(.022,.06,.07))+.10*g3(v,(.19,-.27,.39),(.07,.1,.04))+.06*g3(v,(0,-.34,.70),(.14,.16,.1))
        ax=np.abs(v[:,0])
        q=np.stack([ax-EX,v[:,1]-EY,v[:,2]-EZ],1); r=np.linalg.norm(q,axis=1)
        ap_=aperture(q[:,0],q[:,2],1,pose)
        front=(q[:,1]<-.02)&(r<ER+.035)
        up=q[:,2]-q[:,0]*.11>0
        paint(front*np.exp(-((ap_+.022)/.022)**2)*up*.5,'96583f')
        paint(front*np.exp(-((ap_+.036)/.0045)**2)*up*.65,'6e3626')       # lid crease
        paint(front*np.clip(1+ap_/.011,0,1)*(ap_<.005)*up*.95,'1c0c08')   # dark upper lash line
        paint(front*np.clip(1+ap_/.007,0,1)*(~up)*.4,'7a4232')
        cz=.172; wm=1.16 if pose=='happy' else 1.0; axm=ax/wm; x=np.clip(axm/.096,0,1)
        top=cz+.040+opn*.4*(1-x*x)+lift*x*x-.041*x**2.2-.007*np.exp(-(axm/.012)**2)
        bot=cz-.046-opn*(1-x*x)+lift*x*x+.046*x**2.4
        inside=np.minimum(np.minimum(top-v[:,2],v[:,2]-bot),.098-axm)
        lip=np.clip(inside/.006+.5,0,1)*(v[:,1]<-.29)
        paint(lip*.95,'b4484f')
        paint(lip*np.exp(-((v[:,2]-(cz-.02-opn))/.011)**2)*np.exp(-(ax/.04)**2)*.45,'e0827e')
        rough=rough*(1-lip)+.27*lip
        mid=cz-opn*.35+lift*x*x*.75
        paint(lip*np.exp(-((v[:,2]-mid)/.005)**2)*.85,'6a2328')
        paint(g3(v,(.108,-.33,cz+lift*.9),(.012,.05,.012))*.35,'a85a4c')
        if opn: paint((np.abs(v[:,2]-mid)<opn*.55+.004)*(axm<.075)*(v[:,1]<-.24)*(v[:,1]>-.35)*.9,'4a161c')
        fz=g3(v,(.11,-.33,.34),(.12,.1,.05))
        dots=np.array([noise.noise(V((float(p[0]),float(p[1]),float(p[2])))*85) for p in v],F)
        paint(np.clip((dots-.42)*5,0,1)*fz*.35,'a86a4c')
        mott=np.array([noise.noise(V((float(p[0]),float(p[1]),float(p[2])))*22) for p in v],F)
        c=c*(1+mott[:,None]*.05); rough=rough+mott*.05
        # soft root shadow under the hairline
        edge=hair_edge(v[:,0])
        paint(np.clip((v[:,2]-edge+.045)/.07,0,1)*(v[:,1]<.0)*.8,'3a2016')
        return c,np.clip(rough,.15,.6)
    return f

def eyeball(s,pose,look=(0,0)):
    n_u,n_v=96,96
    ctr=np.array((s*EX,EY,EZ),F)
    axis=np.array((-s*.012+look[0],-1,look[1]),F); axis/=np.linalg.norm(axis)
    r_=np.cross(axis,(0,0,1)); r_/=np.linalg.norm(r_); u_=np.cross(r_,axis)
    verts=[]; cols=[]; R_IRIS=.585
    white,dark,iris,limb,pup=lin3('ece6e0'),lin3('a8857c'),lin3('6e3c19'),lin3('2a150a'),lin3('0a0504')
    for i in range(n_v+1):
        th=pi*(i/n_v)**1.35            # denser at the front
        for j in range(n_u):
            ph=2*pi*j/n_u
            d=axis*cos(th)+(r_*cos(ph)+u_*sin(ph))*sin(th)
            bul=1+.035*math.exp(-(th/.36)**2)
            p=ctr+d*ER*bul; verts.append(p.tolist())
            a=th/R_IRIS
            if a<.40: c=pup
            elif a<1:
                t=(a-.40)/.6; st=.75+.5*noise.noise(V((cos(ph)*9,sin(ph)*9,a*2)))
                c=iris*st*(1.0+1.1*max(0,-sin(ph))*math.exp(-((t-.5)/.33)**2)*1.5)
                k=max(0,(t-.75)/.25); c=c*(1-k)+limb*k
            else:
                c=white.copy(); k=min(1,max(0,(th-.62)/.75)); c=c*(1-k)+dark*k
                sh=max(0,d[2]-.18)*1.1; c=c*(1-min(.4,sh))
            cols.append(c)
    fs=[(i*n_u+j,(i+1)*n_u+j,(i+1)*n_u+(j+1)%n_u,i*n_u+(j+1)%n_u) for i in range(n_v) for j in range(n_u)]
    me=bpy.data.meshes.new('eye'); me.from_pydata(verts,[],fs); me.update()
    for p in me.polygons: p.use_smooth=True
    at=me.color_attributes.new('col','FLOAT_COLOR','POINT')
    at.data.foreach_set('color',np.array([[*c,1] for c in cols],F).ravel())
    o=link(bpy.data.objects.new('eye',me)); me.materials.append(mat('eyem','ffffff',.06,attr=True,spec=.6))
    for dx,dz,rr in ((-.20,.20,.0095),(.17,-.19,.0048)):
        cl=axis*.955+r_*dx+u_*dz; cl/=np.linalg.norm(cl)
        bpy_sphere(ctr+cl*ER*1.045,rr,mat('glint','ffffff',.3,emit=2.6))

def bpy_sphere(c,r,m,sc=(1,1,1)):
    import bmesh
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=r); me=bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    o=link(bpy.data.objects.new('s',me)); o.location=[float(x) for x in c]; o.scale=sc; me.materials.append(m); return o

def lids_lashes(pose):
    lash=mat('lash','1c0e0a',.5)
    r_=random.Random(2); strands=[]
    for s in (-1,1):
        w=.087
        def rim(t,up=True):
            dx=(t*2-1)*w; base=max(0,1-(dx/w)**2)
            hu,hl=lid_h(pose)
            dz=(hu*base**.8 if up else -hl*base)+1*(dx*s*s)*.11
            r=ER+.011
            y=-math.sqrt(max(1e-4,r*r-dx*dx-dz*dz))
            return V((s*(EX+dx),EY+y,EZ+dz))
        pts=[rim(i/24) for i in range(25)]
        strands.append((pts,[.0024+.0042*math.sin(pi*min(1,i/24*.9+.06)) for i in range(25)]))
        for i in range(40):
            t=.18+.82*i/39; p=rim(t); d=V((s*(t-.4)*.8,-.75,.55)).normalized(); L=.015+.022*t
            strands.append(([p,p+d*L*.55+V((0,0,-.002)),p+d*L+V((0,0,.005))],[.0013,.0009,.0002]))
    curves(strands,lash)
    # brows
    br=mat('brow','2b1810',.55); strands=[]
    inner,mid,outer={'idle':(.592,.621,.600),'happy':(.600,.634,.608),'worry':(.640,.628,.586)}[pose]
    fn=head_fn(pose)
    def surf(x,z):
        ys=np.linspace(-.46,-.15,310,dtype=F)
        P=np.stack([np.full(310,x,F),ys,np.full(310,z,F)],1); d=fn(P); i=int(np.argmax(d<0))
        return float(ys[i])
    cache={}
    for s in (-1,1):
        path=smoothpath([(s*.050,0,inner),(s*.120,0,mid-.003),(s*.185,0,mid),(s*.250,0,outer)],14)
        for k in range(340):
            t=r_.random(); i=int(t*(len(path)-2)); p=path[i]; tg=(path[i+1]-path[i]).normalized()
            wid=.019*(1-t*.75)
            x=p.x+r_.uniform(-.004,.004); z=p.z+r_.gauss(0,wid*.45)
            y=surf(x,z)-.0022
            up=(1-t*3) if t<.33 else 0
            d=V((tg.x*(1-max(0,up)*.6),0,tg.z+max(0,up)*.9-.18*(t>.5))).normalized()
            L=r_.uniform(.016,.03)
            x2,z2=x+d.x*L,z+d.z*L
            strands.append(([V((x,y,z)),V(((x+x2)/2,surf((x+x2)/2,(z+z2)/2)-.004,(z+z2)/2)),V((x2,surf(x2,z2)-.0025,z2))],[.0014,.001,.0003]))
    curves(strands,br)

def teeth():
    m=mat('tooth','e6dccd',.3,sss=.008)
    lift,opn=mouth_curve('happy')
    pts=[]; rr=[]
    for i in range(-12,13):
        x=i*.0062; u=abs(x)/.075
        pts.append(V((x,-.355+.036*u*u,.1795+lift*.55*u*u)))
        rr.append(.0112*(1-.45*u**3))
    curves([(pts,rr)],m,res=4)
    for i in range(-3,4):
        x=(i+.5-.5)*.0150+.0075; u=abs(x)/.075
        curves([([V((x,-.358+.034*u*u,.173+lift*.55*u*u)),V((x,-.356+.034*u*u,.187+lift*.55*u*u))],.0005)],mat('toothgap','b5a596',.6),res=1)

# ---------- hair ----------
def skull_r(dirv):
    """radius of cranium ellipsoid along direction from its centre"""
    c=np.array((0,.035,.60)); r=np.array((.342,.397,.412))
    return 1/np.linalg.norm(dirv/r)
CC=np.array((0,.035,.60))
def on_skull(d,off):
    d=d/np.linalg.norm(d); return CC+d*(skull_r(d)+off)
def hairline_z(x,y):
    """lowest z where hair may grow"""
    ax=abs(x)
    if y<-.15: return .815-max(0,ax-.1)*.75-max(0,ax-.22)*2.2
    if y<.06: return .62-(y+.15)*.9 if ax>.27 else .80
    return .25

BUN=np.array((.34,.27,.17))
def hair(pose):
    r=random.Random(11)
    cols=['24120a','35190d','4c2712','7a4520']
    ms=[mat('hair%d'%i,c,.34,coat=.15,spec=.35) for i,c in enumerate(cols)]
    bk=[[] for _ in cols]
    def add(pts,rad_,ci): bk[ci].append((pts,[rad_*min(1,.35+i*.4)*(1 if i<len(pts)-3 else .35+.2*(len(pts)-1-i)) for i in range(len(pts))]))
    # under cap
    def capfn(P):
        d=ell(P,(0,.045,.61),(.362,.418,.432))
        x=np.abs(P[...,0]); y=P[...,1]; z=P[...,2]
        face=ell(P,(-.02,-.37,.47),(.33,.31,.385))
        d=ssub(d,face,.02)
        d=np.maximum(d,np.where(y<.08,.55-z,.27-z))
        return d
    sdf_mesh(capfn,(-.4,-.42,.2),(.4,.48,1.07),.012,mat('haircap','21120b',.55),smooth_it=4)
    PART=-.11
    def clump(guide,n,spread,rad_,ci,wav,phase,freq=14):
        pts=smoothpath(guide,7); N=len(pts)
        for k in range(n):
            o=V((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1)))*spread*.5
            ph=phase+r.uniform(-.7,.7)
            out=[]
            for i,p in enumerate(pts):
                t=i/(N-1); tg=(pts[min(N-1,i+1)]-pts[max(0,i-1)]).normalized()
                side=tg.cross(p-V((0,.05,.55))).normalized()
                w=side*sin(t*freq+ph)*wav*min(1,t*2.5)
                out.append(p+o*(.35+sin(pi*min(1,t*.85+.1)))+w)
            add(out,rad_*r.uniform(.6,1.25),ci if r.random()<.72 else r.randrange(4))
    # swept hair: from the parting over the skull down to the low bun
    for s in (-1,1):
        for j in range(30):
            u=j/29                                  # front -> back along the parting
            sy=-.30+u*.66
            st=on_skull(np.array((PART+s*.012,sy-.035,math.sqrt(max(.02,.412**2*(1-((sy-.035)/.397)**2))))),.012)
            st[0]=PART+s*.008
            # waypoint: temple / side / back
            ang_z=.66-u*.12
            side=on_skull(np.array((s*.34,-.245+u*.56,ang_z-.60+ .10*(1-u))),.055+.06*sin(pi*(1-u)*.8))
            low=on_skull(np.array((s*.30,-.02+u*.36,.34-.60+u*.0)),.065)
            end=BUN+np.array((r.uniform(-.06,.06)+s*.04,r.uniform(-.03,.05),r.uniform(-.04,.06)))
            mid=on_skull((st-CC)*.5+(side-CC)*.5,.05+.04*(1-u))
            g=[st,mid,side,low,end]
            clump([V(tuple(p)) for p in g],48,.026 ,.0021,(j*7)%3,.006+.004*r.random(),r.random()*6)
    for k,(s_,dz) in enumerate(((-1,0),(-1,.035),(-1,.075),(1,0),(1,.035),(1,.075))):
        g=[(PART+s_*.008,-.245-dz*.2,.958+dz*.45),(PART+s_*.09,-.33+dz*.5,.895+dz*.7),(PART*.4+s_*.21,-.30+dz,.80+dz),(s_*.315,-.19+dz,.66+dz),(s_*.33,.02+dz,.50),(.12+s_*.10,.33,.16)]
        clump([V(p) for p in g],45,.022,.0019,(k*3)%3,.005,r.random()*6)
    for s_ in (-1,1):
        for j,(ox,oz) in enumerate(((0,0),(.012,.02),(0,.042))):
            e=[(PART,.835),(s_*.10,.815),(s_*.19,.755),(s_*.265,.655),(s_*.30,.53)]
            g=[]
            for x,z in e:
                x=x+s_*ox; z=z+oz
                g.append(V(tuple(on_skull(np.array((x,-math.sqrt(max(.01,1-(x/.345)**2-((z-.6)/.415)**2))*.397,z-.6)),.014))))
            g+= [V((s_*.325,.02,.40+oz)),V((.14+s_*.09,.33,.15))]
            clump(g,40,.02,.0018,(j+1)%3,.004,r.random()*6)
    # crown fill
    for _ in range(90):
        a=r.uniform(0,2*pi); st=on_skull(np.array((cos(a)*.5,.2+sin(a)*.6,1.0)),.012)
        side=on_skull(np.array(((st[0])*1.3,st[1]*.7+.2,.12)),.025)
        clump([V(tuple(st)),V(tuple(on_skull((st+side)/2-CC,.03))),V(tuple(side)),V(tuple(BUN+(side-BUN)*.25))],9,.02,.002,r.randrange(3),.006,r.random()*6)
    # bun: coiled strands
    for k in range(330):
        a0=r.uniform(0,2*pi); tilt=V((r.gauss(0,.55),r.gauss(0,.55),1)).normalized()
        u=tilt.orthogonal().normalized(); w=tilt.cross(u)
        R=r.uniform(.05,.155); h=r.uniform(-.05,.05); arc_=r.uniform(2.5,5.5)
        pts=[V(tuple(BUN))+u*cos(a0+arc_*i/20)*R+w*sin(a0+arc_*i/20)*R+tilt*(h+sin(i*.5)*.012) for i in range(21)]
        add(pts,.0028,r.randrange(3))
    # soft waves framing the face, both sides
    tend=[([(PART,-.27,.99),(-.28,-.34,.88),(-.375,-.30,.66),(-.335,-.28,.46),(-.40,-.22,.28),(-.33,-.21,.10),(-.39,-.16,-.06)],110,.042,.027),
          ([(PART+.02,-.30,1.005),(.12,-.40,.945),(.31,-.33,.80),(.39,-.24,.60),(.345,-.22,.42),(.415,-.16,.22),(.34,-.14,.06),(.40,-.08,-.08)],120,.044,.028),
          ([(PART,-.22,.99),(-.30,-.24,.82),(-.42,-.12,.60),(-.37,-.08,.34),(-.45,.0,.14),(-.38,.02,-.02)],90,.05,.028),
          ([(.14,-.20,.99),(.34,-.18,.78),(.42,-.07,.56),(.38,-.02,.34),(.45,.06,.16),(.37,.10,-.02)],90,.05,.028)]
    for g,n,sp,wv in tend:
        clump([V(p) for p in g],n,sp,.0019,1,wv*.7,r.random()*6,17)
    for g in ([(-.2,-.33,.87),(-.29,-.36,.62),(-.25,-.355,.40),(-.29,-.31,.22)],[(.22,-.33,.84),(.30,-.33,.55),(.33,-.29,.30),(.28,-.28,.12)]):
        clump([V(p) for p in g],7,.012,.0012,2,.014,r.random()*6,20)
    # baby hairs: a soft, broken hairline
    baby=[]
    for i in range(420):
        x=r.uniform(-.29,.27); s_=1 if x>PART else -1
        z=float(hair_edge(np.float32(x)))+r.uniform(-.018,.035)
        def at_(x_,z_,off=.004):
            yy=-math.sqrt(max(.01,1-(x_/.337)**2-((z_-.6)/.408)**2))*.39+.035
            return V((x_,yy-off,z_))
        L=r.uniform(.03,.085)
        baby.append(([at_(x,z),at_(x+s_*L*.6,z+L*.25,.01),at_(x+s_*L,z-L*.1+r.uniform(-.01,.01),.012)],[.0008,.0006,.0001]))
    for x0,x1,z0,z1 in ((PART,.27,.93,.66),(PART+.01,.30,.90,.60),(PART,-.29,.91,.63),(PART,.20,.95,.74)):
        g=[V((x0,-.335,z0)),V(((x0+x1)/2,-.40,(z0+z1)/2+.07)),V((x1,-.33,z1)),V((x1*1.12,-.27,z1-.14))]
        clump(g,16,.016,.0010,2,.006,r.random()*6)
    for i,b in enumerate(bk[:0]): pass
    curves(baby,ms[2],res=0,name='baby')
    for i,b in enumerate(bk): curves(b,ms[i],res=0,name='hair%d'%i)

def head(pose):
    skin=rough_attr(mat('skin','d9a382',.46,sss=.042,attr=True,spec=.45))
    sdf_mesh(head_fn(pose),(-.4,-.45,-.45),(.4,.45,1.03),.0058,skin,skin_col(pose),smooth_it=3,name='head')
    look={'idle':(-.055,0),'happy':(-.055,0),'worry':(-.045,.05)}[pose]
    for s in (-1,1): eyeball(s,pose,look)
    lids_lashes(pose)
    if pose=='happy': teeth()
    hair(pose)
    gold=mat('gold','d9ae55',.25,1)
    for s in (-1,1):
        bpy_sphere((s*.348,.028,.352),.016,gold)
        bpy_sphere((s*.35,.026,.305),.022,mat('pearl','eee2d4',.15,coat=1),(1,1,1.15))

# ---------- body ----------
def torso_d(P,grow=0.0):
    M=P.copy(); M[...,0]=np.abs(M[...,0])
    d=ell(P,(0,.10,-.84),(.43,.27,.45))
    d=su(d,chain(M,[(0,.11,-.37),(.20,.11,-.52),(.43,.11,-.68)],[.14,.125,.12],.08),.17)
    d=su(d,ell(M,(.17,-.075,-.98),(.175,.18,.20)),.11)
    d=su(d,ell(P,(0,.09,-1.52),(.32,.23,.55)),.20)
    d=su(d,ell(P,(0,.09,-1.90),(.34,.24,.32)),.18)
    d=su(d,ell(P,(0,.11,-2.45),(.52,.32,.48)),.24)
    return d-grow
def creases(P,c,axis,freq,amp,rad2,seed=0.0):
    """sharp-edged folds around a point, running across `axis`"""
    c=np.array(c,F); a=np.array(axis,F); a=a/np.linalg.norm(a); q=P-c
    t=q@a; o=q-t[...,None]*a
    ph=t*freq+np.sin((o[...,0]+o[...,1]*1.7+o[...,2]*.8)*14+seed)*1.6
    w=np.exp(-(q*q).sum(-1)/rad2)
    return amp*w*(np.abs(np.sin(ph*.5))**.6*2-1.2)
def wrinkle(P,f,amp,seed):
    x,y,z=P[...,0],P[...,1],P[...,2]
    return amp*(np.sin(z*f+np.sin(x*7+seed)*2.2+y*5)*np.sin(x*f*.45+z*3+seed)+.5*np.sin((z+x*.8)*f*1.7+seed))

def vneck(P,top,bottom,half):
    """negative inside the V opening"""
    x,y,z=P[...,0],P[...,1],P[...,2]
    t=np.clip((z-bottom)/(top-bottom),0,1.4)
    return np.where(y<.1, np.maximum(np.abs(x)-half*t, bottom-z), 1.0)

def body(pose,arms):
    blouse=mat('blouse','f4ead8',.58,sheen=.35,sss=.02,weave=95)
    vest=mat('vest','74202f',.46,sheen=.6,weave=150,spec=.4)
    trou=mat('trou','22325a',.7,sheen=.3,weave=180)
    gold=mat('gold','d9ae55',.25,1)
    skin=mat('skin2','d9a382',.45,sss=.04,spec=.45)
    def shirt(P):
        x,z=P[...,0],P[...,2]
        d=torso_d(P,.012)+wrinkle(P,13,.009,1)+creases(P,(-.34,-.05,-.86),(.6,0,1),55,.010,.035)+creases(P,(.34,-.05,-.86),(-.6,0,1),55,.010,.035,2)
        d=ssub(d,vneck(P,-.34,-.95,.185),.015)
        d=ssub(d,cap(P,(0,.08,.2),(0,.1,-.46),.14),.02)
        d=np.maximum(d,-1.95-z)
        return d
    sdf_mesh(shirt,(-.85,-.4,-2.0),(.85,.55,-.2),.011,blouse,smooth_it=2)
    sdf_mesh(lambda P: torso_d(P,-.02),(-.8,-.35,-1.2),(.8,.5,-.25),.014,skin,smooth_it=2)
    def waist(P):
        x,y,z=P[...,0],P[...,1],P[...,2]
        d=torso_d(P,.038)+wrinkle(P,9,.0035,4)*np.clip((-z-1.2)*2,0,1)+creases(P,(0,-.1,-1.55),(.15,0,1),42,.006,.14,5)
        d=ssub(d,vneck(P,-.45,-1.52,.29),.012)
        arm=cap(np.stack([np.abs(x),y,z],-1),(.50,.11,-.60),(.62,.11,-1.20),.17,.145)
        d=ssub(d,arm,.015)
        d=np.maximum(d,z-(-.40))
        hem=-2.24+np.abs(x)*.30-.17*np.exp(-((np.abs(x)-.13)/.11)**2)
        d=np.maximum(d,hem-z)
        d=np.maximum(d,-(np.where(y<0,np.maximum(np.abs(x)-.006,z+1.52),1.0))+0.0) if False else d
        d=d+.012*np.exp(-(x/.008)**2)*(y<0)*(z<-1.5)
        return d
    sdf_mesh(waist,(-.8,-.4,-2.45),(.8,.55,-.35),.01,vest,smooth_it=2)
    ys=np.linspace(-.5,.1,600,dtype=F)
    def front(fn,x,z):
        P=np.stack([np.full(600,x,F),ys,np.full(600,z,F)],1); return float(ys[int(np.argmax(fn(P)<0))])
    for z in (-1.60,-1.79,-1.98,-2.16):
        bpy_sphere((.028,front(waist,.03,z)-.008,z),.027,gold,(1,.5,1))
    # lapel edges + welt pockets
    trim=mat('vtrim','4d1220',.45,sheen=.3)
    for s in (-1,1):
        pts=[]
        for i in range(21):
            t=i/20; z=-.56-t*.96; x=s*(.29*((z+1.52)/1.07)+.014)
            pts.append(V((x,front(waist,x,z)-.006,z)))
        curves([(pts,.012)],trim,res=3)
        pk=[V((s*x,front(waist,s*x,-1.93)-.004,-1.93+(x-.18)*.12)) for x in (.14,.19,.24,.29)]
        curves([(pk,.009)],trim,res=2)
    # collar: two folded points each side
    def collar(s):
        N=30; inner=[]; outer=[]
        def cloth_y(x,z): return front(lambda P:torso_d(P,.012),x,z)
        for i in range(N+1):
            t=i/N                                  # 0 = back of neck, 1 = front opening
            a=pi/2-s*t*2.45
            inner.append(V((.158*cos(a),.092+.158*sin(a),-.335-.10*t*t)))
            k=max(0,(t-.45)/.55)
            ox=s*(.0+.285*sin(t*pi*.62)) if t<.8 else s*(.265-(t-.8)*.55)
            oz=-.40-.24*t**1.4-.07*math.exp(-((t-.82)/.09)**2)
            if t<.45:
                q=V((.235*cos(a),.092+.235*sin(a),-.39-.10*t))
            else:
                oy=cloth_y(ox,oz)-.025
                q=V((.235*cos(a),.092+.235*sin(a),-.39-.10*t)).lerp(V((ox,oy,oz)),min(1,k*2.2))
            outer.append(q)
        vs=[]; 
        for j in range(5):
            u=j/4
            for i in range(N+1):
                p=inner[i].lerp(outer[i],u); p.z+=.035*sin(pi*u)*(1-i/N*.6); vs.append(tuple(p))
        fs=[(j*(N+1)+i,j*(N+1)+i+1,(j+1)*(N+1)+i+1,(j+1)*(N+1)+i) for j in range(4) for i in range(N)]
        me=bpy.data.meshes.new('col'); me.from_pydata(vs,[],fs); me.update()
        for p in me.polygons: p.use_smooth=True
        o=link(bpy.data.objects.new('col',me)); me.materials.append(blouse)
        so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.013; so.offset=0
        bv=o.modifiers.new('b','BEVEL'); bv.width=.004; bv.segments=2
    collar(-1); collar(1)
    # thin necklace with a small pendant
    nk=[]
    for i in range(41):
        t=i/40*2-1; x=t*.115; z=-.40-.30*(1-t*t)**1.0
        nk.append(V((x,front(lambda P:su(torso_d(P,-.02),cap(P,(0,.075,-.05),(0,.1,-.5),.125,.14),.06),x,z)-.008,z)))
    curves([(nk,.0055)],gold,res=2)
    bpy_sphere((0,nk[20].y-.008,nk[20].z-.03),.028,gold,(.75,.5,1.15))
    # trousers
    def legs(P):
        x,y,z=P[...,0],P[...,1],P[...,2]
        M=np.stack([np.abs(x),y,z],-1)
        d=ell(P,(0,.11,-2.44),(.52,.32,.44))
        d=su(d,chain(M,[(.25,.11,-2.55),(.265,.09,-3.45),(.29,.10,-4.35),(.30,.11,-5.1)],[.275,.195,.15,.14],.06),.10)
        d=d+wrinkle(P,8,.006,9)*np.clip((-z-2.6),0,1)
        d=d+.014*np.exp(-((np.abs(x)-.245)/.012)**2)*(y<0)*(z<-2.8)*-.6
        d=ssub(d,np.maximum(np.abs(x)-.018-np.clip(-2.95-z,0,3)*.02,z+2.72),.03)
        return np.maximum(d,z-(-2.16))
    sdf_mesh(legs,(-.75,-.35,-5.0),(.75,.55,-2.1),.016,trou,smooth_it=2)
    def belt(P):
        d=torso_d(P,.03); return np.maximum(np.maximum(d,P[...,2]+2.17),-2.29-P[...,2])
    sdf_mesh(belt,(-.75,-.35,-2.32),(.75,.55,-2.14),.011,mat('belt','3a2216',.35,coat=.3),smooth_it=1)
    for s,a in arms.items(): arm(s,a,blouse,skin,gold)

def arm(s,a,blouse,skin,gold):
    sh=V((s*.46,.11,-.68)); el=V(a['el']); wr=V(a['wr'])
    d1=(el-sh); d2=(wr-el).normalized()
    cuff=el+d2*.17
    def sleeve(P):
        d=chain(P,[tuple(sh),tuple(sh.lerp(el,.5)),tuple(el),tuple(cuff)],[.118,.108,.108,.098],.05)
        d=d+creases(P,tuple(el),tuple(d1.normalized()+d2),70,.011,.045,s*2)+creases(P,tuple(sh.lerp(el,.18)),tuple(d1.normalized()+V((s*.8,0,0))),48,.008,.04,s)+wrinkle(P,11,.004,s)
        # keep the cuff end flat
        n=np.array(d2,F); qc=P-np.array(cuff,F); d=np.where(norm(qc)<.26,np.maximum(d,qc@n),d)
        for k,o in enumerate((0,-.055)):
            c=np.array(cuff+d2*o,F); q=P-c; h=q@n; rr=norm(q-h[...,None]*n)
            d=su(d,np.hypot(rr-.092-k*.006,h)-.028,.008)
        return d
    lo=[min(sh[i],el[i],cuff[i])-.25 for i in range(3)]; hi=[max(sh[i],el[i],cuff[i])+.25 for i in range(3)]
    sdf_mesh(sleeve,lo,hi,.011,blouse,smooth_it=2)
    hand(s,el.lerp(wr,.12),wr,V(a['dir']),V(a['nrm']),a.get('curl',[.25,.35,.45,.55]),a.get('thumb',0),skin)

def hand(s,fore,wr,direction,normal,curl,thumb_curl,skin):
    """direction: wrist->fingers, normal: out of the back of the hand"""
    d=direction.normalized(); n=(normal-d*normal.dot(d)).normalized(); lat=d.cross(n)*s   # towards thumb
    parts=[([fore,wr],[.082,.058])]
    base=wr+d*.035
    for i,(off,L) in enumerate(((.060,.235),(.020,.265),(-.021,.245),(-.060,.19))):
        k=base+d*.165+lat*off-n*.004*abs(i-1)
        parts.append(([wr+d*.02+lat*off*.55,k],[.050,.033]))
        p=k; ang=0; pts=[k]; 
        for j,fr in enumerate((.45,.32,.23)):
            ang+=curl[i]*(1.0 if j else .7)
            p=p+(d*cos(ang)-n*sin(ang))*L*fr+lat*off*.06
            pts.append(p)
        parts.append((pts,[.031,.027,.0235,.019]))
    t0=wr+d*.035+lat*.045-n*.015
    t1=t0+(d*.72+lat*.62-n*.3).normalized()*.11
    t2=t1+(d*.9+lat*(.25-thumb_curl*.6)-n*(.3+thumb_curl*.5)).normalized()*.085
    t3=t2+(d*.95+lat*(.05-thumb_curl*.6)-n*(.3+thumb_curl*.4)).normalized()*.065
    parts.append(([wr,t0,t1,t2,t3],[.052,.055,.038,.029,.021]))
    def fn(P):
        out=None
        for pts,r in parts:
            c=chain(P,[tuple(p) for p in pts],r,.008)
            out=c if out is None else su(out,c,.016)
        return out
    allp=[p for pts,_ in parts for p in pts]
    lo=[min(p[i] for p in allp)-.1 for i in range(3)]; hi=[max(p[i] for p in allp)+.1 for i in range(3)]
    sdf_mesh(fn,lo,hi,.0065,skin,smooth_it=2,name='hand')

# ---------- props ----------
def blueprint(a,b,r=.085):
    paper=mat('bp','28598c',.75); back=mat('bpb','dfe6ea',.7); line=mat('bpl','bcd6ee',.6); gold=mat('gold','d9ae55',.25,1)
    a=V(a); b=V(b); ax=(b-a).normalized(); u=ax.orthogonal().normalized(); w=ax.cross(u); L=(b-a).length
    def ring(rr,t,th): return a+ax*L*t+(u*cos(th)+w*sin(th))*rr
    def shell(rr,t0,t1,m,turn=2*pi,nm=40):
        vs=[tuple(ring(rr*(1+.10*i/nm if turn>6 else 1),t,turn*i/nm)) for t in (t0,t1) for i in range(nm+1)]
        fs=[(i,i+1,i+nm+2,i+nm+1) for i in range(nm)]
        me=bpy.data.meshes.new('bp'); me.from_pydata(vs,[],fs); me.update()
        for p in me.polygons: p.use_smooth=True
        o=link(bpy.data.objects.new('bp',me)); me.materials.append(m)
        so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.008
    shell(r,0,1,paper,2*pi+.5,60); shell(r*.72,-.012,1.012,back); shell(r*.45,-.02,1.02,back)
    for t in (.07,.13,.9): curves([([ring(r*1.11,t,th*pi/20) for th in range(41)],.0045)],line)
    for t in (.3,.34): curves([([ring(r*1.13,t,th*pi/20) for th in range(41)],.008)],gold)

# ---------- poses ----------
ARMS={
 'idle':{ -1:{'el':(-.68,-.06,-1.62),'wr':(-.54,-.46,-1.50),'dir':(1,-.05,.22),'nrm':(-.05,-1,0),'curl':[1.0,1.1,1.2,1.25],'thumb':.8},
           1:{'el':(.62,.10,-1.66),'wr':(.66,.0,-2.62),'dir':(0,-.1,-1),'nrm':(1,-.3,0),'curl':[.3,.4,.5,.6]}},
 'happy':{-1:{'el':(-.66,-.14,-1.56),'wr':(-.15,-.54,-1.20),'dir':(.6,-.05,.8),'nrm':(-.6,-.8,.1),'curl':[.75,.85,.95,1.0],'thumb':.5},
           1:{'el':(.66,-.14,-1.56),'wr':(.15,-.55,-1.19),'dir':(-.6,-.05,.8),'nrm':(.6,-.8,.1),'curl':[.75,.85,.95,1.0],'thumb':.5}},
 'worry':{-1:{'el':(-.62,-.22,-1.54),'wr':(.26,-.40,-1.46),'dir':(1,.3,.1),'nrm':(0,-.6,.8),'curl':[.7,.8,.9,1.0],'thumb':.5},
           1:{'el':(.62,-.26,-1.53),'wr':(-.25,-.55,-1.36),'dir':(-1,.12,.16),'nrm':(0,-1,.25),'curl':[.35,.45,.55,.65],'thumb':.3}},
}

def area(loc,target,energy,color,size):
    l=bpy.data.lights.new('a','AREA'); l.energy=energy; l.color=lin(color)[:3]; l.size=size; l.shape='DISK'
    o=link(bpy.data.objects.new('a',l)); o.location=loc
    o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o

def build(pose):
    bpy.ops.wm.read_factory_settings(use_empty=True); _M.clear()
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.use_denoising=True; c.use_adaptive_sampling=True
    c.adaptive_threshold=.02; c.max_bounces=6; c.samples=A.samples; c.sample_clamp_indirect=4
    s.render.film_transparent=True; s.view_settings.view_transform='Standard'; s.view_settings.exposure=.22
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True
    bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=lin('8d8fa8'); bg.inputs[1].default_value=.42
    def group(before,piv,scale,shift,rot,name):
        e=link(bpy.data.objects.new(name,None)); e.location=piv
        bpy.context.view_layer.update()
        for o in set(s.objects)-before-{e}:
            o.parent=e; o.matrix_parent_inverse.translation=-piv
        e.location=(piv.x,piv.y+shift[1],piv.z+shift[2]); e.scale=(scale,scale,scale); e.rotation_euler=rot
    before=set(s.objects)
    head(pose)
    group(before,V((0,.07,-.05)),HS,(0,0,-.265),
          {'idle':(0,rad(7),rad(HYAW)),'happy':(rad(-2),rad(-7),rad(HYAW)),'worry':(rad(5),rad(7),rad(HYAW))}[pose],'neckpivot')
    before=set(s.objects)
    if not A.face:
        body(pose,ARMS[pose])
        if pose=='idle': blueprint((-.20,-.50,-1.80),(-.68,-.26,-.50),.09)
    else:
        body(pose,{})
    group(before,V((0,.10,-.6)),1.0,(0,0,0),(0,0,rad(19)),'torso')
    area((-3.4,-4.6,2.6),(0,0,-.3),260,'ffdcba',2.8)    # warm key, upper left
    area((3.6,-4.5,-.2),(0,0,-.7),85,'dcd8ff',4.0)      # soft fill
    area((2.2,2.0,1.5),(0,0,.1),170,'ffc056',.8)        # thin gold rim
    area((-2.4,2.4,.8),(0,0,-.3),105,'ffc868',.8)
    area((-.5,-5,-.9),(0,0,.1),32,'fff0e6',1.5)

HS,HYAW=1.31,3
def cam(cx,cz,height,wpx,hpx,dist=18):
    c=bpy.data.cameras.new('c'); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.lens=36*dist/height
    o=link(bpy.data.objects.new('c',c)); o.location=(cx,-dist,cz); o.rotation_euler=(rad(90),0,0)
    s=bpy.context.scene; s.camera=o; s.render.resolution_x=int(wpx*A.res); s.render.resolution_y=int(hpx*A.res)

def render(name):
    s=bpy.context.scene; r=s.render; os.makedirs(OUT,exist_ok=True)
    r.image_settings.file_format='WEBP'; r.image_settings.color_mode='RGBA'; r.image_settings.quality=90
    r.filepath=os.path.join(OUT,name+'.webp'); bpy.ops.render.render(write_still=True)

pose='idle' if A.pose=='head' else A.pose
build(pose)
if A.face: cam(0,.22,1.9,600,700); render('face_'+pose)
elif A.pose=='head': cam(0,.16,2.3,300,300); render('selin_head')
else:
    cam(-.02,-.46,3.36,800,1000); render('selin_'+pose)
