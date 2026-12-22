# Přízemí domů: spodní metry stěn jsou na leteckých snímcích rozmazané keři, auty a stíny. U vyšších domů se dopočítají z čisté barvy téhož sloupce stěny,
# doplní se sokl, chybějící okna podle opakování pater a okénka technického podlaží. Vstup fas2, výstup fas3 (čte ho exp_bud.py).
import sys,os,glob,pickle,json,numpy as np,cv2
from concurrent.futures import ProcessPoolExecutor
D='/home/claude/barrandov/data/'; W='/home/claude/barrandov/web/data/'; IN=D+'fas2/'; OUT=D+'fas3/'; os.makedirs(OUT,exist_ok=True); OX,OY=455400.0,5542500.0; S=.08
z=json.load(open(W+'zem.json')); d=np.frombuffer(open(W+'teren.bin','rb').read(),np.int16).reshape(z['th'],z['tw']).astype(np.int64); v=d.copy(); v[:,0]=np.cumsum(d[:,0]); HT=(np.cumsum(v,1)*.005-150+300).astype(np.float32); X0=z['I0']*128; Z0=-(z['J1']+1)*128
def ter(x,n): return cv2.remap(HT,np.float32((x-X0)/2).reshape(1,-1),np.float32((-n-Z0)/2).reshape(1,-1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[0]
sm=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def stena(w,bid,k,hl=None):
    H,B=w['H'],w['W']
    if w['hid'] or H<90 or B<24: return 0
    im=cv2.imdecode(w['alb'],1).astype(np.float32)
    if im.shape[:2]!=(H,B): return 0
    u=w['u0']+(np.arange(B)+.5)*S; p=w['ex'][None,:2]*u[:,None]+w['n'][None,:2]*(w['d']+.6); g=ter(p[:,0]-OX,p[:,1]-OY); h=(w['z1']-(np.arange(H)+.5)*S)[:,None]-g[None]   # výška nad zemí
    if np.median(h[0])<8.5: return 0
    ok=np.ones((H,B),bool); X=lambda a:int(round(a/S))
    for x0,y0,x1,y1,tp in w['win']: ok[max(0,X(y0)-3):X(y1)+3,max(0,X(x0)-3):X(x1)+3]=False
    ok&=im.max(2)>14; band=ok&(h>3.1)&(h<11); lum=im@np.float32([.114,.587,.299]); cnt=band.sum(0); a=np.where(band[:,:,None],im,np.nan); C=np.full((B,3),np.nan,np.float32); good=cnt>18
    if good.sum()<8: return 0
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore'); C[good]=np.nanmedian(a[:,good],0); q=np.nanpercentile(np.where(band,lum,np.nan)[:,good],[20,80],axis=0); r_=q[1]-q[0]; C[np.where(good)[0][r_>(27 if (r_<27).mean()>.35 else 46)]]=np.nan   # sloupce s balkony neberou
    klid=cv2.erode(np.isfinite(C[:,0]).astype(np.uint8).reshape(1,-1),np.ones((1,9),np.uint8)).ravel()>0
    if hl is not None:                                                      # balkony a lodžie vystupují z roviny stěny: jejich barva se dolů netáhne
        with np.errstate(all='ignore'): zz=np.nanmedian(np.where((h>3.1)&(h<11),hl,np.nan),0); C[cv2.dilate((np.abs(np.nan_to_num(zz-np.nanmedian(zz) if np.isfinite(zz).any() else zz,nan=0))>.42).astype(np.uint8).reshape(1,-1),np.ones((1,7),np.uint8)).ravel()>0]=np.nan
    val=np.isfinite(C[:,0])
    if val.sum()<8: return 0
    # tmavé sloupce proti okolí stěny nahradit nejbližším čistým
    ref=np.median(C[val]@np.float32([.114,.587,.299])); L=C@np.float32([.114,.587,.299]); val&=~(L<ref*.55); idx=np.where(val)[0]
    if len(idx)<8: return 0
    ni=np.abs(np.arange(B)[:,None]-idx[None]).argmin(1); C=C[idx[ni]]; C=cv2.GaussianBlur(cv2.medianBlur(C.reshape(1,B,3).astype(np.uint8),5).astype(np.float32),(0,0),.9,borderType=cv2.BORDER_REPLICATE).reshape(B,3)
    # kam až sahá rozmazaná zeleň a auta: od země vzhůru po 0,4 m, dokud se stěna výrazně liší
    dl=np.abs(im-C[None]).mean(2); dl[~ok]=0; dl=cv2.blur(dl,(9,5)); top=np.full(B,2.75,np.float32)
    for lev in np.arange(2.75,6.6,.4):
        m=(h>lev)&(h<lev+.4); r=(dl*m).sum(0)/np.maximum(1,m.sum(0)); top=np.where((r>26)&(top>=lev-.01)&klid,lev+.4,top)
    top=cv2.GaussianBlur(cv2.dilate(top.reshape(1,-1),np.ones((1,7))),(0,0),4,borderType=cv2.BORDER_REPLICATE).ravel()
    rng=np.random.default_rng(bid*131+k); nz=cv2.resize(rng.normal(0,1,(max(2,H//14),max(2,B//22))).astype(np.float32),(B,H),interpolation=cv2.INTER_CUBIC)*.016+cv2.resize(rng.normal(0,1,(max(2,H//4),max(2,B//4))).astype(np.float32),(B,H),interpolation=cv2.INTER_LINEAR)*.010+rng.normal(0,.008,(H,B)).astype(np.float32)
    base=C[None]*(1+nz)[:,:,None]*(1-.10*sm(1.4,.2,h))[:,:,None]; r2=np.random.default_rng(bid); so=float(r2.uniform(.38,.72)); gr=np.float32([118,122,124])*float(r2.uniform(.78,1.0)); sk=sm(so+.02,so-.02,h)[:,:,None]; base=base*(1-sk)+(base*.30+gr*.62*(1+nz[:,:,None]*1.6))*sk; base*=(1-.10*np.exp(-((h-so)/.05)**2))[:,:,None]
    we=sm(top[None]+.22,top[None]-.22,h)[:,:,None]; out=im*(1-we)+base*we; w['alb']=cv2.imencode('.jpg',np.clip(out,0,255).astype(np.uint8),[1,95])[1]
    # okna: chybějící řada pod nejnižší řadou a okénka technického podlaží
    add=0; win=[list(q) for q in w['win']]; cols={}
    for q in win:
        if q[4]==0 or q[4]==1: cols.setdefault(round((q[0]+q[2])/2/.45),[]).append(q)
    row=[max(L,key=lambda q:q[1]) for L in cols.values() if len(L)>1]
    if row:
        for q in row:
            c=min(B-1,X((q[0]+q[2])/2)); hb=w['z1']-q[3]-g[c]                   # výška parapetu nad zemí
            if hb>3.55 and hb<6.4:
                n=[q[0],q[1]+2.8,q[2],q[3]+2.8,q[4]]
                if not any(min(n[2],o[2])>max(n[0],o[0]) and min(n[3],o[3])>max(n[1],o[1])-.1 for o in win): win.append(n); add+=1; hb-=2.8
            if 1.95<hb<3.6 and q[4]==0 and r2.random()<.72:
                cx=(q[0]+q[2])/2; b=w['z1']-g[c]-.98; n=[cx-.52,b-.52,cx+.52,b,0]
                if n[0]>.2 and n[2]<B*S-.2 and not any(min(n[2],o[2])>max(n[0],o[0]) and min(n[3],o[3])>max(n[1],o[1])-.25 for o in win): win.append(n); add+=1
    w['win']=[tuple(q) for q in win]; w['prizemi']=1; return 1+add*1000
def hloubka(a,w):
    for q in a:
        if (q['W'],q['H'])==(w['W'],w['H']) and abs(q['u0']-w['u0'])<.02 and abs(q['d']-w['d'])<.02: z=cv2.imdecode(q['z'],0).astype(np.float32); return np.where(z>0,(z-1)/254*4.2-2.6,np.nan)
def job(f):
    b=pickle.load(open(f,'rb')); a=pickle.load(open(D+'fas/'+os.path.basename(f),'rb'))['walls']; n=[stena(w,int(b['id']),k,hloubka(a,w)) for k,w in enumerate(b['walls'])]; pickle.dump(b,open(OUT+os.path.basename(f),'wb')); return sum(1 for q in n if q),sum(q//1000 for q in n)
if __name__=='__main__':
    F=sorted(glob.glob(IN+'*.pkl'));
    if len(sys.argv)>1: F=[IN+a+'.pkl' for a in sys.argv[1:]]
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(job,F,chunksize=8))
    print('domů',len(F),'upravených stěn',sum(r[0] for r in R),'přidaných oken',sum(r[1] for r in R))
