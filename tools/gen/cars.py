# Zaparkovaná auta z výškového modelu: střechy aut jako semena, natočení z obrysu, barva z ortofota
import sys,numpy as np,cv2,geo,okna,gtool,math,os
sys.path.insert(0,"/home/claude/barrandov/gen")
from hero import *
from shapely import contains_xy
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree
from skimage.segmentation import watershed
import osmras
ND=np.nan_to_num(np.load(geo.D+"hero_ndsm.npy").astype(np.float32),nan=0); BL=np.load(geo.D+"bldmask.npy"); CL=np.load(geo.D+"osmcls.npy"); SH=np.load(geo.D+"hero_shadow.npy")
veg=cv2.resize(np.load(geo.D+"treelab.npy").astype(np.uint8),(geo.HW,geo.HH),interpolation=cv2.INTER_NEAREST)>0
b2=cv2.dilate(BL,np.ones((3,3),np.uint8))>0
# zpevněná plocha: z čisté země (SDF) po buňkách
pav=np.zeros((geo.HH,geo.HW),bool)
import glob,re
for f in glob.glob(geo.D+"gnd/m_*.png"):
    i,j=map(int,re.findall(r"m_(-?\d+)_(-?\d+)",f)[0]); m=cv2.resize(cv2.imread(f)[:,:,2],(512,512),interpolation=cv2.INTER_AREA)>120; r=(geo.HN1-(j+1)*128)*4; c=(i*128-geo.HX0)*4; 
    if r>=0 and c>=0 and r+512<=geo.HH and c+512<=geo.HW: pav[r:r+512,c:c+512]=m
z=cv2.GaussianBlur(ND,(0,0),.8); roof=(z>1.08)&(z<3.1)&~b2; body=(z>.42)&(z<3.3)&~b2
from skimage.feature import peak_local_max
def seeds1():
    nc,lab,st,cen=cv2.connectedComponentsWithStats(roof.astype(np.uint8),connectivity=4); A=st[:,4]/16.; ok=(A>1.1)&(A<13); ok[0]=False; return watershed(-z,np.where(ok[lab],lab,0).astype(np.int32),mask=body),np.flatnonzero(ok)
def seeds2():
    zs=cv2.GaussianBlur(np.minimum(np.where(b2|veg,0,ND),1.62),(0,0),2.3); pk=peak_local_max(zs,min_distance=5,threshold_abs=.62,exclude_border=False); pk=pk[(ND[pk[:,0],pk[:,1]]<3.3)]; mk=np.zeros(z.shape,np.int32); mk[pk[:,0],pk[:,1]]=np.arange(1,len(pk)+1); return watershed(-zs,mk,mask=body&~veg),np.arange(1,len(pk)+1)
N,W,R=geo.osm()
roads=[];rw=[]
for i,w in W.items():
    h=w[1].get("highway")
    if h in osmras.ROAD and w[1].get("service")!="parking_aisle":
        P=geo.pts(N,w)
        if len(P)>1: roads.append(LineString(P)); rw.append((h,osmras.width(w[1])))
ST=STRtree(roads); out=[]; cache={}
def colat(x,n):
    k=(math.floor(x/256),math.floor(n/256))
    if k not in cache: f=geo.D+"top/o_%d_%d.jpg"%k; cache[k]=cv2.imread(f) if os.path.exists(f) else None
    t=cache[k]
    if t is None: return None
    c=int((x-k[0]*256)/.1); r=int(((k[1]+1)*256-n)/.1); q=t[max(0,r-4):r+5,max(0,c-4):c+5].reshape(-1,3)
    return np.median(okna.lin(q[:,::-1]),0) if len(q) else None
for WS,idx in (seeds2(),seeds1()):
  sl=__import__('scipy.ndimage',fromlist=['x']).find_objects(WS)
  for l in idx:
      if l-1>=len(sl) or sl[l-1] is None: continue
      s=sl[l-1]; m=(WS[s]==l); a=m.sum()/16.
      if a<3.2 or a>22: continue
      yy,xx=np.nonzero(m); r0=yy.mean()+s[0].start; c0=xx.mean()+s[1].start; x=geo.HX0+(c0+.5)/4; n=geo.HN1-(r0+.5)/4
      ri,ci=int(r0),int(c0)
      if not pav[ri,ci] and not CL[ri,ci] in(1,2): continue
      if veg[s][m].mean()>.35: continue
      (cx,cy),(w,h),an=cv2.minAreaRect(np.stack([xx,yy],1).astype(np.float32)); L,Wd=max(w,h)/4,min(w,h)/4
      # natočení z druhých momentů střechy
      ym=yy-yy.mean(); xm=xx-xx.mean(); cxx,cyy,cxy=(xm*xm).mean(),(ym*ym).mean(),(xm*ym).mean(); th=.5*math.atan2(2*cxy,cxx-cyy); el=math.sqrt(max(1e-6,((cxx+cyy)/2+math.sqrt(((cxx-cyy)/2)**2+cxy**2))/max(1e-6,(cxx+cyy)/2-math.sqrt(((cxx-cyy)/2)**2+cxy**2))))
      zz=float(np.percentile(z[s][m],92))
      if L<2.8 or L>10.5 or Wd<1.25 or Wd>3.3 or zz<1.0: continue
      if a/(L*Wd)<.62: continue
      if el<1.32: continue
      k=ST.nearest(Point(x,n)); d=roads[k].distance(Point(x,n)); hw,wid=rw[k]
      if CL[ri,ci]!=2:
          if hw in("primary","trunk","primary_link","tertiary","secondary") and d<wid/2-1.3: continue
          if hw in("residential","living_street","service","unclassified") and d<1.25: continue
      c=colat(x,n)
      if c is None: continue
      sh=SH[ri,ci]>127; alb=np.clip(c/(np.array([.0103,.0185,.0212])/.15 if sh else okna.GL),0,.9); out.append((x,n,-th,L,Wd,zz,*alb,el))

from scipy.spatial import cKDTree
o_=sorted(out,key=lambda c:-c[9]); kept=[]; 
for c in o_:
    if all((c[0]-k[0])**2+(c[1]-k[1])**2>(1.75 if abs(math.sin(c[2]-k[2]))<.35 else 2.4)**2 for k in kept[-4000:]): kept.append(c)
out=kept
O_=np.array(out); q=contains_xy(HERO,O_[:,0],O_[:,1]); O_=O_[q]; print("aut",len(O_),"délka",np.percentile(O_[:,3],[5,50,95]).round(2),"výška",np.percentile(O_[:,5],[5,50,95]).round(2)); np.save(geo.D+"cars.npy",O_)
# kontrola: překreslit přes ortofoto
x0,n1,w,h=-10,175,200,130; o=gtool.ortho(x0,n1,w,h)
for c in O_:
    if x0<c[0]<x0+w and n1-h<c[1]<n1:
        u=np.array([math.cos(c[2]),math.sin(c[2])]); v=np.array([-u[1],u[0]]); P=[np.array(c[:2])+u*a*min(2.2,c[3]/2)+v*b*.9 for a,b in((1,1),(1,-1),(-1,-1),(-1,1))]; cv2.polylines(o,[np.array([[(p[0]-x0)*10,(n1-p[1])*10] for p in P],np.int32)],True,(0,0,255),2)
T=np.load(geo.D+"trees.npy")
for t in T:
    if x0<t[0]<x0+w and n1-h<t[1]<n1: cv2.circle(o,(int((t[0]-x0)*10),int((n1-t[1])*10)),int(t[3]*10),(0,255,255) if t[4]<.5 else (255,200,0),2)
cv2.imwrite("/tmp/cars.jpg",cv2.resize(o,None,fx=.85,fy=.85,interpolation=cv2.INTER_AREA),[1,86])
