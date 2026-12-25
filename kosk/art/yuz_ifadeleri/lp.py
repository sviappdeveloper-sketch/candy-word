import cv2,numpy as np,onnxruntime as ort,os
D='/home/claude/w/lp/'
S={k:ort.InferenceSession(D+k+'.onnx',providers=['CPUExecutionProvider']) for k in('feature_extractor','motion_extractor','generator','stitcher')}
def rot(p,y,r):
    p,y,r=[np.radians(float(np.ravel(v)[0])) for v in(p,y,r)]
    X=np.array([[1,0,0],[0,np.cos(p),-np.sin(p)],[0,np.sin(p),np.cos(p)]]);Y=np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]]);Z=np.array([[np.cos(r),-np.sin(r),0],[np.sin(r),np.cos(r),0],[0,0,1]])
    return (Z@Y@X).T
def delta(smile=0,brow=0,wink=0,aaa=0,eee=0,woo=0,gx=0,gy=0,blink=0,frown=0,inner=0,skew=0,ea=0,eb=0,low=0,**k):
    d=np.zeros((1,21,3),np.float32);a=lambda i,j,v:d.__setitem__((0,i,j),d[0,i,j]+v)
    s=smile
    a(20,1,s*-.01);a(14,1,s*-.02);a(17,1,s*.0065);a(17,2,s*.003)
    for i,c in((13,-.00275),(16,-.00275),(3,-.0035),(7,-.0035)):a(i,1,s*c)
    if gx>0:a(11,0,gx*.0007);a(15,0,gx*.001)
    else:a(11,0,gx*.001);a(15,0,gx*.0007)
    b=-gy/2
    a(11,1,gy*-.001+b*-.001);a(15,1,gy*-.001+b*-.001);a(13,1,b*.0003);a(16,1,b*.0003)
    b=blink
    a(11,1,b*-.001);a(13,1,b*.0003);a(15,1,b*-.001);a(16,1,b*.0003)
    a(11,1,wink*.001);a(13,1,wink*-.0003);a(17,0,wink*.0003);a(17,1,wink*.0003);a(3,1,wink*-.0003)
    if brow>0:a(1,1,brow*.001);a(2,1,brow*-.001)
    else:a(1,0,brow*-.001);a(2,0,brow*.001);a(1,1,brow*.0003);a(2,1,brow*-.0003)
    a(19,1,aaa*.001);a(19,2,aaa*.0001);a(17,1,aaa*-.0001)
    a(20,2,eee*-.001);a(20,1,eee*-.001);a(14,1,eee*-.001)
    a(14,1,woo*.001);a(3,1,woo*-.0005);a(7,1,woo*-.0005)
    a(1,1,low*-.001);a(2,1,low*.001);a(19,0,skew*.001);a(11,0,ea*.001);a(15,0,eb*.001)
    return d
class Face:
    def __init__(s,I,cx,cy,size):
        h=size/2;s.I=I;s.M=np.float32([[512/size,0,(h-cx)*512/size],[0,512/size,(h-cy)*512/size]])
        s.c=cv2.warpAffine(I,s.M,(512,512),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
        x=cv2.resize(s.c,(256,256),interpolation=cv2.INTER_AREA)[:,:,::-1].transpose(2,0,1)[None].astype(np.float32)/255
        s.f=S['feature_extractor'].run(None,{'input':x})[0]
        s.p,s.y,s.r,s.sc,s.t,s.e,s.kp=S['motion_extractor'].run(None,{'input':x})
        s.src=s.kpts(s.p,s.y,s.r,s.e)
    def kpts(s,p,y,r,e,sc=1):
        k=s.sc*sc*(s.kp@rot(p,y,r)+e);t=s.t.copy();t[:,2]=0;return (k+t[:,None]).astype(np.float32)
    def go(s,p=0,y=0,r=0,stitch=True,**k):
        d=s.kpts(s.p+p,s.y+y,s.r+r,s.e+delta(**k))
        # modelde adlar ters: 'source' = yeni ifade, 'target' = özgün yüz
        if stitch:d=S['stitcher'].run(None,{'source':d,'target':s.src})[0]
        o=S['generator'].run(None,{'feature_volume':s.f,'source':d,'target':s.src})[0][0]
        return np.ascontiguousarray((np.clip(o,0,1).transpose(1,2,0)[:,:,::-1]*255).round().astype(np.uint8))
