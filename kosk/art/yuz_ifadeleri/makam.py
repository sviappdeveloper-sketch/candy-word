"""Yüzbaşı Salih'in makam koltuğu ve masası (Blender). 1000x1420 tuval; 1 birim = 100 px, x: -5..5, z yukarı."""
import os,sys;sys.argv=['x'];exec(open('/home/claude/w/esya/esya.py').read().split("if __name__=='__main__'")[0])
def leat():return mat('3d0f17',.56,coat=.06,bump=.12,scale=60,var=.12)
def koltuk():
    L=leat();W=wood('4a2614');g=brass()
    # sırt: kapitone
    nx,nz=90,110;X0,X1,Z0,Z1=-3.75,3.75,-7,5.1;v=[]
    btn=[];
    for j,z in enumerate([4.0,2.9,1.8,.7,-.4,-1.5,-2.6,-3.7]):
        for i in range(-3,4):
            x=i*1.05+(.525 if j%2 else 0)
            if abs(x)<3.35:btn.append((x,z))
    for j in range(nz+1):
        for i in range(nx+1):
            x=X0+(X1-X0)*i/nx;z=Z0+(Z1-Z0)*j/nz;d=min(math.hypot(x-a,z-b) for a,b in btn);y=-.30*sin(min(1,d/.72)*pi/2)**1.3
            ed=min(x-X0,X1-x,Z1-z);y+=.4*max(0,1-ed/.5)**2;top=Z1-.45*(abs(x)/3.75)**2.5;v.append((x,y,min(z,top)))
    mesh(v,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)],L,sub=1)
    for a,b in btn:ball(a,-.03,b,(.09,.06,.09),g)
    # ahşap çerçeve
    for s in(-1,1):
        box(s*3.95,.05,-1.2,.42,.55,12.2,W,.1);lathe([(0,-.1),(.3,-.08),(.34,.1),(.2,.25),(.26,.4),(.18,.62),(0,.72)],g,loc=(s*3.95,.05,4.95))
        for z in(3.6,-.5):box(s*3.95,-.24,z,.2,.04,1.6,g,.02)
    P=[];n=40
    for i in range(n+1):
        t=i/n*2-1;P.append((t*4.05,5.02+.75*(1-t*t)**.8+.12*cos(t*9)))
    for i in range(n,-1,-1):
        t=i/n*2-1;P.append((t*4.05,4.62+.35*(1-t*t)))
    poly(P,.5,W,(0,.05,0),bev=.07);poly(tulip(.42),.2,g,(0,-.25,5.42),bev=.04)
    # kolçaklar
    for s in(-1,1):box(s*4.35,-1.6,-4.7,.62,3.4,.42,W,.16);box(s*4.35,-1.6,-4.42,.56,2.6,.3,L,.13)
def masa():
    W=wood('4e2915');W2=wood('3a1d0e');g=brass()
    R=4.85
    box((-9+R)/2,-1.2,-5.32,R+9,2.9,.26,W,.09);box((-9+R-.2)/2,-1.2,-5.52,R+8.8,2.7,.16,W2,.05)
    box((-9+R-.25)/2,-2.62,-5.27,R+8.7,.02,.05,g,.01)
    box((-9+R-.5)/2,-1.2,-7.0,R+8.5,2.3,2.9,W2,.04)
    for x in(-3.6,-.35,2.9):
        box(x,-2.36,-6.75,2.75,.09,1.9,W,.05);
        for a,b,w,h in((x,-5.92,2.5,.05),(x,-7.58,2.5,.05)):box(a,-2.43,b,w,.04,h,g,.01)
        for a in(x-1.24,x+1.24):box(a,-2.43,-6.75,.05,.04,1.7,g,.01)
        poly(tulip(.42),.08,g,(x,-2.46,-6.7),bev=.02)
    # masa üstü: sümen, kâğıtlar, hokka, zil
    z=-5.18
    box(-.2,-1.5,z,4.2,1.9,.05,leather('2f4a34'),.02);box(-.5,-1.55,z+.05,1.9,1.35,.03,paper(),.005,(0,0,.12));box(-.35,-1.6,z+.075,1.9,1.35,.02,paper(),.005,(0,0,-.05))
    lathe([(0,0),(.42,0),(.45,.06),(.36,.12),(.33,.3),(.36,.48),(.2,.52),(.2,.6),(0,.6)],g,loc=(3.35,-1.2,z))
    q=mat('ece4d2',.8,var=.08);v=[];N=22
    for i in range(N+1):
        t=i/N;w=.02 if t<.28 else .17*sin((t-.28)/.72*pi)**.6+.01
        v+=[(3.4+.55*t+.12*t*t-w,-1.2,z+.45+1.55*t),(3.4+.55*t+.12*t*t+w,-1.2,z+.45+1.55*t-w*.4)]
    mesh(v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(N)],q)
    lathe([(0,0),(.4,0),(.42,.05),(.3,.09),(.34,.12),(.3,.28),(.16,.4),(.05,.43),(.06,.5),(0,.55)],g,loc=(4.25,-1.7,z))
def ren(n,s=90):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;globals()[n]()
    sc.render.engine='CYCLES';sc.cycles.samples=s;sc.cycles.use_denoising=True;sc.render.film_transparent=True;sc.render.resolution_x=1000;sc.render.resolution_y=1420;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.45
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;N=w.node_tree.nodes;K=w.node_tree.links;bg=N['Background'];tc=N.new('ShaderNodeTexCoord');no=N.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=1.6;r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.38;r.color_ramp.elements[0].color=(.02,.022,.03,1);r.color_ramp.elements[1].position=.66;r.color_ramp.elements[1].color=(.6,.5,.4,1);K.new(tc.outputs['Generated'],no.inputs['Vector']);K.new(no.outputs[0],r.inputs[0]);K.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.8
    def L(p,e,z,c):
        l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=z;l.color=c;o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((0,0,-1))-Vector(p)).to_track_quat('-Z','Y').to_euler()
    L((-7,-10,8),2300,5,(1,.94,.86));L((9,-5,1),500,6,(.8,.88,1));L((6,6,8),1500,4,(1,.78,.5))
    c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=14.2;o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);el=math.radians(9);d=Vector((0,-cos(el),sin(el)))*30;o.location=Vector((0,0,-.2 if n=='koltuk' else 0))+d;o.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();sc.camera=o
    sc.render.filepath=O+n+'.png';bpy.ops.render.render(write_still=True);print('OK',n,flush=True)
[ren(x) for x in os.environ.get('N','koltuk masa').split()]
