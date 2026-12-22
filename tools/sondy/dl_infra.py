"""Infračervený letecký snímek (NIR, R, G) po 20 cm do data/infra/i_i_j.jpg; dlaždice 2048 px = 409,6 m, počátek −2048/−1433,6. Z něj se počítá NDVI (živá zeleň)."""
import os
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from zaklad import DATA, O

ADRESA = "https://gs-pub.praha.eu/imgs/rest/services/ort/infracervene_letecke_snimkovani/ImageServer/exportImage?"
S, N, X0, Z0 = 409.6, 2048, -2048., -1433.6


def jedna(a):
    i, j = a
    f = DATA + "infra/i_%d_%d.jpg" % (i, j)
    if os.path.exists(f) and os.path.getsize(f) > 20000:
        return 0
    X, Y = O[0] + X0 + i * S, O[1] - Z0 - j * S
    q = dict(bbox="%.3f,%.3f,%.3f,%.3f" % (X, Y - S, X + S, Y), bboxSR=32633, imageSR=32633, size="%d,%d" % (N, N), format="jpg", compressionQuality=92, interpolation="RSP_BilinearInterpolation", f="image")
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
    os.makedirs(DATA + "infra", exist_ok=True)
    J = [(i, j) for i in range(9) for j in range(7)]
    with ThreadPoolExecutor(5) as ex:
        print("staženo", list(ex.map(jedna, J)))
