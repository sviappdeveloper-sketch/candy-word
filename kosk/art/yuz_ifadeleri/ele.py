"""Eşyayı ele yerleştirir: kumaş -> avuç -> eşya -> öndeki parmaklar. Çıktı: img/<kim>_e_<esya>.webp (yüz görsellerinin üstüne binen katman)"""
import cv2,numpy as np,sys,os
sys.path.insert(0,'/home/claude/w/lama');os.chdir('/home/claude/w/lama')
exec(open('el.py').read().split("P={'salih'")[0])
E='/home/claude/w/esya/';OUT='/home/claude/candy-word/kosk/app/src/main/assets/img/'
SAL='durbun ferman tokmak mum sise sancak cicek'.split();MUA='mektup defter kutu fener pusula anahtar lale simit gemi cark kumsaati foto foto2 can'.split()
def base(w):
    A=cv2.imread(f'/home/claude/w/yuz/{w}_idle.png',-1);a=A[:,:,3:]/255.;return (A[:,:,:3]*a+90*(1-a)).astype(np.uint8),A[:,:,3]
def fill(p,off,shape):
    m=np.zeros(shape,np.uint8);cv2.fillPoly(m,[np.array(p,np.int32)+off],255);return m
R={'salih':dict(off=(150,780),hand=[(262,248),(236,280),(205,300),(203,370),(212,420),(262,440),(330,446),(392,424),(404,380),(414,300),(396,262),(352,246)]),
   'muaz':dict(off=(100,700),hand=[(170,230),(268,178),(330,178),(370,196),(376,222),(470,228),(474,244),(446,268),(395,300),(330,356),(270,346),(172,372)])}
S={}
for w,c in R.items():
    I,al=base(w);sh=I.shape[:2];it=cv2.imread(f'/home/claude/w/lama/{w}_maske.png',0)
    if w=='muaz':it[cv2.dilate(fill([(395,247),(480,233),(480,262),(395,262)],c['off'],sh),np.ones((3,3)))>0]=0
    pr=cv2.dilate(fill(c['hand'],c['off'],sh),np.ones((9,9)));g=np.full(sh,cv2.GC_BGD,np.uint8);h=cv2.cvtColor(I,cv2.COLOR_BGR2HSV);sk=(h[:,:,0]<17)&(h[:,:,1]>55)&(h[:,:,1]<190)&(h[:,:,2]>95)
    g[pr>0]=cv2.GC_PR_BGD;g[(pr>0)&sk]=cv2.GC_PR_FGD;tight=cv2.erode(it,np.ones((15,15)));g[tight>0]=cv2.GC_BGD
    b,f=np.zeros((1,65)),np.zeros((1,65));cv2.grabCut(I,g,None,b,f,6,cv2.GC_INIT_WITH_MASK);H=((g==1)|(g==3)).astype(np.uint8)*255
    H=cv2.morphologyEx(cv2.morphologyEx(H,cv2.MORPH_OPEN,np.ones((5,5))),cv2.MORPH_CLOSE,np.ones((7,7)))
    n,L,st,_=cv2.connectedComponentsWithStats(H);H=np.where(np.isin(L,[i for i in range(1,n) if st[i,4]>120]),255,0).astype(np.uint8)
    full=cv2.dilate(H|it|(fill([(440,225),(480,225),(480,255),(440,262)],c['off'],sh) if w=='muaz' else 0),np.ones((13,13)));y0=650;C=I.copy();C[y0:]=lama(I[y0:],full[y0:]);bos=cv2.imread(f'/home/claude/w/lama/{w}_bos.png')
    S[w]=dict(I=I,al=al,it=it,H=H,C=C,bos=bos,full=full)
    v=I.copy();v[H>0]=(v[H>0]*.4+np.array([0,255,0])*.6);ox,oy=c['off'];cv2.imwrite(E+f'el_{w}.png',np.hstack([v[oy:1250,ox:ox+560],C[oy:1250,ox:ox+560]]))
SC=dict(mektup=.92,defter=.95,kutu=.98,fener=.98,pusula=1.,anahtar=1.05,lale=1.05,simit=1.0,gemi=1.05,cark=.92,kumsaati=.95,foto=.92,foto2=.92,can=.95)
def put(w,n):
    s=S[w];K=cv2.imread(E+n+'.png',-1).astype(np.float32)/255;K[:,:,:3]*=K[:,:,3:]
    if w=='salih':
        k=520/640;M=cv2.getRotationMatrix2D((320,320+1.25*640/5.7),11,k);M[:,2]+=np.array([481,1128])-(320,320+1.25*640/5.7)
    else:
        k=390/640*SC[n];ys,xs=np.where(K[:,:,3]>.5);bt=ys.max();cx=(np.percentile(xs,2)+np.percentile(xs,98))/2;M=np.float32([[k,0,522-k*cx],[0,k,942-k*bt]])
    T=cv2.warpAffine(cv2.GaussianBlur(K,(0,0),.55),M.astype(np.float32),(1000,1250),flags=cv2.INTER_AREA)
    a=T[:,:,3:];B=s['C'].astype(np.float32)/255
    soft=lambda m,z:cv2.GaussianBlur((m>0).astype(np.float32),(0,0),z)[:,:,None]
    if w=='muaz': # avuç içi: parmaklarla başparmak arası
        p=fill([(322,205),(350,214),(372,212),(440,236),(452,246),(440,262),(330,262)],R[w]['off'],a.shape[:2]);q=soft(p,2);B=s['bos']/255.*q+B*(1-q)
    sd=cv2.GaussianBlur(np.roll(a[:,:,0],(9,7),(0,1)),(0,0),9)[:,:,None]*.42;B=B*(1-sd)
    B=T[:,:,:3]*.97+B*(1-a)
    H=s['H'].copy()
    if w=='muaz': # yalnız başparmak ucu eşyanın önünde; öbür parmaklar altında ama görünür
        pass
    hs=cv2.GaussianBlur(np.roll((H>0).astype(np.float32),(3,3),(0,1)),(0,0),5)[:,:,None]*.38*a;B=B*(1-hs)
    h=soft(cv2.erode(H,np.ones((2,2))),.8);B=s['I']/255.*h+B*(1-h)
    ys=np.maximum(soft(cv2.dilate(s['full'],np.ones((9,9))),3),np.maximum(a,np.clip(sd*3,0,1)));body=s['al'][:,:,None]/255.
    A=np.clip(np.maximum(ys*body,a),0,1);A[:700]=np.maximum(0,a[:700])
    pm=np.dstack([B*A,A]).astype(np.float32);pm=cv2.resize(pm,(800,1000),interpolation=cv2.INTER_AREA);o=pm.copy();o[:,:,:3]=np.where(pm[:,:,3:]>.004,pm[:,:,:3]/np.maximum(pm[:,:,3:],.004),0)
    o=(np.clip(o,0,1)*255).round().astype(np.uint8);cv2.imwrite(E+f'{w}_e_{n}.png',o)
    from PIL import Image;Image.fromarray(o[:,:,[2,1,0,3]],'RGBA').save(OUT+f'{w}_e_{n}.webp',quality=86,method=6)
    F=cv2.resize(cv2.imread(f'/home/claude/w/yuz/{w}_idle.png',-1),(800,1000),interpolation=cv2.INTER_AREA).astype(np.float32)/255;V=F[:,:,:3]*F[:,:,3:]+.35*(1-F[:,:,3:]);x=o/255.;V=x[:,:,:3]*x[:,:,3:]+V*(1-x[:,:,3:]);return (V*255).astype(np.uint8)
L=[cv2.resize(put('salih',n)[560:1000,60:620],(420,330)) for n in SAL]+[cv2.resize(put('muaz',n)[470:910,140:700],(420,330)) for n in MUA]
cv2.imwrite(E+'elde.png',np.vstack([np.hstack(L[i:i+5]) for i in range(0,20,5)]))
cv2.imwrite(E+'el.png',np.vstack([cv2.resize(cv2.imread(E+f'el_{w}.png'),(1120,470)) for w in R]))
from PIL import Image
for n in SAL+MUA: # tek başına (buluntu kartı ve defter)
    m=Image.open(E+n+'.png');m=m.crop(m.getbbox());s=max(m.size);q=Image.new('RGBA',(int(s*1.06),)*2);q.paste(m,((q.width-m.width)//2,(q.height-m.height)//2));q.resize((300,300),Image.LANCZOS).save(OUT+f's_{n}.webp',quality=88,method=6)
