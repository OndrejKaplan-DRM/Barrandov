"""Terén těsně u opěrných zdí: metrový výškopis má skok zdi rozmazaný přes dva až tři metry, síť pak u zdi tvořila hromady a „zuby“.

Každý bod do 2,4 m od zdi, za kterou je povrch aspoň o 1,2 m jinde, dostane výšku prodlouženou ze své strany (ze vzdálenosti 2,4 a 3,6 m od zdi),
pokud ho dosavadní výška táhne ke druhé straně. Vozovka, trať a domy zůstávají: mají výšku odjinud. Pustit po teren.py a před uzke.py (vyska.npy → vyska.npy).
"""
import numpy as np
import shapely
from shapely import STRtree

from zdroje import OUT, X0, Z0, vystup  # noqa: I001
from spolecne import T  # noqa: E402

DOSAH, BLIZ, DAL, SKOK = 2.4, 2.4, 3.6, 1.2


def vyska(H, x, z):
    a, b = np.clip(x - X0 - .5, 0, H.shape[1] - 1.001), np.clip(z - Z0 - .5, 0, H.shape[0] - 1.001)
    i, j = a.astype(int), b.astype(int)
    f, g = a - i, b - j
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


def body(L, tvar):
    """Body rastru do DOSAH od některé zdi."""
    m = np.zeros(tvar, bool)
    c = shapely.get_coordinates(shapely.segmentize(np.array(L, object), .5))
    i, j = np.floor(c[:, 0] - X0).astype(int), np.floor(c[:, 1] - Z0).astype(int)
    ok = (i > 4) & (j > 4) & (i < tvar[1] - 5) & (j < tvar[0] - 5)
    m[j[ok], i[ok]] = True
    import cv2
    return np.nonzero(cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))))


def srovnej(H):
    L = np.array([l for _, l in vystup("zdi.pkl") if l.length > 1.5], object)
    t = STRtree(L)
    J, I = body(L, H.shape)
    tr = np.load(OUT + "trida.npy", mmap_mode="r")[J * 2 + 1, I * 2 + 1]
    pevne = np.isin(tr, [T[k] + 1 for k in ("vozovka", "trat", "dum", "zeleznice", "voda", "stavba")])
    J, I = J[~pevne], I[~pevne]
    X = np.c_[I + X0 + .5, J + Z0 + .5]
    P = shapely.points(X)
    k = t.nearest(P)
    s = shapely.line_locate_point(L[k], P)
    q = shapely.get_coordinates(shapely.line_interpolate_point(L[k], s))
    v = X - q
    r = np.hypot(*v.T)
    m = (r < DOSAH) & (r > .03) & (s > .4) & (s < shapely.length(L[k]) - .4)      # za koncem zdi se povrch spojuje
    J, I, X, q, v, r, k = J[m], I[m], X[m], q[m], v[m] / r[m, None], r[m], k[m]
    a, b, c = q + v * BLIZ, q + v * DAL, q - v * BLIZ
    krizi = np.zeros(len(r), bool)                       # na své straně nesmí být další zeď
    i, _ = t.query(shapely.linestrings(np.stack([q + v * np.maximum(r, .25)[:, None], b], 1)), predicate="intersects")
    krizi[i] = True
    ha, hb, hc = (vyska(H, *p.T) for p in (a, b, c))
    sklon = np.clip((ha - hb) / (DAL - BLIZ), -.6, .6)
    nova = ha + sklon * (BLIZ - r)
    nyni = H[J, I]
    sm = np.sign(hc - ha)
    u = ~krizi & (np.abs(hc - ha) > SKOK) & ((nyni - nova) * sm > .12)
    w = np.clip((DOSAH + .3 - r) / .7, 0, 1)
    d = ((nova - nyni) * w)[u]
    H[J[u], I[u]] += d
    return int(u.sum()), float(np.abs(d).max(initial=0)), float(np.abs(d).mean()) if len(d) else 0.


def main():
    H = np.load(OUT + "vyska.npy").astype(np.float64)
    for k in range(2):
        print("terén u zdí: bodů %d, nejvíc %.1f m, průměr %.2f m" % srovnej(H))
    np.save(OUT + "vyska.npy", H.astype(np.float32))


if __name__ == "__main__":
    main()
