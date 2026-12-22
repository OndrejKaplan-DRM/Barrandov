# Stáhne Digitální technickou mapu Prahy (© IPR Praha): využití ploch, budovy, liniové a bodové prvky v UTM33N.
import urllib.request as u, urllib.parse as p, json, time, pickle, sys
from concurrent.futures import ThreadPoolExecutor
B='https://gs-pub.praha.eu/arcgis/rest/services/dtmp/dtmp/MapServer/%d/query'; OUT='/home/claude/barrandov/data/dtm/'
def q(l,tries=8,**k):
    d=dict(f='json',outSR=32633); d.update(k)
    for t in range(tries):
        try:
            r=json.load(u.urlopen(u.Request(B%l,data=p.urlencode(d).encode(),headers={'User-Agent':'barrandov-sim'}),timeout=180))
            if 'error' in r: raise RuntimeError(str(r['error'])[:200])
            return r
        except Exception as e:
            if t==tries-1: raise
            time.sleep(min(20,2*(t+1)))
def ids(l,b):
    I=set(); n=6; w=(b[2]-b[0])/n; h=(b[3]-b[1])/n
    J=[(b[0]+i*w,b[1]+j*h,b[0]+(i+1)*w,b[1]+(j+1)*h) for i in range(n) for j in range(n)]
    f=lambda c: q(l,where='1=1',geometry='%f,%f,%f,%f'%c,geometryType='esriGeometryEnvelope',inSR=32633,spatialRel='esriSpatialRelIntersects',returnIdsOnly='true').get('objectIds') or []
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(f,J): I.update(r)
    return sorted(I)
def vse(l,b,pole):
    import os
    fi=OUT+'ids_%d.json'%l
    if os.path.exists(fi): I=json.load(open(fi))
    else: I=ids(l,b); json.dump(I,open(fi,'w'))
    print(l,'objektů',len(I),flush=True); C=[I[i:i+400] for i in range(0,len(I),400)]; F=[]; t=time.time(); os.makedirs(OUT+'cast',exist_ok=True)
    def f(c):
        fn=OUT+'cast/%d_%d.pkl'%(l,c[0])
        if os.path.exists(fn): return pickle.load(open(fn,'rb'))
        r=q(l,tries=14,objectIds=','.join(map(str,c)),outFields=pole,returnGeometry='true')['features']; pickle.dump(r,open(fn,'wb')); return r
    with ThreadPoolExecutor(5) as ex:
        for k,r in enumerate(ex.map(f,C)):
            F+=r
            if k%60==0: print('  ',len(F),'%.0f s'%(time.time()-t),flush=True)
    return F
if __name__=='__main__':
    b=(452400,5540300,458300,5546300)
    for l,n,pole in ((15,'plochy','CTVUK_KOD,CTVUK_POPIS,SHAPE.AREA'),(14,'budovy','KOD_STAVB,TYP_STAVB,CISLODOMOVNI,CTVUK_KOD,CTVUK_POPIS,DAT_ZMENA,SHAPE.AREA'),(9,'body','CTMTP_KOD,CTMTP_POPIS,UHEL,VELIKOST,ROK'),(10,'linie','CTMTP_KOD,CTMTP_POPIS,HRANICE_TVU,HRANA_BUDOVY,ROK')):
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        F=vse(l,b,pole); pickle.dump(F,open(OUT+n+'.pkl','wb')); print(n,len(F),flush=True)
