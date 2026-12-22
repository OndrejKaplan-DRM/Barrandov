"""Přístup ke každému vchodu: chodníček od dveří k ulici nebo cestě, brány a branky v plotech.

Technická mapa zakresluje bránu jako čáru „vjezd“ (61423) mezi konci plotu; chodníčky na zahradách nemá. Cestička se proto hledá jako nejlevnější
trasa od dveří k nejbližší zpevněné ploše: domy a ploty obchází, bránou projde, a když jinak nejde, prorazí si v plotě branku.
Vstup: plochy.pkl, vchody z minulého běhu; výstup: plochy.pkl (doplněné chodníčky) a brany.pkl. Spouští se po uzly/resic.py.
"""
import json
import math
import os
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Point
from skimage.graph import MCP_Geometric

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
sys.path.insert(0, os.environ.get("BARRANDOV_GEN", "/home/claude/barrandov/gen"))
from plochy import cary  # noqa: E402
from spolecne import OUT, X0, X1, Z0, Z1, uloz, vystup  # noqa: E402
from znaceni5 import orto5  # noqa: E402

W = "/home/claude/barrandov/web/data/"
KROK, DOSAH = .25, 34.
CIL = ("chodnik", "zpevnena", "vozovka", "parkoviste", "mlat", "schody")
SIRKA = 1.1


def brany_z_mapy():
    """Brány a branky: čáry vjezdu od 0,7 do 9 m; delší jsou hranice areálů bez brány."""
    L, _ = cary({61423: ""})
    out = []
    for l in L:
        c = shapely.get_coordinates(l)
        if .7 <= l.length <= 9 and np.hypot(*(c[-1] - c[0])) > .96 * l.length:
            out.append(dict(a=c[0], b=c[-1], w=float(l.length), zdroj="mapa"))
    # tatáž brána bývá zakreslená dvakrát
    o, t = [], None
    for g in sorted(out, key=lambda g: -g["w"]):
        m = (g["a"] + g["b"]) / 2
        if all(np.hypot(*(m - q)) > .5 for q in (t if t is not None else [])):
            o.append(g)
            t = np.vstack([t, m]) if t is not None else m[None]
    return o


def cena_povrchu():
    """Cena chůze podle snímku 5 cm po půl metru: šedá dlažba a štěrk 0,55, stín 1,1, tráva 1,35 (uložená v povrch05.npy)."""
    f = OUT + "povrch05.npy"
    if not os.path.exists(f):
        h, w = int((Z1 - Z0) * 2), int((X1 - X0) * 2)
        o = np.full((h, w), 1.2, np.float16)
        for z in range(int(Z0), int(Z1), 128):
            for x in range(int(X0), int(X1), 128):
                im = orto5(x, z, 2560)
                if not im.any():
                    continue
                im = cv2.resize(im, (256, 256), interpolation=cv2.INTER_AREA).astype(np.int16)
                jas, zelen = im.mean(2), im[..., 1] - (im[..., 0] + im[..., 2]) / 2
                C = np.where((jas > 85) & (zelen < 5) & (im.max(2) - im.min(2) < 38), .55, np.where(jas < 48, 1.1, 1.35))
                j, i = int((z - Z0) * 2), int((x - X0) * 2)
                o[j:j + 256, i:i + 256] = np.where(jas < 2, 1.2, C)[:h - j, :w - i]
        np.save(f, o)
    return np.load(f, mmap_mode="r")


class Teren:
    """Co je na zemi vidět: zpevněný povrch na snímku a výška porostu."""

    def __init__(self):
        f = OUT + "koruny.npy"
        self.C = np.load(f, mmap_mode="r") if os.path.exists(f) else None
        self.P = cena_povrchu()

    def cena(self, o, n, krok):
        """Šedý povrch (dlažba, štěrk) je levný, tráva střední, keře a živý plot drahé."""
        i, j, m = int((o[0] - X0) * 2), int((o[1] - Z0) * 2), int(np.ceil(n * krok * 2))
        v = lambda R: cv2.resize(np.asarray(R[max(j, 0):j + m, max(i, 0):i + m], np.float32), (n, n), interpolation=cv2.INTER_NEAREST)
        C = v(self.P)
        if self.C is not None:
            h = v(self.C)
            C = C + np.where((h > .7) & (h < 3.2), 2.2, np.where(h >= 3.2, .5, 0))
        return C.astype(np.float32)


def okno(c, tr, P, D, pl, br, teren, dosah, krok):
    """Cena průchodu kolem bodu c a maska cílů."""
    n = int(2 * dosah / krok)
    o = c - dosah
    f = lambda q: np.round((np.asarray(q)[:, :2] - o) / krok * 16 - 8).astype(np.int32)
    C = teren.cena(o, n, krok)
    cil = np.zeros((n, n), np.uint8)
    dum = np.zeros((n, n), np.uint8)
    box = shapely.box(*o, *(c + dosah))
    for i in tr.query(box):
        g = P[i]
        kusy = [f(q.coords) for q in (g.exterior, *g.interiors)]
        if D[i] == "dum":
            cv2.fillPoly(dum, kusy, 1, 8, 4)
        elif D[i] in CIL:
            cv2.fillPoly(cil, kusy, 1, 8, 4)
        elif D[i] in ("trat", "zeleznice", "voda"):
            m = np.zeros((n, n), np.uint8)
            cv2.fillPoly(m, kusy, 1, 8, 4)
            C[m > 0] = 60
    C[cv2.dilate(dum, np.ones((3, 3), np.uint8)) > 0] += 2.5   # těsně u zdi neradi
    ploty = np.zeros((n, n), np.uint8)
    for i in pl.query(box):
        cv2.polylines(ploty, [f(shapely.get_coordinates(pl.geometries[i]))], False, 1, 2, 8, 4)
    for i in br.query(box):                              # brána plot otevře
        cv2.polylines(ploty, [f(shapely.get_coordinates(br.geometries[i]))], False, 0, 3, 8, 4)
    C[ploty > 0] = 90
    C[dum > 0] = 1e4
    return C, (cil > 0) & (dum == 0), dum, o


def vyhlad(c, C, o, krok, tol=.3):
    """Napne lomenou čáru: body vypustí, když rovná spojnice nestojí o moc víc než trasa (nevede keřem, plotem ani domem)."""
    def cena(a, b):
        l = np.hypot(*(b - a))
        q = a + (b - a) * np.linspace(0, 1, max(2, int(l / krok)))[:, None]
        k = np.clip(((q - o) / krok).astype(int), 0, len(C) - 1)
        v = C[k[:, 1], k[:, 0]]
        return float(v.mean() * l), float(v.max())
    c = shapely.get_coordinates(LineString(c).simplify(tol))
    s = [cena(p, q)[0] for p, q in zip(c[:-1], c[1:])]
    out, i = [c[0]], 0
    while i < len(c) - 1:
        j = len(c) - 1
        while j > i + 1:
            k, m = cena(c[i], c[j])
            if k <= 1.22 * sum(s[i:j]) + .4 and m < 50:
                break
            j -= 1
        out.append(c[j])
        i = j
    return np.array(out)


def main():
    S = vystup("plochy.pkl")
    S = [s for s in S if not (len(s) > 3 and s[3] == "pristup")]
    P, D = np.array([s[2] for s in S], object), np.array([s[0] for s in S])
    t = STRtree(P)
    pl, kod = cary({61209: "", 61210: "", 61422: "", 81422: ""})
    plot = np.array([int(k) in (61209, 61210) for k, l in zip(kod, pl) if l.length > .2])    # opěrnou zdí branka nevede
    pl = np.array([l for l in pl if l.length > .2], object)
    B = brany_z_mapy()
    br = STRtree([LineString([g["a"], g["b"]]) for g in B])
    tp = STRtree(pl)
    V = json.load(open(W + "vchody.json", encoding="utf-8"))["v"]
    cile = STRtree(P[np.isin(D, CIL)])
    teren, nejde = Teren(), []
    novy, st = [], dict(vchodu=len(V), u_cesty=0, pristup=0, branek=0, nejde=0)
    for v in V:
        p = np.array([v[0], v[1]], float)
        s = np.array([math.sin(v[3]), math.cos(v[3])])
        q = p + s * .9
        if len(cile.query(Point(q), predicate="dwithin", distance=.35)):
            st["u_cesty"] += 1
            continue
        for dosah, krok in ((DOSAH, KROK), (72., .5)):
            if not (X0 + dosah < p[0] < X1 - dosah and Z0 + dosah < p[1] < Z1 - dosah):
                continue
            C, cil, dum, o = okno(q, t, P, D, tp, br, teren, dosah, krok)
            k = tuple(np.clip(((q - o) / krok).astype(int), 0, len(C) - 1)[::-1])
            if dum[k] or not cil.any():
                continue
            m = MCP_Geometric(C, fully_connected=True)
            A, _ = m.find_costs([k])
            A = np.where(cil, A, np.inf)
            e = np.unravel_index(int(np.argmin(A)), A.shape)
            if A[e] * krok < 120:
                break
        else:
            st["nejde"] += 1
            nejde.append((*p.round(1), v[5]))
            continue
        c = np.array(m.traceback(e), float)[:, ::-1] * krok + o + krok / 2
        c = np.vstack([p + s * .05, q, c[1:]])
        c = np.vstack([c[:1], vyhlad(c[1:], C, o, krok) if len(c) > 3 else c[1:]])
        c = np.vstack([c, c[-1] + (c[-1] - c[-2]) / max(np.hypot(*(c[-1] - c[-2])), 1e-6) * .5])
        l = LineString(c)
        novy.append((l, SIRKA))
        st["pristup"] += 1
        for i in tp.query(l, predicate="crosses"):       # branka tam, kde trasa prochází plotem mimo bránu
            if not plot[i]:
                continue
            x = shapely.intersection(pl[i], l)
            for b in shapely.get_parts(x):
                b = np.asarray(b.centroid.coords[0])
                if len(br.query(Point(b), predicate="dwithin", distance=.8)) or any(np.hypot(*((g["a"] + g["b"]) / 2 - b)) < 1. for g in B[-40:]):
                    continue
                u = pl[i].project(Point(b))
                w = np.asarray(pl[i].interpolate(max(0, u - .55)).coords[0]), np.asarray(pl[i].interpolate(min(pl[i].length, u + .55)).coords[0])
                if np.hypot(*(w[1] - w[0])) > .7:
                    B.append(dict(a=w[0], b=w[1], w=float(np.hypot(*(w[1] - w[0]))), zdroj="pristup"))
                    st["branek"] += 1
    # branky podle OSM a tam, kde síť cest prochází plotem
    import geo
    N, _, _ = geo.osm()
    J = json.load(open(OUT + "site0.json", encoding="utf-8"))
    st["osm"] = st["cesta"] = 0

    def prorazit(b, i, sir, zdroj):
        tb = STRtree([LineString([g["a"], g["b"]]) for g in B])
        if not plot[i] or len(tb.query(Point(b), predicate="dwithin", distance=1.6)):
            return
        u = pl[i].project(Point(b))
        w = [np.asarray(pl[i].interpolate(np.clip(u + k * sir / 2, 0, pl[i].length)).coords[0]) for k in (-1, 1)]
        if np.hypot(*(w[1] - w[0])) > .7:
            B.append(dict(a=w[0], b=w[1], w=float(np.hypot(*(w[1] - w[0]))), zdroj=zdroj))
            st[zdroj] += 1
    for x, n, g in N.values():
        if g.get("barrier") in ("gate", "wicket_gate") and X0 + 5 < x < X1 - 5 and Z0 + 5 < -n < Z1 - 5:
            i = tp.query_nearest(Point(x, -n), max_distance=1.5, all_matches=False)
            if len(i):
                prorazit((x, -n), i[0], 1.2 if g["barrier"] == "wicket_gate" or g.get("motor_vehicle") == "no" else 3.2, "osm")
    for e in J["pe"]:
        l = LineString([(x, -n) for x, n in e[3]]) if len(e[3]) > 1 else None
        for i in tp.query(l, predicate="crosses") if l is not None else ():
            for b in shapely.get_parts(shapely.intersection(pl[i], l)):
                prorazit(b.centroid.coords[0], i, 3.4 if e[2] == 2 else 1.4, "cesta")
    # otevřená je brána, kterou vede síť chodců nebo aut
    E = [LineString([(x, -n) for x, n in e[3]]) for e in J["pe"] if len(e[3]) > 1] + [LineString([(x, -n) for x, n, *_ in e[7]]) for e in J["edges"] if not e[10]]
    te = STRtree(E)
    for g in B:
        g["otevreno"] = bool(len(te.query(LineString([g["a"], g["b"]]).buffer(.2), predicate="intersects")))
    uloz("brany.pkl", B)
    # nové chodníčky do mozaiky ploch: jen tam, kde je dnes tráva, zahrada nebo hlína
    if novy:
        N_ = shapely.union_all([l.buffer(w / 2, cap_style="flat", join_style="mitre", mitre_limit=2) for l, w in novy], grid_size=.01)
        N_ = shapely.get_parts(N_)
        tn = STRtree(N_)
        out, pridano = [], []
        for s in S:
            j = tn.query(s[2], predicate="intersects")
            if not len(j) or s[0] in ("dum", "stavba", "trat", "zeleznice", "voda", *CIL):
                out.append(s)
                continue
            u = shapely.union_all(N_[j])
            for g in shapely.get_parts(shapely.difference(s[2], u, grid_size=.01)):
                if g.geom_type == "Polygon" and g.area > .02:
                    out.append((s[0], s[1], g, *s[3:]))
            for g in shapely.get_parts(shapely.intersection(s[2], u, grid_size=.01)):
                if g.geom_type == "Polygon" and g.area > .02:
                    pridano.append(g)
        for g in shapely.get_parts(shapely.union_all(pridano, grid_size=.01)):
            if g.geom_type == "Polygon":
                out.append(("zpevnena", 1001, g))
        print("chodníčky", len(novy), "m² %.0f" % sum(g.area for g in pridano), "ploch", len(S), "→", len(out))
        uloz("plochy.pkl", out)
    print(st, "bran celkem", len(B), "otevřených", sum(g["otevreno"] for g in B), "branek do 1,6 m", sum(g["w"] < 1.6 for g in B))
    print("bez přístupu:", nejde[:12])


if __name__ == "__main__":
    main()
