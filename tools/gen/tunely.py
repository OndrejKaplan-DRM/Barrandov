# Niveleta v tunelech: kolej musí být aspoň 5,9 m pod povrchem, sklon nejvýš 5,5 %; spouštět před koleje_teren.py
import json,numpy as np,os,shutil,math
W='/home/claude/barrandov/web/data/'; D='/home/claude/barrandov/data/'
if not os.path.exists(D+'tram_puvodni.json'): shutil.copy(W+'tram.json',D+'tram_puvodni.json')
z=json.load(open(W+'zem.json')); d=np.frombuffer(open(D+'teren_puvodni.bin','rb').read(),np.int16).reshape(z['th'],z['tw']).astype(np.int64); v=d.copy(); v[:,0]=np.cumsum(d[:,0]); h=np.cumsum(v,1)*.005-150; X0=z['I0']*128; Z0=-(z['J1']+1)*128
T=json.load(open(D+'tram_puvodni.json'))
def ter(x,n):
    a,b=(x-X0)/2,(-n-Z0)/2; i,j=int(a),int(b); return h[max(0,j-1):j+3,max(0,i-1):i+3].min()
for k in 'ABCD':
    p=T['paths'][k]; N=len(p['x']); y=np.array(p['y'],float); s=np.r_[0,np.cumsum(np.hypot(np.diff(p['x']),np.diff(p['n'])))]; idx=[i for i in range(N) if p['t'][i]=='T' and not (p['t'][max(0,i-3)]!='T' or p['t'][min(N-1,i+3)]!='T')]
    tg=y.copy()
    for i in idx: tg[i]=min(y[i],ter(p['x'][i],p['n'][i])-5.9)
    new=y.copy()
    for i in idx:
        if tg[i]<y[i]-.01:
            m=np.abs(s-s[i])<90; new[m]=np.minimum(new[m],tg[i]+.055*np.abs(s[m]-s[i]))
    kk=np.ones(9)/9; ch=np.abs(new-y)>.01; sm=np.convolve(np.pad(new,4,'edge'),kk,'valid'); new=np.where(ch,np.minimum(sm,y),new); p['y']=[round(float(q),2) for q in new]; print(k,'sníženo bodů',int(ch.sum()),'nejvíc',round(float((y-new).max()),2),'max sklon',round(float(np.max(np.abs(np.diff(new)/np.maximum(np.diff(s),.1)))),3))
json.dump(T,open(W+'tram.json','w'),separators=(',',':'),ensure_ascii=False)
