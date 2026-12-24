"""Narovnaný snímek podél trati: vodorovně staničení, svisle vzdálenost od osy koleje A; mřížka po 5 m. Zastávky se z něj měří přímo v souřadnicích generátoru.

python3 tools/sondy/pas.py výstup.jpg od do [e_od e_do] [px/m]     (CARY=1 přidá čáry technické mapy s kódy)
"""
import os
import sys

import cv2
import numpy as np

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", q) for q in ("gen2", "uzly")]
import znaceni5 as Z5  # noqa: E402
from stavby_zaklad import Trat  # noqa: E402


def pas(T, s0, s1, e0, e1, r=20):
    """Snímek v soustavě (s, e): sloupec = staničení, řádek = e shora dolů od e0."""
    s, e = np.arange(s0, s1, 1 / r), np.arange(e0, e1, 1 / r)
    f = lambda k: np.interp(s, T.s, k)
    ox, oz, nx, nz = f(T.P[:, 0]), f(T.P[:, 1]), f(T.n[:, 0]), f(T.n[:, 1])
    X, Z = ox[None] + e[:, None] * nx[None], oz[None] + e[:, None] * nz[None]
    x0, z0 = X.min() - 2, Z.min() - 2
    n = int(max(X.max() - x0, Z.max() - z0) + 2) * 20
    im = Z5.orto5(x0, z0, n)
    return cv2.remap(im, ((X - x0) * 20).astype(np.float32), ((Z - z0) * 20).astype(np.float32), cv2.INTER_LINEAR)


def cary(T, im, s0, s1, e0, e1, r):
    """Čáry technické mapy v téže soustavě."""
    from spolecne import nacti, scena
    k = (T.s > s0 - 5) & (T.s < s1 + 5)
    P, n, t, S = T.P[k], T.n[k], T.t[k], T.s[k]
    mez = np.r_[P.min(0) - 25, P.max(0) + 25]
    for q in nacti("dtm/linie.pkl"):
        kod = q["attributes"]["CTMTP_KOD"]
        for p in q["geometry"].get("paths") or []:
            a = np.asarray(scena(p), float)[:, :2]
            if len(a) < 2 or not ((a > mez[:2]) & (a < mez[2:])).all(1).any():
                continue
            i = np.hypot(*(a[:, None] - P[None]).transpose(2, 0, 1)).argmin(1)
            d = a - P[i]
            se = np.c_[S[i] + (d * t[i]).sum(1), (d * n[i]).sum(1)]
            if not ((se > (s0, e0)) & (se < (s1, e1))).all(1).any():
                continue
            b = np.round((se - (s0, e0)) * r).astype(np.int32)
            c = tuple(int(v) for v in np.random.RandomState(kod % 9973).randint(60, 255, 3))
            cv2.polylines(im, [b], False, c, 1, cv2.LINE_AA)
            m = b[len(b) // 2]
            cv2.putText(im, str(kod % 1000 if kod < 71000 else kod - 71000), (int(m[0]), int(m[1])), 0, .34, c, 1, cv2.LINE_AA)


def main():
    T = Trat()
    s0, s1 = map(float, sys.argv[2:4])
    e0, e1 = map(float, sys.argv[4:6]) if len(sys.argv) > 5 else (-16., 16.)
    r = float(sys.argv[6]) if len(sys.argv) > 6 else 20.
    im = np.clip(pas(T, s0, s1, e0, e1, r).astype(float) * 1.2, 0, 255).astype(np.uint8)
    if os.environ.get("CARY"):
        cary(T, im, s0, s1, e0, e1, r)
    for v in np.arange(np.ceil(s0 / 5) * 5, s1, 5):
        x = int((v - s0) * r)
        cv2.line(im, (x, 0), (x, im.shape[0]), (255, 255, 0), 1)
        cv2.putText(im, "%d" % v, (x + 2, 12), 0, .42, (0, 0, 255), 1)
    for v in np.arange(np.ceil(e0 / 2) * 2, e1, 2):
        y = int((v - e0) * r)
        cv2.line(im, (0, y), (im.shape[1], y), (0, 255, 255) if v else (0, 0, 255), 1)
        cv2.putText(im, "%d" % v, (2, y - 2), 0, .42, (0, 0, 255), 1)
    cv2.imwrite(sys.argv[1], im, [1, 88])


if __name__ == "__main__":
    main()
