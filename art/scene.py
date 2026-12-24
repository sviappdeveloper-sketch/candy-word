"""Backgrounds and logo plate. usage: python scene.py [--what menu,game,ribbon] [--res 1.0] [--samples 128] [--out DIR]"""
import bpy, math, random, argparse, os, sys, tempfile
from math import sin, cos, pi, radians as rad
from mathutils import Vector as V, noise
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hero import lin, mat, link, mesh_obj, ball, tube, blend, lathe, area, camera, setup, _M

HAZE='ffd3dc'
def hm(col,h=0.0,rough=0.45,coat=0.1,emit=0.0,metal=0.0):
    """material with aerial perspective h in 0..1"""
    n='%s_%d_%d_%d_%d'%(col,int(h*100),int(rough*100),int(emit*100),int(metal*10))
    if n in _M: return _M[n]
    a=[int(col[i:i+2],16) for i in (0,2,4)]; b=[int(HAZE[i:i+2],16) for i in (0,2,4)]
    c=''.join('%02x'%int(x*(1-h*0.75)+y*h*0.75) for x,y in zip(a,b))
    m=mat(n,c,rough,metal=metal*(1-h),coat=coat)
    e=emit+h*0.22
    if e:
        I=m.node_tree.nodes['Principled BSDF'].inputs
        I['Emission Color'].default_value=lin(c if emit>=h*0.22 else HAZE); I['Emission Strength'].default_value=e
    return m

def at(o,x,y,z): o.location=(o.location.x+x,o.location.y+y,o.location.z+z); return o
def spin(prof,c,m,seg=64,wave=None,sub=0):
    return at(lathe(prof,m,seg=seg,wave=wave,sub=sub),*c)
def ring(c,r,thick,m,squash=1.0,a0=0,a1=None):
    x,y,z=c
    return tube([(x+r*cos(2*pi*i/40),y+r*sin(2*pi*i/40)*squash,z) for i in range(40)],thick,m,n=2,res=4,closed=True)

def cyl(c,r,h,m,bev=0.12,top=None):
    rt=r if top is None else top; b=min(bev,h*0.45,r*0.4)
    return spin([(0.01,0),(r-b,0),(r,b*0.35),(r,b),(rt,h-b),(rt,h-b*0.35),(rt-b,h),(0.01,h)],c,m,seg=48)

def scoop(c,r,m,drips=9,h=0.0):
    x,y,z=c
    ball(c,r,m,sc=(1,1,0.9),sub=4)
    def w(t,i,n):
        return (1, -r*0.42*max(0,sin(t*drips/2+x))**6 if i==0 else (-r*0.2*max(0,sin(t*drips/2+x))**6 if i==1 else 0))
    spin([(r*1.02,-r*0.22),(r*1.08,-r*0.08),(r*1.01,r*0.12),(r*0.8,r*0.3)],c,m,seg=96,wave=w,sub=1)

def flag(c,L,col,h=0.0):
    x,y,z=c; gold=hm('ffc43a',h,0.25,metal=1)
    tube([(x,y,z),(x,y,z+L)],L*0.035,gold,n=2,res=3)
    ball((x,y,z+L),L*0.08,gold)
    n=12; vs=[]; fs=[]
    for i in range(n+1):
        u=i/n; w=0.24*L*(1-u*0.85); zz=z+L*0.78+0.06*L*sin(u*7)
        for s in (1,-1): vs.append((x+u*L*0.85, y+0.08*L*sin(u*9), zz+s*w))
    for i in range(n): fs.append((2*i,2*i+2,2*i+3,2*i+1))
    o=mesh_obj('flag',vs,fs,hm(col,h,0.5)); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=L*0.04

def cone_roof(c,r,H,m,line,h=0.0):
    """ice-cream cone turned into a roof: waffle lattice"""
    x,y,z=c
    spin([(r*1.12,0),(r*1.1,0.1),(r*0.8,H*0.28),(r*0.45,H*0.62),(0.10,H*0.97),(0.01,H)],c,m,seg=48)
    R=lambda t: r*(1.1-1.05*t)
    for k in range(9):
        for d in (1,-1):
            pts=[(x+R(t)*cos(k*2*pi/9+d*t*2.6),y+R(t)*sin(k*2*pi/9+d*t*2.6),z+H*t) for t in [i/16*0.9 for i in range(17)]]
            tube(pts,max(0.025,r*0.035),line,n=2,res=3)

def dome(c,r,col,h,H=None):
    H=H or r*1.15
    m=hm(col,h,0.28,coat=0.6,emit=0.04)
    spin([(r*1.04,0),(r*1.08,H*0.12),(r*0.98,H*0.45),(r*0.72,H*0.78),(r*0.36,H*0.96),(0.01,H)],c,m,seg=48,sub=1)
    sug=hm('fff6fb',h,0.3,emit=0.15); rnd=random.Random(int(c[0]*91+c[2]*7)+5)
    prof=[(1.07,0.12),(0.98,0.45),(0.72,0.78),(0.36,0.96)]
    for _ in range(55):
        k=rnd.randrange(3); t=rnd.random(); a=rnd.uniform(pi,2*pi)
        rr=r*(prof[k][0]*(1-t)+prof[k+1][0]*t); zz=H*(prof[k][1]*(1-t)+prof[k+1][1]*t)
        ball((c[0]+rr*cos(a),c[1]+rr*sin(a),c[2]+zz),r*0.028,sug,sub=1)

def window(x,y,z,w,h_,h=0.0):
    gold=hm('ffc43a',h,0.25,metal=1); glow=hm('ffd878',h*0.5,0.3,emit=0.55)
    pts=[(x-w,y,z),(x-w,y,z+h_),(x-w*0.7,y,z+h_+w*0.75),(x,y,z+h_+w*1.05),(x+w*0.7,y,z+h_+w*0.75),(x+w,y,z+h_),(x+w,y,z)]
    vs=[(p[0],y+0.02,p[2]) for p in pts]
    mesh_obj('win',vs,[tuple(range(len(vs)))],glow,smooth=False)
    tube(pts+[(x,y,z-0.02)],w*0.17,gold,n=3,res=4,closed=True)
    tube([(x,y-0.03,z),(x,y-0.03,z+h_+w)],w*0.07,gold,n=2,res=3)
    tube([(x-w,y-0.03,z+h_*0.7),(x+w,y-0.03,z+h_*0.7)],w*0.07,gold,n=2,res=3)

def marsh_tower(c,r,H,cols,h):
    x,y,z=c; seg=H/len(cols)
    for i,col in enumerate(cols):
        cyl((x,y,z+i*seg),r*(1.0 if i%2==0 else 0.96),seg*1.02,hm(col,h,0.55),bev=seg*0.3)

def wafer_tower(c,r,H,h,col='f7c57a'):
    x,y,z=c
    cyl(c,r,H,hm(col,h,0.6),bev=0.15)
    ln=hm('dc9448',h,0.6)
    k=int(H/(r*0.55))+1
    for i in range(1,k): ring((x,y,z+H*i/k),r*1.005,r*0.045,ln)
    for j in range(16):
        a=2*pi*j/16; tube([(x+r*cos(a),y+r*sin(a),z+0.1),(x+r*cos(a),y+r*sin(a),z+H-0.1)],r*0.028,ln,n=1,res=2)

def tower(x,y,z,r,H,kind,roof,h=0.0,win=True):
    gold=hm('ffc43a',h,0.25,metal=1); cream=hm('fff1dc',h,0.45)
    if kind=='wafer': wafer_tower((x,y,z),r,H,h)
    else: marsh_tower((x,y,z),r,H,['ffc2dd','fff3ea','ffc2dd','fff3ea','ffc2dd'],h)
    ring((x,y,z+0.12),r*1.06,r*0.11,gold)
    scoop_z=z+H
    cyl((x,y,z+H-0.1),r*1.18,r*0.3,cream)
    for j in range(12):
        a=2*pi*j/12; ball((x+r*1.16*cos(a),y+r*1.16*sin(a),z+H-0.1),r*0.17,cream,sub=2)
    zz=z+H+r*0.18
    if roof[0]=='cone':
        RH=r*2.6
        cone_roof((x,y,zz),r,RH,hm(roof[1],h,0.4,coat=0.3),hm(roof[2],h,0.4),h)
        ring((x,y,zz+0.05),r*1.13,r*0.09,gold)
        scoop((x,y,zz+RH*0.93),r*0.30,hm(roof[3],h,0.35,coat=0.4),drips=7)
        flag((x,y,zz+RH*0.93+r*0.2),r*1.3,roof[3],h)
    else:
        dome((x,y,zz),r*1.04,roof[1],h)
        ball((x,y,zz+r*1.25),r*0.17,gold)
        flag((x,y,zz+r*1.3),r*1.3,roof[2],h)
    if win:
        window(x,y-r-0.04,z+H*0.55,r*0.27,r*0.5,h)

def palace(h=0.06):
    gold=hm('ffc43a',h,0.25,metal=1); cream=hm('fff1dc',h,0.45); pink=hm('ff86bd',h,0.35,coat=0.4)
    # cake plinth with dripping icing
    for r,z,H,col in ((8.6,-0.2,1.5,'f7a8c9'),(7.3,1.2,1.0,'fff1dc')):
        o=cyl((0,1.5,z),r,H,hm(col,h,0.5),bev=0.3); 
        def w(t,i,n,z=z):
            return (1, -0.75*max(0,sin(t*19+2*sin(t*5)))**5 if i==0 else 0)
        spin([(r*1.015,H*0.72),(r*1.02,H*0.9),(r*0.99,H*1.04),(r*0.9,H*1.07)],(0,1.5,z),hm('ff6fae' if z<0 else '9fe8cf',h,0.3,coat=0.5),seg=240,wave=w,sub=1)
    # back towers
    tower(-4.3,4.0,2.1,1.0,7.2,'marsh',('cone','b58cf0','e8d3ff','ff6fae'),h+0.14)
    tower(4.3,4.0,2.1,1.0,7.2,'marsh',('cone','6fd9c4','d9fff2','ff9a4d'),h+0.14)
    tower(0,3.5,2.1,2.1,8.0,'wafer',('cone','ff6fae','ffd1e6','7fd8ff'),h+0.08,win=False)
    for x in (-0.75,0.75): window(x,1.35,7.9,0.42,0.9,h)
    # keep
    cyl((0,1.0,2.1),3.6,3.9,cream,bev=0.35)
    ring((0,1.0,5.95),3.62,0.22,gold); ring((0,1.0,2.35),3.66,0.2,pink)
    for j in range(20):
        a=2*pi*j/20; ball((3.55*cos(a),1.0+3.55*sin(a),6.1),0.36,hm(('ff86bd','8fe3cb','ffd45e','b99cf5')[j%4],h,0.25,coat=0.7,emit=0.04),sc=(1,1,1.2))
    dome((0,1.0,6.1),2.5,'ff5ea6',h,H=2.3)
    ball((0,1.0,8.55),0.32,gold); flag((0,1.0,8.6),1.5,'ffd23f',h)
    for x in (-2.15,2.15): window(x,1.0-math.sqrt(3.6**2-x*x)-0.12,3.8,0.4,0.75,h)
    # front towers
    tower(-6.0,-0.6,1.0,1.25,4.6,'wafer',('dome','8fe3cb','ff6fae'),h)
    tower(6.0,-0.6,1.0,1.25,4.6,'wafer',('dome','b99cf5','ff9a4d'),h)
    tower(-3.2,-2.7,1.6,0.9,4.4,'marsh',('cone','ff9a4d','ffe0b0','ff5ea6'),h)
    tower(3.2,-2.7,1.6,0.9,4.4,'marsh',('cone','7fc8ff','e0f4ff','ffd23f'),h)
    # gate
    y=-3.35
    pts=[(-1.35,y,1.2),(-1.35,y,3.2),(-0.95,y,4.15),(0,y,4.5),(0.95,y,4.15),(1.35,y,3.2),(1.35,y,1.2)]
    cyl((0,-2.2,1.2),1.7,2.3,cream,bev=0.3)
    y=-3.95
    pts=[(p[0],y,p[2]) for p in pts]
    mesh_obj('door',pts,[tuple(range(7))],hm('8a3f2a',h,0.5),smooth=False)
    for x in (-0.9,-0.45,0,0.45,0.9): tube([(x,y-0.03,1.2),(x,y-0.03,4.1-abs(x)*0.5)],0.05,hm('5e2718',h),n=1,res=2)
    tube(pts,0.28,gold,n=6)
    for i,p in enumerate(catp(pts,11)): ball((p[0],y-0.25,p[2]),0.18,hm(('ff5ea6','7fe0c8','ffd45e')[i%3],h,0.2,coat=1,emit=0.08))
    for s in (-1,1): ball((s*0.3,y-0.12,2.6),0.13,gold)

def catp(pts,n):
    L=[0]
    for a,b in zip(pts,pts[1:]): L.append(L[-1]+(V(b)-V(a)).length)
    out=[]
    for i in range(n):
        d=L[-1]*(i+0.5)/n; k=next(j for j in range(len(L)-1) if L[j+1]>=d)
        out.append(V(pts[k]).lerp(V(pts[k+1]),(d-L[k])/(L[k+1]-L[k])))
    return out

def terrain(x0,x1,y0,y1,fz,m,nx=120,ny=60):
    vs=[(x,y,fz(x,y)) for j in range(ny+1) for y in [y0+(y1-y0)*j/ny] for i in range(nx+1) for x in [x0+(x1-x0)*i/nx]]
    fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    return mesh_obj('terr',vs,fs,m)

def bezier_y(y,keys):
    """smooth x(y) through [(y,x,width)]"""
    keys=sorted(keys)
    for (a,xa,wa),(b,xb,wb) in zip(keys,keys[1:]):
        if a<=y<=b:
            t=(y-a)/(b-a); t=t*t*(3-2*t); return xa+(xb-xa)*t, wa+(wb-wa)*t
    k=keys[0] if y<keys[0][0] else keys[-1]; return k[1],k[2]

def ground_z(x,y):
    d=max(0,min(1,(abs(x)-7)/10))
    return -0.3+d*1.3*(0.6+0.4*sin(x*0.3+y*0.17))+0.12*sin(x*0.45)*cos(y*0.31) - (0.25 if y>-6 else 0)*0

def lolly(x,y,z,H,cols,h,tilt=0.0,ph=0.0):
    r=H*0.30
    c=V((x+H*tilt,y,z+H))
    tube([(x,y,z-0.2),(x+H*tilt*0.5,y,z+H*0.5),(c.x,y,c.z-r*0.8)],H*0.035,hm('fff4ea',h,0.35),n=4,res=5)
    ball(c,r,hm(cols[0],h,0.18,coat=0.8,emit=0.05),sc=(1,0.33,1),sub=3)
    for k in range(3):
        pts=[];rr=[]
        for i in range(36):
            t=i/35; rad_=r*(0.03+0.93*t); th=ph+k*2*pi/3+t*4.6
            pts.append(c+V((rad_*cos(th),-r*0.33*math.sqrt(max(0,1-(rad_/r*0.98)**2)),rad_*sin(th))))
            rr.append(r*(0.035+0.08*sin(pi*min(1,t*0.92+0.04))**0.6))
        tube(pts,rr,hm(cols[1],h,0.18,coat=0.8,emit=0.08),n=2,res=4)
    tube([c+V((r*cos(2*pi*i/36),0,r*sin(2*pi*i/36))) for i in range(36)],r*0.10,hm(cols[2],h,0.18,coat=0.8),n=2,res=4,closed=True)

def cloud(c,s,col,h,seed):
    r=random.Random(seed); c=V(c); parts=[(c,s)]
    for i in range(12):
        dx=r.uniform(-2.2,2.2)
        parts.append((c+V((dx*s,r.uniform(-0.4,0.4)*s,r.uniform(-0.25,0.55)*s*(1-abs(dx)/3))),s*r.uniform(0.45,0.8)*(1-abs(dx)/4)))
    blend(parts,s*0.08,hm(col,h,0.9,coat=0,emit=0.16),smooth=5)

def sky(top,mid,low,strength):
    w=bpy.context.scene.world; nt=w.node_tree; bg=nt.nodes['Background']
    tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); rp=nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs['Z'],rp.inputs[0])
    e=rp.color_ramp.elements; e[0].position=0.04; e[0].color=lin(low); e[1].position=0.40; e[1].color=lin(top)
    m=rp.color_ramp.elements.new(0.17); m.color=lin(mid)
    nt.links.new(rp.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=strength

def sun(dirv,strength,color,angle):
    l=bpy.data.lights.new('s','SUN'); l.energy=strength; l.color=color; l.angle=rad(angle)
    o=link(bpy.data.objects.new('s',l)); o.rotation_euler=V(dirv).to_track_quat('-Z','Y').to_euler(); o.rotation_euler=(-V(dirv)).to_track_quat('Z','Y').to_euler()

def menu():
    sky('74b4ff','ffcfe4','ffdca8',0.80)
    sun((0.55,0.6,-0.55),2.35,(1.0,0.84,0.62),12)
    sun((-0.7,0.3,-0.3),0.55,(0.7,0.78,1.0),30)
    sun((-0.2,-0.6,-0.45),1.1,(1.0,0.55,0.8),20)
    palace()
    random.seed(11)
    # ground
    terrain(-45,45,-48,9,ground_z,hm('86dcae',0.0,0.75,coat=0))
    # far hills
    for y,amp,base,col,h,ph in ((13,6.0,-0.2,'ff86bd',0.14,0.4),(25,10.0,0.2,'6fd8b0',0.34,2.2),(43,14.0,0.6,'ee8fd0',0.52,4.1),(70,20.0,0.5,'a98ae8',0.68,1.3)):
        def fz(x,yy,y=y,amp=amp,base=base,ph=ph):
            u=(yy-y)/9
            return -1+(base+1+amp*(0.55+0.45*sin(x*0.19+ph))*(0.75+0.25*sin(x*0.47+ph*2)))*max(0,1-u*u)
        terrain(-70,70,y-9,y+9,fz,hm(col,h,0.8,coat=0),nx=200,ny=24)
        for k in range(16):
            x=random.uniform(-32,32)
            if abs(x)<10 and y<30: continue
            lolly(x,y,fz(x,y)-0.3,random.uniform(1.6,2.8),random.choice([('ff6fae','fff0f8','ffd23f'),('7fd8ff','ffffff','b99cf5'),('ffb13d','fff3d0','ff6fae')]),h)
    # syrup river
    rv=hm('c80a58',0.0,0.12,coat=0.3,emit=0.05)
    def ry(x): return -12.5+2.2*sin(x*0.17+0.6)+0.8*sin(x*0.43)
    for dy,m,zz,w in ((0,hm('ffd9a0',0,0.6),0.02,2.6),(0,rv,0.08,2.1)):
        vs=[];fs=[]
        for i in range(161):
            x=-32+i*0.4
            for s in (-1,1): vs.append((x,ry(x)+s*w,ground_z(x,ry(x))+zz+0.06))
        for i in range(160): fs.append((2*i,2*i+2,2*i+3,2*i+1))
        mesh_obj('river',vs,fs,m)
    for s,dy in ((-1,0),(1,0)):
        tube([(x,ry(x)+s*2.25,ground_z(x,ry(x))+0.12) for x in [-32+i*1.0 for i in range(65)]],0.17,hm('fff1f6',0,0.35),n=3)
    for x in (-9,-6.5,7,10.5,-13):
        ball((x,ry(x)+random.uniform(-1,1),0.0),random.uniform(0.2,0.4),hm('ffe0f0',0,0.1,coat=1,emit=0.15),sc=(1.4,1,0.4))
    # cookie path
    keys=[(-48,0.0,3.4),(-34,1.8,3.0),(-23,-2.4,2.4),(-13,1.5,1.9),(-5,0.0,1.5)]
    def pz(x,y): 
        bridge=max(0,1-((y-ry(x))/3.0)**2)*0.75
        return ground_z(x,y)+0.17+bridge
    vs=[];fs=[];L=[];R=[]
    for i in range(141):
        y=-48+i*0.31
        x,w=bezier_y(y,keys)
        for s in (-1,-0.5,0,0.5,1): vs.append((x+s*w,y,pz(x,y)))
        L.append((x-w,y,pz(x,y)+0.1)); R.append((x+w,y,pz(x,y)+0.1))
    for i in range(140):
        for j in range(4): a=i*5+j; fs.append((a,a+1,a+6,a+5))
    mesh_obj('path',vs,fs,hm('ffdca6',0,0.75,coat=0))
    for E in (L,R): tube(E[::3],0.20,hm('e8a558',0,0.6),n=3)
    y=-45.0; k=0
    while y<-6:
        x,w=bezier_y(y,keys)
        cx=x+(0.3 if k%2 else -0.3)*w
        rr=w*0.30
        o=cyl((cx,y,pz(cx,y)-0.02),rr,0.14,hm('e7a352',0,0.6),bev=0.08)
        for q in range(5):
            a=random.random()*6.28; d=random.random()*rr*0.7
            ball((cx+d*cos(a),y+d*sin(a),pz(cx,y)+0.12),rr*0.11,hm('7a3f24',0,0.4),sc=(1,1,0.6),sub=2)
        y+=w*0.62; k+=1
    # lollipop trees and gumdrops
    pal=[('ff5ea6','fff0f8','ffd23f'),('58c9ff','ffffff','b06cff'),('ffa033','fff3d0','ff4f8e'),('a877f0','f3e6ff','6fe0c4'),('5fd9b0','f0fff8','ff6fae')]
    for x,y,H,i,t in ((-8.3,-7,6.0,0,0.03),(8.6,-6,6.8,1,-0.03),(-10.5,-2,7.8,3,-0.02),(11.0,0,7.0,2,0.02),
                      (-7.3,-19,4.2,2,0.05),(8.0,-20,3.8,3,-0.05),(-12,-14,5.0,4,0),(12.5,-13,5.4,0,0),(-6.2,-32,2.2,4,0.05),(6.6,-30,2.6,1,-0.06),(-8.5,4,6,4,0),(9,5,5.5,0,0)):
        lolly(x,y,ground_z(x,y),H,pal[i],0.04 if y>-8 else 0,t,ph=x)
    for x,y,r,col in ((-7.6,-7.6,1.1,'b06cff'),(7.4,-7.2,1.0,'ffb13d'),(-9.3,-6.5,0.7,'5fd9b0'),(9.6,-8,0.8,'ff5ea6'),
                      (-5.6,-25,0.65,'ff5ea6'),(-6.5,-26,0.45,'ffd23f'),(5.8,-24,0.6,'58c9ff'),(6.6,-36,0.5,'b06cff'),(-4.8,-37,0.4,'ffb13d'),(5.0,-18,0.55,'5fd9b0')):
        dome((x,y,ground_z(x,y)-0.05),r,col,0.0)
    for _ in range(260):
        x=random.uniform(-9,9); y=random.uniform(-42,-16); px,w=bezier_y(y,keys)
        if abs(x-px)<w+0.4: continue
        ball((x,y,ground_z(x,y)+0.05),random.uniform(0.05,0.11),hm(random.choice(['ffffff','ff8cc0','ffe066','b99cf5']),0,0.4,emit=0.1),sc=(1,1,0.6),sub=1)
    # clouds (below the calm logo area)
    cloud((-13,10,13.5),1.9,'ffe3f2',0.15,1); cloud((14,12,16.0),2.1,'fff0f6',0.2,2)
    cloud((-17,30,21),2.0,'f8dcff',0.35,3); cloud((19,35,9),2.6,'ffd6ea',0.4,4)
    cloud((-11,-1,0.3),1.1,'ffc6e2',0.0,5); cloud((11.5,-2,0.3),1.2,'e6ccff',0.0,6)
    c=camera((0,-60,9),(0,0,9),50,900,1600); c.data.shift_y=-0.075

def arch(x,y,z0,w,h_,m,thick,pointed=1.0,n=24):
    pts=[(x-w,y,z0),(x-w,y,z0+h_*0.5),(x-w,y,z0+h_)]
    pts+=[(x+w*cos(a),y,z0+h_+w*sin(a)*pointed) for a in [pi-pi*i/n for i in range(1,n)]]
    pts+=[(x+w,y,z0+h_),(x+w,y,z0+h_*0.5),(x+w,y,z0)]
    tube(pts,thick,m,n=3,res=5); return pts

def game():
    w=bpy.context.scene.world.node_tree.nodes['Background']; w.inputs[0].default_value=lin('4a1a6e'); w.inputs[1].default_value=0.55
    wall=mat('wall','5a2085',0.6); wall2=mat('wall2','74309c',0.5); col=mat('col','a04fc0',0.3,coat=0.4)
    gold=mat('gold','e8a83a',0.28,metal=1.0); pink=mat('pk','d0479a',0.35,coat=0.3); cream=mat('cr','d9a8d8',0.4)
    glass=mat('glass','ffd590',0.3,emit=1.5); glass2=mat('glass2','ff9ec8',0.3,emit=1.1); bokeh=mat('bk','ffe2a0',0.3,emit=4.0)
    mesh_obj('back',[(-20,9,-2),(20,9,-2),(20,9,32),(-20,9,32)],[(0,1,2,3)],wall,smooth=False)
    # floor tiles
    for i in range(-6,7):
        for j in range(-11,5):
            x,y=i*2.0,j*2.0
            mesh_obj('t',[(x,y,0),(x+2,y,0),(x+2,y+2,0),(x,y+2,0)],[(0,1,2,3)],mat('f%d'%((i+j)%2),('4c1a70','6c2a8c')[(i+j)%2],0.18),smooth=False)
    # great arched windows high on the back wall
    for x,z,wd,hh in ((0,13.0,2.6,4.2),(-6.4,12.2,1.7,3.6),(6.4,12.2,1.7,3.6)):
        pts=arch(x,8.7,z,wd,hh,gold,0.24)
        mesh_obj('g',[(p[0],8.9,p[2]) for p in pts],[tuple(range(len(pts)))],glass,smooth=False)
        arch(x,8.8,z,wd+0.55,hh,wall2,0.34)
        for dx in (-wd/3,wd/3): tube([(x+dx,8.8,z),(x+dx,8.8,z+hh+wd*0.9)],0.09,gold,n=2)
        for k in range(1,3): tube([(x-wd,8.8,z+hh*k/2.4),(x+wd,8.8,z+hh*k/2.4)],0.09,gold,n=2)
        ball((x,8.6,z+hh),wd*0.22,glass2,sc=(1,0.3,1))
        tube([(x-wd-0.5,8.5,z-0.2),(x+wd+0.5,8.5,z-0.2)],0.32,cream)
    # wall panels
    for x in (-6.4,0,6.4):
        arch(x,8.8,1.0,2.1,6.5,wall2,0.3); arch(x,8.85,1.6,1.5,5.8,gold,0.09)
    # columns, receding
    for y,xx in ((6.5,3.9),(1.0,5.3),(-6,6.6)):
        for s in (-1,1):
            x=s*xx
            spin([(1.0,0),(1.05,0.4),(0.8,0.7),(0.62,1.0),(0.55,6),(0.52,12.5),(0.65,13.0),(1.0,13.5),(1.05,14.0),(0.01,14.0)],(x,y,0),col,seg=48)
            pts=[(x+0.6*cos(t*14+s),y+0.6*sin(t*14+s),1.1+t*11.3) for t in [i/140 for i in range(141)]]
            tube(pts,0.10,pink,n=2,res=4)
            for z in (0.75,1.05,12.7,13.35): ring((x,y,z),0.9 if z in (0.75,13.35) else 0.68,0.12,gold)
            ball((x,y,14.5),0.7,mat('gd%d'%int(y),'ff62b0',0.2,coat=0.8,emit=0.15),sc=(1,1,1.1))
        arch(0,y,14.2,xx,0.0,col,0.45,pointed=0.62,n=40); arch(0,y-0.3,14.2,xx-0.5,0.0,gold,0.12,pointed=0.62,n=40)
    # valance drapes at the very top
    for s in (-1,1):
        for k in range(4):
            x=s*(1.1+k*2.0)
            tube([(x-s*1.0,-3,23.2-k*0.2),(x,-3.2,22.0-k*0.3),(x+s*1.0,-3,23.2-k*0.2)],[0.35,0.7,0.35],mat('dr','b0308a',0.5),n=10)
            ball((x+s*1.0,-3.4,23.0-k*0.2),0.35,gold)
    # chandelier and fairy lights
    tube([(0,3,26),(0,3,19.4)],0.07,gold,n=2)
    ring((0,3,18.9),1.7,0.14,gold,squash=1)
    for j in range(12):
        a=2*pi*j/12; ball((1.7*cos(a),3+1.7*sin(a),19.25),0.17,bokeh); 
        tube([(0,3,20.4),(1.7*cos(a),3+1.7*sin(a),18.9)],0.04,gold,n=2)
    ball((0,3,18.6),0.5,glass2)
    r=random.Random(3)
    for i in range(70):
        ball((r.uniform(-9,9),r.uniform(-2,8),r.uniform(14,23)),r.uniform(0.035,0.09),bokeh,sub=1)
    for s in (-1,1):
        for i in range(12):
            t=i/11; ball((s*(1.0+t*4.6),6.0,11.2-1.3*sin(pi*t)),0.11,bokeh,sub=1)
    # candy jars by the side walls
    for s in (-1,1):
        x=s*4.6
        cyl((x,3,0),0.9,2.2,cream,bev=0.25); ring((x,3,2.2),0.92,0.12,gold)
        dome((x,3,2.3),0.85,'e0489a' if s<0 else '8b5cf0',0.0)
    area((0,6.5,21),(0,3,8),900,(1.0,0.75,0.5),5)
    area((0,5,13),(0,9,10),500,(1.0,0.62,0.55),6)
    area((-10,-12,14),(0,2,8),900,(0.75,0.55,1.0),6)
    area((10,-6,10),(0,3,6),600,(1.0,0.4,0.75),4)
    c=camera((0,-34,10),(0,0,10),62,900,1600); c.data.shift_y=0.045
    c.data.dof.use_dof=True; c.data.dof.focus_distance=23; c.data.dof.aperture_fstop=0.13

def ribbon():
    sc=bpy.context.scene
    w=sc.world.node_tree.nodes['Background']; w.inputs[0].default_value=lin('e9c9f0'); w.inputs[1].default_value=0.65
    mag=mat('mag','e0218a',0.16,coat=0.8); mag2=mat('mag2','a4126c',0.25,coat=0.5); inner=mat('inner','c7157c',0.22,coat=0.6)
    gold=mat('gold','ffc442',0.20,metal=1.0); cream=mat('cr','fff1f8',0.3,emit=0.1)
    def outline(sx,sz,n=160):
        pts=[]
        for i in range(n):
            a=2*pi*i/n; c,s=cos(a),sin(a)
            x=math.copysign(abs(c)**0.32,c)*sx; z=math.copysign(abs(s)**0.55,s)*sz
            z+=0.16*(1-(x/sx)**2)     # gentle arch
            pts.append((x,z))
        return pts
    def slab(sx,sz,y,depth,m,bev):
        p=outline(sx,sz); n=len(p)
        vs=[(x,y,z) for x,z in p]+[(x,y+depth,z) for x,z in p]
        fs=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
        o=mesh_obj('slab',vs,fs,m,smooth=False)
        b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=5; b.limit_method='ANGLE'
        for q in o.data.polygons: q.use_smooth=True
        return p
    p=slab(3.25,1.30,0,0.5,mag,0.18)
    tube([(x,-0.04,z) for x,z in p[::2]],0.145,gold,n=2,res=8,closed=True)
    slab(2.80,0.93,-0.09,0.1,inner,0.05)
    q=outline(2.80,0.93)
    tube([(x,-0.11,z) for x,z in q[::2]],0.055,gold,n=2,res=6,closed=True)
    for x,z in outline(3.02,1.115,56):
        ball((x,-0.06,z),0.040,cream,sub=2)
    # swallow-tail ribbons behind
    for s in (-1,1):
        pts=[(2.6,0.55),(4.25,0.40),(3.72,-0.22),(4.25,-0.90),(2.6,-0.85)]
        vs=[(s*x,0.55,z-0.10) for x,z in pts]+[(s*x,0.75,z-0.10) for x,z in pts]
        n=5; fs=[tuple(range(n)),tuple(range(9,4,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
        o=mesh_obj('tail',vs,fs,mag2,smooth=False); b=o.modifiers.new('b','BEVEL'); b.width=0.07; b.segments=4
        v=[V((s*x,0.52,z-0.10)) for x,z in pts]
        for a,c in zip(v,v[1:]): tube([a,a.lerp(c,0.5),c],0.075,gold,n=1,res=6)
    def candy(x,z,r,a,b):
        ball((x,-0.28,z),r,mat('c'+a,a,0.12,coat=1,emit=0.06),sc=(1,0.55,1),sub=4)
        pts=[];rr=[]
        for i in range(40):
            t=i/39; d=r*(0.05+0.88*t); th=t*9
            pts.append((x+d*cos(th),-0.28-r*0.55*math.sqrt(max(0,1-(d/r*0.96)**2)),z+d*sin(th))); rr.append(r*(0.05+0.09*sin(pi*min(1,t*0.9+0.05))))
        tube(pts,rr,mat('c'+b,b,0.12,coat=1,emit=0.1),n=2,res=5)
        tube([(x+r*cos(2*pi*i/24),-0.28,z+r*sin(2*pi*i/24)) for i in range(24)],r*0.11,gold,n=2,closed=True)
    for s in (-1,1):
        candy(s*2.92,1.12,0.40,'ff8cc6' if s<0 else '58c9ff','fff4fa')
        candy(s*2.92,-1.02,0.33,'ffb13d' if s<0 else '7fe0b8','fffbe8')
        for dx,dz,c,rr in ((-0.50,0.30,'6fe0c4',0.19),(0.20,-0.45,'b47cff',0.16)):
            ball((s*(2.92+dx*1.0),-0.25,(1.12 if s else 0)+dz*0.55),rr,mat('gm'+c,c,0.15,coat=1,emit=0.08),sub=3)
        ball((s*(2.45),-0.2,-1.10),0.15,mat('gm2','ffd23f',0.15,coat=1,emit=0.08),sub=3)
    # crown jewel heart at top centre
    for s in (-1,1):
        tube([(0,-0.22,1.28),(s*0.14,-0.22,1.52)],[0.04,0.19],mat('gem','ff62b4',0.08,coat=1,emit=0.15),n=10,res=10)
        ball((s*0.52,-0.2,1.45),0.12,gold); ball((s*0.78,-0.2,1.47),0.075,gold)
    area((-4,-6,5),(0,0,0),320,(1.0,0.93,0.85),3); area((5,-4,-1),(0,0,0),90,(0.75,0.8,1.0),4)
    area((0,-2.5,4),(0,0,0.5),90,(1,1,1),1.5); area((3,2,3),(0,0,0),150,(1.0,0.5,0.8),2)
    c=camera((0,-20,0),(0,0,0),50,900,420); c.data.type='ORTHO'; c.data.sensor_fit='HORIZONTAL'; c.data.ortho_scale=9.0; c.location.z=0.10

def post_game(src,dst):
    import numpy as np
    from PIL import Image
    a=np.asarray(Image.open(src).convert('RGB'),dtype=np.float32)/255
    H,W,_=a.shape; y,x=np.mgrid[0:H,0:W]; u=x/W*2-1; v=y/H
    dark=1-0.30*np.exp(-((u/0.85)**2+((v-0.58)/0.30)**2)) - 0.34*np.clip((v-0.62)/0.38,0,1)
    lift=0.04
    a=(a*(1-lift)+np.array([0.20,0.05,0.30])*lift)*dark[...,None]
    Image.fromarray((np.clip(a,0,1)*255+0.5).astype(np.uint8)).save(dst,'WEBP',quality=82,method=6)

def run(what,out,res,samples):
    s=setup(samples,what=='ribbon','ffffff',1.0)
    {'menu':menu,'game':game,'ribbon':ribbon}[what]()
    r=s.render; r.resolution_percentage=int(res*100)
    name={'menu':'bg_menu','game':'bg_game','ribbon':'ribbon'}[what]+'.webp'
    dst=os.path.join(out,name)
    r.image_settings.file_format='PNG' if what=='game' else 'WEBP'
    r.image_settings.color_mode='RGBA' if what=='ribbon' else 'RGB'
    r.image_settings.quality=90 if what=='ribbon' else 82
    r.filepath=os.path.join(tempfile.gettempdir(),'lila_game.png') if what=='game' else dst
    bpy.ops.render.render(write_still=True)
    if what=='game': post_game(r.filepath,dst); os.remove(r.filepath)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--what',default='menu,game,ribbon'); ap.add_argument('--res',type=float,default=1.0)
    ap.add_argument('--samples',type=int,default=128)
    ap.add_argument('--out',default=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../app/src/main/assets/img'))
    a=ap.parse_args()
    for w in a.what.split(','): run(w,os.path.abspath(a.out),a.res,a.samples)
