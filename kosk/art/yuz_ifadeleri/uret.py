import sys;sys.path.insert(0,'/home/claude/w/lp')
from lp import *;import ifade
who=sys.argv[1].split(',');only=sys.argv[2].split(',') if len(sys.argv)>2 else list(ifade.M)
P={'salih':(500,250),'muaz':(490,262)};BG=np.array([120,105,95])
os.makedirs(D+'out',exist_ok=True)
for w in who:
    A=cv2.imread(f'/home/claude/w/yuz/{w}'+('2' if w=='muaz' else '')+'_idle.png',-1);a=A[:,:,3:]/255.
    f=Face((A[:,:,:3]*a+BG*(1-a)).round().astype(np.uint8),*P[w],560)
    for n in only:
        k={**ifade.M[n],**(ifade.SALIH if w=='salih' else ifade.MUAZ).get(n,{})}
        cv2.imwrite(D+f'out/{w}_{n}.png',f.go(**k))
    L=[]
    for n in ifade.M:
        q=D+f'out/{w}_{n}.png';x=cv2.imread(q)[40:470,30:460] if os.path.exists(q) else np.zeros((430,430,3),np.uint8);x=cv2.resize(x,(300,300),interpolation=cv2.INTER_AREA);cv2.putText(x,n,(8,26),0,.8,(255,255,255),2);L.append(x)
    L+=[L[0]*0]*(30-len(L))
    cv2.imwrite(D+f's_{w}.png',np.vstack([np.hstack(L[i:i+6]) for i in range(0,30,6)]))
