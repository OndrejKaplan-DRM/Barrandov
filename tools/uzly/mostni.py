"""Povrch pod mosty a lávkami.

Mapa pod mostem ukazuje mostovku. Skutečný povrch se poskládá takto:
  1. mostovka = plochy mapy, které leží na 3D modelu mostu (řez po hranách mostu 71425),
  2. řeší se jen část, kde je pod mostem volno (spodek mostu nad terénem),
  3. do ní pokračují zaměřené skryté hrany; kde chybí, spojí se protilehlé konce silnic, chodníků a tratí,
  4. každá vzniklá plocha dostane druh podle toho, na co navazuje a jaká cesta v dané úrovni jí vede,
  5. malé uzavřené skryté tvary jsou pilíře.
"""
import collections

import numpy as np
import shapely
from shapely import STRtree

from zdroje import MOSTNI, PRUCHOD, uroven

SVETLOST = .9                                                # níž než tolik metrů pod mostem se povrch neřeší
VYSOKO = 6.5                                             # od takové světlé výšky je mostovka estakáda a zem pod ní přirozená
SKRYTE_HRANY = (71810, 81810, 21910, 71430, 60409, PRUCHOD, 91852)
VAHA = {"stavba": .05, "dum": .05, "trat": 1.3, "zeleznice": 1.3, "vozovka": 1.15, "voda": 1.1, "chodnik": 1., "trava": .6, "les": .5, "zpevnena": .8}
TVRDE = ("vozovka", "chodnik", "trat", "zeleznice", "voda", "zpevnena", "parkoviste")


def jen_plochy(g):
    if g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    q = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon"]
    return shapely.union_all(q) if q else shapely.Polygon()


class Mostovka:
    """Výška spodku a vršku mostu v libovolném místě (i těsně vedle modelu)."""

    def __init__(self, m):
        self.G, self.K = [], []
        for r, g in m["ruz"]:
            p0 = r[0, [0, 2]]
            k = np.linalg.lstsq(np.c_[r[:, [0, 2]] - p0, np.ones(len(r))], r[:, 1], rcond=None)[0]
            self.G.append(g)
            self.K.append((p0, k))
        self.G = np.array(self.G, object)
        self.t = STRtree(self.G)

    def rozsah(self, x, z):
        """(spodek, vršek) v bodech; mimo model podle nejbližší plochy."""
        q = shapely.points(x, z)
        lo, hi = np.full(len(q), np.inf), np.full(len(q), -np.inf)
        i, j = self.t.query(q, predicate="dwithin", distance=.05)
        chybi = np.setdiff1d(np.arange(len(q)), i)
        if len(chybi):
            a = self.t.query_nearest(q[chybi], all_matches=True)
            i, j = np.r_[i, chybi[a[0]]], np.r_[j, a[1]]
        for f in np.unique(j):
            p0, k = self.K[f]
            m = i[j == f]
            c = shapely.get_coordinates(q[m])
            y = (c - p0) @ k[:2] + k[2]
            lo[m], hi[m] = np.minimum(lo[m], y), np.maximum(hi[m], y)
        return lo, hi


def rastr_na_plochu(M, x0, z0, k, zjemni=.18):
    """Maska (krok k m) → vyhlazený polygon."""
    import cv2
    c, h = cv2.findContours(np.pad(M.astype(np.uint8), 1), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    o = []
    for q, r in zip(c, h[0] if h is not None else []):
        if len(q) > 3 and r[3] < 0:
            o.append(shapely.Polygon((q[:, 0] - .5) * k + (x0, z0)).buffer(0))
    g = shapely.union_all(o) if o else shapely.Polygon()
    for q, r in zip(c, h[0] if h is not None else []):
        if len(q) > 3 and r[3] >= 0:
            g = g.difference(shapely.Polygon((q[:, 0] - .5) * k + (x0, z0)).buffer(0))
    return g.buffer(k * .5, join_style="mitre").simplify(zjemni)


def obrys_mostovky(Z, m):
    """Plochy mapy ležící na mostě, rozříznuté po hranách mostu, spolu s obrysem modelu."""
    F = m["obrys"]
    S, t = Z.plochy
    I = t.query(F.buffer(1.5), predicate="intersects")
    L = [l for _, l in Z.cary(F.buffer(1.5), (MOSTNI,))]
    P = shapely.get_parts(shapely.polygonize([shapely.union_all([*[S[i][2].boundary for i in I], *L, F.buffer(3).boundary], grid_size=.01)]))
    a, b = shapely.area(shapely.intersection(P, F)), shapely.area(P)
    V, o = Mostovka(m), []
    for p, i, c in zip(P, a, b):                             # pruh vedle modelu patří k mostu, když tam měření povrchu ukazuje mostovku
        if i > .5 * c:
            o.append(p)
            continue
        q = jen_plochy(shapely.difference(p, F)).intersection(F.buffer(2.2))
        if q.is_empty or q.area < .3:
            continue
        x0, z0, x1, z1 = q.bounds
        X, Y = (w.ravel() for w in np.meshgrid(np.arange(x0, x1, .3) + .15, np.arange(z0, z1, .3) + .15))
        u = shapely.contains_xy(q, X, Y)
        if u.sum() < 4:
            continue
        lo, hi = V.rozsah(X[u], Y[u])
        T, N = Z.vyska(X[u], Y[u]), Z.vyska(X[u], Y[u], True)
        if np.mean((np.abs(N - hi) < 1.3) & (lo - T > SVETLOST)) > .6:
            o.append(q)
    return shapely.union_all([F, *o], grid_size=.01).buffer(.02).buffer(-.02)


def volno(Z, m, D, mez=SVETLOST, V=None):
    """Část mostovky, pod kterou je volno aspoň mez metrů, a funkce výšky."""
    V = V or Mostovka(m)
    x0, z0, x1, z1 = D.bounds
    k = .25
    X, Y = np.meshgrid(np.arange(x0, x1, k) + k / 2, np.arange(z0, z1, k) + k / 2)
    u = shapely.contains_xy(D, X.ravel(), Y.ravel())
    lo = np.full(X.size, -np.inf)
    lo[u] = V.rozsah(X.ravel()[u], Y.ravel()[u])[0]
    H = Z.vyska(X.ravel(), Y.ravel())
    M = (lo - H > mez).reshape(X.shape)
    g = jen_plochy(rastr_na_plochu(M, x0, z0, k).buffer(.3).intersection(D))
    return shapely.union_all([p for p in shapely.get_parts(g) if p.area > 1.5]), V


def useky(R, O, druh):
    """Úseky obvodu R, na které zvenku navazuje daný povrch: [(krajní body, střed, směr dovnitř)]."""
    G = [g for t, g in O if t == druh or druh == "vozovka" and t == "parkoviste"]
    if not G:
        return []
    U = shapely.union_all(G)
    h = shapely.intersection(R.boundary, U.buffer(.05))
    h = shapely.line_merge(h) if h.geom_type == "MultiLineString" else h
    o = []
    for l in shapely.get_parts(h):
        if l.geom_type != "LineString" or l.length < .8:
            continue
        c = shapely.get_coordinates(l)
        p, q = c[0], c[-1]
        s = shapely.get_coordinates(l.interpolate(.5, normalized=True))[0]
        t = q - p
        if np.linalg.norm(t) < .5:
            continue
        # směr, kterým povrch do R vstupuje: podle bočních hran vnější plochy
        sm = []
        okr = U.boundary
        for k in (p, q):
            v = shapely.intersection(okr, shapely.Point(k).buffer(4.)).difference(R.buffer(.12))
            v = shapely.line_merge(v) if v.geom_type == "MultiLineString" else v
            for g in shapely.get_parts(v):
                if g.geom_type == "LineString" and g.length > 1.2 and g.distance(shapely.Point(k)) < .3:
                    w = shapely.get_coordinates(g)
                    w = w if np.hypot(*(w[0] - k)) < np.hypot(*(w[-1] - k)) else w[::-1]
                    sm.append((w[0] - w[-1]) / np.hypot(*(w[0] - w[-1])))
        n = np.array([-t[1], t[0]]) / np.linalg.norm(t)
        if not R.buffer(.01).contains(shapely.Point(s + n * .3)):
            n = -n
        sm = [v for v in sm if v @ n > .1]
        d = np.mean(sm, 0) if sm else n
        o.append((p, q, s, d / max(np.linalg.norm(d), 1e-9), sm))
    return o


def hermit(a, b, da, db):
    l = np.linalg.norm(b - a)
    t = np.linspace(0, 1, max(2, int(l / 1.5)))[:, None]
    return (2 * t**3 - 3 * t**2 + 1) * a + (t**3 - 2 * t**2 + t) * da * l + (3 * t**2 - 2 * t**3) * b + (t**3 - t**2) * -db * l


def pasy(R, O, L, konce):
    """Povrchy, které pod mostem spojitě procházejí: [(druh, polygon)] podle důležitosti; hrany převezme ze zaměření, když existují.
    Do seznamu konce uloží středy a směry obou ústí každého pásu."""
    out, obs = [], shapely.Polygon()
    for druh, kody in (("trat", (71810, 21910)), ("zeleznice", (71810,)), ("vozovka", (71810, 21910)), ("voda", (91852, 71430)), ("chodnik", (81810, 71810))):
        U = useky(R, O, druh)
        hr = [shapely.get_coordinates(l) for k, l in L if k in kody and l.length > 1.5]
        par = []
        for i in range(len(U)):
            for j in range(i):
                v = U[j][2] - U[i][2]
                l = np.linalg.norm(v)
                w0, w1 = np.hypot(*(U[i][1] - U[i][0])), np.hypot(*(U[j][1] - U[j][0]))
                if l < 1. or max(w0, w1) > 3.2 * min(w0, w1) + 1:
                    continue
                s = min(v @ U[i][3], -v @ U[j][3]) / l
                if s > .55:
                    par.append((l * (1.9 - s), i, j))
        hot = set()
        for _, i, j in sorted(par):
            if i in hot or j in hot:
                continue
            (p, q, _, di, _), (r, s, _, dj, _) = U[i], U[j]
            if np.hypot(*(p - r)) + np.hypot(*(q - s)) > np.hypot(*(p - s)) + np.hypot(*(q - r)):
                r, s = s, r
            hrany = []
            for a, b in ((p, r), (q, s)):
                nej = None
                for c in hr:                             # zaměřená hrana se stejnými konci
                    for e in (c, c[::-1]):
                        d = np.hypot(*(e[0] - a)) + np.hypot(*(e[-1] - b))
                        if d < 4.2 and (nej is None or d < nej[0]):
                            nej = (d, e)
                hrany.append(np.vstack([a, nej[1], b]) if nej else hermit(a, b, di, dj))
            g = shapely.make_valid(shapely.Polygon(np.vstack([hrany[0], hrany[1][::-1]])))
            g = jen_plochy(shapely.difference(jen_plochy(shapely.intersection(jen_plochy(g), R)), obs, grid_size=.005))
            if g.area < .5:
                continue
            hot |= {i, j}
            out.append((druh, g))
            konce.append((druh, g, U[i][2], U[i][3], U[j][2], U[j][3]))
            obs = shapely.union_all([obs, g], grid_size=.005)
    return out


def druh_cesty(a):
    """Druh povrchu a obvyklá šířka cesty z OpenStreetMap."""
    h = a.get("highway")
    try:
        w = float(a.get("width", 0))
    except ValueError:
        w = 0
    if a.get("railway"):
        return ("trat" if a["railway"] == "tram" else "zeleznice"), w or 3.2
    if a.get("waterway"):
        return "voda", w or 1.6
    if h in ("footway", "path", "cycleway", "steps", "pedestrian", "platform", "bridleway"):
        return "chodnik", w or (1.3 if h == "path" else 2.4)
    return ("vozovka", w or 5.5) if h != "track" else ("chodnik", w or 2.8)


def res(Z, m, ramena=(), ladeni=False):
    """Vrátí dict(oblast, plochy [(druh, polygon)], pilire [polygon], mostovka, vyska); ramena = schodiště, jejich podesty nejsou pilíře."""
    D = obrys_mostovky(Z, m)
    R, V = volno(Z, m, D)
    out = dict(oblast=R, mostovka=D, vyska=V, plochy=[], pilire=[], okoli=[])
    if R.is_empty:
        return out
    S, t = Z.plochy
    O = []
    zavrene = jen_plochy(shapely.difference(D, R)).buffer(.01)
    for i in t.query(R.buffer(1.), predicate="intersects"):
        g = jen_plochy(shapely.difference(S[i][2], shapely.union_all([R, zavrene]), grid_size=.005))
        O += [(S[i][0], p) for p in shapely.get_parts(g) if p.area > .02]
    out["okoli"] = O
    L = []
    for k, l in Z.cary(R, SKRYTE_HRANY):
        for p in shapely.get_parts(shapely.intersection(l, R.buffer(.05))):
            if p.geom_type == "LineString" and p.length > .05:
                L.append((k, p))
    U = shapely.get_parts(shapely.polygonize([shapely.union_all([l for _, l in L], grid_size=.01)])) if L else []
    for p in U:                                              # pilíře: malé a kompaktní uzavřené tvary
        r = shapely.minimum_rotated_rectangle(p)
        if .08 < p.area < (30 if R.area > 1500 else 6) and p.area > .72 * r.area and not any(p.buffer(-.05).intersects(q) for q in out["pilire"]):
            a, b = sorted(np.hypot(*np.diff(np.array(r.exterior.coords)[:3], axis=0).T))
            if b < 6.5 * a and a > .25 and len(Z.cary(p.buffer(-.08), (60407, 60409))) == 0 and not any(p.dwithin(q["obrys"], .12) for q in ramena):
                out["pilire"].append(p)
    ust = []
    pas = pasy(R, O, L, ust)
    B = shapely.union_all([g.boundary for _, g in pas]) if pas else shapely.LineString()
    hr = [shapely.difference(l, B.buffer(.9)) if pas else l for k, l in L if k in (71810, 81810, 21910, 91852)]   # dvojité čáry (obrubník) podél už známé hrany vynechat
    hr = [h for h in hr if not h.is_empty]
    P = shapely.get_parts(shapely.polygonize([shapely.union_all([R.boundary, *hr, B], grid_size=.01)]))
    P = [p for p in P if p.area > .05 and R.contains(p.representative_point())]
    C = Z.cesty(R, lambda t: uroven(t) == 0 and (t.get("highway") not in (None, "proposed", "corridor", "elevator") or t.get("railway") in ("rail", "tram") or t.get("waterway")))
    tO = STRtree([g for _, g in O]) if O else None
    vysl = []
    for p in P:
        v = collections.Counter()
        for j in tO.query(p, predicate="dwithin", distance=.03) if tO is not None else ():
            l = shapely.intersection(p.boundary, O[j][1].buffer(.03)).length
            if l > .15:
                v[{"parkoviste": "vozovka"}.get(O[j][0], O[j][0])] += l * VAHA.get(O[j][0], .7)
        for d2, g in pas:
            if shapely.intersection(p, g).area > .6 * p.area:
                v[d2] += 1e3
        rez = []
        for l, a in C if max(v.values(), default=0) < 1e3 else ():
            q = shapely.intersection(l, p).length
            if q > .8:
                dr, w = druh_cesty(a)
                if q > 3 and w * q < .55 * p.area and not v.get(dr, 0) > 3:     # cesta vede jen částí velké plochy: vlastní pruh
                    rez.append((dr, jen_plochy(shapely.intersection(l.buffer(w / 2, cap_style="flat"), p, grid_size=.005))))
                else:
                    v[dr] += q * (.9 if dr != "voda" else .3)
        for k, l in L:
            if k in (71810, 81810):
                q = shapely.intersection(p.boundary, l.buffer(.03)).length
                if q > .3:
                    v["vozovka" if k == 71810 else "chodnik"] += .35 * q
        dr = v.most_common(1)[0][0] if v else "zpevnena"
        if ladeni:
            print("   plocha %.0f m2" % p.area, dr, {a: round(b, 1) for a, b in v.items()})
        for d2, g in rez:
            g = jen_plochy(shapely.intersection(g, p, grid_size=.005))
            if d2 != dr and g.area > 1:
                vysl.append((d2, g))
                p = jen_plochy(shapely.difference(p, g, grid_size=.005))
        vysl.append((dr, p))
    vysl = proved_logiku(Z, m, D, V, O, vysl)
    out["prubeh"] = [z for z in (prubeh(Z, *k) for k in ust if k[0] in ("vozovka", "chodnik")) if z]
    # pod širším nízkým mostem tráva neroste: svahy jsou vydlážděné; pod vysokou estakádou a u úzkých lávek zůstává, co je kolem
    r = shapely.minimum_rotated_rectangle(R)
    a = min(np.hypot(*np.diff(np.array(r.exterior.coords)[:3], axis=0).T))
    vysoko = volno(Z, m, D, VYSOKO, V)[0].buffer(1.5)
    zem = collections.Counter()
    for t, g in O:
        if t in ("trava", "les", "pole"):
            zem[t] += g.area
    for dr, p in vysl:
        if dr == "zpevnena" and zem and p.intersection(vysoko).area > .5 * p.area and not any(shapely.intersection(p, g).area > .6 * p.area for _, g in pas):
            dr = zem.most_common(1)[0][0]                    # bez cesty a bez dokladu je pod estakádou táž zem jako vedle ní
        if dr in ("trava", "les", "pole") and a > 4.5:
            j = jen_plochy(shapely.difference(p.intersection(R.buffer(-.9)), vysoko))
            if not j.is_empty and j.area > .8:
                out["plochy"] += [("zpevnena", q) for q in shapely.get_parts(j)]
                p = jen_plochy(shapely.difference(p, j))
        out["plochy"] += [(dr, q) for q in shapely.get_parts(p) if q.area > .02]
    return out


def proved_logiku(Z, m, D, V, O, F):
    """Cesta potřebuje výšku a pokračování: kde se pod most nevejde nebo nikam nevede, je tam jen zpevněný svah."""
    R19 = volno(Z, m, D, 1.9, V)[0]
    out = []
    for dr, p in F:
        if dr in ("vozovka", "chodnik"):
            z = jen_plochy(shapely.difference(p, R19, grid_size=.005))
            if z.area > .5:
                out += [("zpevnena", q) for q in shapely.get_parts(z) if q.area > .02]
                p = jen_plochy(shapely.difference(p, z, grid_size=.005))
        out += [(dr, q) for q in shapely.get_parts(p) if q.geom_type == "Polygon" and q.area > .02]
    ven = [g for t, g in O if t in ("vozovka", "parkoviste")]
    celky = shapely.get_parts(shapely.union_all([g.buffer(.03) for t, g in out if t == "vozovka"]))
    slepe = []
    for c in celky:
        n = [shapely.intersection(c, g.buffer(.12)) for g in ven if g.dwithin(c, .1)]
        n = [q for q in shapely.get_parts(shapely.union_all(n)) if q.length > 2.4] if n else []
        if not n or len(n) < 2 and c.area < 45:
            slepe.append(c)
    U = shapely.union_all(slepe)
    return [("zpevnena" if t == "vozovka" and U.contains(g.representative_point()) else t, g) for t, g in out]


def prubeh(Z, druh, g, a, da, b, db):
    """Cesta pod mostem spojuje výšky obou ústí rovně; vrátí záplatu, když se výškopis pod mostem liší."""
    y = []
    for p, d in ((a, da), (b, db)):
        q = p - d * np.array([[1.], [2.], [3.5]])
        y.append(float(np.median(Z.vyska(*q.T))))
    L = float(np.hypot(*(b - a)))
    if L < 3 or abs(y[1] - y[0]) / L > .16:
        return None
    e = (b - a) / L
    c = shapely.get_coordinates(shapely.segmentize(g, 2.))
    u = np.clip((c - a) @ e, 0, L)
    if np.percentile(np.abs(Z.vyska(*c.T) - np.interp(u, [0, L], y)), 80) < .3:
        return None
    return dict(g=g, o=a, e=e, body=[(0, y[0]), (L, y[1])])


def zasyp(S, reseni):
    """Nahradí v mozaice (třída, kód, polygon) oblasti pod mosty vyřešenými plochami."""
    from spolecne import KOD
    kod = {}
    for k, v in KOD.items():
        kod.setdefault(v, k)
    A = [r["oblast"] for r in reseni if not r["oblast"].is_empty]
    t = STRtree(A)
    out = []
    for typ, k, p in S:
        j = t.query(p, predicate="intersects")
        if len(j):
            p = jen_plochy(shapely.difference(p, shapely.union_all([A[q] for q in j]), grid_size=.005))
        out += [(typ, k, g) for g in shapely.get_parts(p) if g.geom_type == "Polygon" and g.area > .004]
    for r in reseni:
        out += [(d, kod.get(d, 0), shapely.set_precision(g, .005)) for d, g in r["plochy"]]
    return [q for q in out if not q[2].is_empty and q[2].geom_type == "Polygon"]
