# Srovná terén (2 m mřížka) pod kolejemi a nástupišti na skutečnou výšku tratě; spouštět po exp_gnd.py
import json,numpy as np,math,shutil,os
W='/home/claude/barrandov/web/data/'; z=json.load(open(W+'zem.json')); tw,th=z['tw'],z['th']; X0=z['I0']*128; Z0=-(z['J1']+1)*128
src=W+'teren.bin'; bak='/home/claude/barrandov/data/teren_puvodni.bin'
if not os.path.exists(bak): shutil.copy(src,bak)
d=np.frombuffer(open(bak,'rb').read(),np.int16).reshape(th,tw).astype(np.int64); v=d.copy(); v[:,0]=np.cumsum(d[:,0]); v=np.cumsum(v,1)  # první sloupec proti předchozímu řádku, ostatní proti sousedovi
h=v*.005-150; print('rozsah',h.min(),h.max())
T=json.load(open(W+'tram.json')); D=np.full(h.shape,9.); Y=np.zeros(h.shape)
def put(x,n,y,r,t):
    a=(x-X0)/2; b=(-n-Z0)/2; k=int(math.ceil(r/2))+1
    for j in range(max(0,int(b)-k),min(th,int(b)+k+2)):
        for i in range(max(0,int(a)-k),min(tw,int(a)+k+2)):
            e=math.hypot((i-a)*2,(j-b)*2)/r
            if e<D[j,i]: D[j,i]=e; Y[j,i]=y
for k,p in T['paths'].items():
    if k in 'CD': continue
    N=len(p['x'])
    for i in range(N):
        if p['t'][i]!='.': continue
        put(p['x'][i],p['n'][i],p['y'][i],2.9,1)
    if k in 'AB':
        s=[0]
        for i in range(1,N): s.append(s[-1]+math.hypot(p['x'][i]-p['x'][i-1],p['n'][i]-p['n'][i-1]))
        for st in p['stops']:
            for i in range(N-1):
                if p['t'][i]=='.' and st-34<s[i]<st+4:
                    dx,dn=p['x'][i+1]-p['x'][i],p['n'][i+1]-p['n'][i]; l=math.hypot(dx,dn) or 1; put(p['x'][i]+dn/l*3,p['n'][i]-dx/l*3,p['y'][i],2.9,1)
m=D<=1; f=np.clip((1.45-D)/.45,0,1); f[m]=1; before=h.copy(); h=h*(1-f)+(Y-.02)*f
# kde vedou koleje v různé výšce vedle sebe nebo podél svahu, terén mezi vrcholy mřížky pořád prorůstal ložem: vrcholy dotčených trojúhelníků postupně stáhnout (a pod ložem dorovnat propady)
SX,SZ,SY,LO=[],[],[],[]
for k,p in T['paths'].items():
    x=np.array(p['x'],float); zz=-np.array(p['n'],float); y=np.array(p['y'],float); t=np.array(list(p['t'])); dx,dz=np.gradient(x),np.gradient(zz); l=np.hypot(dx,dz)+1e-9; dx/=l; dz/=l
    ok=t=='.'; most=np.convolve(t=='M',np.ones(7),'same')>0
    for q in (0,.5):          # i uprostřed mezi body osy
        x1=x[:-1]*(1-q)+x[1:]*q; z1=zz[:-1]*(1-q)+zz[1:]*q; y1=y[:-1]*(1-q)+y[1:]*q; o1=ok[:-1]&ok[1:]
        for o in (-1.72,-1.3,-.8,-.3,.3,.8,1.3,1.72): SX.append((x1-dz[:-1]*o)[o1]); SZ.append((z1+dx[:-1]*o)[o1]); SY.append(y1[o1]); LO.append((~most[:-1])[o1]&(abs(o)<1.4))
SX,SZ,SY,LO=map(np.concatenate,(SX,SZ,SY,LO)); a=(SX-X0)/2; b=(SZ-Z0)/2; i=np.floor(a).astype(int); j=np.floor(b).astype(int); g=(i>=0)&(j>=0)&(i<tw-1)&(j<th-1); SY,LO,a,b,i,j=(q[g] for q in (SY,LO,a,b,i,j)); u=a-i; w=b-j; dol=u+w<1
I=np.where(dol[:,None],np.stack([j*tw+i,j*tw+i+1,(j+1)*tw+i],1),np.stack([(j+1)*tw+i+1,(j+1)*tw+i,j*tw+i+1],1)); Wt=np.where(dol[:,None],np.stack([1-u-w,u,w],1),np.stack([u+w-1,1-u,1-w],1)); hf=h.ravel().copy(); mezih=hf.copy()
for it in range(60):
    H_=(hf[I]*Wt).sum(1); e=H_-(SY-.03); m1=e>.004
    if not m1.any(): break
    c=np.zeros_like(hf); d1=(e[:,None]*Wt/(Wt**2).sum(1)[:,None])[m1]; np.maximum.at(c,I[m1].ravel(),d1.ravel()); hf-=c*.9
kol=it
for it in range(12):          # propady hlubší než 45 cm pod ložem dosypat (mimo okolí mostů), ale nikdy nad lože
    H_=(hf[I]*Wt).sum(1); e=(SY-.45)-H_; m1=(e>.01)&LO
    if not m1.any(): break
    c=np.zeros_like(hf); d1=(e[:,None]*Wt)[m1]; np.maximum.at(c,I[m1].ravel(),d1.ravel()); hf+=c*.8
for _ in range(40):
    H_=(hf[I]*Wt).sum(1); e=H_-(SY-.03); m1=e>.004
    if not m1.any(): break
    c=np.zeros_like(hf); d1=(e[:,None]*Wt/(Wt**2).sum(1)[:,None])[m1]; np.maximum.at(c,I[m1].ravel(),d1.ravel()); hf-=c*.9
H_=(hf[I]*Wt).sum(1); print('stahování kol',kol,'zbývá nad ložem >1 cm',int((H_-(SY-.03)>.01).sum()),'změněno vrcholů',int((np.abs(hf-mezih)>.005).sum()),'nejvíc dolů/nahoru',round(float((hf-mezih).min()),2),round(float((hf-mezih).max()),2)); h=hf.reshape(h.shape)
print('upraveno vrcholů',int((f>0).sum()),'změna p5/50/95',np.percentile((h-before)[f>0],[5,50,95]).round(2))
q=np.round((h+150)/.005).astype(np.int64); o=q.copy(); o[:,1:]=q[:,1:]-q[:,:-1]; o[1:,0]=q[1:,0]-q[:-1,0]; assert abs(o).max()<32768,abs(o).max()
open(src,'wb').write(o.astype(np.int16).tobytes())
