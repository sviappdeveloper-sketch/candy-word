import cv2,numpy as np,glob,sys
from rembg import new_session,remove
from PIL import Image
from pymatting import estimate_alpha_cf,estimate_foreground_ml
D=glob.glob('/tmp/claude-tool-results/*/')[0]+'mcp-remote-browser-blob-'
T={'salih_idle':('1798188094489-vp74qk-b3c6d57f','1798188094347-2jofjm-74bdcb49'),'salih_happy':('1798188110919-mcprez-544e69ea','1798188110920-s65wrq-c063d3cf'),
'salih_worry':('1798188112673-15odls-92845933','1798188112673-keh7tp-59615de6'),'muaz_happy':('1798188114325-zjjjy6-41b9cc4d','1798188114326-dknhap-a843d280'),
'muaz_idle':('1798188116112-dbtqrn-5db7fa46','1798188116113-nrdzxe-026685b3')}
im={}
for k,(a,b) in T.items():
    A,B=cv2.imread(D+a+'.png'),cv2.imread(D+b+'.png')
    # örtüşme: en iyi satır kayması
    best=min(range(855,866),key=lambda s:np.abs(A[s:865,60:1330].astype(int)-B[:865-s,60:1330]).mean() if s<865 else 1e9)
    F=np.vstack([A[:best],B])[:1722,2:1384]; im[k]=F; print(k,best,F.shape)
def warp(I,pts):
    h,w=I.shape[:2];Y,X=np.mgrid[0:h,0:w].astype(np.float32);dx=np.zeros_like(X);dy=np.zeros_like(X)
    for x,y,mx,my,sx,sy in pts:
        g=np.exp(-((X-x)**2/(2*sx*sx)+(Y-y)**2/(2*sy*sy)));dx+=mx*g;dy+=my*g
    return cv2.remap(I,X-dx,Y-dy,cv2.INTER_CUBIC)
W=warp(im['muaz_idle'],[(664,500,5,12,30,26),(812,481,-6,17,30,26),(738,510,0,-3,34,20),(676,326,3,-15,30,17),(757,307,-3,-17,28,17),(585,350,0,7,30,18),(858,300,0,9,28,18),(635,455,0,10,30,40),(832,430,0,12,30,40)])
im['muaz_worry']=W
cv2.imwrite('muaz_worry_face.png',W[200:620,420:980])
S=new_session('isnet-general-use')
OUT='/home/claude/candy-word/kosk/app/src/main/assets/img/'
for k,F in im.items():
    m=np.array(remove(Image.fromarray(F[:,:,::-1]),session=S,only_mask=True))
    w=1000;hh=round(F.shape[0]*w/F.shape[1]);R=cv2.resize(F,(w,hh),interpolation=cv2.INTER_AREA)[:,:,::-1]/255.;m=cv2.resize(m,(w,hh),interpolation=cv2.INTER_AREA)
    e=np.ones((3,3),np.uint8);fg=cv2.erode((m>230).astype(np.uint8),e,iterations=5);bg=cv2.dilate((m>25).astype(np.uint8),e,iterations=6)
    # saç çevresinde daha geniş belirsiz bölge
    top=np.zeros_like(fg);top[:260]=1;fg=np.where(top==1,cv2.erode(fg,e,iterations=6),fg);bg=np.where(top==1,cv2.dilate(bg,e,iterations=10),bg)
    tri=np.full(m.shape,.5);tri[fg==1]=1;tri[bg==0]=0
    # alt kenarda gövde kesintisiz sürsün
    a=estimate_alpha_cf(R,tri);f=estimate_foreground_ml(R,a)
    a=np.clip((a-.06)/.9,0,1)
    O=(np.dstack([f,a])*255).clip(0,255).astype(np.uint8)
    C=np.zeros((1250,1000,4),np.uint8);C[1250-hh if hh<=1250 else 0:]=O[:1250]
    P=Image.fromarray(C,'RGBA');P.save(k+'.png');P.save(OUT+k+'.webp',quality=90,method=6)
    if k.endswith('idle'):
        cx,cy,r=(505,235,235) if k[0]=='s' else (515,240,240)
        P.crop((cx-r,cy-r,cx+r,cy+r)).resize((300,300),Image.LANCZOS).save(OUT+k[:-5]+'_head.webp',quality=90,method=6)
S=Image.new('RGB',(2100,1760))
for i,k in enumerate(['salih_idle','salih_happy','salih_worry','muaz_idle','muaz_happy','muaz_worry']):
    q=Image.open(k+'.png').resize((700,875));bgc=['#0d1930','#d9b981','#7d95b5'][i%3]
    t=Image.new('RGB',(700,880),bgc);t.paste(q,(0,5),q);S.paste(t,(700*(i%3),880*(i//3)))
S.save('sheet.png')
