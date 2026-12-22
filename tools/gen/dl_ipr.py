# Ortofoto IPR 10 cm (poslední a mimovegetační), 3D mosty, RÚIAN – vše v UTM33N. python3 dl_ipr.py orto|mosty|ruian
import urllib.request as u, urllib.parse as p, os, sys, json, time, pickle, zipfile, io
from concurrent.futures import ThreadPoolExecutor
D='/home/claude/barrandov/data/'; O=(455400.0,5542500.0); UA={'User-Agent':'barrandov-sim/2.0'}
def get(url,data=None,tries=8,t=180):
    for k in range(tries):
        try: return u.urlopen(u.Request(url,data=data,headers=UA),timeout=t).read()
        except Exception as e:
            if k==tries-1: raise
            time.sleep(3*(k+1))
T=2048; R=.1; X0,N1=-1843.2,1228.8; NX,NY=21,12      # dlaždice 204,8 m; levý horní roh v místních souřadnicích (x, sever)
def dlazdice(a):
    v,i,j=a; f=D+'orto10/%s_%d_%d.jpg'%(v[0],i,j)
    if os.path.exists(f) and os.path.getsize(f)>2000: return 0
    s=T*R; x=O[0]+X0+i*s; n=O[1]+N1-j*s
    q=dict(bbox='%.3f,%.3f,%.3f,%.3f'%(x,n-s,x+s,n),bboxSR=32633,imageSR=32633,size='%d,%d'%(T,T),format='jpg',compressionQuality=92,interpolation='RSP_BilinearInterpolation',f='image')
    b=get('https://gs-pub.praha.eu/imgs/rest/services/ort/%s/ImageServer/exportImage?'%v[1]+p.urlencode(q)); open(f,'wb').write(b); return 1
if __name__=='__main__':
    os.makedirs(D+'orto10',exist_ok=True); w=sys.argv[1]; t=time.time()
    if w=='orto':
        J=[(v,i,j) for v in (('z','mimovegetacni_letecke_snimkovani'),('l','letecke_snimkovani')) for j in range(NY) for i in range(NX)]
        with ThreadPoolExecutor(6) as ex:
            for k,r in enumerate(ex.map(dlazdice,J)):
                if k%40==0: print(k,len(J),'%.0f s'%(time.time()-t),flush=True)
    if w=='mosty':
        b=get('https://www.arcgis.com/sharing/rest/content/items/622e66a29f3d459a8dbc57939954db8c/data',t=600); print(len(b)); zipfile.ZipFile(io.BytesIO(b)).extractall(D+'mosty_shp'); print(os.listdir(D+'mosty_shp'))
    if w=='ruian':
        B='https://ags.cuzk.gov.cz/arcgis/rest/services/RUIAN/MapServer/%d/query'; box=(452400,5540300,458300,5546300); n=8
        for l,na in ((3,'objekty'),(1,'adresy')):
            F={}
            def f(c):
                o=[]; off=0
                while True:
                    r=json.loads(get(B%l,p.urlencode(dict(f='json',where='1=1',outFields='*',geometry='%f,%f,%f,%f'%c,geometryType='esriGeometryEnvelope',inSR=32633,outSR=32633,spatialRel='esriSpatialRelIntersects',resultOffset=off,resultRecordCount=1000)).encode()))
                    if 'error' in r: raise RuntimeError(r['error'])
                    o+=r['features']; off+=len(r['features'])
                    if not r.get('exceededTransferLimit') or not r['features']: return o
            J=[(box[0]+(box[2]-box[0])*i/n,box[1]+(box[3]-box[1])*j/n,box[0]+(box[2]-box[0])*(i+1)/n,box[1]+(box[3]-box[1])*(j+1)/n) for i in range(n) for j in range(n)]
            with ThreadPoolExecutor(5) as ex:
                for r in ex.map(f,J):
                    for a in r: F[a['attributes']['objectid']]=a
            pickle.dump(list(F.values()),open(D+'ruian_%s.pkl'%na,'wb')); print(na,len(F),'%.0f s'%(time.time()-t),flush=True)
