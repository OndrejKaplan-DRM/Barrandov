"""Výřez mimovegetačního leteckého snímku Prahy po 5 cm (IPR, březen 2025): snimek5(x, z, polovina) → BGR; ukládá do data/orto5."""
import os
import urllib.parse
import urllib.request

import cv2
import numpy as np

from zaklad import DATA, O

ADRESA = "https://gs-pub.praha.eu/imgs/rest/services/ort/mimovegetacni_letecke_snimkovani/ImageServer/exportImage?"


def snimek5(x, z, p=20., k=20):
    """Čtverec 2p × 2p metrů se středem (x, z), k bodů na metr (20 = plné rozlišení)."""
    os.makedirs(DATA + "orto5", exist_ok=True)
    f = DATA + "orto5/%d_%d_%d_%d.jpg" % (round(x * 10), round(z * 10), round(p * 10), k)
    if not os.path.exists(f):
        X, N, n = O[0] + x, O[1] - z, int(2 * p * k)
        q = dict(bbox="%.3f,%.3f,%.3f,%.3f" % (X - p, N - p, X + p, N + p), bboxSR=32633, imageSR=32633, size="%d,%d" % (n, n), format="jpg", compressionQuality=95, interpolation="RSP_BilinearInterpolation", f="image")
        b = urllib.request.urlopen(urllib.request.Request(ADRESA + urllib.parse.urlencode(q), headers={"User-Agent": "barrandov-sim/2.0"}), timeout=60).read()
        with open(f, "wb") as h:
            h.write(b)
    return cv2.imread(f)


if __name__ == "__main__":
    import sys
    im = snimek5(float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 20.)
    cv2.imwrite(sys.argv[4] if len(sys.argv) > 4 else "/tmp/s5.png", im)
    print(im.shape, np.round(im.mean((0, 1))))
