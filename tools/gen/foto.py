# Uliční snímky Panoramax (CC BY-SA 4.0): najde snímky mířící na zadané místo a složí je do mřížky.
# python3 foto.py výstup.jpg x z [počet] [min_dálka] [max_dálka]
import pickle, sys, os, math, urllib.request as u, cv2, numpy as np
D='/home/claude/barrandov/data/panoramax/'; P=pickle.load(open(D+'p.pkl','rb')); UA={'User-Agent':'barrandov-sim/2.0 (https://github.com/OndrejKaplan-DRM/Barrandov)'}
def smery():
    # azimut v metadatech bývá posunutý; u jedoucího auta i chodce ho nahradí směr pohybu mezi sousedními snímky
    from datetime import datetime
    T=[]
    for i,p in enumerate(P):
        try: T.append((datetime.fromisoformat(p[5]).timestamp(),i))
        except Exception: pass
    T.sort(); n=0
    for k,(t,i) in enumerate(T):
        q=[]
        for d in range(-6,7):
            if d and 0<=k+d<len(T) and abs(T[k+d][0]-t)<9:
                b=P[T[k+d][1]]; dx=(b[1]-P[i][1])*(1 if d>0 else -1); dn=(b[2]-P[i][2])*(1 if d>0 else -1); L=math.hypot(dx,dn)
                if 2<L<60: q.append((dx/L,dn/L))
        if len(q)>1:
            x=sum(a for a,_ in q)/len(q); y=sum(b for _,b in q)/len(q)
            if math.hypot(x,y)>.9: P[i]=list(P[i]); P[i][3]=math.degrees(math.atan2(x,y))%360; n+=1
    return n
def soubor(p,velikost='sd'):
    f=D+velikost+'/'+p[0]+'.jpg'
    if not os.path.exists(f) or not os.path.getsize(f):
        os.makedirs(D+velikost,exist_ok=True); url={'sd':p[6],'thumb':p[7],'hd':p[8]}[velikost]
        for k in range(4):
            try: b=u.urlopen(u.Request(url,headers=UA),timeout=60).read(); open(f,'wb').write(b); break      # nejdřív stáhnout, pak zakládat soubor: jinak po chybě zůstane prázdný
            except Exception as e: err=e
        else: print('chyba',err); return None
    return f
smery()
def miri(x,z,n=6,a=8,b=70,krok=6):
    L=[]
    for p in P:
        if p[3] is None: continue
        dx=x-p[1]; dz=z+p[2]; d=math.hypot(dx,dz)
        if not a<=d<=b: continue
        az=math.degrees(math.atan2(dx,-dz))%360; o=abs((az-p[3]+180)%360-180)
        if o<(p[4] or 70)*.36: L.append((o+abs(d-(a+b)*.4)*.4,p,d,o))
    L.sort(key=lambda t:t[0]); V=[]
    for t in L:
        if all(math.hypot(t[1][1]-v[1][1],t[1][2]-v[1][2])>krok for v in V): V.append(t)
        if len(V)>=n: break
    return V
def mrizka(V,out,sl=3,w=640):
    I=[]
    for _,p,d,o in V:
        f=soubor(p); a=cv2.imread(f) if f else None
        if a is None: continue
        h=int(w*.75); s=max(w/a.shape[1],h/a.shape[0]); a=cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)[:h,:w]
        if a.shape[:2]!=(h,w): a=cv2.copyMakeBorder(a,0,h-a.shape[0],0,w-a.shape[1],cv2.BORDER_CONSTANT)
        cv2.putText(a,'x%.0f z%.0f az%.0f d%.0f %s'%(p[1],-p[2],p[3],d,p[5][:10]),(6,16),0,.45,(0,0,0),3,cv2.LINE_AA); cv2.putText(a,'x%.0f z%.0f az%.0f d%.0f %s'%(p[1],-p[2],p[3],d,p[5][:10]),(6,16),0,.45,(255,255,255),1,cv2.LINE_AA); I.append(a)
    if not I: print('nic'); return
    while len(I)%sl: I.append(np.zeros_like(I[0]))
    cv2.imwrite(out,np.vstack([np.hstack(I[i:i+sl]) for i in range(0,len(I),sl)]),[1,88]); print(out,len(I))
if __name__=='__main__':
    a=sys.argv; x,z=float(a[2]),float(a[3]); mrizka(miri(x,z,int(a[4]) if len(a)>4 else 6,float(a[5]) if len(a)>5 else 8,float(a[6]) if len(a)>6 else 70),a[1])
