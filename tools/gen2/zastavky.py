"""Označníky autobusových zastávek na správném místě: u obrubníku na nástupišti, natočené proti jízdě. Zálivy vydlážděné kostkami.

Mapa (OSM) říká, že zastávka je a jak se jmenuje; polohu upřesní zaměřený stojan z technické mapy (kód 75240, do 5 m) a pravidlo:
označník stojí na chodníku 0,3–1 m za obrubníkem po pravé ruce řidiče. Výstup: objekty.json → busstop [x, n, jméno, přístřešek, úhel],
zalivy.pkl [polygon zálivu s dlažbou].
"""
import json
import pickle
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

from spolecne import DATA, O, OUT, uloz, vystup

WEB = "/home/claude/barrandov/web/data/"


def zamerene(kod):
    b = pickle.load(open(DATA + "dtm/body.pkl", "rb"))
    return np.array([(f["geometry"]["x"] - O[0], O[1] - f["geometry"]["y"]) for f in b if f["attributes"]["CTMTP_KOD"] == kod and f.get("geometry")])


class Kraj:
    """Hrana vozovky s normálou ven (na chodník)."""

    def __init__(self, V):
        us, no = [], []
        for p in shapely.get_parts(shapely.union_all(V, grid_size=.01)):
            p = shapely.geometry.polygon.orient(p)
            for r in [p.exterior, *p.interiors]:
                c = np.asarray(r.coords)
                us.append(np.stack([c[:-1], c[1:]], 1))
                d = c[1:] - c[:-1]
                no.append(np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.hypot(*d.T)[:, None], 1e-9))
        self.u, self.n = np.concatenate(us), np.concatenate(no)
        self.l = shapely.linestrings(self.u)
        self.t = STRtree(self.l)

    def __call__(self, p, dosah=9.):
        """Nejbližší bod hrany, normála ven a vzdálenost (kladná mimo vozovku); normála zprůměrovaná přes 4 m kolem."""
        j = self.t.query_nearest(Point(p), max_distance=dosah, all_matches=False)
        if not len(j):
            return None
        q = np.asarray(self.l[j[0]].interpolate(self.l[j[0]].project(Point(p))).coords[0])
        k = self.t.query(Point(q), predicate="dwithin", distance=2.)
        d = self.u[k, 1] - self.u[k, 0]
        ok = (self.n[k] @ self.n[j[0]]) > .8
        n = (self.n[k][ok] * np.hypot(*d[ok].T)[:, None]).sum(0)
        n /= max(np.hypot(*n), 1e-9)
        v = np.asarray(p) - q
        return q, n, float(np.sign(v @ n) * np.hypot(*v))


def osa_ulice(p, dosah=14.):
    """Nejbližší bod osy ulice a její směr."""
    global _OSY
    if _OSY is None:
        from znaceni2 import hrany_silnic
        u = hrany_silnic()
        _OSY = u, STRtree(shapely.linestrings(u))
    u, t = _OSY
    j = t.query_nearest(Point(p), max_distance=dosah, all_matches=False)
    if not len(j):
        return None
    a, b = u[j[0]]
    d = (b - a) / max(np.hypot(*(b - a)), 1e-9)
    return a + d * ((p - a) @ d), d


_OSY = None


def oznacniky(S):
    f = WEB + "objekty.json"
    J = json.load(open(f, encoding="utf-8"))
    kr = Kraj(np.array([s[2] for s in S if s[0] == "vozovka"], object))
    Z = zamerene(75240)
    with open(WEB + "uzly.json", encoding="utf-8") as g:
        zakaz = shapely.STRtree([shapely.Polygon(np.reshape(q, (-1, 2))) for q in json.load(g)["zakaz"]])
    out, stat = [], dict(zamereno=0, posunuto=0, beze_zmeny=0)
    for s in J["busstop"]:
        p = np.array([s[0], -s[1]])
        r = kr(p)
        if r is None:
            out.append([*s[:4], 0.])
            continue
        q, n, d = r
        z = Z[np.argmin(np.hypot(*(Z - p).T))]
        e = kr(z) if np.hypot(*(z - p)) < 5. else None
        if e is not None and .1 < e[2] < 2.6:
            p, n = z, e[1]
            stat["zamereno"] += 1
        elif not .25 < d < 1.8:
            p = q + n * .55
            stat["posunuto"] += 1
        else:
            stat["beze_zmeny"] += 1
        j = np.array([n[1], -n[0]])                      # směr jízdy: obrubník je vpravo
        o = osa_ulice(p)
        if o is not None and abs(j @ o[1]) < .82:        # nejbližší hrana je čelo zálivu nebo ústí ulice: směr dá osa ulice
            j = o[1] * np.sign(o[1] @ np.array([(p - o[0])[1], -(p - o[0])[0]]))
            stat["podle osy"] = stat.get("podle osy", 0) + 1
        for krok in (0, 1.5, -1.5, 3, -3, 4.5, -4.5, 6, -6, 8, -8):      # označník nesmí stát na schodech podchodu: posunout podél obrubníku
            if not len(zakaz.query(shapely.Point(p + j * krok), predicate="intersects")):
                p = p + j * krok
                break
        out.append([round(float(p[0]), 2), round(float(-p[1]), 2), s[2], s[3], round(float(np.arctan2(-j[0], -j[1])), 3)])
    J["busstop"] = out
    json.dump(J, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("označníky", stat)


def zrnitost(im):
    """Zrnitost povrchu 2–12 cm vůči jasu: asfalt je na snímku 5 cm hladký, kostky ne."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    h = (cv2.GaussianBlur(g, (0, 0), .8) - cv2.GaussianBlur(g, (0, 0), 2.6)) / np.maximum(cv2.blur(g, (41, 41)), 8)
    return np.abs(np.clip(h, -.15, .15))


def zalivy(S, stani):
    """Záliv = část vozovky mezi vodicí čárou 0,5/0,5 m a obrubníkem. Materiál pozná zrnitost proti sousednímu pruhu."""
    import znaceni5 as Z5
    V = np.array([s[2] for s in S if s[0] == "vozovka"], object)
    t = STRtree(V)
    C = [c for c in vystup("cary.pkl") if c[3] == (.5, .5) and c[2] == "bila"]
    if not C:
        return []
    M = np.array([c[0].mean(0) for c in C])
    D = np.array([(c[0][-1] - c[0][0]) / max(np.hypot(*(c[0][-1] - c[0][0])), 1e-9) for c in C])
    sk = np.arange(len(C))                               # čárky jedné čáry do skupiny
    q = STRtree(shapely.points(M))
    i, j = q.query(shapely.points(M), predicate="dwithin", distance=6.5)
    v = M[j] - M[i]
    ok = (np.abs(v[:, 0] * -D[i][:, 1] + v[:, 1] * D[i][:, 0]) < .12 + .03 * np.hypot(*v.T)) & (np.abs((D[i] * D[j]).sum(1)) > .97)
    for _ in range(40):
        m = np.minimum(sk[i[ok]], sk[j[ok]])
        n = sk.copy()
        np.minimum.at(n, i[ok], m)
        if (n == sk).all():
            break
        sk = n
    out = []
    for g in np.unique(sk):
        k = np.flatnonzero(sk == g)
        if len(k) < 8:
            continue
        m = M[k]
        d = np.linalg.svd(m - m.mean(0), full_matrices=False)[2][0]
        o = np.argsort(m @ d)
        l = m[o]
        L = np.hypot(*(l[-1] - l[0]))
        if not 8 < L < 90:
            continue
        nej = None
        for s in (-1, 1):
            r = np.array([-d[1], d[0]]) * s
            pas = Polygon(np.r_[l, (l + r * 5.5)[::-1]]).buffer(0)
            x = shapely.union_all(shapely.intersection(V[t.query(pas)], pas))
            sir = shapely.area(x) / L
            kus = max(shapely.get_parts(x), key=shapely.area) if not x.is_empty else None
            if kus is not None and 1.6 < sir < 4.6 and (nej is None or sir < nej[0]):
                nej = (sir, kus, r)
        if nej is None:
            continue
        sir, g_, r = nej
        c = np.asarray(g_.centroid.coords[0])
        h = L / 2 + 6
        im = Z5.orto5(c[0] - h, c[1] - h, int(2 * h * 20))
        zr = zrnitost(im)
        jas = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)

        def med(p):
            a = Z5.maska([q for q in shapely.get_parts(p) if q.geom_type == "Polygon"], c[0] - h, c[1] - h, len(im)) > 0
            a &= jas > 45                                # stín a koruny stromů nepočítat
            return float(np.mean(zr[a])) if a.sum() > 900 else None
        a = med(shapely.buffer(g_, -.45))
        b = med(Polygon(np.r_[l - r * .5, (l - r * 2.6)[::-1]]).buffer(0))
        blizko = np.hypot(*(stani - c).T).min()
        kostky = a is not None and b is not None and a > 1.35 * b
        out.append((g_, r, l, sir, kostky))
        print("   záliv [%.0f, %.0f] délka %.0f m, šířka %.1f m, zrnitost %.4f proti pruhu %.4f, zastávka %.0f m %s" % (*c, L, sir, a or 0, b or 0, blizko, "kostky" if kostky else ""))
    return out


def main():
    S = vystup("plochy.pkl")
    co = sys.argv[1] if len(sys.argv) > 1 else "vse"
    if co in ("zalivy", "vse"):                          # před povrchy: záliv dostane materiál kostky
        J = json.load(open(WEB + "objekty.json", encoding="utf-8"))
        Z = zalivy(S, np.array([[o[0], -o[1]] for o in J["busstop"]]))
        uloz("zalivy.pkl", Z)
        print("zálivů", len(Z), "s kostkami", sum(z[4] for z in Z))
    if co in ("oznacniky", "vse"):                       # po predmety.py, které skládá objekty.json znovu
        oznacniky(S)


if __name__ == "__main__":
    main()
