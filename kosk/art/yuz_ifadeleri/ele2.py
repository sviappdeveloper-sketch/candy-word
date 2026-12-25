"""Muaz: eşyayı iki eliyle önünde tutar (eller ve kol ağızları önde). Salih: masanın arkasında, yumruğunda. Tuvaller: muaz 800x1376, salih 800x1136."""
import cv2,numpy as np
from PIL import Image
D='/home/claude/w/';E=D+'esya/';OUT='/home/claude/candy-word/kosk/app/src/main/assets/img/'
SAL='durbun ferman tokmak mum sise sancak cicek'.split();MUA='mektup defter kutu fener pusula anahtar lale simit gemi cark kumsaati foto foto2 can cay'.split()
rd=lambda p:cv2.imread(p,-1).astype(np.float32)/255
soft=lambda m,z:cv2.GaussianBlur((m>0).astype(np.float32),(0,0),z)[:,:,None]
def save(pm,name,wh):
    pm=cv2.resize(pm.astype(np.float32),wh,interpolation=cv2.INTER_AREA);o=pm.copy();o[:,:,:3]=np.where(pm[:,:,3:]>.004,pm[:,:,:3]/np.maximum(pm[:,:,3:],.004),0)
    o=(np.clip(o,0,1)*255).round().astype(np.uint8);Image.fromarray(o[:,:,[2,1,0,3]],'RGBA').save(OUT+name+'.webp',quality=86,method=6);return o
# ---- Salih: eski el katmanı + masa kesimi
masa=rd(E+'masa.png');masa=cv2.resize(masa,(800,1136),interpolation=cv2.INTER_AREA)
VS=[]
for n in SAL:
    q=rd(E+f'salih_e_{n}.png');c=np.zeros((1136,800,4),np.float32);c[48:1048]=q;c[:,:,:3]*=c[:,:,3:];c*=1-masa[:,:,3:];save(c,f'salih_e_{n}',(800,1136))
# ---- Muaz
A=rd(D+'yuz/muaz2_idle.png');I=(A[:,:,:3]*A[:,:,3:]+.35*(1-A[:,:,3:]));I8=(I*255).astype(np.uint8);h=cv2.cvtColor(I8,cv2.COLOR_BGR2HSV);H,W=I8.shape[:2]
z=np.zeros((H,W),np.uint8);z[1235:1600,215:830]=1
skin=(h[:,:,0]<18)&(h[:,:,1]>60)&(h[:,:,1]<190)&(h[:,:,2]>95);bur=((h[:,:,0]>165)|(h[:,:,0]<4))&(h[:,:,1]>120)&(h[:,:,2]>45);pip=(h[:,:,1]<60)&(h[:,:,2]>105)
g=np.full((H,W),cv2.GC_BGD,np.uint8);g[z>0]=cv2.GC_PR_BGD;g[(z>0)&(skin|bur|pip)]=cv2.GC_FGD
b,f=np.zeros((1,65)),np.zeros((1,65));cv2.grabCut(I8,g,None,b,f,4,cv2.GC_INIT_WITH_MASK);F=((g==1)|(g==3)).astype(np.uint8)
F=cv2.morphologyEx(cv2.morphologyEx(F,cv2.MORPH_CLOSE,np.ones((9,9))),cv2.MORPH_OPEN,np.ones((5,5)));k,L,st,_=cv2.connectedComponentsWithStats(F);F=np.isin(L,[i for i in range(1,k) if st[i,4]>2500]).astype(np.uint8)
v=I8.copy();v[F>0]=(v[F>0]*.5+np.array([0,255,0])*.5);cv2.imwrite(E+'el2.png',v[1150:1650,100:900])
# çay: ilk çizimden kesilir
old=cv2.imread(D+'yuz/muaz_idle.png',-1);mk=cv2.erode(cv2.imread(D+'lama/muaz_maske.png',0),np.ones((3,3)),iterations=5);gg=np.full(mk.shape,cv2.GC_BGD,np.uint8);full=cv2.imread(D+'lama/muaz_maske.png',0)
O8=old[:,:,:3].copy();gg[full>0]=cv2.GC_PR_FGD;hh=cv2.cvtColor(O8,cv2.COLOR_BGR2HSV);gg[(full>0)&(hh[:,:,2]<62)&(hh[:,:,1]<170)]=cv2.GC_PR_BGD;gg[(full>0)&(((hh[:,:,1]<40)&(hh[:,:,2]>120))|((hh[:,:,1]>190)&(hh[:,:,2]>70)))]=cv2.GC_FGD
skn=(hh[:,:,0]<17)&(hh[:,:,0]>5)&(hh[:,:,1]>70)&(hh[:,:,1]<170)&(hh[:,:,2]>130)
b,f=np.zeros((1,65)),np.zeros((1,65));cv2.grabCut(O8,gg,None,b,f,4,cv2.GC_INIT_WITH_MASK);cm=((gg==1)|(gg==3)).astype(np.uint8);cm=cv2.morphologyEx(cm,cv2.MORPH_CLOSE,np.ones((9,9)))
cs,_=cv2.findContours(cm,cv2.RETR_EXTERNAL,2);cm[:]=0;cv2.drawContours(cm,[max(cs,key=cv2.contourArea)],-1,1,-1)
ys,xs=np.where(cm>0);ca=soft(cm,.8);cay=np.dstack([O8/255.,ca[:,:,0]])[ys.min()-6:ys.max()+7,xs.min()-6:xs.max()+7]
Image.fromarray((cay[:,:,[2,1,0,3]]*255).astype(np.uint8),'RGBA').resize((cay.shape[1]*2,cay.shape[0]*2),Image.LANCZOS).save(E+'cay.png');s=max(cay.shape[:2]);q=Image.new('RGBA',(int(s*1.06),)*2);c=Image.fromarray((cay[:,:,[2,1,0,3]]*255).astype(np.uint8),'RGBA');q.paste(c,((q.width-c.width)//2,(q.height-c.height)//2));q.resize((300,300),Image.LANCZOS).save(OUT+'s_cay.webp',quality=88)
SC=dict(mektup=1.12,defter=1.08,kutu=1.12,foto=1.06,foto2=1.06,cark=1.02,simit=1.12);SINK=dict(cay=14,simit=8,anahtar=16,lale=26,kutu=60,gemi=36)
V=[]
for n in MUA:
    K=rd(E+n+'.png');K[:,:,:3]*=K[:,:,3:];k=(390/640*1.12*SC.get(n,1.05)) if n!='cay' else .62
    ys,xs=np.where(K[:,:,3]>.5);bt=ys.max();cx=(np.percentile(xs,2)+np.percentile(xs,98))/2
    M=np.float32([[k,0,520-k*cx],[0,k,1352+SINK.get(n,66)-k*bt]]);T=cv2.warpAffine(cv2.GaussianBlur(K,(0,0),.5),M,(W,H),flags=cv2.INTER_AREA);a=T[:,:,3:]
    sd=cv2.GaussianBlur(np.roll(a[:,:,0],(10,8),(0,1)),(0,0),10)[:,:,None]*.45
    B=I*(1-sd);B=T[:,:,:3]*.97+B*(1-a);fs=cv2.GaussianBlur(np.roll(F.astype(np.float32),(-4,2),(0,1)),(0,0),6)[:,:,None]*.42*a;B=B*(1-fs)
    m=soft(cv2.erode(F,np.ones((2,2))),.8);B=I*m+B*(1-m)
    al=np.maximum(a,np.clip(sd*3,0,1)*A[:,:,3:]);al=np.clip(al,0,1)
    o=save(np.dstack([B*al,al]),f'muaz_e_{n}',(800,1376))
    X=cv2.resize(np.dstack([A[:,:,:3]*A[:,:,3:],A[:,:,3]]),(800,1376),interpolation=cv2.INTER_AREA);x=o/255.;y=X[:,:,:3]+.3*(1-X[:,:,3:]);y=x[:,:,:3]*x[:,:,3:]+y*(1-x[:,:,3:]);V.append(cv2.resize((y*255).astype(np.uint8)[780:1300,120:720],(420,364)))
cv2.imwrite(E+'elde2.png',np.vstack([np.hstack(V[i:i+5]) for i in(0,5,10)]))
