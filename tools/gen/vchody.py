# Vchody do domů podle adresních míst (RÚIAN přes OSM): nejbližší stěna k bodu adresy, výška podle terénu; okna v místě dveří se vyřadí. Po prizemi.py, před exp_bud.py.
import sys,glob,pickle,json,collections,os,numpy as np
sys.path.insert(0,'/home/claude/barrandov/gen'); from hero import *; from shapely.geometry import Point; import geo,prizemi
N,Wy,R=geo.osm(); OX,OY=O; W0='/home/claude/barrandov/web/data/'
A={}
for x,n,t in N.values():
    if not t or not HERO.buffer(6).contains(Point(x,n)): continue
    cp=t.get('addr:conscriptionnumber') or (t.get('addr:housenumber','').split('/')[0]); co=t.get('addr:streetnumber') or (t.get('addr:housenumber','').split('/')+[''])[1]
    if not cp or not cp[0].isdigit() or 'zrušeno' in t.get('note:addr','') : continue
    k=(cp,co,t.get('addr:street') or t.get('addr:place') or ''); q=A.get(k); ru='ref:ruian:addr' in t
    if q is None or (ru and not q[3]): A[k]=(x,n,t,ru)
FILES=sorted(glob.glob(geo.D+'fas3/*.pkl')); BUD=[pickle.load(open(f,'rb')) for f in FILES]; WL=[]
for bi,b in enumerate(BUD):
    for wi,w in enumerate(b['walls']):
        if w['hid'] or w['n'][0]**2+w['n'][1]**2<.8 or (w['u1']-w['u0'])<2.4: continue
        p0=w['ex'][:2]*w['u0']+w['n'][:2]*w['d']; p1=w['ex'][:2]*w['u1']+w['n'][:2]*w['d']; WL.append((p0[0]-OX,p0[1]-OY,p1[0]-OX,p1[1]-OY,w['n'][0],w['n'][1],w['z0']-300,w['z1']-300,bi,wi))
WL=np.array(WL); a=WL[:,:2]; e=WL[:,2:4]-a; L=np.sqrt((e**2).sum(1)); out=[]; obs=collections.defaultdict(list); bez=0; vyr=0
import cv2; cells={}
def pevne(x,n):     # zpevněná plocha před stěnou (maska z ortofota)
    k=(int(np.floor(x/128)),int(np.floor(n/128)))
    if k not in cells: cells[k]=cv2.imread(W0+'m_%d_%d.webp'%k,0)
    m=cells[k]; return m is not None and m[1024+int(np.clip((128-(n-k[1]*128))*255/128,0,255)),int(np.clip((x-k[0]*128)*255/128,0,255))]>128
_z=np.load(geo.D+'strechy_25.npz'); _H,_x,_y,_s=_z['H'],float(_z['x0']),float(_z['y0']),float(_z['s'])
def strecha(x,n): return _H[int(np.clip((n-_y)/_s,0,_H.shape[0]-1)),int(np.clip((x-_x)/_s,0,_H.shape[1]-1))]
for (cp,co,ul),(x,n,t,ru) in sorted(A.items()):
    s=np.clip(((x-a[:,0])*e[:,0]+(n-a[:,1])*e[:,1])/L**2,0,1); q=a+e*s[:,None]; d=np.hypot(q[:,0]-x,q[:,1]-n); best=None
    for k in np.argsort(d)[:10]:
        if d[k]>9: break
        nx,nn=WL[k,4],WL[k,5]; u=float(np.clip(s[k]*L[k],1.25,L[k]-1.25)) if L[k]>2.5 else L[k]/2; px,pn=a[k]+e[k]/L[k]*u; g=float(prizemi.ter(np.array([px+nx*.9]),np.array([pn+nn*.9]))[0])-300
        if WL[k,7]-g<2.5 or WL[k,6]-g>.9: continue
        if any(strecha(px+nx*q,pn+nn*q)>g+2.1 for q in (.7,1.3,2.0)): continue          # před dveřmi musí být venku, ne sousední dům
        c=d[k]-(1.6 if pevne(px+nx*2,pn+nn*2) else 0)-(.8 if pevne(px+nx*5,pn+nn*5) else 0)+(2.5 if any(np.hypot(px-o[0],pn-o[1])<2.9 for o in obs[int(WL[k,8])]) else 0)
        if best is None or c<best[0]: best=(c,k,u,px,pn,g,nx,nn)
    if best is None: bez+=1; continue
    c,k,u,px,pn,g,nx,nn=best; bi,wi=int(WL[k,8]),int(WL[k,9]); w=BUD[bi]['walls'][wi]; zv=max(q['z1'] for q in BUD[bi]['walls'])-300-g; ty=0 if zv>9.5 else 1
    obs[bi].append((px,pn)); h=1.35 if ty==0 else .75; top=2.95 if ty==0 else 2.45; win=[]
    for o in w['win']:
        hb=w['z1']-300-o[3]-g; uk=w['u0']; ux0,ux1=o[0],o[2]          # okno v místě dveří pryč
        if hb<top and ux0<u+h and ux1>u-h: vyr+=1; continue
        win.append(o)
    w['win']=win; out.append([round(px,2),round(-pn,2),round(g,2),round(float(np.arctan2(nx,-nn)),3),ty,cp,co,ul,int(BUD[bi]['id'])])
for f,b in zip(FILES,BUD): pickle.dump(b,open(f,'wb'))
UL=sorted({o[7] for o in out}); json.dump(dict(ulice=UL,v=[o[:7]+[UL.index(o[7]),o[8]] for o in out]),open(W0+'vchody.json','w'),ensure_ascii=False,separators=(',',':'))
print('adres',len(A),'vchodů',len(out),'z toho u paneláků',sum(o[4]==0 for o in out),'bez stěny',bez,'vyřazených oken',vyr,'ulic',len(UL),os.path.getsize(W0+'vchody.json')//1024,'kB')
