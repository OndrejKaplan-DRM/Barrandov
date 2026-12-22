import cv2,numpy as np,sys
o=sys.argv[1]; c=int(sys.argv[2]); w=int(sys.argv[3]); I=[]
for f in sys.argv[4:]:
    i=cv2.imread(f)
    if i is None: print('chybí',f); continue
    i=cv2.resize(i,(w,int(w*i.shape[0]/i.shape[1])),interpolation=cv2.INTER_AREA); cv2.putText(i,f.split('/')[-1][:-4],(8,22),0,.6,(0,0,0),3); cv2.putText(i,f.split('/')[-1][:-4],(8,22),0,.6,(0,255,255),1); I.append(i)
h=max(i.shape[0] for i in I); I=[np.vstack([i,np.zeros((h-i.shape[0],w,3),np.uint8)]) for i in I]
while len(I)%c: I.append(I[0]*0)
cv2.imwrite(o,np.vstack([np.hstack(I[k:k+c]) for k in range(0,len(I),c)]),[1,88])
