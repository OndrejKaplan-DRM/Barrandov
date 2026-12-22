# Společné načítání: OSM v UTM/lokálních souřadnicích, rastry CORE a hero
import json,numpy as np,cv2,os
from pyproj import Transformer
from hero import *
D="/home/claude/barrandov/data/"
_T=Transformer.from_crs(4326,32633,always_xy=True)
def osm():
    d=json.load(open(D+"osm.json")); ids=list(d["nodes"]); a=np.array([d["nodes"][i][:2] for i in ids]); x,y=_T.transform(a[:,0],a[:,1])
    N={int(i):(float(x[k]-O[0]),float(y[k]-O[1]),d["nodes"][i][2]) for k,i in enumerate(ids)}
    W={int(i):(w[0],w[1]) for i,w in d["ways"].items()}; R={int(i):(r[0],r[1]) for i,r in d["rels"].items()}
    return N,W,R
def pts(N,w): return np.array([N[i][:2] for i in w[0] if i in N])
# hero rastry: počátek vlevo nahoře = lokální (HX0, HN1), krok 0.25 m
HX0,HN1=-7*256,3*256; HW,HH=13*256*4,7*256*4
def hero_dsm(res=.25):
    fn=D+"hero_dsm.npy"
    if os.path.exists(fn): return np.load(fn)
    A=np.full((HH,HW),np.nan,np.float32); n=1024
    for i in range(-7,6):
        for j in range(-4,3):
            f=D+"top/z_%d_%d.npy"%(i,j)
            if not os.path.exists(f): continue
            z=np.load(f); z[z<0]=np.nan; m=np.isfinite(z).astype(np.float32); zz=np.nan_to_num(z)
            a=cv2.resize(zz,(n,n),interpolation=cv2.INTER_AREA); b=cv2.resize(m,(n,n),interpolation=cv2.INTER_AREA); r=np.where(b>.5,a/np.maximum(b,1e-3),np.nan)
            A[(2-j)*n:(3-j)*n,(i+7)*n:(i+8)*n]=r
    np.save(fn,A); return A
def rc(x,n): return (HN1-n)*4-.5,(x-HX0)*4-.5
def samp(A,x,n):
    r,c=rc(np.asarray(x),np.asarray(n)); c=np.float32(c).reshape(-1,1); r=np.float32(r).reshape(-1,1)
    return np.concatenate([cv2.remap(A,c[i:i+30000],r[i:i+30000],cv2.INTER_LINEAR,borderValue=float("nan")).reshape(-1) for i in range(0,len(c),30000)]) if len(c) else np.zeros(0)
def dmr():   # 2 m CORE → vrací funkci pro lokální souřadnice
    A=np.load(D+"dmr5g_2m.npy"); X0=CORE[0]-O[0]; N1=CORE[3]-O[1]
    def f(x,n):
        c=(np.asarray(x,float)-X0)/2-.5; r=(N1-np.asarray(n,float))/2-.5
        c=np.float32(c).reshape(-1,1); r=np.float32(r).reshape(-1,1)
        return np.concatenate([cv2.remap(A,c[i:i+30000],r[i:i+30000],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).reshape(-1) for i in range(0,len(c),30000)]) if len(c) else np.zeros(0)
    return f
def grid():
    x=HX0+(np.arange(HW)+.5)*.25; n=HN1-(np.arange(HH)+.5)*.25; return x,n
