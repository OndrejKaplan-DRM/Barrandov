# Export země: hrubá barva 0,5 m, buňky 0,125 m, masky, výšky, viditelnost oblohy
import sys,os,ctypes,json,gzip,base64,numpy as np,cv2,glob,re
sys.path.insert(0,"/home/claude/barrandov/gen"); import geo
from hero import *
OUT="/home/claude/barrandov/web/data"; I0,I1,J0,J1=-13,10,-8,5; NX,NY=I1-I0+1,J1-J0+1; X0,N1=I0*128,(J1+1)*128
W,H=NX*128,NY*128; print("rozsah",X0,N1,W,H)
A=np.zeros((H*2,W*2,3),np.uint8); M=np.zeros((H,W,3),np.uint8); tot=[0,0]; L=[]
S=np.load(geo.D+"hero_dsm.npy"); T1=np.load(geo.D+"hero_dtm1.npy")
f=geo.dmr(); gx=X0+np.arange(W//2+1)*2.; gn=N1-np.arange(H//2+1)*2.; XX,NN=np.meshgrid(gx,gn); Z=f(XX.ravel(),NN.ravel()).reshape(XX.shape)
r,c=(geo.HN1-NN)-.5,(XX-geo.HX0)-.5; Zh=cv2.remap(cv2.GaussianBlur(T1,(0,0),.6),np.float32(c),np.float32(r),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=float("nan")); Z=np.where(np.isfinite(Zh),Zh,Z).astype(np.float32); print("výšky",Z.shape,Z.min(),Z.max())
q=np.round((Z-150)*200).astype("<u2")   # 5 mm
d=q.astype(np.int32); dd=d.copy(); dd[:,1:]-=d[:,:-1]; dd[1:,0]-=d[:-1,0]; open(OUT+"/teren.bin","wb").write(dd.astype("<i2").tobytes())
# viditelnost oblohy 1 m
zs=cv2.resize(np.nan_to_num(S,nan=0),(S.shape[1]//4,S.shape[0]//4),interpolation=cv2.INTER_AREA); hz=np.isfinite(cv2.resize(S,(S.shape[1]//4,S.shape[0]//4),interpolation=cv2.INTER_NEAREST)); zs=np.where(hz&(zs>200),zs,T1)
B=cv2.resize(np.load(geo.D+"bldmask.npy"),(zs.shape[1],zs.shape[0]),interpolation=cv2.INTER_NEAREST)
ND=zs-T1; tree=(ND>2.5)&(B==0); z2=np.where(tree,T1+ND*.55,zs).astype(np.float32)   # koruny stíní oblohu jen částečně
l=ctypes.CDLL("./sky.so"); fp=ctypes.POINTER(ctypes.c_float); o=np.zeros(zs.shape,np.uint8); z2=np.ascontiguousarray(z2); T1c=np.ascontiguousarray(T1.astype(np.float32)); l.svf(z2.ctypes.data_as(fp),T1c.ctypes.data_as(fp),zs.shape[1],zs.shape[0],ctypes.c_float(1),ctypes.c_float(70),ctypes.c_float(.3),o.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8))); o=cv2.GaussianBlur(o,(0,0),.9)
def put(a):   # z hero rastru 1 m do rozsahu exportu
    r0=int(geo.HN1-N1); c0=int(X0-geo.HX0); b=np.zeros((H,W),a.dtype); b[:]=a[r0:r0+H,c0:c0+W]; return b
M[:,:,0]=put(o)
for j in range(J0,J1+1):
    for i in range(I0,I1+1):
        fc=geo.D+"gnd/c_%d_%d.png"%(i,j)
        if not os.path.exists(fc): continue
        c=cv2.imread(fc); m=cv2.imread(geo.D+"gnd/m_%d_%d.png"%(i,j)); y=(J1-j)*256; x=(i-I0)*256; A[y:y+256,x:x+256]=cv2.resize(c,(256,256),interpolation=cv2.INTER_AREA); y//=2;x//=2
        M[y:y+128,x:x+128,2]=cv2.resize(((m[:,:,2]>128)*255).astype(np.uint8),(128,128),interpolation=cv2.INTER_AREA); M[y:y+128,x:x+128,1]=cv2.resize(m[:,:,0],(128,128),interpolation=cv2.INTER_NEAREST)*20
        cv2.imwrite(OUT+"/c_%d_%d.webp"%(i,j),c,[cv2.IMWRITE_WEBP_QUALITY,66]); m[:,:,1]=np.where(m[:,:,1]<24,0,(m[:,:,1]//16)*17); m[:,:,2]=np.where(m[:,:,2]<28,0,np.where(m[:,:,2]>228,255,(m[:,:,2]//4)*4)); m[:,:,0]*=20
        cv2.imwrite(OUT+"/m_%d_%d.webp"%(i,j),m,[cv2.IMWRITE_WEBP_QUALITY,101]); tot[0]+=os.path.getsize(OUT+"/c_%d_%d.webp"%(i,j)); tot[1]+=os.path.getsize(OUT+"/m_%d_%d.webp"%(i,j)); L.append([i,j])
cv2.imwrite(OUT+"/zemA.webp",A,[cv2.IMWRITE_WEBP_QUALITY,74]); cv2.imwrite(OUT+"/zemA_m.webp",M[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,101])
json.dump(dict(I0=I0,J1=J1,NX=NX,NY=NY,cells=L,hero=HP,tw=Z.shape[1],th=Z.shape[0]),open(OUT+"/zem.json","w"),separators=(",",":"))
print("buňky barva %.1f MB masky %.1f MB; zemA %.1f MB, maska %.1f MB; terén gz %.2f MB"%(tot[0]/1e6,tot[1]/1e6,os.path.getsize(OUT+"/zemA.webp")/1e6,os.path.getsize(OUT+"/zemA_m.webp")/1e6,len(gzip.compress(open(OUT+"/teren.bin","rb").read()))/1e6))
