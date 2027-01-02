#!/bin/sh
# Snímky z daných míst složené do jedné mřížky /tmp/sk.jpg: [Q=vysoka W=960 H=600 WEB=složka] sh snimky.sh '[{"pos":[x,1.7,z],"look":[x,1,z],"fov":60,"time":[2026,9,20,13],"w":"podesti"}]'
D=$(cd "$(dirname "$0")" && pwd); cd /tmp && rm -f sk_*.jpg
node "$D/snimky.mjs" "${Q:-vysoka}" sk "$1" | tail -8
python3 -P - <<'P'
import glob
import cv2
import numpy as np
A = [cv2.resize(a, (1000, a.shape[0] * 1000 // a.shape[1]), interpolation=cv2.INTER_AREA) for a in map(cv2.imread, sorted(glob.glob("/tmp/sk_*.jpg"), key=lambda f: int(f[8:-4])))]
if len(A) % 2 and len(A) > 1:
    A.append(np.zeros_like(A[0]))
n = min(2, len(A))
if A:
    cv2.imwrite("/tmp/sk.jpg", np.vstack([np.hstack(A[i:i + n]) for i in range(0, len(A), n)]), [1, 88])
P
