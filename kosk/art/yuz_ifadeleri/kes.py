import glob,cv2,numpy as np
from PIL import Image
from rembg import new_session,remove
from pymatting import estimate_alpha_cf,estimate_foreground_ml
D=glob.glob('/tmp/claude-tool-results/*/')[0]+'mcp-Figma-blob-'
T=dict(salih_yan='1798201078497-soaxj8-f6eb52fc',salih_on='1798201959401-ev15dw-df740894',salih_gizem='1798202350254-jo3i58-89b73911',salih_merak='1798202351664-842ity-cd078b24',salih_azar='1798202353305-6jay6g-516e45ec',
muaz_yan='1798201078310-bnahsl-af0f2e54',muaz_on='1798201960378-7pr85b-77d7dce1',muaz_ikram='1798202334723-v55d9a-c97077b5',muaz_gizem='1798202342754-f5ehmy-ffc49177',muaz_uzgun='1798202342631-rv6ih8-3743441e',muaz_merak='1798202343812-530oir-94e18165',muaz_urk='1798202344805-qwyihc-a038d3ef',muaz_kahkaha='1798202345997-md6m96-f7e6c3cc',muaz_sunum='1798202346767-z6773t-c05293ef',muaz_mahcup='1798202348279-wolotr-88b176ff',muaz_gurur='1798202349051-rl57c8-17547c8b',muaz_anlat='1798202349711-kkl4a9-b3aa3834')
S=new_session('isnet-general-use');e=np.ones((3,3),np.uint8);L=[]
for k,f in T.items():
    if __import__("os").environ.get("K") and k[0]!=__import__("os").environ["K"]:continue
    I=np.array(Image.open(D+f+'.png').convert('RGB'))
    if k=='muaz_urk':I=I[:,::-1].copy()
    cv2.imwrite('ham_'+k+'.png',I[:,:,::-1])
    m=np.array(remove(Image.fromarray(I),session=S,only_mask=True));H=I.shape[0]
    bgc=np.median(I[:60,:40].reshape(-1,3),0).astype(int);d=np.abs(I.astype(int)-bgc).max(2);sat=I.max(2).astype(int)-I.min(2)
    gray=((d<26)&(sat<12)).astype(np.uint8);gray=cv2.morphologyEx(gray,cv2.MORPH_OPEN,np.ones((7,7)));n,lb,st,_=cv2.connectedComponentsWithStats(gray);gb=np.isin(lb,[i for i in range(1,n) if st[i,4]>900])
    if k[0]=='s': # masa ve koltuk da korunur: gri olmayan her şey
        g2=((sat<20)&(I.max(2)>88)&(d<75)).astype(np.uint8);g2=cv2.morphologyEx(g2,cv2.MORPH_OPEN,np.ones((5,5)));n,lb,st,_=cv2.connectedComponentsWithStats(g2);gb=np.isin(lb,[i for i in range(1,n) if st[i,4]>700 and (st[i,1]<5 or st[i,0]<3 or st[i,0]+st[i,2]>1021 or st[i,4]>700)]);m=((~cv2.morphologyEx(gb.astype(np.uint8),cv2.MORPH_CLOSE,e).astype(bool))*255).astype(np.uint8)
        n,lb,st,_=cv2.connectedComponentsWithStats((m>0).astype(np.uint8));m=np.where(lb==1+st[1:,4].argmax(),255,0).astype(np.uint8)
    fg=cv2.erode(((m>225)&~cv2.dilate(gb.astype(np.uint8),e,iterations=2).astype(bool)).astype(np.uint8),e,iterations=5);bg=cv2.dilate((m>25).astype(np.uint8),e,iterations=8)
    tri=np.full(m.shape,.5);tri[fg==1]=1;tri[bg==0]=0;tri[cv2.erode(gb.astype(np.uint8),e,iterations=1)==1]=0
    for sl in(np.s_[-7:,:],np.s_[:,:7],np.s_[:,-7:]):tri[sl]=np.where((m[sl]>128)&~gb[sl],1,0)
    R=I/255.;a=estimate_alpha_cf(R,tri);F=estimate_foreground_ml(R,a);a=np.clip((a-.08)/.88,0,1)
    if k[0]=='s': # masanın sağ ucunu bitir
        x1=1000;a[:,x1:]=0;ys=np.where((a[:,x1-8]>.5)&(np.arange(H)>H*.55))[0]
        if len(ys):
            y0=ys.min()
            for x in range(x1-26,x1):
                t=(x-(x1-26))/26.;y9=y0+int(10*t**3)
                shade=.95-.55*t;br=np.exp(-((t-.25)/.12)**2);F[y9:,x]=F[y9:,x]*shade*(1-br)+np.array([.72,.52,.22])*br*(.75+.25*np.sin(np.arange(H-y9)/90.))[:,None];a[y0:y9,x]=0
    P=Image.fromarray((np.dstack([F,a])*255).clip(0,255).astype(np.uint8),'RGBA');P.save(k+'.png')
    q=Image.new('RGB',P.size,'#1d3558');q.paste(P,(0,0),P);q.thumbnail((250,375));t=Image.new('RGB',(250,375));t.paste(q);L.append(np.array(t)[:,:,::-1])
L+=[L[0]*0]*(18-len(L));cv2.imwrite('kes.png',np.vstack([np.hstack(L[i:i+6]) for i in(0,6,12)]))
