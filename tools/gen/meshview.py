import numpy as np,ctypes,cv2,i3s,functools
from concurrent.futures import ThreadPoolExecutor
L=ctypes.CDLL("/home/claude/barrandov/gen/ras.so"); fp=ctypes.POINTER(ctypes.c_float); bp=ctypes.POINTER(ctypes.c_uint8)
L.ras.argtypes=[ctypes.c_int,fp,fp,bp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_float,ctypes.c_float,fp,bp]
@functools.lru_cache(maxsize=1200)
def load(i):
    p,uv=i3s.geom(i); t=cv2.imdecode(np.frombuffer(i3s.tex(i),np.uint8),cv2.IMREAD_COLOR); return p,uv,t
def fetch(ids,w=16):
    def f(i): i3s.raw("/nodes/%d/geometries/0"%i3s.node(i)["mesh"]["geometry"]["resource"]); i3s.tex(i)
    with ThreadPoolExecutor(w) as ex: list(ex.map(f,ids))
def view(ids,org,ex,ey,ez,W,H,res,zmin,zmax,bg=(0,0,0)):
    """org = levý horní roh ve světě; ex vpravo, ey dolů, ez k pozorovateli (jednotkové vektory)"""
    Z=np.full(W*H,-1e9,np.float32); O=np.zeros((H*W,3),np.uint8); O[:]=bg
    M=np.stack([np.array(ex)/res,np.array(ey)/res,np.array(ez)],1)
    for i in ids:
        p,uv,t=load(i); q=((p-np.array(org))@M).astype(np.float32); tr=q.reshape(-1,3,3)
        mn=tr.min(1);mx=tr.max(1); k=(mx[:,0]>=0)&(mx[:,1]>=0)&(mn[:,0]<W)&(mn[:,1]<H)&(mx[:,2]>=zmin)&(mn[:,2]<=zmax)
        if not k.any(): continue
        P=np.ascontiguousarray(tr[k]); U=np.ascontiguousarray((uv.reshape(-1,3,2)[k]*np.array([t.shape[1],t.shape[0]],np.float32)).astype(np.float32))
        L.ras(len(P),P.ctypes.data_as(fp),U.ctypes.data_as(fp),t.ctypes.data_as(bp),t.shape[1],t.shape[0],W,H,zmin,zmax,Z.ctypes.data_as(fp),O.ctypes.data_as(bp))
    return O.reshape(H,W,3),Z.reshape(H,W)
def leaves(utm,depth=None):
    N=i3s.walk(utm); return [i for i,d,n in N if "mesh" in n and ((depth is None and not n.get("children")) or d==depth)]
