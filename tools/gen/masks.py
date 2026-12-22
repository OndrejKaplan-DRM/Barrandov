# Úsporné masky buněk: šedý WebP 1024×1280 (nahoře značení 0,125 m; dole vzdálenost od hrany zpevněné plochy a třída, obojí 256×256)
# Vzdálenost je v uzlech k·128/255 m, takže sousední buňky mají na společné hranici stejnou hodnotu a obrubník na sebe navazuje.
import glob,re,cv2,numpy as np,os
D="/home/claude/barrandov/data/gnd/"; O="/home/claude/barrandov/web/data/"; tot=0; P=24
F={tuple(map(int,re.findall(r"m_(-?\d+)_(-?\d+)",f)[0])):f for f in glob.glob(D+"m_*.png")}; C={}
def M(k):
    if k not in F: return None
    if k not in C:
        if len(C)>40: C.pop(next(iter(C)))
        C[k]=cv2.imread(F[k])
    return C[k]
u=np.arange(256)*(1024/255)+P-.5; mx,my=np.meshgrid(u.astype(np.float32),u.astype(np.float32)); sk=[0,0]
for (i,j) in sorted(F):
    m=M((i,j)); a=np.zeros((1280,1024),np.uint8); g=m[:,:,1]; a[:1024]=np.where(g<24,0,np.where(g>232,255,(g//24)*24))
    s=cv2.copyMakeBorder(m[:,:,2],P,P,P,P,cv2.BORDER_REPLICATE)
    for di,dj,ds,sr in((-1,0,(slice(P,-P),slice(0,P)),(slice(None),slice(-P,None))),(1,0,(slice(P,-P),slice(-P,None)),(slice(None),slice(0,P))),(0,1,(slice(0,P),slice(P,-P)),(slice(-P,None),slice(None))),(0,-1,(slice(-P,None),slice(P,-P)),(slice(0,P),slice(None)))):
        q=M((i+di,j+dj))
        if q is not None: s[ds]=q[:,:,2][sr]
    s=cv2.remap(cv2.GaussianBlur(s.astype(np.float32),(0,0),1.5),mx,my,cv2.INTER_LINEAR); a[1024:,:256]=np.where(s<8,0,np.where(s>247,255,np.round(s/5)*5)); a[1024:,256:512]=cv2.resize(m[:,:,0],(256,256),interpolation=cv2.INTER_NEAREST)*20
    fn=O+"m_%d_%d.webp"%(i,j); cv2.imwrite(fn,cv2.cvtColor(a,cv2.COLOR_GRAY2BGR),[cv2.IMWRITE_WEBP_QUALITY,101]); tot+=os.path.getsize(fn)
print("masky",len(F),"%.1f MB"%(tot/1e6))
r=lambda k: cv2.imread(O+"m_%d_%d.webp"%k,0)[1024:,:256].astype(int); d=[np.abs(r((i,j))[:,255]-r((i+1,j))[:,0]).max() for (i,j) in F if (i+1,j) in F]+[np.abs(r((i,j))[0]-r((i,j+1))[255]).max() for (i,j) in F if (i,j+1) in F]; print("největší skok na hranici buněk",max(d)/100,"m")
