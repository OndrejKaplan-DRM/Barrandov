# Stáhne výšky (DMR 5G, DMP OK, DMP 1G) a ortofoto ČÚZK v UTM33N pro jádro oblasti a hrubší data pro okolí.
import urllib.request as u, urllib.parse as p, numpy as np, tifffile, io, os, sys, time, cv2
O=(455400.0,5542500.0)
CORE=(O[0]-2160,O[1]-1440,O[0]+2448,O[1]+1440)     # 4608 x 2880 m
def fetch(url,tries=4):
    for k in range(tries):
        try: return u.urlopen(u.Request(url,headers={"User-Agent":"Mozilla/5.0 barrandov-sim"}),timeout=240).read()
        except Exception as e:
            print("  znovu",k,repr(e)[:120],flush=True); time.sleep(3*(k+1))
    raise SystemExit("stažení selhalo")
def elev(svc,b,res,out,tile=2048):
    W=int(round((b[2]-b[0])/res)); H=int(round((b[3]-b[1])/res)); A=np.zeros((H,W),np.float32)
    for y0 in range(0,H,tile):
        for x0 in range(0,W,tile):
            w=min(tile,W-x0);h=min(tile,H-y0)
            bb=(b[0]+x0*res,b[3]-(y0+h)*res,b[0]+(x0+w)*res,b[3]-y0*res)
            q=dict(bbox="%.3f,%.3f,%.3f,%.3f"%bb,bboxSR=32633,imageSR=32633,size="%d,%d"%(w,h),format="tiff",pixelType="F32",interpolation="RSP_BilinearInterpolation",f="image")
            raw=fetch("https://ags.cuzk.gov.cz/arcgis2/rest/services/%s/ImageServer/exportImage?%s"%(svc,p.urlencode(q)))
            t=tifffile.imread(io.BytesIO(raw)); A[y0:y0+h,x0:x0+w]=t.reshape(h,w)
            print(svc,x0,y0,t.shape,float(np.nanmin(t)),float(np.nanmax(t)),flush=True)
    A[(A<-100)|(A>3000)]=np.nan
    np.save(out,A); print(out,A.shape,"nan",int(np.isnan(A).sum()),flush=True)
def ortho(b,res,out,tile=4096,q=92):
    W=int(round((b[2]-b[0])/res)); H=int(round((b[3]-b[1])/res)); A=np.zeros((H,W,3),np.uint8)
    for y0 in range(0,H,tile):
        for x0 in range(0,W,tile):
            w=min(tile,W-x0);h=min(tile,H-y0)
            bb=(b[0]+x0*res,b[3]-(y0+h)*res,b[0]+(x0+w)*res,b[3]-y0*res)
            d=dict(bbox="%.3f,%.3f,%.3f,%.3f"%bb,bboxSR=32633,imageSR=32633,size="%d,%d"%(w,h),format="png24",dpi=96,transparent="false",f="image")
            raw=fetch("https://ags.cuzk.gov.cz/arcgis1/rest/services/ORTOFOTO/MapServer/export?"+p.urlencode(d))
            im=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
            if im is None: print(raw[:300]); raise SystemExit("ortofoto: neplatná odpověď")
            A[y0:y0+h,x0:x0+w]=im; print("orto",x0,y0,im.shape,len(raw)//1024,"kB",flush=True)
    cv2.imwrite(out,A,[cv2.IMWRITE_PNG_COMPRESSION,3]); print(out,A.shape,flush=True)
if __name__=="__main__":
    w=sys.argv[1]
    if w=="dmr": elev("dmr5g",CORE,2,"dmr5g_2m.npy")
    if w=="dmp": elev("dmp",CORE,0.5,"dmpok_05m.npy")
    if w=="dmp1": elev("dmp1g",CORE,1,"dmp1g_1m.npy")
    if w=="orto": ortho(CORE,0.25,"orto_025.png")
    if w=="far":
        F=(O[0]-14336,O[1]-14336,O[0]+14336,O[1]+14336); elev("dmr4g",F,28,"far_dmr_28m.npy",1024)
