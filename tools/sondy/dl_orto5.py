"""Stáhne mimovegetační letecký snímek po 5 cm pro celou oblast (dlaždice 4096 × 4096 = 204,8 m) do data/orto5/d_i_j.jpg.

python3 dl_orto5.py [x0 z0 x1 z1]; pořadí od středu sídliště, hotové přeskočí."""
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from zaklad import DATA, O

ADRESA = "https://gs-pub.praha.eu/imgs/rest/services/ort/mimovegetacni_letecke_snimkovani/ImageServer/exportImage?"
S, N5 = 204.8, 4096
X0, Z0 = -2048., -1433.6                                 # levý horní roh dlaždice 0, 0


def jedna(a):
    i, j = a
    f = DATA + "orto5/d_%d_%d.jpg" % (i, j)
    if os.path.exists(f) and os.path.getsize(f) > 20000:
        return 0
    X, N = O[0] + X0 + i * S, O[1] - Z0 - j * S
    q = dict(bbox="%.3f,%.3f,%.3f,%.3f" % (X, N - S, X + S, N), bboxSR=32633, imageSR=32633, size="%d,%d" % (N5, N5), format="jpg", compressionQuality=90, interpolation="RSP_BilinearInterpolation", f="image")
    for k in range(6):
        try:
            b = urllib.request.urlopen(urllib.request.Request(ADRESA + urllib.parse.urlencode(q), headers={"User-Agent": "barrandov-sim/2.0"}), timeout=180).read()
            if len(b) > 5000:
                with open(f, "wb") as h:
                    h.write(b)
                return 1
        except Exception:
            pass
        time.sleep(4 * (k + 1))
    return -1


if __name__ == "__main__":
    os.makedirs(DATA + "orto5", exist_ok=True)
    x0, z0, x1, z1 = (float(v) for v in sys.argv[1:5]) if len(sys.argv) > 4 else (-2048, -1433.6, 2432, 1280)
    J = [(i, j) for i in range(int((x0 - X0) // S), int((x1 - X0 - 1) // S) + 1) for j in range(int((z0 - Z0) // S), int((z1 - Z0 - 1) // S) + 1)]
    J.sort(key=lambda a: (X0 + a[0] * S + 100) ** 2 + (Z0 + a[1] * S + 100) ** 2)
    t = time.time()
    with ThreadPoolExecutor(5) as ex:
        for k, r in enumerate(ex.map(jedna, J)):
            if k % 10 == 0 or r < 0:
                print(k, len(J), r, "%.0f s" % (time.time() - t), flush=True)
    print("HOTOVO")
