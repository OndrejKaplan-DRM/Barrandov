"""Obloha na fotkách a v modelu: průměrná barva, kontrast mraků a modrost. Čte snímky z /tmp/faze_<k>.jpg, které udělal faze.py.

    python3 tools/sondy/obloha.py [jen=02,03,04]

Na snímku ze zatažených dnů 2025–2026 mají mraky s kresbou (02, 03, 04, 08, 12, 13) jas 180–214, modrá převyšuje červenou o 6–30 a směrodatná odchylka jasu je 16–24;
bez kresby (05, 09–11, 19–21) je obloha skoro bílá.
"""
import pickle
import sys

import cv2
import numpy as np

from faze import MISTA, PX, fotka


def mira(a):
    """[R, G, B, odchylka jasu, 5. a 95. percentil] oblohy v horní čtvrtině snímku, nebo None."""
    a = cv2.resize(a, (1024, 768), interpolation=cv2.INTER_AREA)[20:230]
    j = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    mez, _ = cv2.threshold(j, 0, 255, cv2.THRESH_OTSU)
    m = cv2.erode((j > max(mez, 90)).astype(np.uint8), np.ones((9, 9))) > 0
    if m.sum() < 2000:
        return None
    v = j[m].astype(float)
    return [round(float(q)) for q in a[m].mean(0)[::-1]] + [round(float(v.std()), 1), round(float(np.percentile(v, 5))), round(float(np.percentile(v, 95)))]


def main():
    jen = next((a[4:].split(",") for a in sys.argv[1:] if a.startswith("jen=")), None)
    P = pickle.load(open(PX + "p.pkl", "rb"))
    for k, (zac, w, *_) in MISTA.items():
        b = cv2.imread("/tmp/faze_%s.jpg" % k)
        f = fotka(zac, P)[1]
        if b is None or not f or jen and k not in jen:
            continue
        print(k, "%-10s" % w, "fotka", mira(cv2.imread(f)), "model", mira(b))


if __name__ == "__main__":
    main()
