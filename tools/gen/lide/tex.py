# Textury postav: 2 vrstvy 512² na postavu (tělo; hlava + vlasy s průhledností), 3 stránky 4×4
import cv2,json,glob,re,numpy as np,os
from PIL import Image
L=json.load(open('seznam.json'))['postavy']; RB='/tmp/rb/Assets/Avatars/'; OUT='/home/claude/barrandov/web/data/'
def rd(f):
    a=np.array(Image.open(f)); return a[...,[2,1,0,3]] if a.shape[2]==4 else a[...,::-1].copy()
def dil(a):
    m=(a[...,3]>40).astype(np.float32); c=a[...,:3].astype(np.float32)*m[...,None]; 
    for k in (3,9,27,81):
        cb=cv2.GaussianBlur(c,(0,0),k); mb=cv2.GaussianBlur(m,(0,0),k); f=mb>1e-3; h=(m<.5)&f; c[h]=cb[h]/mb[h][:,None]; m[h]=1
    a[...,:3]=np.clip(c,0,255); return a
def cer(a):
    k=(a.max(2)>7).astype(np.uint8)*255; k=cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); return dil(np.dstack([a,k]))[...,:3]
P=[np.zeros((2048,2048,4),np.uint8) for _ in range(3)]
for i,(p,g,w,k) in enumerate(L):
    F={re.search(r'(body|head|opacity)_color',f).group(1):f for f in glob.glob(RB+p+'/Textures/*_color.tga') if 'glasses' not in f}
    r=lambda f,s: cv2.resize(rd(f),s,interpolation=cv2.INTER_AREA)
    a=np.zeros((512,1024,4),np.uint8); b=r(F['body'],(512,512)); a[:,:512,:3]=cer(b[...,:3].copy()); a[:,:512,3]=255
    h=r(F['head'],(256,512)); a[:,512:768,:3]=cer(h[...,:3].copy()); a[:,512:768,3]=255
    if 'opacity' in F:
        o=r(F['opacity'],(256,512)); 
        if o.shape[2]==3: o=np.dstack([o,np.full(o.shape[:2],255,np.uint8)])
        a[:,768:]=dil(o)
    for q in range(2):
        l=i*2+q; pg,t=divmod(l,16); y,x=divmod(t,4); P[pg][y*512:(y+1)*512,x*512:(x+1)*512]=a[:,q*512:(q+1)*512]
from PIL import Image
for i,p in enumerate(P): Image.fromarray(cv2.cvtColor(p,cv2.COLOR_BGRA2RGBA)).save(OUT+f'lide_{i}.webp',quality=80,method=6,alpha_quality=80,exact=True); print(i,os.path.getsize(OUT+f'lide_{i}.webp'))
cv2.imwrite('/tmp/lt.jpg',cv2.resize(P[0][...,:3],(900,900),interpolation=cv2.INTER_AREA))
