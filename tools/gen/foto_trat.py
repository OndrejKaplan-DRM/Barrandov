# Snímky podél tramvajové trati: seřadí podle staničení a složí archy. python3 foto_trat.py od do krok výstup [smer]
import sys, json, numpy as np, cv2, math; sys.path.insert(0,'/home/claude/barrandov/gen'); from foto import *
T=json.load(open('/home/claude/barrandov/web/data/tram.json'))['paths']
def osa(k): p=T[k]; return np.array(p['x']),-np.array(p['n']),np.array(p['y'])
if __name__=='__main__':
    for k in T: x,z,y=osa(k); s=np.concatenate([[0],np.cumsum(np.hypot(np.diff(x),np.diff(z)))]); print(k,len(x),'dél %.0f'%s[-1],'z (%.0f,%.0f) do (%.0f,%.0f)'%(x[0],z[0],x[-1],z[-1]))
    a=sys.argv; s0,s1,kr=map(float,a[1:4]); x,z,y=osa(a[5] if len(a)>5 else 'A'); s=np.concatenate([[0],np.cumsum(np.hypot(np.diff(x),np.diff(z)))]); V=[]
    for q in np.arange(s0,s1,kr):
        px,pz=np.interp(q,s,x),np.interp(q,s,z); qx,qz=np.interp(q+3,s,x),np.interp(q+3,s,z); az=math.degrees(math.atan2(qx-px,-(qz-pz)))%360; b=None
        for p in P:
            if p[3] is None: continue
            d=math.hypot(p[1]-px,-p[2]-pz); o=abs((az-p[3]+180)%360-180)
            if d<14 and o<60 and (b is None or d+o*.1<b[0]): b=(d+o*.1,p,q,o)
        if b: V.append(b)
    U=[]; 
    for v in V:
        if not U or v[1][0]!=U[-1][1][0]: U.append(v)
    mrizka(U,a[4],5,400)
