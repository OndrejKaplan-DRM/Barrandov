# Stromy: polohy IPR + místní maxima výšek; koruny z rozvodí nad modelem korun; druh a odstín z ortofota
import sys,pickle,numpy as np,cv2,geo
sys.path.insert(0,"/home/claude/barrandov/gen")
from hero import *
from skimage.segmentation import watershed
from scipy import ndimage as ndi
import okna,gtool,json
ND=np.load(geo.D+"hero_ndsm.npy").astype(np.float32); BL=np.load(geo.D+"bldmask.npy"); SH=np.load(geo.D+"hero_shadow.npy")
H2,W2=geo.HH//2,geo.HW//2; nd=cv2.resize(np.nan_to_num(ND,nan=0),(W2,H2),interpolation=cv2.INTER_AREA); bl=cv2.resize(cv2.dilate(BL,np.ones((5,5),np.uint8)),(W2,H2),interpolation=cv2.INTER_NEAREST)>0
# barva 0,5 m bez dobového osvětlení
col=np.zeros((H2,W2,3),np.float32)
import os
for i in range(-7,6):
    for j in range(-4,3):
        f=geo.D+"top/o_%d_%d.jpg"%(i,j)
        if os.path.exists(f): col[(2-j)*512:(3-j)*512,(i+7)*512:(i+8)*512]=cv2.resize(okna.lin(cv2.imread(f)[:,:,::-1]),(512,512),interpolation=cv2.INTER_AREA)
sh=cv2.resize(SH,(W2,H2),interpolation=cv2.INTER_AREA)>120; c=col.copy(); mx=c.max(2);mn=c.min(2); exg=(2*c[:,:,1]-c[:,:,0]-c[:,:,2])/np.maximum(c.sum(2),1e-3); green=cv2.GaussianBlur(exg,(0,0),1.6)>.045
rough=cv2.GaussianBlur(np.abs(nd-cv2.GaussianBlur(nd,(0,0),1.5)),(0,0),2)
veg=(nd>1.7)&~bl&(green|(rough>.55)); veg=cv2.morphologyEx(veg.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))>0
def ij(x,n): return ((geo.HN1-np.asarray(n))*2).astype(int),((np.asarray(x)-geo.HX0)*2).astype(int)
P=pickle.load(open(geo.D+"ipr_body.pkl","rb"))["trees"]; T=np.array(P); x=T[:,0]-O[0]; n=T[:,1]-O[1]; m=(x>geo.HX0)&(x<geo.HX0+W2/2)&(n<geo.HN1)&(n>geo.HN1-H2/2); T=T[m];x=x[m];n=n[m]; r,cc=ij(x,n)
loc=cv2.dilate(nd,np.ones((5,5),np.uint8)); ok=(loc[r,cc]>1.9)&~bl[r,cc]&(cv2.dilate(veg.astype(np.uint8),np.ones((5,5),np.uint8))[r,cc]>0); print("IPR stromy",len(T),"potvrzené",ok.sum()); r,cc=r[ok],cc[ok]
g=cv2.GaussianBlur(nd,(0,0),1.8); mxm=(g==cv2.dilate(g,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))))&veg&(nd>2.2); occ=np.zeros((H2,W2),np.uint8); occ[r,cc]=1; far=cv2.distanceTransform(1-occ,cv2.DIST_L2,5)>5.5; er,ec=np.nonzero(mxm&far); print("doplněno z výšek",len(er)); r=np.concatenate([r,er]);cc=np.concatenate([cc,ec])
# sloučit body blíž než 1,6 m
o=np.argsort(-loc[r,cc]); occ[:]=0; keep=[]
for k in o:
    a,b=r[k],cc[k]
    if occ[max(0,a-3):a+4,max(0,b-3):b+4].any(): continue
    occ[a,b]=1; keep.append(k)
r,cc=r[keep],cc[keep]; mk=np.zeros((H2,W2),np.int32); mk[r,cc]=np.arange(1,len(r)+1); print("stromů",len(r))
lab=watershed(-g,mk,mask=veg|(mk>0)); idx=np.arange(1,len(r)+1); area=np.bincount(lab.ravel(),minlength=len(r)+1)[1:]/4; hm=ndi.maximum(nd,lab,idx); mean=ndi.mean(nd,lab,idx); cx=ndi.mean(np.arange(W2)[None].repeat(H2,0),lab,idx); cy=ndi.mean(np.arange(H2)[:,None].repeat(W2,1),lab,idx)
lit=~sh; C=np.stack([ndi.mean(col[:,:,k]*lit,lab,idx)/np.maximum(ndi.mean(lit.astype(np.float32),lab,idx),.05) for k in range(3)],1)
rad=np.clip(np.sqrt(area/np.pi)*1.12,.7,7.5); hm=np.clip(hm,2,32); rad=np.minimum(rad,hm*.62); X=geo.HX0+(cx*.55+cc*.45+.5)/2; Nn=geo.HN1-(cy*.55+r*.45+.5)/2
from shapely import contains_xy
ins=contains_xy(HERO.buffer(4),X,Nn); lum=C@okna.LW; bg=C[:,2]/np.maximum(C[:,1],1e-3); conic=mean/hm
con=(conic<.60)&(rad/hm<.30)&(hm>4); con|=(lum<np.percentile(lum[ins],22))&(bg>np.percentile(bg[ins],70))&(hm>5)&(conic<.68)
print("v hero",ins.sum(),"jehličnany",(con&ins).sum(),"výšky",np.percentile(hm[ins],[5,50,95]),"poloměr",np.percentile(rad[ins],[5,50,95]))
out=np.stack([X,Nn,hm,rad,con.astype(float),C[:,0],C[:,1],C[:,2]],1)[ins]; np.save(geo.D+"trees.npy",out)
# keře a živé ploty 0,5–1,9 m
sv=(nd>.55)&(nd<=2.2)&~bl&green&(lab==0); sv=cv2.morphologyEx(sv.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); osm=cv2.resize(np.load(geo.D+"osmcls.npy"),(W2,H2),interpolation=cv2.INTER_NEAREST); sv[(osm==1)|(osm==2)|(osm==10)]=0
nc,lb,st,_=cv2.connectedComponentsWithStats(sv,connectivity=8); sm=st[:,4]<8; sv[sm[lb]]=0; rng=np.random.default_rng(4); step=3; b=[]
ys,xs=np.mgrid[0:H2:step,0:W2:step]; ys=(ys+rng.integers(0,step,ys.shape)).clip(0,H2-1); xs=(xs+rng.integers(0,step,xs.shape)).clip(0,W2-1); k=sv[ys,xs]>0; bx=geo.HX0+(xs[k]+.5)/2; bn=geo.HN1-(ys[k]+.5)/2; bh=nd[ys[k],xs[k]]; q=contains_xy(HERO,bx,bn); np.save(geo.D+"bushes.npy",np.stack([bx,bn,bh],1)[q]); print("keřů",q.sum())
np.save(geo.D+"treelab.npy",(lab>0)); 
