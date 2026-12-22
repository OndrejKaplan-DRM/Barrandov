import cv2,numpy as np,os,sys
sys.path.insert(0,"/home/claude/barrandov/gen")
def pull(a,w):
    L=[(a*w[...,None],w)]
    while min(L[-1][1].shape)>2: x,v=L[-1]; s=(max(1,v.shape[1]//2),max(1,v.shape[0]//2)); L.append((cv2.resize(x,s,interpolation=cv2.INTER_AREA),cv2.resize(v,s,interpolation=cv2.INTER_AREA)))
    x,v=L[-1]; f=x/np.maximum(v,1e-4)[...,None]
    for x,v in L[-2::-1]: f=cv2.resize(f,(v.shape[1],v.shape[0])); k=np.clip(v*4,0,1)[...,None]; f=f*(1-k)+x/np.maximum(v,1e-4)[...,None]*k
    return f
O="/home/claude/barrandov/web/data/"; A=[cv2.imread("at_%d.png"%i,-1) for i in range(9)]; T=np.concatenate(A,0); print(T.shape); N=T.shape[0]//160
for r in range(N):
    for c in range(8):
        s=(slice(r*160,r*160+160),slice(c*160,c*160+160)); t=T[s].astype(np.float32); a=t[...,3]/255; f=pull(t[...,:3],(a>.5).astype(np.float32)); T[s]=np.dstack([np.clip(f,0,255),t[...,3]]).astype(np.uint8)
# dvě poloviny vedle sebe: 16 sloupců
h=(N+1)//2; B=np.zeros((h*160,16*160,4),np.uint8); B[:,:1280]=T[:h*160]; q=T[h*160:]; B[:len(q),1280:]=q; print("atlas",B.shape); cv2.imwrite(O+"impostor.webp",B,[cv2.IMWRITE_WEBP_QUALITY,80]); print(os.path.getsize(O+"impostor.webp")//1024,"kB")
L=np.zeros((1024,2048,4),np.uint8)
for i in range(4):
    l=cv2.imread("leaf_%d.png"%i,-1)
    if i==2: q=(l[...,:3].astype(np.float32)/255)**2.2; y=q@np.array([.1,.4,.5],np.float32); l[...,:3]=np.clip((y[...,None]*np.array([.26,1.05,.62],np.float32)*1.25)**(1/2.2)*255,0,255).astype(np.uint8)
    l=l if l.shape[2]==4 else np.dstack([l,np.full(l.shape[:2],255,np.uint8)]); f=pull(l[...,:3].astype(np.float32),(l[...,3]>127).astype(np.float32)); L[:512,i*512:i*512+512]=np.dstack([np.clip(f,0,255).astype(np.uint8),l[...,3]]); b=cv2.imread("bark_%d.png"%i); L[512:,i*512:i*512+512]=np.dstack([b,np.full((512,512),255,np.uint8)])
cv2.imwrite(O+"listi.webp",L,[cv2.IMWRITE_WEBP_QUALITY,82]); print(os.path.getsize(O+"listi.webp")//1024,"kB")
v=B[...,:3]*(B[...,3:]/255.)+np.array([200,170,140])*(1-B[...,3:]/255.); cv2.imwrite("/tmp/imp.jpg",cv2.resize(v.astype(np.uint8),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),[1,85]); cv2.imwrite("/tmp/lis.jpg",cv2.resize((L[...,:3]*(L[...,3:]/255.)+120*(1-L[...,3:]/255.)).astype(np.uint8),None,fx=.4,fy=.4))
