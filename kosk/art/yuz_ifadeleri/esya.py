"""Salih ve Muaz'in elinde tuttugu buluntular (bpy / Cycles). usage: python esya.py [ad ...]"""
import bpy,sys,os,math,random
from math import pi,sin,cos
from mathutils import Vector,Matrix,Euler
from PIL import Image,ImageDraw,ImageFont,ImageFilter
O=os.environ.get('ESYA_OUT','/home/claude/w/esya/');SER='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(0,2,4)];return tuple(v/12.92 if v<=.04045 else((v+.055)/1.055)**2.4 for v in c)+(1,)
def mat(col,rough=.5,metal=0,coat=0,bump=0,scale=20,var=.25,glow=0,trans=0,img=None):
    m=bpy.data.materials.new('m');m.use_nodes=True;N=m.node_tree.nodes;K=m.node_tree.links;b=N['Principled BSDF'];I=b.inputs
    I['Roughness'].default_value=rough;I['Metallic'].default_value=metal;I['Coat Weight'].default_value=coat;I['Base Color'].default_value=lin(col)
    if trans:I['Transmission Weight'].default_value=trans;I['IOR'].default_value=1.3
    if glow:I['Emission Color'].default_value=lin(col);I['Emission Strength'].default_value=glow
    if img:
        t=N.new('ShaderNodeTexImage');t.image=bpy.data.images.load(img);K.new(t.outputs['Color'],I['Base Color'])
    elif var and not trans and not glow:
        tc=N.new('ShaderNodeTexCoord');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale/6;n.inputs['Detail'].default_value=8;K.new(tc.outputs['Object'],n.inputs['Vector'])
        r=N.new('ShaderNodeValToRGB');c=lin(col);r.color_ramp.elements[0].position=.3;r.color_ramp.elements[1].position=.72
        r.color_ramp.elements[0].color=tuple(v*(1-var*1.6) for v in c[:3])+(1,);r.color_ramp.elements[1].color=tuple(min(1,v*(1+var)) for v in c[:3])+(1,)
        K.new(n.outputs[0],r.inputs[0]);K.new(r.outputs[0],I['Base Color'])
    if bump:
        tc=N.new('ShaderNodeTexCoord');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=6;K.new(tc.outputs['Object'],n.inputs['Vector'])
        u=N.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.05;K.new(n.outputs[0],u.inputs['Height']);K.new(u.outputs[0],I['Normal'])
    return m
def wood(c='6b4226'):
    m=mat(c,.45,coat=.25,bump=.25,scale=14,var=.4)
    for n in m.node_tree.nodes:
        if n.type=='TEX_NOISE':
            mp=m.node_tree.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(6,6,.7);l=n.inputs['Vector'].links[0];s=l.from_socket;m.node_tree.links.new(s,mp.inputs[0]);m.node_tree.links.new(mp.outputs[0],n.inputs['Vector'])
    return m
brass=lambda:mat('b98a3c',.3,1,bump=.06,scale=9,var=.28)
brassd=lambda:mat('8a6328',.42,1,bump=.12,scale=12,var=.4)
iron=lambda:mat('4a4a4e',.5,1,bump=.2,scale=18)
paper=lambda:mat('d9c59a',.85,bump=.25,scale=9,var=.18)
leather=lambda c='5a2f1c':mat(c,.55,coat=.12,bump=.5,scale=45,var=.35)
wax=lambda:mat('8e1420',.3,coat=.6,bump=.15,scale=8,var=.15)
velvet=lambda:mat('6d1226',.9,bump=.3,scale=60,var=.25)
def fin(o,m,bev=0,smooth=True,sub=0):
    o.data.materials.append(m)
    if bev:
        b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=4;b.limit_method='ANGLE'
    if sub:
        s=o.modifiers.new('s','SUBSURF');s.levels=s.render_levels=sub
    if smooth:
        for p in o.data.polygons:p.use_smooth=True
        if bev and not sub:
            w=o.modifiers.new('w','WEIGHTED_NORMAL')
    return o
def mesh(v,f,m,**k):
    d=bpy.data.meshes.new('x');d.from_pydata(v,[],f);d.update();o=bpy.data.objects.new('x',d);bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o
    import bmesh;b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(d);b.free()
    return fin(o,m,**k)
def lathe(P,m,N=72,loc=(0,0,0),rot=(0,0,0),**k):
    v=[(r*cos(2*pi*i/N),r*sin(2*pi*i/N),z) for r,z in P for i in range(N)];f=[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(len(P)-1) for i in range(N)]
    o=mesh(v,f,m,**k);o.location=loc;o.rotation_euler=rot;return o
def box(x,y,z,w,d,h,m,bev=.03,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z),rotation=rot);o=bpy.context.object;o.scale=(w,d,h);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return fin(o,m,bev)
def cyl(x,y,z,r,h,m,rot=(0,0,0),bev=.02):
    bpy.ops.mesh.primitive_cylinder_add(vertices=72,radius=r,depth=h,location=(x,y,z),rotation=rot);return fin(bpy.context.object,m,bev)
def ball(x,y,z,s,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=(x,y,z),rotation=rot);o=bpy.context.object;o.scale=(s,s,s) if not isinstance(s,tuple) else s;return fin(o,m)
def tor(x,y,z,R,r,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=72,minor_segments=20,location=(x,y,z),rotation=rot);return fin(bpy.context.object,m)
def tube(P,r,m):
    c=bpy.data.curves.new('c','CURVE');c.dimensions='3D';s=c.splines.new('NURBS');s.points.add(len(P)-1)
    for q,p in zip(s.points,P):q.co=(*p,1)
    s.use_endpoint_u=True;c.bevel_depth=r;c.bevel_resolution=6;c.use_fill_caps=True;o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);o.data.materials.append(m);return o
def plane(x,y,z,w,h,img,rot,rough=.7):
    bpy.ops.mesh.primitive_plane_add(size=1,location=(x,y,z),rotation=rot);o=bpy.context.object;o.scale=(w,h,1);o.data.materials.append(mat('ffffff',rough,img=img,var=0));return o
def disk(y,R,img):
    N=96;d=bpy.data.meshes.new('d');d.from_pydata([(R*cos(2*pi*i/N),y,R*sin(2*pi*i/N)) for i in range(N)],[],[tuple(range(N))]);u=d.uv_layers.new()
    for i,l in enumerate(u.data):l.uv=(.5+.47*cos(2*pi*i/N),.5+.47*sin(2*pi*i/N))
    o=bpy.data.objects.new('d',d);bpy.context.collection.objects.link(o);o.data.materials.append(mat('ffffff',.6,img=img,var=0));return o
def poly(pts,d,m,loc=(0,0,0),rot=(0,0,0),bev=.03):
    n=len(pts);v=[(x,-d/2,z) for x,z in pts]+[(x,d/2,z) for x,z in pts];f=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    o=mesh(v,f,m,bev=bev,smooth=False);o.location=loc;o.rotation_euler=rot;return o
def group(objs,loc=(0,0,0),rot=(0,0,0)):
    e=bpy.data.objects.new('e',None);bpy.context.collection.objects.link(e)
    for o in objs:o.parent=e
    e.location=loc;e.rotation_euler=rot;return e
def tulip(s=1.):
    # yandan lale: uc yaprakli siluet
    L=[(0,-.62),(.3,-.55),(.52,-.25),(.56,.1),(.5,.62),(.27,.25),(0,.75),(-.27,.25),(-.5,.62),(-.56,.1),(-.52,-.25),(-.3,-.55)];return [(x*s,z*s) for x,z in L]
def sealimg():pass
def flame(z,s=1,x=0,y=0):
    lathe([(0,-.02),(.07*s,.03*s),(.1*s,.13*s),(.07*s,.28*s),(.02*s,.43*s),(0,.47*s)],mat('ffb347',glow=3.2),loc=(x,y,z));lathe([(0,0),(.045*s,.05*s),(.05*s,.13*s),(0,.26*s)],mat('fff3c4',glow=7),loc=(x,y-.05*s,z))
# ------------------------------------------------ Salih: yumrukta tutulan (z=-2.6..2.1, yaricap ~.5)
def durbun():
    b=brass();L=leather('4a1c1a')
    lathe([(0,-2.6),(.4,-2.6),(.43,-2.5),(.38,-2.4),(.38,-1.2),(.44,-1.18),(.44,-1.02),(.42,-1)],b)
    lathe([(.42,-1.02),(.45,-1),(.45,.5),(.42,.52)],L)
    lathe([(.42,.45),(.5,.47),(.52,.55),(.5,.63),(.47,.65),(.5,.72)],b)
    lathe([(.49,.7),(.5,.72),(.52,1.72),(.5,1.74)],L)
    lathe([(.5,1.68),(.57,1.7),(.6,1.8),(.6,2.02),(.57,2.1),(.5,2.1),(.48,2.0)],b);cyl(0,0,1.99,.49,.04,mat('28485c',.05,.3,coat=1,var=0))
    for z in(-.2,1.2):lathe([(.44,z-.04),(.54,z-.03),(.54,z+.03),(.44,z+.04)],b)
def spiral(z,s=1):
    P=[((.06+.42*t/60)*cos(t*.52),(.06+.42*t/60)*sin(t*.52),z) for t in range(61)];tube(P,.018,mat('8d744a',.9,var=0))
def ferman():
    p=paper();lathe([(0,-2.5),(.46,-2.5),(.485,-2.46),(.48,0),(.49,1.9),(.47,1.94),(.3,1.92),(0,1.9)],p);spiral(1.95)
    for z in(.95,1.12):tor(0,0,z,.485,.035,velvet())
    lathe([(.488,.93),(.505,.95),(.505,1.12),(.488,1.14)],velvet())
    r=velvet()
    for x,a in((-.12,.2),(.12,-.16)):box(x,-.53,.5,.17,.025,.85,r,.005,(0.05,a,0))
    o=lathe([(0,.08),(.16,.09),(.2,.06),(.27,.09),(.31,.05),(.3,0),(0,0)],wax(),loc=(0,-.55,1.0),rot=(pi/2,0,0));poly(tulip(.17),.05,wax(),(0,-.64,1.0),bev=.01)
    box(.42,-.27,.1,.006,.02,3.4,mat('9c8252',.9),.002)
def tokmak():
    w=wood('7a4a28');lathe([(0,-2.6),(.36,-2.6),(.4,-2.5),(.37,-1.5),(.4,-.6),(.36,.4),(.33,1.2)],w)
    h=wood('5b3218');o=lathe([(0,-.95),(.42,-.95),(.5,-.88),(.55,0),(.5,.88),(.42,.95),(0,.95)],h,loc=(0,0,1.45),rot=(0,pi/2,0))
    for x in(-.68,.68):lathe([(.5,-.09),(.565,-.08),(.565,.08),(.5,.09)],iron(),loc=(x,0,1.45),rot=(0,pi/2,0))
    cyl(0,-.55,1.45,.13,.06,brass(),(pi/2,0,0));cyl(0,0,2.03,.2,.05,iron())
def mum():
    b=brass();lathe([(0,-2.6),(.5,-2.6),(.53,-2.5),(.45,-2.35),(.42,-1),(.45,-.1),(.6,.12),(.74,.2),(.76,.27),(.7,.27),(.5,.22),(.42,.2)],b)
    c=mat('efe2c2',.45,coat=.2,var=.08);c.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=.5
    lathe([(.36,.1),(.36,1.42),(.33,1.5),(.27,1.44),(.1,1.38),(0,1.38)],c)
    for a,l in((-1.9,.5),(-1.2,.8),(-2.6,.3)):tube([(.37*cos(a),.37*sin(a),1.45),(.39*cos(a),.39*sin(a),1.3),(.385*cos(a),.385*sin(a),1.45-l)],.045,c)
    tube([(0,0,1.36),(0,0,1.5),(.02,0,1.6)],.02,mat('1a1210',.9));flame(1.56,1.15)
def sise():
    g=mat('d5ebe0',.03,trans=1)
    lathe([(0,-2.45),(.4,-2.5),(.47,-2.4),(.47,.55),(.42,.85),(.26,1.1),(.2,1.25),(.2,1.62),(.25,1.64),(.25,1.76),(.2,1.78),(.16,1.76),(.16,1.2),(.37,.82),(.425,.55),(.425,-2.34),(0,-2.4)],g)
    p=paper();lathe([(0,-1.9),(.2,-1.9),(.2,.7),(.17,.72),(.05,.7),(0,.7)],p,loc=(.03,0,0),rot=(0,.05,0));tor(.0,0,-.0,.205,.03,velvet())
    k=mat('9a7044',.9,bump=.6,scale=25);lathe([(0,1.4),(.15,1.4),(.17,1.75),(.19,2.0),(.17,2.05),(0,2.05)],k)
    tube([(.2+.03,-.0,1.35),(0,-.24,1.33),(-.23,0,1.37),(0,.24,1.35),(.2,-.1,1.33),(.25,-.25,1.0),(.3,-.36,.7)],.028,mat('b79b67',.95,bump=.5))
def sancak():
    w=wood('5a341b');lathe([(0,-2.6),(.2,-2.6),(.2,1.9),(.17,1.95),(0,1.95)],w)
    v=velvet();random.seed(4)
    N=90;P=[]
    vs=[];Z=[-2.2+i*.1 for i in range(39)]
    for z in Z:
        t=(z+2.2)/3.8;R=.3+.2*sin(pi*min(1,t*1.05))**.6
        for i in range(N):
            a=2*pi*i/N;r=R*(1+.10*sin(5*a+z*1.6)+.05*sin(9*a-z*2.3));vs.append((r*cos(a),r*sin(a),z))
    f=[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(len(Z)-1) for i in range(N)];mesh(vs,f,v)
    g=brass()
    for z in(-.1,.95):lathe([(.42,z-.07),(.56,z-.05),(.58,z),(.56,z+.05),(.42,z+.07)],g)
    lathe([(0,1.85),(.26,1.86),(.28,1.95),(.18,2.02),(.14,2.1),(.24,2.22),(.2,2.4),(0,2.75)],g)
    for x in(-.1,.05,.2):tube([(x,-.55,.92),(x+.03,-.6,.6),(x,-.57,.25)],.04,g)
def cicek():
    p=mat('c9b083',.85,bump=.3,scale=8,var=.15);vs=[];N=72;Z=[-2.6+i*.2 for i in range(16)]
    for k,z in enumerate(Z):
        R=.3+.05*k*.55+(.02*k if k>9 else 0)
        for i in range(N):
            a=2*pi*i/N;vs.append((R*(1+.03*sin(7*a))*cos(a),R*(1+.03*sin(7*a))*sin(a),z+(.25*sin(2*a+.6) if k==15 else 0)))
    mesh(vs,[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(15) for i in range(N)],p)
    lathe([(.4,-1.1),(.57,-1.08),(.58,-.86),(.42,-.84)],velvet());[tube([(x*.4,-.56,-.95),(x*1.6,-.62,-.8),(x*2.6,-.58,-1.02),(x*.6,-.6,-.98),(x*1.6,-.6,-1.45)],.045,velvet()) for x in(-.12,.12)]
    G=mat('3f6a34',.55,var=.3);R=[mat(c,.4,coat=.15,var=.2,scale=8) for c in('b3202c','c8402e','a3182e')]
    random.seed(2)
    for i,(x,y,z) in enumerate([(-.42,-.25,1.25),(.05,-.42,1.5),(.5,-.18,1.2),(-.2,.1,1.85),(.32,.12,1.75),(-.62,.15,1.6),(.7,.2,1.55)]):
        tube([(x*.3,y*.3,-.4),(x*.7,y*.7,.6),(x,y,z-.2)],.04,G)
        for a in range(6):
            t=a*pi/3+i;q=ball(0,0,0,(.15,.07,.3),R[(a+i)%3]);q.matrix_world=Matrix.Translation((x+.12*cos(t),y+.12*sin(t),z))@Euler((0,0,t+pi/2)).to_matrix().to_4x4()@Euler((.16,0,0)).to_matrix().to_4x4()@Matrix.Diagonal((.16,.06,.31,1))
    for i in range(7):
        a=i*.9+.3;x,y=.62*cos(a),.62*sin(a);q=ball(0,0,0,1,G);q.matrix_world=Matrix.Translation((x,y,.85+.2*(i%3)))@Euler((.35*sin(a),.35*cos(a),a)).to_matrix().to_4x4()@Matrix.Diagonal((.03,.13,.55,1))
# ------------------------------------------------ Muaz: avucta duran (taban z=0, genislik ~2)
def kagit(name,w,h,draw,base=(214,193,150)):
    random.seed(name);im=Image.effect_noise((w,h),26).convert('L');n=Image.effect_noise((w//16,h//16),70).resize((w,h),3)
    c=Image.new('RGB',(w,h),base);c=Image.blend(c,Image.merge('RGB',(im,im,im)),.07);c=Image.blend(c,Image.merge('RGB',(n,n,n)),.12);e=Image.new('L',(w,h),0);ImageDraw.Draw(e).rectangle((w*.03,h*.03,w*.97,h*.97),fill=255);e=e.filter(ImageFilter.GaussianBlur(w*.03));c=Image.composite(c,Image.new('RGB',(w,h),(138,104,62)),e);draw(ImageDraw.Draw(c),c);p=O+name+'_tex.png';c.save(p);return p
def yazi(d,x,y,w,n,seed=1,col=(70,45,30),th=3,lh=34):
    random.seed(seed)
    for i in range(n):
        X=x;Y=y+i*lh;e=x+w*(random.uniform(.8,1) if i<n-1 else .5)
        while X<e:
            L=random.randint(24,70);P=[(X+k*5,Y+random.uniform(-7,7)) for k in range(L//5)];d.line(P,fill=col,width=th,joint='curve');X+=L+12
def mektup():
    def dr(d,c):
        d.line([(0,0),(500,330),(1000,0)],fill=(120,90,55),width=7);d.line([(0,700),(400,270)],fill=(165,135,90),width=4);d.line([(1000,700),(600,270)],fill=(165,135,90),width=4)
    b=[box(0,0,0,2.7,.07,1.85,paper(),.02),plane(0,-.042,0,2.66,1.81,kagit('zarf',1000,700,dr),(pi/2,0,0)),
       lathe([(0,.1),(.2,.11),(.24,.07),(.32,.1),(.36,.05),(.34,0),(0,0)],wax(),loc=(0,-.05,.05),rot=(pi/2,0,0)),poly(tulip(.2),.05,wax(),(0,-.17,.05),bev=.01)]
    group(b,(0,0,.85),(-.18,-.12,0))
def defter():
    L=leather();b=[box(0,0,0,1.75,.09,2.2,L,.05),box(0,.36,0,1.75,.09,2.2,L,.05),box(.04,.18,0,1.6,.3,2.06,mat('d8c79f',.9,bump=.5,scale=60,var=.2),.01),cyl(-.86,.18,0,.225,2.2,L,bev=.05)]
    g=brass()
    for x in(.78,):
        for z in(-1.0,1.0):b.append(poly([(0,0),(-.42,0),(0,-.42*(1 if z>0 else -1))],.12,g,(x+.11,-.01,z+.11*(1 if z>0 else -1)),bev=.02))
    b+=[box(.35,-.055,0,.2,.03,2.24,leather('3a1c10'),.01),box(.35,-.08,.0,.3,.05,.34,g,.03),poly(tulip(.42),.05,g,(-.28,-.06,.1),bev=.012)]
    group(b,(0,0,1.02),(-.16,.1,.32))
def kutu():
    w=wood('6e4022');g=brass();b=[box(0,0,.45,2.05,1.3,.9,w,.05),box(0,0,1.06,2.12,1.36,.3,w,.08)]
    for x in(-.98,.98):
        b+=[box(x*1.0,-.62,.45,.16,.14,.92,g,.02),box(x*1.02,-.64,1.06,.17,.14,.32,g,.02)]
    b+=[box(0,-.67,.9,.42,.08,.5,g,.05),cyl(0,-.72,.86,.07,.06,mat('140d08',.9),(pi/2,0,0)),box(0,-.72,.74,.05,.04,.18,mat('140d08',.9),.01),poly(tulip(.17),.04,g,(-.6,-.67,.45),bev=.01),poly(tulip(.17),.04,g,(.6,-.67,.45),bev=.01)]
    group(b,(0,0,0),(0,0,.32))
def fener():
    g=brassd();lathe([(0,0),(.72,0),(.76,.08),(.7,.2),(.5,.3),(.52,.38),(.6,.42),(.6,.48),(0,.48)],g)
    lathe([(.5,.48),(.56,.8),(.56,1.3),(.48,1.65),(.46,1.65),(.54,1.3),(.54,.8),(.48,.48)],mat('ffffff',.03,trans=1))
    lathe([(.52,1.62),(.6,1.66),(.58,1.76),(.36,1.95),(.32,2.1),(.4,2.14),(.36,2.24),(.12,2.36),(0,2.38)],g)
    for i in range(4):
        a=i*pi/2+.5;tube([(.6*cos(a),.6*sin(a),.44),(.64*cos(a),.64*sin(a),1.05),(.58*cos(a),.58*sin(a),1.7)],.03,g)
    tor(0,0,1.05,.63,.022,g);tube([(-.3,0,2.12),(-.42,0,2.6),(0,0,2.95),(.42,0,2.6),(.3,0,2.12)],.04,g)
    lathe([(0,.48),(.2,.48),(.2,.7),(.1,.78),(0,.78)],g);flame(.78,1.35)
def pusula():
    def dr(d,c):
        W=700;m=W/2
        d.ellipse((14,14,W-14,W-14),outline=(80,50,25),width=8);d.ellipse((90,90,W-90,W-90),outline=(120,85,45),width=4)
        for i in range(72):
            a=i*pi/36;r=300 if i%9 else 278;d.line([(m+325*sin(a),m-325*cos(a)),(m+r*sin(a),m-r*cos(a))],fill=(70,45,25),width=5 if i%9==0 else 3)
        for i in range(8):
            a=i*pi/4;R=235 if i%2==0 else 150;q=pi/8;P=lambda r,t:(m+r*sin(t),m-r*cos(t));d.polygon([P(R,a),P(52,a+q),(m,m)],fill=(125,28,34) if i%2==0 else (60,72,82));d.polygon([P(R,a),P(52,a-q),(m,m)],fill=(175,60,55) if i%2==0 else (110,122,130))
    t=kagit('kadran',700,700,dr);g=brass();R=(pi/2,0,0)
    b=[lathe([(0,-.2),(.9,-.2),(1.0,-.12),(1.03,0),(1.03,.12),(.98,.2),(.9,.21),(.87,.1),(0,.09)],g,rot=R),disk(-.1,.885,t),
       poly([(0,.72),(.09,0),(0,-.05),(-.09,0)],.03,mat('9c1820',.3,.4),(0,-.17,0),(0,.75,0),.005),poly([(0,-.72),(.09,0),(0,.05),(-.09,0)],.03,mat('e6e6ea',.2,.9),(0,-.17,0),(0,.75,0),.005),ball(0,-.2,0,.07,g),
       cyl(0,0,1.12,.1,.24,g),tor(0,0,1.36,.17,.045,g)]
    group(b,(0,0,1.02),(-.22,-.1,0))
def yastik():
    v=velvet();bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,.24));o=bpy.context.object;o.scale=(2.1,1.5,.5);bpy.ops.object.transform_apply(location=False);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.subdivide(number_cuts=6);bpy.ops.object.mode_set(mode='OBJECT')
    for q in o.data.vertices:
        x,y=q.co.x/1.05,q.co.y/.75;q.co.z*=1-.62*max(x*x,y*y)**2;k=1-.07*(1-x*x)*(y*y)-.0;q.co.y*=k
    fin(o,v,sub=2)
    g=brass()
    for x in(-1.03,1.03):
        for y in(-.73,.73):ball(x,y,.24,.08,g)
def anahtar():
    yastik();g=brassd();b=[tor(-.62,0,0,.24,.07,g,(pi/2,0,0)),tor(-.95,0,.2,.17,.055,g,(pi/2,0,0)),tor(-.95,0,-.2,.17,.055,g,(pi/2,0,0)),cyl(.25,0,0,.085,1.5,g,(0,pi/2,0)),box(.72,0,-.22,.13,.09,.4,g,.02),box(.93,0,-.2,.12,.09,.34,g,.02),box(.82,0,-.36,.3,.09,.09,g,.02),lathe([(.08,-.06),(.15,-.04),(.15,.04),(.08,.06)],g,loc=(-.28,0,0),rot=(0,pi/2,0)),lathe([(.08,-.06),(.14,-.04),(.14,.04),(.08,.06)],g,loc=(.5,0,0),rot=(0,pi/2,0))]
    e=group(b,(0,-.25,.78),(-.75,-.16,.12));e.scale=(1.12,)*3
def lale():
    yastik();g=mat('c89a46',.24,1,bump=.05,scale=8,var=.22);b=[poly(tulip(.86),.13,g,bev=.04),poly(tulip(.5),.18,mat('8e1a2c',.25,.3,coat=1,var=.15),(0,-.01,-.06),bev=.03)]
    group(b,(0,-.2,1.0),(-.42,.12,0))
def simit():
    lathe([(0,.0),(.6,0),(.66,.06),(1.05,.17),(1.2,.27),(1.19,.3),(1.0,.23),(.6,.12),(0,.12)],mat('e9e6e0',.12,coat=1,var=.03))
    c=mat('9a4f1c',.42,coat=.25,bump=.35,scale=12,var=.35);N=140
    def P(t,o,z0=.32):
        R=.66+.12*cos(5*t+o);return (R*cos(t),R*sin(t),z0+.12*sin(5*t+o))
    for o in(0,pi):
        cu=tube([P(2*pi*i/N,o) for i in range(N+3)],.17,c)
    s=mat('ead7a4',.5,var=.1);random.seed(5);d=bpy.data.meshes.new('s')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=6);B=bpy.context.object;B.data.materials.append(s);B.scale=(.034,.02,.016);me=B.data
    for i in range(300):
        t=random.uniform(0,2*pi);o=random.choice((0,pi));p=Vector(P(t,o));u=random.uniform(-.2,pi+.2);n=Vector((cos(t)*cos(u),sin(t)*cos(u),sin(u)));q=bpy.data.objects.new('s',me);bpy.context.collection.objects.link(q);q.scale=B.scale;q.location=p+n*.172;q.rotation_euler=Euler((0,0,0)).to_matrix().to_euler();q.rotation_euler=(n.to_track_quat('Z','Y')@Euler((0,0,random.uniform(0,3))).to_quaternion()).to_euler()
    B.location=(0,0,-9)
def gemi():
    w=wood('8a5a30');vs=[];S=24
    for i in range(S+1):
        t=i/S*2-1;W=.42*(1-abs(t)**2.6)**.7+.015;top=.62+.24*t*t
        for k in range(9):
            a=pi*k/8;vs.append((t*1.15*(1-.10*sin(a)),-W*cos(a),top-(top-.08-.2*abs(t)**4)*sin(a)**.75))
    f=[(i*9+k,i*9+k+1,(i+1)*9+k+1,(i+1)*9+k) for i in range(S) for k in range(8)]+[tuple(i*9+q for q in(0,8)) +tuple((i+1)*9+q for q in(8,0)) for i in range(S)]
    mesh(vs,f,w,bev=0)
    d=wood('5a341b');cyl(.05,0,1.6,.045,2.1,d);cyl(.05,0,.92,.03,1.5,d,(0,pi/2,0));c=mat('e2d4b2',.9,bump=.4,scale=30,var=.12)
    def sail(P):
        A,B,C=[Vector(p) for p in P];n=14;v=[];ix={}
        for i in range(n+1):
            for j in range(n+1-i):
                u,q=i/n,j/n;p=A*(1-u-q)+B*u+C*q;b=27*u*q*(1-u-q);p=p+Vector((0,-.22*b,0));ix[i,j]=len(v);v.append(p)
        f=[(ix[i,j],ix[i+1,j],ix[i,j+1]) for i in range(n) for j in range(n-i)]+[(ix[i+1,j],ix[i+1,j+1],ix[i,j+1]) for i in range(n) for j in range(n-i-1)];mesh(v,f,c)
    sail([(.1,0,2.55),(.1,0,1.0),(.85,0,1.0)]);sail([(0,0,2.4),(0,0,1.0),(-.95,0,.95)]);poly([(0,0),(.42,.1),(0,.22)],.02,velvet(),(.05,0,2.45))
    cu=bpy.data.curves.new('t','FONT');cu.body='ELİF';cu.size=.27;cu.extrude=.01;cu.align_x='CENTER';cu.font=bpy.data.fonts.load(SER);t=bpy.data.objects.new('t',cu);bpy.context.collection.objects.link(t);t.data.materials.append(mat('2b150b',.8));t.location=(0,-.46,.42);t.rotation_euler=(pi/2-.18,0,0)
def gear(R,n,d,g,loc,rot,hole=.3):
    P=[]
    for i in range(n):
        a=2*pi*i/n;s=pi/n
        for r,o in((R*.86,-.95),(R,-.5),(R,.5),(R*.86,.95)):P.append((r*sin(a+o*s*.8),r*cos(a+o*s*.8)))
    o=poly(P,d,g,bev=.02);b=[o,lathe([(hole,-d*.8),(hole+.12,-d*.8),(hole+.12,d*.8),(hole,d*.8)],g,rot=(pi/2,0,0)),tor(0,-d/2,0,R*.72,.035,g,(pi/2,0,0)),cyl(0,-d/2-.0,0,hole*.98,.05,mat('100c08',.9),(pi/2,0,0))]
    for i in range(6):
        a=i*pi/3;b.append(cyl(R*.52*sin(a),-d/2,R*.52*cos(a),R*.13,.04,mat('1c130a',.9),(pi/2,0,0)))
    return group(b,loc,rot)
def cark():gear(1.12,18,.22,brass(),(0,0,1.1),(-.12,0,.35));gear(.5,11,.18,brassd(),(1.0,-.35,.5),(-.1,.2,.2),.12)
def kumsaati():
    w=wood('5e3219');g=brass()
    for z in(.09,2.35):lathe([(0,-.09),(.76,-.09),(.8,-.03),(.8,.05),(.74,.09),(0,.09)],w,loc=(0,0,z))
    for i in range(4):
        a=i*pi/2+.45;lathe([(.05,.15),(.08,.3),(.05,.5),(.045,1.2),(.05,1.95),(.08,2.15),(.05,2.3)],g,loc=(.63*cos(a),.63*sin(a),0))
    lathe([(.0,.2),(.48,.22),(.52,.5),(.4,.9),(.08,1.17),(.05,1.22),(.08,1.27),(.4,1.54),(.52,1.95),(.48,2.23),(0,2.25)],mat('ffffff',.02,trans=1))
    s=mat('d9a94e',.9,bump=.6,scale=90,var=.15);lathe([(0,.22),(.45,.24),(.47,.4),(.3,.58),(0,.8)],s);lathe([(0,1.27),(.07,1.3),(.36,1.56),(.4,1.66),(.2,1.6),(0,1.57)],s);cyl(0,0,1.0,.014,.5,s,bev=0)
def foto2():
    def dr(d,c):
        W,H=900,680;d.rectangle((50,50,W-50,H-50),fill=(178,150,108));d.rectangle((50,400,W-50,H-50),fill=(128,112,84));d.polygon([(560,400),(700,250),(840,400)],fill=(150,126,90));d.polygon([(120,330),(205,130),(205,330)],fill=(208,186,146));d.polygon([(90,345),(330,345),(290,400),(130,400)],fill=(88,66,44))
        d.rounded_rectangle((360,250,500,620),34,fill=(70,54,38));d.ellipse((388,150,472,256),fill=(196,166,122));d.pieslice((380,126,480,220),180,360,fill=(52,38,26));d.rectangle((376,170,484,180),fill=(52,38,26));d.ellipse((400,222,460,246),fill=(120,100,76))
        for b in range(5):d.ellipse((424,300+b*50,436,312+b*50),fill=(210,184,132))
        d.polygon([(590,400),(660,400),(700,620),(550,620)],fill=(206,184,146));d.ellipse((588,300,662,392),fill=(200,170,126));d.pieslice((578,284,672,390),160,380,fill=(64,46,30));d.ellipse((560,340,590,420),fill=(64,46,30));d.ellipse((660,340,690,420),fill=(64,46,30))
        d.ellipse((585,440,680,520),fill=(96,90,84));d.ellipse((600,402,652,452),fill=(106,100,94));d.polygon([(602,418),(606,388),(626,408)],fill=(106,100,94));d.polygon([(650,418),(646,388),(626,408)],fill=(106,100,94))
        c.paste(c.filter(ImageFilter.GaussianBlur(2.4)))
    fotocer(dr)
def foto():
    def dr(d,c):
        W,H=900,680;d.rectangle((50,50,W-50,H-50),fill=(178,150,108));d.rectangle((50,430,W-50,H-50),fill=(120,95,64))
        d.rectangle((640,110,740,430),fill=(136,110,76));d.polygon([(630,110),(690,60),(750,110)],fill=(100,78,52));d.ellipse((662,140,718,196),fill=(214,192,150))
        for i,x in enumerate((130,220,310,400,490,580)):
            y=300-(i%2)*26;d.rounded_rectangle((x-40,y+52,x+40,560),18,fill=(72+i*5,54+i*4,36+i*3));d.ellipse((x-24,y,x+24,y+58),fill=(196,166,122));d.pieslice((x-28,y-16,x+28,y+36),180,360,fill=(58,42,28))
            for b in range(4):d.ellipse((x-4,y+80+b*34,x+4,y+88+b*34),fill=(205,180,130))
        d.ellipse((690,500,770,580),fill=(90,84,78));d.ellipse((700,462,752,512),fill=(100,94,88));d.polygon([(702,478),(706,448),(724,466)],fill=(100,94,88));d.polygon([(750,478),(746,448),(728,466)],fill=(100,94,88))
        c.paste(c.filter(ImageFilter.GaussianBlur(2.2)))
    fotocer(dr)
def fotocer(dr):
    t=kagit('foto',900,680,dr);w=wood('4a2815');b=[plane(0,-.03,0,2.4,1.8,t,(pi/2,0,0),.35)]
    for x,z,W,H in((0,.98,2.72,.24),(0,-.98,2.72,.24),(-1.25,0,.24,2.0),(1.25,0,.24,2.0)):b.append(box(x,0,z,W,.2,H,w,.05))
    for x in(-1.24,1.24):
        for z in(-.97,.97):b.append(ball(x,-.1,z,.07,brass()))
    group(b,(0,0,1.02),(-.2,-.1,.12))
def can():
    g=brassd();lathe([(0,2.0),(.2,2.0),(.42,1.92),(.55,1.7),(.6,1.2),(.7,.7),(.92,.3),(1.02,.12),(1.0,.05),(.92,.08),(.8,.3),(.6,.75),(.5,1.3),(.3,1.8),(0,1.85)],g)
    for z,r in((1.55,.575),(.62,.735),(.5,.785)):tor(0,0,z,r,.025,g)
    tube([(-.18,0,1.95),(-.22,0,2.3),(0,0,2.5),(.22,0,2.3),(.18,0,1.95)],.07,g);ball(0,0,.12,.17,iron());poly(tulip(.34),.08,g,(0,-.63,1.08),(-.1,0,0),.015)
SAL='durbun ferman tokmak mum sise sancak cicek'.split();MUA='mektup defter kutu fener pusula anahtar lale simit gemi cark kumsaati foto foto2 can'.split()
def render(n):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;globals()[n]()
    sc.render.engine='CYCLES';sc.cycles.samples=72;sc.cycles.use_denoising=True;sc.cycles.device='CPU';sc.render.film_transparent=True;sc.cycles.film_transparent_glass=True;sc.render.resolution_x=sc.render.resolution_y=640;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.35
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;N=w.node_tree.nodes;K=w.node_tree.links;bg=N['Background'];tc=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.4,1.4,2.2);no=N.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=1.6;r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.38;r.color_ramp.elements[0].color=(.02,.022,.03,1);r.color_ramp.elements[1].position=.66;r.color_ramp.elements[1].color=(.62,.52,.42,1);K.new(tc.outputs['Generated'],mp.inputs[0]);K.new(mp.outputs[0],no.inputs['Vector']);K.new(no.outputs[0],r.inputs[0]);K.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.85
    s=n in SAL;c=(0,0,.05 if s else 1.25);el=math.radians(14)
    def L(p,e,z,col):
        l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=z;l.color=col;o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.location=Vector(c)+Vector(p);o.rotation_euler=(-Vector(p)).to_track_quat('-Z','Y').to_euler()
    L((-4,-6,5),520,3,(1,.95,.88));L((5,-3,1),110,4,(.8,.88,1));L((3.5,4,4),420,2,(1,.78,.5))
    cm=bpy.data.cameras.new('c');cm.type='ORTHO';cm.ortho_scale=5.7 if s else 3.9;o=bpy.data.objects.new('c',cm);bpy.context.collection.objects.link(o);d=Vector((0,-cos(el),sin(el)))*12;o.location=Vector(c)+d;o.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();sc.camera=o
    sc.render.filepath=O+n+'.png';bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    for n in sys.argv[1:] or SAL+MUA:
        try:render(n);print('OK',n,flush=True)
        except Exception as e:
            import traceback;traceback.print_exc();print('HATA',n,e,flush=True)
