# Stromy v okolí (mimo HERO) z výškového modelu: okolni.bin; snížení hrbolatých korun ve fotogrammetrickém meshi
import numpy as np,json,cv2,geo,os,shutil
from hero import *
W='/home/claude/barrandov/web/data/'; D='/home/claude/barrandov/data/'
dsm=np.load(D+'dmp1g_1m.npy'); dmr=np.load(D+'dmr5g_2m.npy'); H,Wd=dsm.shape; g=cv2.resize(dmr,(Wd,H),interpolation=cv2.INTER_LINEAR); X0=CORE[0]-O[0]; N1=CORE[3]-O[1]
g=np.nan_to_num(g,nan=np.nanmedian(g)); chm=np.nan_to_num(dsm-g); chm[(chm<0)|(chm>45)]=0
# budovy a zpevněné plochy z OSM
N,Wy,R=geo.osm(); b=np.zeros((H,Wd),np.uint8)
def P(w): return np.array([[(N[k][0]-X0),(N1-N[k][1])] for k in w if k in N],np.float32)
for i,w in Wy.items():
    t=w[1]
    if 'building' in t and len(w[0])>3: cv2.fillPoly(b,[np.round(P(w[0])).astype(np.int32)],255)
    elif t.get('highway') in('motorway','trunk','primary','secondary','tertiary','residential','unclassified','motorway_link','trunk_link','primary_link','secondary_link','service') or t.get('railway') in('tram','rail'):
        q=P(w[0])
        if len(q)>1: cv2.polylines(b,[np.round(q).astype(np.int32)],False,255,12 if t.get('highway','') in('motorway','trunk','primary') else 7)
b=cv2.dilate(b,np.ones((5,5),np.uint8)); hero=np.zeros((H,Wd),np.uint8); cv2.fillPoly(hero,[np.array([[x-X0,N1-n] for x,n in HP],np.int32)],255)
c=chm.copy(); c[(b>0)|(c<3.2)]=0; s=cv2.GaussianBlur(c.astype(np.float32),(0,0),1.15); mx=cv2.dilate(s,np.ones((5,5),np.uint8)); pk=(s>=mx-1e-6)&(s>2.6)&(cv2.dilate(hero,np.ones((9,9),np.uint8))==0)
ys,xs=np.nonzero(pk); h=np.maximum(cv2.dilate(c.astype(np.float32),np.ones((3,3),np.uint8))[ys,xs],3.5); print('vrcholů',len(ys))
rng=np.random.RandomState(5)
# doplnit porost mezi vrcholy (mřížka 6 m s rozptylem)
gy,gx=np.mgrid[2:H-2:6,2:Wd-2:6]; gy=np.clip(gy+rng.randint(-2,3,gy.shape),0,H-1).ravel(); gx=np.clip(gx+rng.randint(-2,3,gx.shape),0,Wd-1).ravel(); free=cv2.distanceTransform((~pk).astype(np.uint8),cv2.DIST_L2,5); ok=(c[gy,gx]>4.5)&(free[gy,gx]>3.6)&(hero[gy,gx]==0); ys=np.r_[ys,gy[ok]]; xs=np.r_[xs,gx[ok]]; h=np.r_[h,c[gy[ok],gx[ok]]]; print('doplněno',int(ok.sum()))
keep=np.ones(len(ys),bool)
# vzdálenost od HERO a tratě: dál řidší
dist=cv2.distanceTransform((hero==0).astype(np.uint8),cv2.DIST_L2,5)[ys,xs]; T=json.load(open(W+'tram.json')); tm=np.full((H,Wd),1,np.uint8)
for k in 'AB': cv2.polylines(tm,[np.array([[x-X0,N1-n] for x,n in zip(T['paths'][k]['x'],T['paths'][k]['n'])],np.int32)],False,0,3)
dt=cv2.distanceTransform(tm,cv2.DIST_L2,5)[ys,xs]; dd=np.minimum(dist,dt); p=np.clip(1.15-dd/1500,.42,1); keep=rng.rand(len(ys))<p; ys,xs,h,dd=ys[keep],xs[keep],h[keep],dd[keep]; r=np.clip(h*rng.uniform(.22,.36,len(h)),1.6,6.5)
x=X0+xs+rng.uniform(0,1,len(xs)); n=N1-ys-rng.uniform(0,1,len(ys))
import shapely
from shapely.geometry import Polygon
VODA=[(Polygon(q['p'],[r for r in (q.get('h') or []) if len(r)>3]).buffer(0),q['y']) for q in json.load(open(W+'voda.json'))]
for q,_ in VODA:   # stromy nerostou ve vodě
    k=~shapely.contains_xy(q,x,n); x,n,ys,xs,h,r=x[k],n[k],ys[k],xs[k],h[k],r[k]
y=g[ys,xs]-300 if g.mean()>100 else g[ys,xs]
o=np.zeros(len(x),dtype=[('x','<i2'),('n','<i2'),('y','<i2'),('h','u1'),('r','u1')]); o['x']=np.round(x*10); o['n']=np.round(n*10); o['y']=np.round(y*50); o['h']=np.clip(np.round(h*6),0,255); o['r']=np.clip(np.round(r*20),0,255); open(W+'okolni.bin','wb').write(o.tobytes()); print('stromů okolo',len(o),'výška med',np.median(h).round(1),'y',y.min(),y.max())
# mesh: vrcholy v korunách mimo budovy stáhnout k zemi
rj=json.load(open(W+'ring.json')); f=(chm>2.6)&(b==0)&(hero==0); f=cv2.morphologyEx(f.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); f=cv2.dilate(f,np.ones((5,5),np.uint8)); f[b>0]=0
from scipy.spatial import cKDTree
TP=np.array([[x,-n,y,0 if t=='T' else 1] for kk in 'AB' for x,n,y,t in zip(T['paths'][kk]['x'],T['paths'][kk]['n'],T['paths'][kk]['y'],T['paths'][kk]['t'])]); TP=TP[TP[:,3]>0]; KD=cKDTree(TP[:,:2])
for nm,k in(('ringN','near'),('ringF','far'),('ringD','fine')):
    src=W+nm+'.bin'; bak=D+nm+'_puvodni.bin'
    if not os.path.exists(bak): shutil.copy(src,bak)
    B=bytearray(open(bak,'rb').read()); sc=rj[k]['scale']; cnt=0; tot=0; tr=0; vd=0
    for t in rj[k]['tiles']:
        off,nv,cx,cz=t[1],t[2],t[5],t[6]; a=np.frombuffer(B,np.int16,nv*4,off).reshape(-1,4); X=a[:,0]*sc+cx; Z=a[:,2]*sc+cz; Y=a[:,1]*sc; i=np.round(X-X0).astype(int); j=np.round(N1+Z).astype(int); ok=(i>=0)&(j>=0)&(i<Wd)&(j<H); m=np.zeros(nv,bool); m[ok]=f[j[ok],i[ok]]>0; gy=np.zeros(nv); gy[ok]=g[j[ok],i[ok]]-(300 if g.mean()>100 else 0); d=Y-gy; m&=(d>1.2)&(d<45); a=a.copy(); a[m,1]=np.round((gy[m]+d[m]*.42)/sc); q,qi=KD.query(np.c_[X,Z],distance_upper_bound=5.2); u=np.isfinite(q); ty=np.zeros(nv); ty[u]=TP[qi[u],2]; u&=(a[:,1]*sc>ty-1.4)&(a[:,1]*sc<ty+9); a[u,1]=np.floor((ty[u]-1.5)/sc); tr+=int(u.sum()); 
        for q,wy in VODA:   # dno: síť z leteckých snímků hladinu drží s chybou až několika metrů, vodní plocha by v ní zmizela
            if q.area<900: continue
            k=shapely.contains_xy(q,X,-Z)&(a[:,1]*sc-wy<5.5)&(a[:,1]*sc-wy>-20); a[k,1]=np.floor((wy-2.5)/sc); vd+=int(k.sum())
        B[off:off+nv*8]=a.tobytes(); cnt+=int(m.sum()); tot+=nv
    open(src,'wb').write(bytes(B)); print(nm,'staženo vrcholů',cnt,'z',tot,'u tratě',tr,'pod vodou',vd)
