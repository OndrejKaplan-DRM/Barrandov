# Pravé ortofoto a model povrchu hero oblasti z nejjemnějších listů meshe: dlaždice 256 m, 0,1 m/px
import sys,json,os,time,numpy as np,cv2
sys.path.insert(0,"/home/claude/barrandov/gen")
import meshview as mv
from hero import *
from shapely.geometry import box
from concurrent.futures import ProcessPoolExecutor
OUT="/home/claude/barrandov/data/top"; os.makedirs(OUT,exist_ok=True)
L=[a for a in json.load(open("/home/claude/barrandov/data/hero_nodes.json")) if a[2]]
E=np.array([[a[3],a[4],a[5],a[6]] for a in L]); ID=np.array([a[0] for a in L])
S=256; RES=.1
def job(k):
    i,j=k; x0=O[0]+i*S; y1=O[1]+(j+1)*S
    m=(E[:,0]<=x0+S+2)&(E[:,2]>=x0-2)&(E[:,1]<=y1+2)&(E[:,3]>=y1-S-2)
    n=int(S/RES); im,Z=mv.view(ID[m].tolist(),(x0,y1,0),(1,0,0),(0,-1,0),(0,0,1),n,n,RES,0,1000)
    cv2.imwrite(OUT+"/o_%d_%d.jpg"%k,im,[1,95]); np.save(OUT+"/z_%d_%d.npy"%k,Z.astype(np.float32)); mv.load.cache_clear(); return k,int(m.sum()),float((Z>0).mean())
if __name__=="__main__":
    J=[(i,j) for i in range(-7,6) for j in range(-4,3) if HERO.buffer(30).intersects(box(i*S,j*S,(i+1)*S,(j+1)*S))]
    print(len(J),"dlaždic",flush=True); t=time.time()
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job,J): print(r,"%.0fs"%(time.time()-t),flush=True)
