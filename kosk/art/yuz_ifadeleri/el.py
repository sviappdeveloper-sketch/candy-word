import torch,cv2,numpy as np
net=torch.jit.load('big-lama.pt',map_location='cpu').eval()
def lama(I,m):
    h,w=m.shape;H,W=-(-h//8)*8,-(-w//8)*8
    I2=cv2.copyMakeBorder(I,0,H-h,0,W-w,cv2.BORDER_REFLECT);m2=cv2.copyMakeBorder(m,0,H-h,0,W-w,cv2.BORDER_REFLECT)
    with torch.no_grad():o=net(torch.from_numpy(I2[:,:,::-1].copy()).permute(2,0,1)[None].float()/255,torch.from_numpy((m2>0).astype(np.float32))[None,None])
    o=(o[0].permute(1,2,0).numpy()[:h,:w,::-1]*255).clip(0,255);a=cv2.GaussianBlur((m>0).astype(np.float32),(0,0),1.5)[:,:,None]
    a=np.maximum(a,(m>0)[:,:,None]);return (o*a+I*(1-a)).astype(np.uint8)
P={'salih':((150,730),[[(208,92),(222,64),(270,54),(322,58),(333,90),(352,200),(364,256),(350,288),(280,294),(264,262),(246,190)],[(306,424),(388,412),(404,480),(312,480)]]),
   'muaz':((100,650),[[(350,64),(478,64),(480,120),(478,190),(512,196),(516,214),(496,240),(445,250),(390,247),(340,240),(322,226),(352,216),(362,190),(356,130)]])}
for w,((ox,oy),pol) in P.items():
    A=cv2.imread(f'/home/claude/w/yuz/{w}_idle.png',-1);a=A[:,:,3:]/255.;I=(A[:,:,:3]*a+90*(1-a)).astype(np.uint8)
    dy=50
    m=np.zeros(I.shape[:2],np.uint8)
    for p in pol: cv2.fillPoly(m,[np.array(p,np.int32)+(ox,oy+dy)],255)
    c=I[oy-200:,:];o=lama(c,m[oy-200:]);C=I.copy();C[oy-200:]=o;cv2.imwrite(w+'_bos.png',C);cv2.imwrite(w+'_maske.png',m)
    v=I.copy();cv2.drawContours(v,cv2.findContours(m,0,2)[0],-1,(0,255,0),1)
    cv2.imwrite(w+'_v.png',np.hstack([v[oy+50:1250,ox:ox+620],C[oy+50:1250,ox:ox+620]]))
cv2.imwrite('v.png',np.vstack([cv2.resize(cv2.imread(w+'_v.png'),(1240,480)) for w in P]))
