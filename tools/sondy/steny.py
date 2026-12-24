"""Stěny domů pro ladění barev: co kde stojí, odkud se vzala barva a kam se dívat.

python3 tools/sondy/steny.py kolem x z poloměr      stěny kolem bodu: dům, střed, azimut pohledu, rozměr, barva, styl
python3 tools/sondy/steny.py barva dům:index …      stěna, kde je barvy palety nejvíc → "x,z,azimut" pro dvojice.py
python3 tools/sondy/steny.py paleta dům [počet]     největší přečtené stěny: slunce, syrová barva ze snímku a barva v modelu
"""
import sys

import numpy as np

from zaklad import vystup


def srgb(l):
    l = np.clip(np.asarray(l, float), 0, 1)
    return (np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055) * 255).round().astype(int).tolist()


def steny():
    """(dům, panel, střed, normála, šířka, výška, barvy polí) všech stěn."""
    S = vystup("steny.pkl")
    P, C, pal = S["P"], S["C"], np.array(S["pal"])
    for pid, b, ex, n, u0, _, r, uv in S["steny"]:
        p = P[pid]
        k, pole = int(p[8]), int(p[9]) * int(p[10])
        w, h = np.ptp(uv.reshape(-1, 2), axis=0)
        yield b, pid, ex * (u0 + uv[..., 0].mean()) + n * r, n, float(w), float(h), pal[C[k:k + max(pole, 1)].ravel()], int(p[11])


def azimut(n):
    return round(float(np.degrees(np.arctan2(n[0], -n[1])))) % 360


def kolem(x, z, R):
    for b, pid, m, n, w, h, c, styl in steny():
        if np.hypot(m[0] - x, m[1] - z) < R and w * h > 25:
            print(b, pid, m.round().astype(int).tolist(), "az", azimut(n), "%.0f × %.0f m" % (w, h), srgb(np.median(c, 0)), "polí", len(c), "styl", styl)


def barva(hledat):
    B, V = vystup("barvy.pkl"), []
    for b, k in (map(int, q.split(":")) for q in hledat):
        c = np.log(np.maximum(B[b][1][k], .01))
        L = [((np.abs(np.log(np.maximum(q[6], .01)) - c).max(-1) < .08).mean() * q[4] * q[5], q) for q in steny() if q[0] == b]
        s, q = max(L, key=lambda t: t[0], default=(0, None))
        if s > 0:
            V.append('"%d,%d,%d"' % (*q[2], azimut(q[3])))
            print("%d:%d %.0f m2 %s" % (b, k, s, V[-1]), file=sys.stderr)
    print(" ".join(V))


def paleta(b, kolik=20):
    F, (I, P) = vystup("fasady3.pkl"), vystup("barvy.pkl")[b][:2]
    print("paleta", [srgb(p) for p in P])
    for i in sorted(I, key=lambda i: -I[i].size)[:kolik]:
        r, x = F[b, i], I[i]
        k = int(np.bincount(x.ravel()).argmax())
        p = r["pole"][:len(x)]
        m = (x[:len(p)] == k) & np.isfinite(p[..., 0]) & (np.nan_to_num(r["vaha"])[:len(x)] > .3)
        a = np.median(p[m], 0) if m.any() else np.full(3, np.nan)
        l = np.log(np.maximum(a, .003))
        print("stěna", i, "slunce %.2f" % r["slunce"], "polí", x.size, "barva", k, srgb(P[k]), "syrově", srgb(np.nan_to_num(a)), "log R/B %.2f R/G %.2f" % (l[0] - l[2], l[0] - l[1]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["kolem"]:
        kolem(*map(float, a[1:4]))
    elif a[:1] == ["barva"]:
        barva(a[1:])
    elif a[:1] == ["paleta"]:
        paleta(*map(int, a[1:3]))
    else:
        sys.exit(__doc__)
