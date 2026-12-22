import os,ctypes,numpy as np,cv2,geo,math
L=ctypes.CDLL("/home/claude/barrandov/gen/shadow.so"); fp=ctypes.POINTER(ctypes.c_float); bp=ctypes.POINTER(ctypes.c_uint8)
L.shade.argtypes=[fp,ctypes.c_int,ctypes.c_int]+[ctypes.c_float]*5+[bp]
def shade(Z,res,az,el,maxm=130,bias=.25):
    Z=np.ascontiguousarray(Z,np.float32); o=np.zeros(Z.shape,np.uint8); a=math.radians(az); L.shade(Z.ctypes.data_as(fp),Z.shape[1],Z.shape[0],math.sin(a),-math.cos(a),math.tan(math.radians(el))*res,maxm/res,bias,o.ctypes.data_as(bp)); return o
def ortho(x0,n1,w,h,res=.1):
    W=int(round(w/.1));H=int(round(h/.1)); out=np.zeros((H,W,3),np.uint8)
    for i in range(int(np.floor(x0/256)),int(np.floor((x0+w-.01)/256))+1):
        for j in range(int(np.floor((n1-h+.01)/256)),int(np.floor((n1-.01)/256))+1):
            t=cv2.imread(geo.D+"top/o_%d_%d.jpg"%(i,j)) if os.path.exists(geo.D+"top/o_%d_%d.jpg"%(i,j)) else None
            if t is None: continue
            ox=int(round((i*256-x0)/.1)); oy=int(round((n1-(j+1)*256)/.1)); xa=max(0,ox);ya=max(0,oy);xb=min(W,ox+2560);yb=min(H,oy+2560)
            if xb>xa and yb>ya: out[ya:yb,xa:xb]=t[ya-oy:yb-oy,xa-ox:xb-ox]
    return out if res==.1 else cv2.resize(out,(int(round(w/res)),int(round(h/res))),interpolation=cv2.INTER_AREA)
