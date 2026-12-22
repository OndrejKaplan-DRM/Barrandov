"""Spis uzlu: jeden list se vším, co je o víceúrovňovém místě známo, pro posouzení očima (člověkem nebo AI).

python3 spis.py most:1000163 [výstup.jpg]      jeden uzel
python3 spis.py prehled výstup.jpg id id …      víc uzlů pod sebou, každý jako řádek
python3 spis.py vse [druh]                      všechny uzly z uzly.json
"""
import json
import math
import sys

import cv2
import numpy as np
import shapely

from zdroje import MOSTNI, PILIR, PODCHODNA, PORTAL, PRUCHOD, SCHODY, SKRYTE, SLOUP, UZLY, Zdroje, nacti_obraz, uroven

BARVY = {"trava": (120, 190, 120), "les": (90, 150, 90), "vozovka": (150, 150, 150), "chodnik": (150, 205, 250), "parkoviste": (205, 170, 140), "trat": (205, 140, 205),
         "zpevnena": (160, 225, 235), "dum": (130, 130, 215), "stavba": (140, 140, 190), "hriste": (210, 210, 130), "voda": (240, 180, 110), "pole": (150, 210, 210), "zeleznice": (150, 150, 120),
         "schody": (60, 200, 255), "svah": (120, 175, 200), "opera": (90, 90, 120)}
KRES = {"vozovka": (90, 90, 90), "chodnik": (0, 130, 255), "podzemni": (180, 0, 180)}


class Platno:
    """Mapový výřez se středem (x, z) a poloviční šířkou h metrů."""

    def __init__(self, x, z, h, px=620, podklad=None):
        self.x, self.z, self.h, self.px, self.s = x, z, h, px, px / (2 * h)
        self.im = podklad.copy() if podklad is not None else np.full((px, px, 3), 245, np.uint8)

    def b(self, q):
        q = np.asarray(q, float)
        return np.round((q - (self.x - self.h, self.z - self.h)) * self.s * 16).astype(np.int32)

    def plocha(self, g, barva, kryti=1., obrys=None):
        for p in shapely.get_parts(g):
            if p.geom_type != "Polygon":
                continue
            r = [self.b(p.exterior.coords)] + [self.b(i.coords) for i in p.interiors]
            if kryti < 1:
                o = self.im.copy()
                cv2.fillPoly(o, r, barva, cv2.LINE_AA, 4)
                self.im = cv2.addWeighted(o, kryti, self.im, 1 - kryti, 0)
            else:
                cv2.fillPoly(self.im, r, barva, cv2.LINE_AA, 4)
            if obrys:
                cv2.polylines(self.im, r, True, obrys, 1, cv2.LINE_AA, 4)

    def cara(self, g, barva, w=1):
        for p in shapely.get_parts(g):
            if p.geom_type == "Polygon":
                p = p.exterior
            if p.geom_type in ("LineString", "LinearRing"):
                cv2.polylines(self.im, [self.b(p.coords)], False, barva, w, cv2.LINE_AA, 4)

    def bod(self, x, z, barva, r=3):
        cv2.circle(self.im, tuple(int(v) for v in self.b((x, z))), r * 16, barva, -1, cv2.LINE_AA, 4)

    def text(self, x, z, s, barva=(0, 0, 0), v=.4):
        p = tuple(int(q) // 16 for q in self.b((x, z)))
        cv2.putText(self.im, s, p, 0, v, (255, 255, 255), 3, cv2.LINE_AA)
        cv2.putText(self.im, s, p, 0, v, barva, 1, cv2.LINE_AA)

    def nadpis(self, s):
        cv2.rectangle(self.im, (0, 0), (self.px, 20), (40, 40, 40), -1)
        cv2.putText(self.im, s, (5, 14), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
        m = 10 if self.h > 14 else 2
        cv2.line(self.im, (10, self.px - 10), (10 + int(m * self.s), self.px - 10), (0, 0, 0), 3)
        cv2.putText(self.im, "%d m" % m, (12, self.px - 15), 0, .4, (0, 0, 0), 1, cv2.LINE_AA)
        return self.im


def bez_hacku(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


def mapa(Z, x, z, h, px, obrys):
    p = Platno(x, z, h, px)
    S, t = Z.plochy
    R = shapely.box(x - h, z - h, x + h, z + h)
    for i in t.query(R, predicate="intersects"):
        p.plocha(S[i][2], BARVY.get(S[i][0], (200, 200, 200)))
    for k, L in Z.linie.items():
        if k in (21900, 31800, 60407, 61209, 61210, 61422, 61530, 71422, 71425, 71800, 81800, 81422, 71210, 61423):
            for i in Z.stromy_linii[k].query(R, predicate="intersects"):
                p.cara(L[i], (120, 120, 120) if k not in (60407, 60408) else (0, 90, 160))
    for k, l in Z.cary(R, SKRYTE):
        p.cara(l, {71810: (0, 0, 255), 81810: (0, 120, 255), 60409: (0, 160, 0), 60410: (0, 160, 0), 71430: (200, 0, 120), 76430: (180, 0, 180), 71850: (180, 0, 180)}.get(k, (255, 90, 0)), 2)
    for k, l in Z.cary(R, {PRUCHOD}):
        p.cara(l, (255, 0, 255), 2)
    for k, l in Z.cary(R, PORTAL):
        p.cara(l, (0, 0, 0), 3)
    p.cara(obrys, (0, 200, 255), 2)
    for l, a in Z.cesty(R):
        u = uroven(a)
        b = (255, 60, 60) if u > 0 else (200, 0, 200) if u < 0 else (40, 140, 40)
        p.cara(shapely.intersection(l, R), b, 1)
    for b in Z.znacky(R, SLOUP):
        p.bod(b[0], b[1], (0, 0, 0), 3)
    for b in Z.znacky(R, PILIR):
        p.bod(b[0], b[1], (90, 0, 90), 4)
    for b in Z.znacky(R, PODCHODNA):
        p.bod(b[0], b[1], (255, 0, 255), 4)
    return p


def vysky(Z, x, z, h, px, obrys):
    n = int(2 * h * 2)
    g = (np.arange(n) + .5) / 2 - h
    X, Y = np.meshgrid(x + g, z + g)
    H = Z.vyska(X, Y)
    P = Z.vyska(X, Y, True)
    gy, gx = np.gradient(H, .5)
    s = np.clip(.62 - gx * .5 - gy * .35, 0, 1)
    im = np.dstack([s * 235, s * 240, s * 245]).astype(np.uint8)
    im[P - H > 2] = (im[P - H > 2] * .75 + np.array([60, 60, 20])).astype(np.uint8)
    im = cv2.resize(im, (px, px), interpolation=cv2.INTER_LINEAR)
    p = Platno(x, z, h, px, im)
    Hb = cv2.resize(cv2.GaussianBlur(H.astype(np.float32), (0, 0), 1), (px, px), interpolation=cv2.INTER_CUBIC)
    a, b = math.floor(H.min()), math.ceil(H.max())
    k = 1. if b - a > 7 else .5
    for v in np.arange(a, b, k):
        c, _ = cv2.findContours((Hb > v).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        c = [q for q in c if len(q) > 30]
        cv2.drawContours(p.im, c, -1, (30, 60, 150) if abs(v - round(v)) < .01 else (120, 150, 220), 1, cv2.LINE_AA)
        if c and abs(v - round(v)) < .01:
            q = max(c, key=len)
            for w in (len(q) // 3, 2 * len(q) // 3):
                u = q[w][0]
                if 25 < u[0] < px - 40 and 25 < u[1] < px - 15:
                    cv2.putText(p.im, "%d" % v, tuple(int(e) for e in u), 0, .38, (0, 0, 160), 1, cv2.LINE_AA)
    p.cara(obrys, (0, 160, 255), 2)
    return p


def hlavni_smer(g):
    c = np.array(shapely.minimum_rotated_rectangle(g).exterior.coords)
    a, b = c[1] - c[0], c[2] - c[1]
    e = a if np.linalg.norm(a) > np.linalg.norm(b) else b
    return e / max(np.linalg.norm(e), 1e-9), max(np.linalg.norm(a), np.linalg.norm(b)), min(np.linalg.norm(a), np.linalg.norm(b))


def rez(Z, a, b, px, py, vrstvy, nadpis):
    """Svislý řez z bodu a do b: terén, povrch, případně vodorovné vrstvy [(barva, [(x, z, y0, y1)])]."""
    im = np.full((py, px, 3), 250, np.uint8)
    L = float(np.linalg.norm(b - a))
    t = np.linspace(0, 1, 260)
    q = a + (b - a) * t[:, None]
    H, P = Z.vyska(q[:, 0], q[:, 1]), Z.vyska(q[:, 0], q[:, 1], True)
    W = [(c, f(q)) for c, f in vrstvy]
    vs = np.concatenate([H] + [w[np.isfinite(w)] for _, u in W for w in u] or [H])
    y0, y1 = vs.min() - 1, max(vs.max() + 2, min(P.max(), vs.max() + 6))
    sx, sy = (px - 50) / L, (py - 40) / (y1 - y0)
    B = lambda i, y: (int(40 + t[i] * L * sx), int(py - 12 - (y - y0) * sy))
    for v in range(math.ceil(y0), math.floor(y1) + 1):
        w = B(0, v)[1]
        cv2.line(im, (38, w), (px, w), (225, 225, 225) if v % 5 else (190, 190, 190), 1)
        if (y1 - y0) < 16 or v % 5 == 0:
            cv2.putText(im, str(v), (6, w + 4), 0, .36, (90, 90, 90), 1, cv2.LINE_AA)
    for m in range(0, int(L) + 1, 5):
        w = int(40 + m * sx)
        cv2.line(im, (w, py - 12), (w, py - 6), (0, 0, 0), 1)
        if m % 10 == 0:
            cv2.putText(im, str(m), (w + 2, py - 2), 0, .33, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.polylines(im, [np.array([B(i, min(P[i], y1)) for i in range(len(t))])], False, (150, 190, 120), 1, cv2.LINE_AA)
    cv2.polylines(im, [np.array([B(i, H[i]) for i in range(len(t))])], False, (30, 80, 160), 2, cv2.LINE_AA)
    for c, u in W:
        for w in u:
            for i in range(len(t) - 1):
                if np.isfinite(w[i]) and np.isfinite(w[i + 1]):
                    cv2.line(im, B(i, w[i]), B(i + 1, w[i + 1]), c, 2, cv2.LINE_AA)
    cv2.rectangle(im, (0, 0), (px, 20), (40, 40, 40), -1)
    cv2.putText(im, nadpis, (5, 14), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    return im


def vyska_plochy(kusy):
    """Funkce (n, 2) → výška nejbližší vodorovné plochy modelu nad bodem (nan mimo)."""
    R = []
    for r, g in kusy:
        A = np.c_[r[:, [0, 2]] - r[0, [0, 2]], np.ones(len(r))]
        k, *_ = np.linalg.lstsq(A, r[:, 1], rcond=None)
        R.append((g, r[0, [0, 2]], k))

    def f(q):
        o = []
        for g, p0, k in R:
            m = shapely.contains_xy(g, q[:, 0], q[:, 1])
            if m.any():
                o.append(np.where(m, (q - p0) @ k[:2] + k[2], np.nan))
        return o
    return f


def snimky(Z, u, w, n=3):
    o = []
    for v in Z.snimky(u["x"], u["z"], n, 5, max(45, u.get("h", 20) * 2)):
        a = nacti_obraz(v[1], "hd" if w > 700 else "sd")
        if a is None:
            continue
        h = int(w * .75)
        s = max(w / a.shape[1], h / a.shape[0])
        a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)[:h, :w]
        a = cv2.copyMakeBorder(a, 0, h - a.shape[0], 0, w - a.shape[1], cv2.BORDER_CONSTANT)
        t = "z [%.0f, %.0f] na azimut %.0f, %.0f m, %s" % (v[1][1], -v[1][2], v[1][3], v[2], v[1][5][:10])
        cv2.putText(a, t, (6, 16), 0, .45, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(a, t, (6, 16), 0, .45, (255, 255, 255), 1, cv2.LINE_AA)
        o.append((a, v))
    return o


def list_uzlu(Z, u, out, navrh=None, px=620, foto=3):
    """Složí list: ortofoto, technická mapa, výšky, řezy, návrh a uliční snímky."""
    g = shapely.from_wkt(u["obrys"])
    x, z, h = u["x"], u["z"], u["h"]
    A = Platno(x, z, h, px, Z.orto(x, z, h, px))
    A.cara(g, (0, 220, 255), 1)
    F = snimky(Z, u, px, foto)
    M = mapa(Z, x, z, h, px, g)
    for i, (_, v) in enumerate(F):
        for p in (A, M):
            p.bod(v[1][1], -v[1][2], (0, 0, 255), 4)
            az = math.radians(v[1][3])
            p.cara(shapely.LineString([(v[1][1], -v[1][2]), (v[1][1] + math.sin(az) * 6, -v[1][2] - math.cos(az) * 6)]), (0, 0, 255), 2)
            p.text(v[1][1] + 1, -v[1][2], "F%d" % (i + 1), (0, 0, 200))
    e, l, w = hlavni_smer(g)
    c = np.array([x, z])
    n = np.array([-e[1], e[0]])
    vr = [((0, 140, 255), vyska_plochy(Z.mosty[u["id_mostu"]]["ruz"]))] if u.get("id_mostu") else []
    if navrh and navrh.get("rezy"):
        vr += navrh["rezy"]
    rl, rq = max(l * .5 + 12, h * .6), max(w * .5 + 14, 18)
    R = np.vstack([rez(Z, c - e * rl, c + e * rl, px, px // 2, vr, "rez podel (modra teren, zelena povrch, oranzova model)"),
                   rez(Z, c - n * rq, c + n * rq, px, px - px // 2, vr, "rez napric")])
    I = [A.nadpis("ortofoto  %s  [%.0f, %.0f]" % (bez_hacku(u["id"]), x, z)), M.nadpis("technicka mapa: cervena/oranz. skryta hrana, zelena osm 0, modra most, fial. tunel"),
         vysky(Z, x, z, h, px, g).nadpis("teren DMR (vrstevnice), tmave povrch o 2 m vys"), R]
    if navrh:
        p = Platno(x, z, h, px)
        for t, q in navrh["okoli"]:
            p.plocha(q, tuple(int(150 + v * .4) for v in BARVY.get(t, (200, 200, 200))))
        for t, q in navrh["plochy"]:
            p.plocha(q, BARVY.get(t, (200, 200, 200)), 1, (0, 0, 0))
        for s in navrh.get("schody", []):
            p.plocha(shapely.Polygon(s["obrys"]), BARVY["schody"], 1, (0, 0, 200))
        p.cara(g, (0, 200, 255), 2)
        I.append(p.nadpis("navrh povrchu pod uzlem"))
    I += [a if a.shape[0] == px else cv2.copyMakeBorder(a, 0, px - a.shape[0], 0, 0, cv2.BORDER_CONSTANT) for a, _ in F]
    while len(I) % 4:
        I.append(np.full((px, px, 3), 30, np.uint8))
    cv2.imwrite(out, np.vstack([np.hstack(I[i:i + 4]) for i in range(0, len(I), 4)]), [1, 88])
    return out


def rada(Z, u, px=420, foto=2, hmax=34.):
    """Jeden uzel jako řádek dlaždic: ortofoto, technická mapa, výšky, řezy a uliční snímky."""
    g = shapely.from_wkt(u["obrys"])
    x, z, h = u["x"], u["z"], min(u["h"], hmax)
    p = Platno(x, z, h, px, Z.orto(x, z, h, px))
    p.cara(g, (0, 220, 255), 1)
    M = mapa(Z, x, z, h, px, g)
    F = snimky(Z, u, px, foto)
    for i, (_, v) in enumerate(F):
        az = math.radians(v[1][3])
        for q in (p, M):
            q.bod(v[1][1], -v[1][2], (0, 0, 255), 4)
            q.cara(shapely.LineString([(v[1][1], -v[1][2]), (v[1][1] + math.sin(az) * 6, -v[1][2] - math.cos(az) * 6)]), (0, 0, 255), 2)
    e, l, w = hlavni_smer(g)
    if u.get("osa"):
        e = np.array(u["osa"])
    c, n = np.array([x, z]), np.array([-e[1], e[0]])
    vr = [((0, 140, 255), vyska_plochy(Z.mosty[u["id_mostu"]]["ruz"]))] if u.get("id_mostu") else []
    rl, rq = min(l * .5 + 10, h * 1.3), min(max(w * .5 + 10, 14), h * 1.3)
    R = np.vstack([rez(Z, c - e * rl, c + e * rl, px, px // 2, vr, "rez podel"), rez(Z, c - n * rq, c + n * rq, px, px - px // 2, vr, "rez napric")])
    I = [p.nadpis("%s [%.0f,%.0f] %s" % (u["id"], x, z, bez_hacku(u.get("jmeno", ""))[:26])), M.nadpis("technicka mapa"), vysky(Z, x, z, h, px, g).nadpis("teren"), R]
    I += [cv2.copyMakeBorder(a, 0, px - a.shape[0], 0, 0, cv2.BORDER_CONSTANT) if a.shape[0] < px else a for a, _ in F]
    while len(I) < 4 + foto:
        I.append(np.full((px, px, 3), 30, np.uint8))
    return np.hstack(I)


def prehled(Z, U, out, px=420, foto=2, hmax=34.):
    cv2.imwrite(out, np.vstack([rada(Z, u, px, foto, hmax) for u in U]), [1, 86])
    return out


if __name__ == "__main__":
    Z = Zdroje()
    U = {u["id"]: u for u in json.load(open(UZLY + "uzly.json", encoding="utf-8"))}
    if sys.argv[1] == "prehled":                          # prehled výstup.jpg id id …
        print(prehled(Z, [U[k] for k in sys.argv[3:]], sys.argv[2]))
    elif sys.argv[1] == "vse":
        for u in U.values():
            if len(sys.argv) < 3 or u["druh"] == sys.argv[2]:
                print(list_uzlu(Z, u, UZLY + u["id"].replace(":", "_") + ".jpg"))
    else:
        print(list_uzlu(Z, U[sys.argv[1]], sys.argv[2] if len(sys.argv) > 2 else UZLY + sys.argv[1].replace(":", "_") + ".jpg"))
