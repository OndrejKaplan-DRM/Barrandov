# Terén hero oblasti 1 m: DMR 5G + jemná oprava podle povrchu tam, kde je volná zem; nDSM 0,25 m
import numpy as np,cv2,geo
S=geo.hero_dsm(); x,n=geo.grid(); f=geo.dmr()
# DMR do mřížky 0,25 m po pásech
A=np.load(geo.D+"dmr5g_2m.npy"); X0=geo.CORE[0]-geo.O[0]; N1=geo.CORE[3]-geo.O[1]
mx=np.float32((x-X0)/2-.5)[None].repeat(len(n),0); my=np.float32((N1-n)/2-.5)[:,None].repeat(len(x),1)
G=cv2.remap(A,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); del mx,my
D=S-G; ok=(np.abs(np.nan_to_num(D,nan=9))<.35)
# jen hladká místa (tráva a asfalt, ne nízké keře)
g=cv2.GaussianBlur(np.nan_to_num(S,nan=0),(0,0),2); 
m=ok.astype(np.float32); d=np.where(ok,D,0).astype(np.float32)
def down(a): return cv2.resize(a,(geo.HW//4,geo.HH//4),interpolation=cv2.INTER_AREA)
m1,d1=down(m),down(d); w=cv2.GaussianBlur(m1,(0,0),2.5); C=cv2.GaussianBlur(d1,(0,0),2.5)/np.maximum(w,1e-3); C=np.where(w>.25,np.clip(C,-.3,.3)*np.clip((w-.25)*3,0,1),0)
T1=down(G)+C; np.save(geo.D+"hero_dtm1.npy",T1.astype(np.float32))
T=cv2.resize(T1.astype(np.float32),(geo.HW,geo.HH),interpolation=cv2.INTER_LINEAR); ND=(S-T).astype(np.float16); np.save(geo.D+"hero_ndsm.npy",ND); print(T1.shape,np.nanpercentile(ND.astype(np.float32),[1,25,50,75,99]),"oprava",np.percentile(C,[1,50,99]))
