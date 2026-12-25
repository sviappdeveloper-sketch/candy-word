"""Yan ve karsidan pozlara mimik verir, oyuna yazar. usage: python poz.py [ad ...]"""
import sys,os;sys.path.insert(0,'/home/claude/w/lp')
from lp import *;import ifade
from PIL import Image
from rembg import new_session,remove
from pymatting import estimate_alpha_cf,estimate_foreground_ml
W='/home/claude/w/fig/';OUT='/home/claude/candy-word/kosk/app/src/main/assets/img/'
FC=dict(salih_yan=(500,215,600),salih_on=(512,230,580),muaz_yan=(495,195,560),muaz_on=(500,200,560),muaz_anlat=(560,215,560),muaz_sunum=(610,205,560))
yan='idle smile happy grin laugh wink surprised shocked scared sad worry shy proud sleepy relief talk explain ooh aside eyeroll dream cringe stern doubt smirk'.split()
J={}
for m in yan:J['salih_'+m]=('salih_yan',m)
J.update(salih_think=('salih_merak',0),salih_mystery=('salih_gizem',0),salih_angry=('salih_azar',0))
for m in 'idle smile happy grin laugh proud wink worry think doubt scared sad relief aside dream explain'.split():J['salih_on_'+m]=('salih_on',m)
for m in 'idle smile happy grin wink worry sleepy relief aside eyeroll smirk dream cringe doubt'.split():J['muaz_'+m]=('muaz_yan',m)
for m in 'talk surprised angry ooh'.split():J['muaz_'+m]=('muaz_anlat',m)
J.update(muaz_stern=('muaz_on','stern'),muaz_laugh=('muaz_kahkaha',0),muaz_sad=('muaz_uzgun',0),muaz_shy=('muaz_mahcup',0),muaz_proud=('muaz_gurur',0),muaz_think=('muaz_merak',0),muaz_shocked=('muaz_urk',0),muaz_mystery=('muaz_gizem',0),muaz_serve=('muaz_ikram',0),muaz_explain=('muaz_anlat',0),muaz_tut=('muaz_sunum',0),muaz_tut2=('muaz_sunum','surprised'),muaz_tut3=('muaz_sunum','worry'))
S2=new_session('isnet-general-use');e=np.ones((3,3),np.uint8);faces={}
def matte(C,w):
    C=C[:,:,::-1];sat=C.max(2).astype(int)-C.min(2);bgc=np.median(C[4:30,4:30].reshape(-1,3),0).astype(int);d=np.abs(C.astype(int)-bgc).max(2)
    g=((sat<(20 if w=='s' else 12))&(d<(60 if w=='s' else 26))&(C.max(2)>88)).astype(np.uint8);g=cv2.morphologyEx(g,cv2.MORPH_OPEN,np.ones((5,5)));n,lb,st,_=cv2.connectedComponentsWithStats(g);gb=np.isin(lb,[i for i in range(1,n) if st[i,4]>700])
    m=np.array(remove(Image.fromarray(C),session=S2,only_mask=True))
    if w=='s':m=np.where(gb,0,255).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5)))
    G=cv2.dilate(gb.astype(np.uint8),e,iterations=2)>0
    fg=cv2.erode(((m>225)&~G).astype(np.uint8),e,iterations=6);bg=cv2.dilate((m>25).astype(np.uint8),e,iterations=9);t=np.full(m.shape,.5);t[fg==1]=1;t[bg==0]=0;t[cv2.erode(gb.astype(np.uint8),e)==1]=0
    R=C/255.;a=estimate_alpha_cf(R,t);F=estimate_foreground_ml(R,a);return np.dstack([F[:,:,::-1],np.clip((a-.08)/.88,0,1)])
def expr(b,m):
    k=dict(ifade.M[m]);k['smile']=max(-1.0,k.get('smile',0));
    if b!='salih_on':
        k['y']=k.get('y',0)*.5;k['p']=k.get('p',0)*.7;k['r']=k.get('r',0)*.7
        if m in('surprised','shocked','scared','ooh'):k['blink']=k.get('blink',0)*.9
    return k
if __name__=='__main__':
    for n in sys.argv[1:] or J:
        b,m=J[n];A=cv2.imread(W+b+'.png',-1).astype(np.float32)/255
        if m and not(m=='idle'):
            cx,cy,N=FC[b]
            if b not in faces:faces[b]=Face(cv2.imread(W+'ham_'+b+'.png'),cx,cy,N)
            C=cv2.resize(faces[b].go(**expr(b,m)),(N,N),interpolation=cv2.INTER_CUBIC);C=cv2.addWeighted(C,1.3,cv2.GaussianBlur(C,(0,0),1.5),-.3,0)
            x0,y0=cx-N//2,cy-N//2;t=max(0,-y0);q=matte(C[t:],b[0]);yy,xx=np.mgrid[t:N,0:N]
            g=np.clip((N-14-yy)/45.,0,1)*np.clip((xx-5)/22.,0,1)*np.clip((N-5-xx)/22.,0,1);g=(g*g*(3-2*g))[:,:,None]
            r=A[y0+t:y0+N,x0:x0+N];n1=np.dstack([q[:,:,:3]*q[:,:,3:],q[:,:,3]]);n0=np.dstack([r[:,:,:3]*r[:,:,3:],r[:,:,3]]);z=n1*g+n0*(1-g)
            r[:,:,:3]=np.where(z[:,:,3:]>.004,z[:,:,:3]/np.maximum(z[:,:,3:],.004),0);r[:,:,3]=z[:,:,3]
        p=np.dstack([A[:,:,:3]*A[:,:,3:],A[:,:,3]]).astype(np.float32);p=cv2.resize(p,(800,p.shape[0]*800//1024),interpolation=cv2.INTER_AREA);p[:,:,:3]/=np.maximum(p[:,:,3:],.004)
        Image.fromarray((np.clip(p,0,1)*255).round().astype(np.uint8)[:,:,[2,1,0,3]],'RGBA').save(OUT+n+'.webp',quality=86,method=6);print(n,flush=True)
