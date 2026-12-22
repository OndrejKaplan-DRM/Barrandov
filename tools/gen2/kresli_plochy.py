"""Kontrolní obrázek: plochy přes ortofoto. python3 kresli_plochy.py x z polovina výstup.jpg [linie]"""
import sys

import cv2
import numpy as np

from spolecne import DATA, T, nacti, scena, vystup

BAR = {"trava": (70, 160, 70), "les": (30, 90, 30), "vozovka": (120, 120, 120), "chodnik": (60, 170, 255), "parkoviste": (200, 140, 90), "trat": (200, 60, 200),
       "zpevnena": (80, 220, 240), "dum": (40, 40, 200), "stavba": (30, 30, 120), "hriste": (200, 200, 60), "voda": (255, 120, 0), "pole": (100, 200, 200), "zeleznice": (90, 90, 60)}


def orto(cx, cz, h, px, druh="z"):
    """Výřez ortofota 10 cm; vrací obrázek px × px."""
    out = np.zeros((px, px, 3), np.uint8)
    i0, i1 = int((cx - h + 1843.2) // 204.8), int((cx + h + 1843.2) // 204.8)
    j0, j1 = int((1228.8 + cz - h) // 204.8), int((1228.8 + cz + h) // 204.8)
    s = px / (2 * h)
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            a = cv2.imread(DATA + "orto10/%s_%d_%d.jpg" % (druh, i, j))
            if a is None:
                continue
            x0, z0 = -1843.2 + 204.8 * i, -1228.8 + 204.8 * j
            k = 204.8 / a.shape[1] * s
            M = np.float32([[k, 0, (x0 - cx + h) * s], [0, k, (z0 - cz + h) * s]])
            b = cv2.warpAffine(a, M, (px, px), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
            m = b.any(2)
            out[m] = b[m]
    return out


if __name__ == "__main__":
    cx, cz, h = map(float, sys.argv[1:4])
    px = 1600
    s = px / (2 * h)
    im = orto(cx, cz, h, px)
    ov = im.copy()

    def P(q):
        return np.round((np.asarray(q) - (cx - h, cz - h)) * s * 16).astype(np.int32)
    hr = []
    for t, k, p in vystup("plochy.pkl"):
        a, b, c, d = p.bounds
        if c < cx - h or a > cx + h or d < cz - h or b > cz + h:
            continue
        r = [P(p.exterior.coords)] + [P(q.coords) for q in p.interiors]
        cv2.fillPoly(ov, r, BAR.get(t, (255, 255, 255)), cv2.LINE_AA, 4)
        hr += r
    im = cv2.addWeighted(im, .62, ov, .38, 0)
    for r in hr:
        cv2.polylines(im, [r], True, (20, 20, 20), 1, cv2.LINE_AA, 4)
    if len(sys.argv) > 5:
        for f in nacti("dtm/linie.pkl"):
            k = f["attributes"]["CTMTP_KOD"]
            for q in f["geometry"].get("paths") or []:
                q = scena(q)
                if q[:, 0].max() < cx - h or q[:, 0].min() > cx + h or q[:, 1].max() < cz - h or q[:, 1].min() > cz + h:
                    continue
                c = {60407: (0, 0, 255), 61209: (255, 0, 255), 61530: (0, 255, 255)}.get(k, (0, 0, 180) if k % 10000 in (1422, 1210) else None)
                if c:
                    cv2.polylines(im, [P(q)], False, c, 2, cv2.LINE_AA, 4)
    cv2.imwrite(sys.argv[4], im, [1, 88])
