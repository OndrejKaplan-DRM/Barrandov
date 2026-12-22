# Hrubý výškopis povrchu i s korunami a domy (24 m) pro celé okolí: kamera se mimo sídliště drží nad ním, zblízka je okolní síť příliš hrubá
import numpy as np,json,base64,cv2
from hero import *
D='/home/claude/barrandov/data/'; W='/home/claude/barrandov/web/data/'; S=24
a=np.load(D+'dmp1g_1m.npy').astype(np.float32); g=cv2.resize(np.load(D+'dmr5g_2m.npy').astype(np.float32),(a.shape[1],a.shape[0]),interpolation=cv2.INTER_LINEAR); g=np.nan_to_num(g,nan=float(np.nanmedian(g))); a=np.where(np.isfinite(a)&(a-g<70)&(a-g>-5),a,g); a=cv2.medianBlur(a,3)
if a.mean()>100: a=a-300
h,w=a.shape[0]//S,a.shape[1]//S; b=a[:h*S,:w*S].reshape(h,S,w,S); b=np.percentile(b.transpose(0,2,1,3).reshape(h,w,-1),97,axis=2).astype(np.float32); b=cv2.GaussianBlur(cv2.dilate(b,np.ones((3,3),np.uint8)),(0,0),.7)
q=np.clip(np.round((b+140)/1.1),0,255).astype(np.uint8); print(q.shape,b.min(),b.max(),'x0',CORE[0]-O[0],'z0',-(CORE[3]-O[1]))
json.dump(dict(x0=CORE[0]-O[0],z0=-(CORE[3]-O[1]),s=S,w=w,h=h,k=1.1,o=-140,d=base64.b64encode(q.tobytes()).decode()),open(W+'strop.json','w'),separators=(',',':'))
