# Odstranění dobového osvětlení fasád, doplnění zakrytých míst a nalezení oken a lodžií
import pickle,numpy as np,cv2,math
RES=.08
GL=np.array([1.20,1.17,1.03],np.float32); GS=np.array([.125,.168,.20],np.float32)   # osvit na slunci / ve stínu (změřeno z meshe)
def lin(c): c=c.astype(np.float32)/255; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4).astype(np.float32)
def srgb(l): l=np.clip(l,0,1); return (np.where(l<=.0031308,l*12.92,1.055*l**(1/2.4)-.055)*255+.5).astype(np.uint8)
LW=np.array([.2126,.7152,.0722],np.float32)
def load(w):
    im=cv2.imdecode(w["im"],1)[:,:,::-1]; z=cv2.imdecode(w["z"],0).astype(np.float32); d=np.where(z>0,(z-1)/254*4.2-2.6,-9); return im,d
def pct(L,ok,k,p=80,s=4):
    """místní percentil jasu ve zmenšeném obraze"""
    h,w=L.shape; a=cv2.resize(np.where(ok,L,0),(max(1,w//s),max(1,h//s)),interpolation=cv2.INTER_AREA); b=cv2.resize(ok.astype(np.float32),(a.shape[1],a.shape[0]),interpolation=cv2.INTER_AREA)
    a=np.where(b>.3,a/np.maximum(b,.3),0); k=max(3,int(k/s)|1); q=cv2.dilate(a,np.ones((k,k))); q=cv2.erode(q,np.ones((max(1,k//2)|1,)*2)); q=cv2.GaussianBlur(q,(0,0),max(1,k/5)); return cv2.resize(q,(w,h),interpolation=cv2.INTER_LINEAR)
def med(L,ok,size=5.2,s=4):
    """místní medián jasu = barva zdi (okna a rámy jsou menšina)"""
    h,w=L.shape; H,W=max(1,h//s),max(1,w//s); a=cv2.resize(np.where(ok,L,0),(W,H),interpolation=cv2.INTER_AREA); b=cv2.resize(ok.astype(np.float32),(W,H),interpolation=cv2.INTER_AREA)
    good=b>.6; g=float(np.median(a[good])) if good.any() else .3; a=np.where(good,a/np.maximum(b,.3),g); k=int(size/RES/s)|1; k=min(k,255,max(3,(min(H,W)*2-1)|1))
    lo,hi=np.log(np.maximum(a,1e-3)).min(),np.log(np.maximum(a,1e-3)).max()+1e-3; q=((np.log(np.maximum(a,1e-3))-lo)/(hi-lo)*255).astype(np.uint8); q=cv2.medianBlur(cv2.copyMakeBorder(q,k,k,k,k,cv2.BORDER_REFLECT_101 if min(H,W)>k else cv2.BORDER_REPLICATE),k)[k:-k,k:-k]
    m=np.exp(q.astype(np.float32)/255*(hi-lo)+lo); return cv2.resize(cv2.GaussianBlur(m,(0,0),1.2),(w,h),interpolation=cv2.INTER_LINEAR)
def otsu(v):
    if float(v.max()-v.min())<1e-3: return float(v.min())
    h,e=np.histogram(v,64); c=(e[:-1]+e[1:])/2; w=np.cumsum(h)/h.sum(); mu=np.cumsum(h*c)/h.sum(); t=mu[-1]; x=(t*w-mu)**2/np.maximum(w*(1-w),1e-6); return c[int(np.argmax(x))]
def delight(im,d,n,sun=108.):
    """vrátí odrazivost (lineární RGB) a masku platných míst; stěna celá na slunci, celá ve stínu, nebo rozdělená hranou stínu"""
    l=lin(im); ok=(d>-2.2)&(d<.55); L=l@LW; az=math.degrees(math.atan2(n[0],n[1])); cs=math.cos(math.radians(az-sun)); sh=0.
    if ok.sum()<50: return np.full_like(l,.45),ok,0.
    br=med(L,ok); v=np.log(np.maximum(br[ok][::7],1e-3)); g0=None
    if cs>-.05 and len(v)>200:
        t=otsu(v); lo,hi=v[v<t],v[v>=t]
        if len(lo)>.07*len(v) and len(hi)>.07*len(v) and np.median(hi)-np.median(lo)>1.05:
            thr=math.exp((np.median(hi)+np.median(lo))/2); s1=med(L,ok,1.5,3); S=((s1<thr)).astype(np.uint8)
            for inv in (0,1):
                nc,lab,st,_=cv2.connectedComponentsWithStats((S if not inv else 1-S),connectivity=4)
                small=st[:,4]*RES*RES<14; small[0]=False; S=np.where(small[lab],1-S if False else (0 if not inv else 1),S).astype(np.uint8)
            if 40<S.sum()<S.size-40:
                k=int(1.2/RES); er=cv2.erode(S,np.ones((k,k),np.uint8)); di=cv2.dilate(S,np.ones((k,k),np.uint8)); k2=int(4/RES); near=cv2.dilate(cv2.morphologyEx(S,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8)),np.ones((k2,k2),np.uint8))>0
                A=(er>0)&near&ok&(L>br*.75)&(L<br*1.3); Bm=(di==0)&near&ok&(L>br*.75)&(L<br*1.3)
                if A.sum()>60 and Bm.sum()>60:
                    wal=(L>br*.8)&(L<br*1.25)&ok; A2=wal&(er>0); B2=wal&(di==0); ca=np.median(l[A],0); cb=np.median(l[Bm],0); r1=ca/np.maximum(cb,1e-3); r2=np.median(l[A2],0)/np.maximum(np.median(l[B2],0),1e-3) if A2.sum()>200 and B2.sum()>200 else r1; ratio=np.clip(np.sqrt(r1*r2),.035,.8); m=cv2.GaussianBlur(S.astype(np.float32),(0,0),.16/RES); g=GL*np.exp(np.log(ratio)*m[:,:,None]); g0=g; sh=float(m.mean())
    if g0 is None:
        M=float(np.median(br[ok])); f=np.clip((math.log(max(M,1e-3))-math.log(.16))/(math.log(.42)-math.log(.16)),0,1)
        if cs<-.1: f=min(f,.35)
        g0=np.exp(np.log(GS)*(1-f)+np.log(GL)*f); sh=1-f
    a=l/g0; wm=float(np.median((a@LW)[ok])); t=np.clip(wm,.10,.66); 
    if cs<-.1 or sh>.5: t=np.clip(wm*.92,.10,.62)
    return np.clip(a*(t/max(wm,1e-3)),0,.95),ok,sh
def fold(D,ok,res=RES,lo=2.55,hi=3.45):
    """výška patra a fáze z autokorelace svislého profilu tmavosti"""
    c=ok.sum(1); r=np.where(ok,D,0).sum(1)/np.maximum(c,1); mr=float(r[c>0].mean()) if (c>0).any() else 0; r=np.where(c>0,r,mr); r=r-cv2.GaussianBlur(r.reshape(-1,1).astype(np.float32),(0,0),2.2/res).ravel(); H=len(r); best=(0,0)
    for h in np.arange(lo/res,hi/res,.25):
        s=0;c=0
        for m in (1,2,3):
            k=int(round(h*m)); 
            if H-k<h*1.5: break
            a,b=r[:-k],r[k:]; s+=float((a*b).sum()/max(1e-6,math.sqrt((a*a).sum()*(b*b).sum()))); c+=1
        if c and s/c>best[0]: best=(s/c,h)
    return best
def windows(alb,d,ok,zspan,panel=True):
    """vrátí (kvalita, výška patra m, seznam [u0,v0,u1,v1 v metrech od levého horního rohu, typ 0 okno / 1 lodžie], mapa odchylky od zdi)"""
    import warnings
    L=np.maximum(alb@LW,1e-3); Lw=np.maximum(med(L,ok),.02); H,W=L.shape
    F=np.clip(np.abs(np.log(L/Lw))*1.15,0,1); F=cv2.blur(F,(3,3)); F[~ok]=0
    q,h=fold(F,ok); out=[]
    if zspan>8 and (q>.3 or (panel and zspan>13)):
        if q<.45 and panel: 
            h2=2.79/RES; h=h2 if abs(h-h2)>.12/RES or q<.25 else h
        hh=int(round(h)); best=None
        for ph in np.arange(0,h,h/16):
            rows=[int(round(ph+i*h)) for i in range(int((H-ph)/h))]; rows=[a for a in rows if a+hh<=H]
            if len(rows)<3: continue
            e=np.mean([F[max(0,a-1):a+3][ok[max(0,a-1):a+3]].mean() if ok[max(0,a-1):a+3].any() else 0 for a in rows])
            if best is None or e<best[0]: best=(e,ph,rows)
        if best is None: return q,0,[],F
        rows=best[2]; lL=np.log(L)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); st=lambda X: np.nan_to_num(np.nanmedian(np.stack([np.where(ok[a:a+hh],X[a:a+hh],np.nan) for a in rows]),0))
            M=st(lL); ZM=st(d); FM=st(F)
        # barva parapetního pásu v každém sloupci zvlášť (střídají se světlé a cihlové panely)
        rp=FM.mean(1); rp=cv2.GaussianBlur(rp.reshape(-1,1).astype(np.float32),(0,0),.12/RES).ravel(); sel=rp<=np.percentile(rp,32); sp=np.median(M[sel],0); sp=cv2.medianBlur(sp.astype(np.float32).reshape(1,-1),5).ravel()
        E=np.clip(np.abs(M-sp[None])*1.1,0,1); t=max(.16,min(.30,float(np.percentile(E,45))+.10)); B=(E>t).astype(np.uint8); B=cv2.morphologyEx(B,cv2.MORPH_CLOSE,np.ones((int(.34/RES)|1,int(.26/RES)|1),np.uint8)); B=cv2.morphologyEx(B,cv2.MORPH_OPEN,np.ones((int(.5/RES)|1,int(.42/RES)|1),np.uint8))
        nc,lab,sts,_=cv2.connectedComponentsWithStats(B,connectivity=4); win=[]
        for i in range(1,nc):
            x,y,w,hx,ar=sts[i]; wm,hm=w*RES,hx*RES
            if wm<.42 or hm<.45 or ar<.42*w*hx: continue
            # skutečný svislý rozsah podle střední části (bez ocásků)
            col=(lab[y:y+hx,x:x+w]==i).mean(1)>.45; yy=np.flatnonzero(col)
            if len(yy)<.4/RES: continue
            y0,y1=y+yy[0],y+yy[-1]+1; zz=float(ZM[y0:y1,x:x+w].mean()); win.append([x,y0,x+w,y1,1 if (wm>2.7 or (zz<-.45 and wm>1.5)) else 0])
        one=[w for w in win if w[4]==0]
        # sloupce lodžií: neklidný povrch po celé výšce patra
        cm=cv2.GaussianBlur(np.median(FM,0).astype(np.float32).reshape(1,-1),(0,0),.15/RES).ravel(); c=(cm>.21).astype(np.uint8); i=0
        while i<W:
            if not c[i]: i+=1; continue
            j=i
            while j<W and c[j]: j+=1
            if (j-i)*RES>1.7:
                cov=sum(max(0,min(j,w[2])-max(i,w[0])) for w in win)/(j-i)
                if cov<.55:
                    win=[w for w in win if min(j,w[2])-max(i,w[0])<.5*(w[2]-w[0])]; one=[w for w in win if w[4]==0]
                    ty=float(np.median([w[1] for w in one])) if one else hh*.14; by=float(np.median([w[3] for w in one])) if one else hh*.66
                    win.append([i,int(max(0,ty-.1/RES)),j,int(by-.05/RES),1])
            i=j
        if one:
            ty=float(np.median([w[1] for w in one])); by=float(np.median([w[3] for w in one]))
            for w in win:
                if w[4]==0 and abs(w[1]-ty)<.45/RES and abs(w[3]-by)<.45/RES: w[1],w[3]=int(round(w[1]*.3+ty*.7)),int(round(w[3]*.3+by*.7))
                if w[4]==1: w[1],w[3]=int(max(0,min(w[1],ty))),int(max(w[3],by-.15/RES)) if (w[3]-w[1])*RES>1. else int(by)
        def sup(x0,y0,x1,y1):
            v=[];rg=[]
            m=int(.45/RES); xa,xb=max(0,x0-m),min(W,x1+m)
            for a in rows:
                if a+y1>H or a+y0<0: continue
                o=ok[a+y0:a+y1,x0:x1]
                if o.mean()<.4: continue
                c=float(F[a+y0:a+y1,x0:x1][o].mean()); R=F[max(0,a+y0):a+y1,xa:xb]; oo=ok[max(0,a+y0):a+y1,xa:xb]; r=(float(R[oo].sum())-c*o.sum())/max(1,int(oo.sum()-o.sum())); v.append(c>.12); rg.append(c-r)
            return (np.mean(v),float(np.median(rg))) if v else (0,0)
        win=[w for w in win if (lambda s:s[0]>=.45 and s[1]>(.05 if w[4]==0 else .02))(sup(*w[:4]))]
        hf=hh//2; M2=np.roll(FM,-hf,0) if False else None
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); r2=[a+hf for a in rows if a+hf+hh<=H]
            if len(r2)>=3:
                G=np.nan_to_num(np.nanmedian(np.stack([np.where(ok[a:a+hh],lL[a:a+hh],np.nan) for a in r2]),0)); lo=G[:max(2,int(hh*.12))]; hi=G[-max(2,int(hh*.12)):]; ref=np.median(np.concatenate([lo,hi]),0); ref=cv2.medianBlur(ref.astype(np.float32).reshape(1,-1),5).ravel()
                E2=np.clip((ref[None]-G)*1.1,0,1.5); B2=(E2>.30).astype(np.uint8); B2=cv2.morphologyEx(B2,cv2.MORPH_CLOSE,np.ones((int(.34/RES)|1,int(.3/RES)|1),np.uint8)); B2=cv2.morphologyEx(B2,cv2.MORPH_OPEN,np.ones((int(.5/RES)|1,int(.45/RES)|1),np.uint8)); nc2,_,s2,_=cv2.connectedComponentsWithStats(B2,connectivity=4)
                for i in range(1,nc2):
                    x,y,w,hx,ar=s2[i]
                    if not(.5<w*RES<4 and .5<hx*RES<2.1 and ar>.5*w*hx) or y<=1 or y+hx>=hh-1: continue
                    if any(min(x+w,q0[2])-max(x,q0[0])>.25*w for q0 in win): continue
                    if float(E2[y:y+hx,x:x+w].mean())>.4: win.append([x,y+hf,x+w,y+hx+hf,2])
        for a in rows:
            for x0,y0,x1,y1,tp in win:
                if a+y1>H: continue
                c=F[a+y0:a+y1,x0:x1]; o=ok[a+y0:a+y1,x0:x1]
                if o.mean()>.4 and c[o].mean()<.085: continue
                if (y1-y0)*RES>2.45: continue
                n=1 if tp!=1 else max(1,int(round((x1-x0)*RES/3.3)))
                for k in range(n): out.append(((x0+(x1-x0)*k/n)*RES,(a+y0)*RES,(x0+(x1-x0)*(k+1)/n)*RES,(a+y1)*RES,tp))
        return q,h*RES,out,F
    D=np.clip(1-L/Lw,0,1); B=((D>.36)&ok).astype(np.uint8); B=cv2.morphologyEx(B,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); B=cv2.morphologyEx(B,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); nc,lab,st,_=cv2.connectedComponentsWithStats(B,connectivity=4)
    for i in range(1,nc):
        x,y,w,hx,ar=st[i]; wm,hm=w*RES,hx*RES
        if .45<wm<4.5 and .45<hm<2.7 and ar>.62*w*hx: out.append((x*RES,y*RES,(x+w)*RES,(y+hx)*RES,0))
    return q,0,out,F
