# Čistá zem: ortofoto bez stínů, aut a stromů; maska zpevněných ploch, značení a tříd. Buňky 128 m, 1024 px (0,125 m).
import sys,os,time,numpy as np,cv2
sys.path.insert(0,"/home/claude/barrandov/gen"); import gtool,geo,okna
from okna import lin,srgb,LW
from hero import *
from shapely.geometry import box
from concurrent.futures import ProcessPoolExecutor
OUT=geo.D+"gnd"; os.makedirs(OUT,exist_ok=True); SUN=(108,41); R=.125
GLIT=np.array([.1746,.2015,.1946],np.float32)/.150; GSH=np.array([.0103,.0185,.0212],np.float32)/.150
def pyr(a,w,n=9):
    """vážené doplnění pyramidou; a (H,W,C) již násobené vahou"""
    L=[(a,w)]
    for _ in range(n):
        x,v=L[-1]; h,q=v.shape
        if min(h,q)<=2: break
        s=(max(1,q//2),max(1,h//2)); x2=cv2.resize(x,s,interpolation=cv2.INTER_AREA); L.append((x2 if x2.ndim==3 else x2[:,:,None],cv2.resize(v,s,interpolation=cv2.INTER_AREA)))
    x,v=L[-1]; f=x/np.maximum(v,1e-5)[:,:,None]; m=(L[-1][0].sum((0,1))/max(L[-1][1].sum(),1e-6)); f=np.where(v[:,:,None]>1e-4,f,m)
    for x,v in L[-2::-1]:
        f=cv2.resize(f,(v.shape[1],v.shape[0]),interpolation=cv2.INTER_LINEAR); f=f if f.ndim==3 else f[:,:,None]; k=np.clip(v,0,1)[:,:,None]; q=x/np.maximum(v,1e-5)[:,:,None]; f=q*k+(1-k)*f
    return f
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def block(k):
    bi,bj=k; M=32; x0=bi*256-M; n1=(bj+1)*256+M; w=256+2*M; N=int(w/R)
    r=int(round((geo.HN1-n1)*4)); c=int(round((x0-geo.HX0)*4)); n4=w*4
    def cut(A,fillv=0):
        o=np.full((n4,n4),fillv,A.dtype); ra,rb=max(0,r),min(geo.HH,r+n4); ca,cb=max(0,c),min(geo.HW,c+n4); o[ra-r:rb-r,ca-c:cb-c]=A[ra:rb,ca:cb]; return o
    ND=cut(np.load(geo.D+"hero_ndsm.npy",mmap_mode="r"),np.nan).astype(np.float32); SH=cut(np.load(geo.D+"hero_shadow.npy",mmap_mode="r")); BL=cut(np.load(geo.D+"bldmask.npy",mmap_mode="r")); CL=cut(np.load(geo.D+"osmcls.npy",mmap_mode="r"))
    up=lambda A,i=cv2.INTER_LINEAR: cv2.resize(A,(N,N),interpolation=i)
    o=gtool.ortho(x0,n1,w,w,.1); have=(o.max(2)>0); l=cv2.resize(lin(o[:,:,::-1]),(N,N),interpolation=cv2.INTER_AREA); have=cv2.resize(have.astype(np.float32),(N,N),interpolation=cv2.INTER_AREA)>.9
    nd=up(np.nan_to_num(ND,nan=5)); bl=up(BL.astype(np.float32))>.5; cl=up(CL,cv2.INTER_NEAREST); g=up(SH.astype(np.float32)/255); g=cv2.GaussianBlur(g,(0,0),.12/R)
    # --- hrana stínu podle jasu v pásu ±1,3 m kolem geometrické hrany
    hs=(SH>127).astype(np.uint8); e=cv2.dilate(cv2.morphologyEx(hs,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8)),np.ones((11,11),np.uint8)); band=up(cv2.GaussianBlur(e.astype(np.float32),(0,0),1.2)); band=np.clip(band*1.3,0,1)
    L=np.maximum(l@LW,1e-4); t=np.log(cv2.GaussianBlur(L,(0,0),.8)); sl=np.clip((-2.55-t)/1.15,0,1); rd=up(np.isin(CL,(1,2)).astype(np.float32)); band=np.maximum(band,cv2.GaussianBlur(rd,(0,0),2)*.95); s=g*(1-band)+sl*band
    s=np.where((g>.9)&(t>-2.3),sl,s); s=cv2.GaussianBlur(s.astype(np.float32),(0,0),.8)
    alb=l/np.exp(np.log(GLIT)*(1-s[:,:,None])+np.log(GSH)*s[:,:,None]); alb=np.clip(alb,.004,.85)
    # --- předměty (auta, stromy, lavičky) mimo budovy
    obj=((nd>.30)&~bl)|~have; obj=cv2.dilate(obj.astype(np.uint8),np.ones((int(.8/R)|1,)*2,np.uint8))>0; obj&=~bl
    a=cv2.GaussianBlur(alb,(0,0),1.6); mx=a.max(2); mn=a.min(2); sat=(mx-mn)/np.maximum(mx,1e-3); exg=(2*a[:,:,1]-a[:,:,0]-a[:,:,2])/np.maximum(a.sum(2),1e-3); warm=a[:,:,0]/np.maximum(a[:,:,2],1e-3)
    p=1-np.maximum(sm(.20,.36,sat)*sm(1.12,1.42,warm),sm(.035,.09,exg)); p=np.where(s>.5,1-np.maximum(sm(.30,.5,sat)*sm(1.25,1.7,warm),sm(.05,.12,exg)),p)
    osm=np.isin(cl,(1,2,3,5,6)).astype(np.float32); vis=(~obj&~bl).astype(np.float32)
    pf=pyr((p*vis)[:,:,None],vis)[:,:,0]; big=cv2.erode(obj.astype(np.uint8),np.ones((int(3/R)|1,)*2,np.uint8)); big=cv2.dilate(big,np.ones((int(3/R)|1,)*2,np.uint8))>0
    pv=np.where(vis>0,p*.86+osm*.14,np.where(big,osm*.8+pf*.2,pf*.62+osm*.38)); pv[bl]=1; pv=cv2.GaussianBlur(pv.astype(np.float32),(0,0),.30/R); B=(pv>.5).astype(np.uint8)
    for inv in (0,1):
        q=B if not inv else 1-B; nc,lab,st,_=cv2.connectedComponentsWithStats(q,connectivity=4); sml=st[:,4]*R*R<(2.0 if not inv else 1.0); sml[0]=False; B=np.where(sml[lab],1-q if not inv else q,B).astype(np.uint8) if not inv else np.where(sml[lab],1,B).astype(np.uint8)
    # --- barva: zpevněné a zelené plochy se doplňují zvlášť
    wp=((B==1)&(vis>0)).astype(np.float32); wg=((B==0)&(vis>0)).astype(np.float32)
    fp=pyr(alb*wp[:,:,None],wp); fg=pyr(alb*wg[:,:,None],wg); f=np.where((B==1)[:,:,None],fp,fg); out=np.where((vis>0)[:,:,None]|bl[:,:,None],alb,f)
    Lo=out@LW; Lf=np.maximum(fp@LW,1e-3); q=np.log(np.maximum(Lo,1e-3)/Lf); near=cv2.GaussianBlur(np.maximum(s*(1-s)*4,(s>.5)*.55).astype(np.float32),(0,0),.5/R); dark=sm(.22,.55,-q); lite=sm(.35,.8,q)*sm(.45,.8,near); hp=np.clip(q-cv2.GaussianBlur(q.astype(np.float32),(0,0),.7/R),-1,1); vr=np.sqrt(cv2.GaussianBlur((np.minimum(hp,.15)**2).astype(np.float32),(0,0),.5/R)); rough=sm(.13,.24,vr); k=np.where((B==1)&~bl,np.clip(dark*np.clip(near*2.2+.15,0,1)+lite+rough,0,1),0).astype(np.float32); k=cv2.GaussianBlur(k,(0,0),.9)[:,:,None]; out=out*(1-k)+fp*k*np.exp(np.clip(q,-.12,.12))[:,:,None]
    # --- trávník: suchý červenec posunout k běžné zeleni, zachovat kresbu
    Lg=np.maximum(out@LW,1e-3); Lm_=cv2.GaussianBlur(Lg.astype(np.float32),(0,0),6/R*.5); det=np.clip(Lg/np.maximum(Lm_,1e-3),.55,1.7); rng=np.random.default_rng(abs(bi*97+bj*13+5000)); nz=sum(cv2.resize(rng.normal(0,1,(max(2,int(w/q0)),max(2,int(w/q0)))).astype(np.float32),(N,N),interpolation=cv2.INTER_CUBIC)*a0 for q0,a0 in ((14,.35),(5,.3),(1.6,.25),(.5,.2)))
    dry=np.clip(sm(1.05,1.75,out[:,:,0]/np.maximum(out[:,:,1],1e-3)*1.25)*.55+nz*.16,0,1)[:,:,None]; G1=np.array([.070,.105,.030],np.float32); G2=np.array([.175,.150,.070],np.float32); gc=(G1*(1-dry)+G2*dry)*np.where(vis>0,det**.8,1+nz*.10)[:,:,None]; gw=cv2.GaussianBlur(((B==0)&~bl&~np.isin(cl,(4,5,7))).astype(np.float32),(0,0),1.0)[:,:,None]*.86; out=np.clip(out*(1-gw)+gc*gw,.004,.85)
    # --- vodorovné značení: světlé tenké útvary na asfaltu
    La=out@LW; road=(cv2.dilate(np.isin(cl,(1,2)).astype(np.uint8),np.ones((9,9),np.uint8))>0)&(B==1)&~bl; w1=(road&(vis>0)).astype(np.float32); m=pyr((np.minimum(La,.34)*w1)[:,:,None],w1,5)[:,:,0]; m=cv2.GaussianBlur(m,(0,0),1.2/R*.6)
    th=cv2.morphologyEx(La.astype(np.float32),cv2.MORPH_TOPHAT,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(1.25/R)|1,)*2)); mk=sm(.30,.72,th/np.maximum(m,.05))*sm(1.18,1.5,La/np.maximum(m,.05)); so=(out.max(2)-out.min(2))/np.maximum(out.max(2),1e-3); mk*=1-sm(.25,.45,so); mk=np.where(road&(vis>0)&(nd<.22),mk,0).astype(np.float32)
    nc,lab,st,_=cv2.connectedComponentsWithStats((mk>.4).astype(np.uint8),connectivity=8); sml=st[:,4]*R*R<.16; sml[0]=False; mk[sml[lab]]=0
    dp=cv2.distanceTransform(B,cv2.DIST_L2,5)*R; dn=cv2.distanceTransform(1-B,cv2.DIST_L2,5)*R; sd=np.clip(128+(dp-dn)*100,0,255).astype(np.uint8)
    c8=srgb(out); mm=int(M/R)
    for i in (0,1):
        for j in (0,1):
            ca=mm+i*1024; ra=mm+j*1024; nm="%d_%d"%(bi*2+i,bj*2+1-j)
            if not HERO.buffer(8).intersects(box((bi*2+i)*128,(bj*2+1-j)*128,(bi*2+i+1)*128,(bj*2+2-j)*128)): continue
            sl=(slice(ra,ra+1024),slice(ca,ca+1024)); cv2.imwrite(OUT+"/c_%s.png"%nm,c8[sl][:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,2]); cv2.imwrite(OUT+"/m_%s.png"%nm,np.dstack([cl[sl],(mk[sl]*255).astype(np.uint8),sd[sl]]),[cv2.IMWRITE_PNG_COMPRESSION,4])   # B=třída G=značení R=vzdálenost od hrany
    return 0
if __name__=="__main__":
    if not os.path.exists(geo.D+"hero_shadow.npy"): np.save(geo.D+"hero_shadow.npy",gtool.shade(geo.hero_dsm(),.25,*SUN,maxm=140,bias=.3))
    J=[(i,j) for i in range(-7,6) for j in range(-4,3) if HERO.buffer(8).intersects(box(i*256,j*256,(i+1)*256,(j+1)*256))]
    if len(sys.argv)>1: J=[tuple(map(int,sys.argv[1].split(",")))]
    t=time.time()
    with ProcessPoolExecutor(2) as ex:
        for q,k in enumerate(ex.map(block,J)): 
            if q%8==0: print(q,len(J),"%.0f s"%(time.time()-t),flush=True)
    print("hotovo %.0f s"%(time.time()-t))
