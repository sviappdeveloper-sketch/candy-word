import sys;sys.path.insert(0,'/home/claude/w/lp')
import cv2,numpy as np,os,glob,ifade
from rembg import new_session,remove
from PIL import Image
from pymatting import estimate_alpha_cf,estimate_foreground_ml
D='/home/claude/w/lp/';OUT='/home/claude/candy-word/kosk/app/src/main/assets/img/';os.makedirs(D+'son',exist_ok=True)
P={'salih':(500,250),'muaz':(490,262)};TUV={'salih':(1420,60),'muaz':(1720,0)} # tuval boyu, gövdenin üst payı
kat=lambda n:cv2.imread('/home/claude/w/esya/'+n+'.png',-1).astype(np.float32)/255
kol,mas=kat('koltuk'),kat('masa')
def ust(a,b):a[:,:,:]=np.dstack([b[:,:,:3]*b[:,:,3:]+a[:,:,:3]*(1-b[:,:,3:]),b[:,:,3:]+a[:,:,3:]*(1-b[:,:,3:])])
N=560;S=new_session('isnet-general-use');e=np.ones((3,3),np.uint8)
for w,(cx,cy) in P.items():
    A=cv2.imread(f'/home/claude/w/yuz/{w}'+('2' if w=='muaz' else '')+'_idle.png',-1).astype(np.float32)/255
    A=cv2.copyMakeBorder(A,40,0,0,0,cv2.BORDER_CONSTANT,value=0);x0,y0=cx-N//2,cy-N//2+40
    for n in ifade.M:
        q=D+f'out/{w}_{n}.png'
        if not os.path.exists(q):continue
        C=cv2.resize(cv2.imread(q),(N,N),interpolation=cv2.INTER_CUBIC)
        # üretici sınırı hafif yumuşatır: az keskinleştirme
        C=cv2.addWeighted(C,1.35,cv2.GaussianBlur(C,(0,0),1.6),-.35,0)
        m=np.array(remove(Image.fromarray(C[:,:,::-1]),session=S,only_mask=True))
        fg=cv2.erode((m>230).astype(np.uint8),e,iterations=8);bg=cv2.dilate((m>25).astype(np.uint8),e,iterations=11)
        fg[-3:]=(m[-3:]>200);tri=np.full(m.shape,.5);tri[fg==1]=1;tri[bg==0]=0
        R=C[:,:,::-1]/255.;a=estimate_alpha_cf(R,tri);f=estimate_foreground_ml(R,a);a=np.clip((a-.06)/.9,0,1)
        o=A.copy();r=o[y0:y0+N,x0:x0+N]
        yy,xx=np.mgrid[0:N,0:N]
        # omuzlara doğru özgün gövdeye geçiş
        g=np.clip((N-22-yy)/45.,0,1)*np.clip((xx-6)/24.,0,1)*np.clip((N-6-xx)/24.,0,1);g=(g*g*(3-2*g))[:,:,None]
        n1=np.dstack([f[:,:,::-1]*a[:,:,None],a]);n0=np.dstack([r[:,:,:3]*r[:,:,3:],r[:,:,3]])
        z=n1*g+n0*(1-g);r[:,:,:3]=np.where(z[:,:,3:]>.004,z[:,:,:3]/np.maximum(z[:,:,3:],.004),0);r[:,:,3]=z[:,:,3]
        top=int(o[:40,:,3].max()*255);o=np.clip(o,0,1)[40:];hh,dy=TUV[w];c=np.zeros((hh,1000,4),np.float32)
        if w=='salih':ust(c,kol)
        G=np.zeros_like(c);m2=min(hh-dy,o.shape[0]);G[dy:dy+m2]=o[:m2]
        if w=='salih': # koltuğa düşen gölge
            gs=cv2.GaussianBlur(np.roll(G[:,:,3],(14,16),(0,1)),(0,0),22)[:,:,None]*.45;c[:,:,:3]*=1-gs
        ust(c,G)
        if w=='salih':
            ms=cv2.GaussianBlur(np.roll(mas[:,:,3],-12,0),(0,0),10)[:,:,None]*.4;c[:,:,:3]*=1-ms*(1-mas[:,:,3:]);ust(c,mas)
        pre=cv2.resize(c,(800,int(hh*.8)),interpolation=cv2.INTER_AREA);pre[:,:,:3]=pre[:,:,:3]/np.maximum(pre[:,:,3:],.004);pre*=255
        k=Image.fromarray(np.clip(pre,0,255).astype(np.uint8)[:,:,[2,1,0,3]],'RGBA');k.save(D+f'son/{w}_{n}.png');k.save(OUT+f'{w}_{n}.webp',quality=86,method=6)
        print(w,n,'tepe',top,os.path.getsize(OUT+f'{w}_{n}.webp')//1024)
for w in P:
    L=[]
    for i,n in enumerate(ifade.M):
        q=D+f'son/{w}_{n}.png'
        t=Image.new('RGB',(240,360),['#0d1930','#d9b981','#7d95b5'][i%3])
        if os.path.exists(q):k=Image.open(q);k.thumbnail((240,360));t.paste(k,(0,0),k)
        L.append(np.array(t)[:,:,::-1])
    L+=[L[0]*0]*(28-len(L));cv2.imwrite(D+f'k_{w}.png',np.vstack([np.hstack(L[i:i+7]) for i in range(0,28,7)]))
for w,(cx,cy,r) in dict(salih=(505,300,235),muaz=(490,255,240)).items():
    k=Image.open(D+f'son/{w}_idle.png');q=.8;k.crop([int(v*q) for v in(cx-r,cy-r,cx+r,cy+r)]).resize((300,300),Image.LANCZOS).save(OUT+w+'_head.webp',quality=90,method=6)
