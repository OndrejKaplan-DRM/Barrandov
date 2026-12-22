# Dávka: odstínění, doplnění zakrytých míst, okna → data/fas2/<id>.pkl
import sys,pickle,os,glob,time,numpy as np,cv2
sys.path.insert(0,"/home/claude/barrandov/gen"); import okna,geo
from okna import RES,LW
from concurrent.futures import ProcessPoolExecutor
OUT=geo.D+"fas2"; os.makedirs(OUT,exist_ok=True)
def pull(a,ok):
    """vyplnění děr pyramidou (pull-push)"""
    L=[(a*ok[:,:,None],ok.astype(np.float32))]
    while min(L[-1][1].shape)>2 and L[-1][1].min()<.5 and len(L)<10:
        x,w=L[-1]; h,v=w.shape; s=(max(1,v//2),max(1,h//2)); L.append((cv2.resize(x,s,interpolation=cv2.INTER_AREA),cv2.resize(w,s,interpolation=cv2.INTER_AREA)))
    x,w=L[-1]; f=x/np.maximum(w,1e-4)[:,:,None]
    e=w<.03
    if e.any() and not e.all():                                            # kde nejsou žádná data ani v nejhrubší úrovni: barva nejbližšího místa s daty (dřív tu zůstávala černá)
        yy,xx=np.nonzero(~e); ey,ex=np.nonzero(e); k=((ey[:,None]-yy[None])**2*1.6+(ex[:,None]-xx[None])**2).argmin(1); f[ey,ex]=f[yy[k],xx[k]]
    if w.max()<=0: f=np.full_like(x,.4)
    for x,w in L[-2::-1]:
        f=cv2.resize(f,(w.shape[1],w.shape[0]),interpolation=cv2.INTER_LINEAR); 
        if f.ndim==2: f=f[:,:,None]
        k=np.clip(w,0,1)[:,:,None]; f=x+(1-k)*f
    return f
def fill(a,ok,h,wins):
    """zakrytá místa: nejdřív stejné místo o patro výš/níž, pak pyramida"""
    H,W=ok.shape; b=a.copy(); g=cv2.erode(ok.astype(np.uint8),np.ones((5,5),np.uint8))>0; b[~g]=0
    if h>0:
        k=int(round(h/RES))
        for m in (1,2,3,-1,-2,4,5,6):
            s=k*m; src=np.zeros_like(b); sg=np.zeros_like(g)
            if s>0 and s<H: src[s:]=b[:-s]; sg[s:]=g[:-s]
            elif s<0 and -s<H: src[:s]=b[-s:]; sg[:s]=g[-s:]
            t=sg&~g; b[t]=src[t]; g|=t
            if g.mean()>.995: break
    return pull(b,g) if not g.all() else b
def job(f):
    b=pickle.load(open(f,"rb")); out=[]
    for w in b["walls"]:
        im,d=okna.load(w); a,ok,sh=okna.delight(im,d,w["n"]); vis=float(ok.mean()); zs=w["z1"]-w["z0"]; q,h,W=0,0,[]
        if vis<.04: out.append(dict(hid=1,**{k:w[k] for k in("n","d","ex","u0","u1","z0","z1","area","tri","W","H")})); continue
        if w["area"]>6 and zs>2.2: q,h,W,F=okna.windows(a,d,ok,zs)
        # okna v místech bez dat (pod zemí, za sousedem) zahodit jen úplně dole
        c=fill(a,ok&(d<.45)&(d>-1.9),h,W); col=np.median(a[ok],0) if ok.any() else np.array([.4,.4,.4])
        out.append(dict(hid=0,vis=vis,q=q,fh=h,sh=sh,win=W,col=col,alb=cv2.imencode(".png",okna.srgb(c)[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,2])[1],okm=cv2.imencode(".png",(cv2.resize(ok.astype(np.uint8)*255,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA) if min(ok.shape)>8 else ok.astype(np.uint8)*255))[1],**{k:w[k] for k in("n","d","ex","u0","u1","z0","z1","area","tri","W","H")}))
    pickle.dump(dict(id=b["id"],walls=out,roof=b["roof"],roofn=b["roofn"]),open(OUT+"/%d.pkl"%b["id"],"wb")); return b["id"]
if __name__=="__main__":
    F=sorted(glob.glob(geo.D+"fas/*.pkl")); t=time.time()
    with ProcessPoolExecutor(2) as ex:
        for k,_ in enumerate(ex.map(job,F,chunksize=4)):
            if k%200==0: print(k,"%.0f s"%(time.time()-t),flush=True)
    print("hotovo %.0f s"%(time.time()-t))
