"""Drobné stavby, u kterých pohled shora neříká, jak vypadají zepředu: garáže, trafostanice, technické domky, kůlny,
výdejní boxy, přístřešky, čerpací stanice a stání na vozíky.

Druh dává RÚIAN a OpenStreetMap, čelo se pozná podle toho, kam stavba vede (vozovka, parkoviště, chodník). Vrata a dveře mají
rozměry běžných výrobků; vše bez značek a nápisů.
"""
import json

import numpy as np
import shapely
from shapely import STRtree

import strisky
from spolecne import OUT, T, X0, X1, Z0, Z1, nacti, rucni_fasady, scena, uloz, vystup

YO = .12
VRATA = [(96, 64, 44), (58, 88, 66), (124, 128, 130), (204, 203, 197), (56, 74, 104), (112, 44, 36), (150, 142, 124)]
SKORE = {"vozovka": 3., "parkoviste": 3.2, "zpevnena": 2.2, "chodnik": 1.6, "stavba": .8, "trava": .1, "les": -1., "dum": -9., "voda": -9.}
GARAZ, TECHNIKA, JINA = 18, 16, 19


def nahoda(x, z, k=0):
    v = np.sin(x * 12.9898 + z * 78.233 + k * 37.719) * 43758.5453
    return float(v - np.floor(v))


class Drobne:
    def __init__(self, S):
        self.S, self.G = S, S.G
        self.tr = np.load(OUT + "trida.npy", mmap_mode="r")
        self.sk = np.zeros(256)
        for k, v in SKORE.items():
            self.sk[T[k] + 1] = v
        I = vystup("budovy.pkl")["info"]
        self.w = [w for w in I if w["sir"] > 1.2]
        ex, n = np.array([w["ex"] for w in self.w]), np.array([w["n"] for w in self.w])
        a = ex * np.array([w["u0"] for w in self.w])[:, None] + n * np.array([w["d"] for w in self.w])[:, None]
        self.a, self.ex, self.n = a, ex, n
        b = a + ex * np.array([w["sir"] for w in self.w])[:, None]
        self.t = STRtree(shapely.linestrings(np.stack([a, b], 1)))
        self.uzly = json.load(open(OUT + "uzly/uzly.json", encoding="utf-8"))
        self.vr = {}                                     # (dům, levý kraj, vzdálenost stěny): vrata a dveře

    def zem(self, x, z):
        return float(self.S.zem(np.array([x], float), np.array([z], float))[0]) + YO

    def skore(self, p, n):
        """Jak moc vede od stěny p ven směrem n něco pojízdného nebo pochozího."""
        s = 0.
        for o, v in ((.9, 1.), (2., 1.2), (3.5, 1.), (5.5, .6)):
            x, z = p + n * o
            i, j = int((x - X0) * 2), int((z - Z0) * 2)
            if 0 <= i < self.tr.shape[1] and 0 <= j < self.tr.shape[0]:
                s += v * self.sk[self.tr[j, i]]
        return s

    def celo(self, g, nejmin=2.2):
        """Přední hrana půdorysu a stěna domu, na které leží: (levý kraj, směr, normála ven, délka, výška horní hrany)."""
        c = shapely.get_coordinates(shapely.simplify(g.exterior, .25))
        nej = None
        for a, b in zip(c[:-1], c[1:]):
            L = float(np.hypot(*(b - a)))
            if L < nejmin:
                continue
            d = (b - a) / L
            n = np.array([d[1], -d[0]])
            if g.contains(shapely.Point((a + b) / 2 + n * .15)):
                n = -n
            s = np.mean([self.skore(a + d * L * u, n) for u in (.25, .5, .75)])
            if nej is None or s > nej[0]:
                nej = (s, a, b, d, n, L)
        if nej is None or nej[0] < .15:
            return None
        s, a, b, d, n, L = nej
        m = (a + b) / 2
        best = None
        for i in self.t.query(shapely.Point(m), predicate="dwithin", distance=1.1):
            if self.n[i] @ n < .985:
                continue
            o = (self.a[i] - m) @ self.n[i]
            u = [(q - self.a[i]) @ self.ex[i] for q in (a, b)]
            u0, u1 = max(min(u), .06), min(max(u), self.w[i]["sir"] - .06)
            if u1 - u0 > .7 * L and (best is None or abs(o) < best[0]):
                best = (abs(o), i, u0, u1)
        if best is None:
            return None
        _, i, u0, u1 = best
        return self.a[i] + self.ex[i] * u0, self.ex[i], self.n[i], u1 - u0, self.w[i]["y1"], (i, u0)

    def bez_okna(self, kde, u, w, y):
        """Místo ve stěně, kde stojí vrata: příští výpočet domů tam okno nedá."""
        i, u0 = kde
        q = self.w[i]
        self.vr.setdefault((q["b"], round(q["u0"], 1), round(q["d"], 1)), []).append((round(u0 + u, 2), round(w / 2 + .12, 2), round(q["y1"] - y - .15, 2)))

    # --- díly na stěnu: souřadnice u podél stěny zleva doprava při pohledu zvenku, o ven, y ---
    def ramec(self, p, ex, n):
        return lambda u, o, y: np.array([p[0] + ex[0] * u + n[0] * o, y, p[1] + ex[1] * u + n[1] * o])

    def deska(self, A, u0, u1, y0, y1, o, barva, druh="hladka"):
        self.G.b(barva, druh).ctyr(A(u0, o, y0), A(u1, o, y0), A(u1, o, y1), A(u0, o, y1))

    def ram(self, A, u0, u1, y0, y1, o, barva, s=.06):
        for a, b, c, d in ((u0 - s, u0, y0, y1 + s), (u1, u1 + s, y0, y1 + s), (u0, u1, y1, y1 + s)):
            self.deska(A, a, b, c, d, o, barva, "kov")

    def vrata(self, A, u, y, w, h, k):
        """Garážová vrata šířky w se středem u: výklopná s prolisy, dvoukřídlá plechová, dřevěná."""
        b = VRATA[int(k * 6.99)]
        typ = int((k * 31.7) % 1 * 3)
        self.ram(A, u - w / 2, u + w / 2, y, y + h, .035, tuple(int(c * .55) for c in b))
        if typ == 0:
            self.deska(A, u - w / 2, u + w / 2, y + .02, y + h, .022, b, "trapez")
        elif typ == 1:
            for s in (-1, 1):
                self.deska(A, *sorted((u + s * .012, u + s * w / 2)), y + .03, y + h, .022, b, "kov")
            self.deska(A, u + .05, u + .09, y + .95, y + 1.12, .05, (30, 30, 32), "kov")
        else:
            self.deska(A, u - w / 2, u + w / 2, y + .02, y + h, .022, (112, 78, 50) if b[0] > 90 else b, "drevo")
        self.deska(A, u - w / 2 + .02, u + w / 2 - .02, y - .02, y + .03, .03, (40, 40, 42), "kov")

    def dvere(self, A, u, y, w, h, barva, dvoje=False):
        self.ram(A, u - w / 2, u + w / 2, y, y + h, .035, tuple(int(c * .6) for c in barva), .05)
        for s in ((-1, 1) if dvoje else (0,)):
            a, b = (u - w / 2, u + w / 2) if not dvoje else sorted((u + s * .01, u + s * w / 2))
            self.deska(A, a, b, y + .02, y + h, .022, barva, "kov")
        self.deska(A, u + (.04 if dvoje else w / 2 - .16), u + (.08 if dvoje else w / 2 - .10), y + .98, y + 1.10, .055, (190, 192, 194), "kov")

    def zaluzie(self, A, u, y, w, h, barva=(120, 124, 124)):
        self.ram(A, u - w / 2, u + w / 2, y, y + h, .04, barva, .04)
        self.deska(A, u - w / 2, u + w / 2, y, y + h, .012, (26, 27, 28))
        for i in range(int(h / .085)):
            self.deska(A, u - w / 2, u + w / 2, y + .02 + i * .085, y + .07 + i * .085, .03, barva, "kov")

    def okenko(self, A, u, y, w, h):
        self.ram(A, u - w / 2, u + w / 2, y, y + h, .03, (206, 206, 200), .05)
        self.deska(A, u - w / 2 - .05, u + w / 2 + .05, y - .06, y, .05, (206, 206, 200))
        self.deska(A, u - w / 2, u + w / 2, y, y + h, .015, (32, 38, 42))

    def domky(self):
        """Garáže, trafostanice, technické domky a kůlny podle RÚIAN."""
        trafo = STRtree([shapely.from_wkt(u["obrys"]).centroid for u in self.uzly if u["druh"] == "trafo"])
        n = dict(garaz=0, technika=0, kulna=0, bez=0)
        for r in nacti("ruian_objekty.pkl"):
            kod = r["attributes"]["zpusobvyuzitikod"]
            if kod not in (GARAZ, TECHNIKA, JINA) or not r.get("geometry", {}).get("rings"):
                continue
            q = scena(np.array(r["geometry"]["rings"][0])[:, :2])
            if not (X0 + 4 < q[:, 0].min() and q[:, 0].max() < X1 - 4 and Z0 + 4 < q[:, 1].min() and q[:, 1].max() < Z1 - 4):
                continue
            g = shapely.Polygon(q).buffer(0)
            if g.geom_type != "Polygon" or not 4 < g.area < (260 if kod == GARAZ else 110):
                continue
            jt = kod != GARAZ and (kod == TECHNIKA or len(trafo.query(g.buffer(2.5), predicate="intersects")) > 0)
            c = self.celo(g, 2.2 if kod == GARAZ else 1.4)
            if c is None:
                n["bez"] += 1
                continue
            p, ex, nn, L, y1, kde = c
            m = p + ex * L / 2 + nn * .8
            y = self.zem(*m)
            v = y1 - y
            if v < 1.9:
                n["bez"] += 1
                continue
            A = self.ramec(p, ex, nn)
            k = nahoda(round(m[0] / 9), round(m[1] / 9))
            with self.S.zblizka():
                if kod == GARAZ:
                    h = min(2.12, v - .22)
                    i = max(1, int((L - .2) // 2.85))
                    w = min(2.5, L / i - .32)
                    for j in range(i):
                        self.vrata(A, L * (j + .5) / i, y, w, h, nahoda(m[0], m[1], j) if nahoda(m[0], m[1], 7) < .45 else k)
                        self.bez_okna(kde, L * (j + .5) / i, w, y + h)
                    n["garaz"] += 1
                elif jt:
                    b = [(104, 112, 108), (72, 92, 78), (128, 130, 128), (150, 146, 134)][int(k * 3.99)]
                    h, u = min(2.08, v - .2), L * .5 if L < 3.4 else L * .34
                    self.dvere(A, u, y, min(1.5, L - .5), h, b, dvoje=True)
                    self.bez_okna(kde, L / 2, L, y + v)
                    if h > 1.8:                          # výstražná tabulka
                        self.deska(A, u - .42, u - .20, y + 1.45, y + 1.65, .045, (232, 196, 40))
                    if L > 3.4:
                        self.zaluzie(A, L * .74, y + .55, min(1.1, L * .3), min(.9, v - 1.1))
                    W = float(((p - shapely.get_coordinates(g.exterior)) @ nn).max())
                    if L > 1.8 and W > 1.2 and g.area > .85 * L * W:       # větrání i na zadní stěně
                        z = p + ex * L - nn * W
                        yz, B = self.zem(*(z - ex * L / 2 - nn * .8)), self.ramec(z, -ex, -nn)
                        if y1 - yz > 1.7:
                            for f in ((.5,) if L < 3 else (.27, .73)):
                                self.zaluzie(B, L * f, yz + (y1 - yz) * .45, min(1., L * .34), min(.62, (y1 - yz) * .28))
                    n["technika"] += 1
                else:
                    h = min(1.96, v - .2)
                    self.dvere(A, L * .5 if L < 2.4 else L * .32, y, .88, h, [(104, 74, 50), (88, 92, 86), (70, 84, 96)][int(k * 2.99)])
                    self.bez_okna(kde, L / 2, L, y + v)
                    if L > 2.9 and v > 2.1:
                        self.okenko(A, L * .72, y + 1.15, .75, .6)
                    n["kulna"] += 1
        print("drobné stavby", n)

    def haly(self):
        """Haly dostanou sekční vrata a dveře na stěně k příjezdu, obchody prosklený vchod se stříškou (stěny samy jsou bez oken)."""
        n = dict(hala=0, market=0)
        for k, (druh, odecet, g) in vystup("druhy_fasad.pkl").items():
            if odecet or druh not in n or g.area < 180 or g.geom_type != "Polygon":
                continue
            c = self.celo(g, 7.)
            if c is None:
                continue
            p, ex, nn, L, y1, kde = c
            A = self.ramec(p, ex, nn)
            y = self.zem(*(p + ex * L / 2 + nn * 1.2))
            v = y1 - y
            if v < 3.2:
                continue
            r = nahoda(round(p[0]), round(p[1]), 3)
            with self.S.zblizka():
                if druh == "hala":
                    m, w, h = max(1, min(4, int(L // 13))), 3.4 + round(r * 2) * .4, min(4.2, v - .9)
                    for j in range(m):
                        u = L * (j + .5) / m
                        yu = self.zem(*(p + ex * u + nn * 1.2))
                        self.sekcni(A, u, yu, w, min(h, y1 - yu - .5), nahoda(p[0], p[1], 11))
                        self.bez_okna(kde, u, w, yu + h)
                    u = L * .5 / m + w / 2 + 1.1
                    if u < L - .8:
                        self.dvere(A, u, self.zem(*(p + ex * u + nn * 1.2)), .95, 2.1, (92, 98, 102))
                else:
                    w, h = float(np.clip(L * .34, 4.5, 15.)), min(3.3, v - .7)
                    u = L * (.5 if r < .4 else .27 if r < .7 else .73)
                    self.vyloha(A, u, y, w, h, p, ex, nn)
                    self.bez_okna(kde, u, w, y + h)
            n[druh] += 1
        print("vrata hal a vchody obchodů", n)

    def sekcni(self, A, u, y, w, h, k):
        """Sekční vrata: vodorovné lamely, úzká okénka ve třetí, rám a nárazníky."""
        b = [(196, 198, 198), (92, 104, 118), (74, 96, 82), (150, 154, 156)][int(k * 3.99)]
        self.ram(A, u - w / 2, u + w / 2, y, y + h, .05, (70, 74, 78), .09)
        m = max(4, round(h / .55))
        for i in range(m):
            a, c = y + .02 + h * i / m, y + h * (i + 1) / m - .015
            self.deska(A, u - w / 2, u + w / 2, a, c, .03, b, "kov")
            if i == min(2, m - 1):
                for j in range(3):
                    q = u + (j - 1) * w * .3
                    self.deska(A, q - w * .11, q + w * .11, a + .12, c - .12, .036, (30, 36, 42))
        for a, c in ((u - w / 2 - .24, u - w / 2 - .10), (u + w / 2 + .10, u + w / 2 + .24)):
            self.deska(A, a, c, y, y + .9, .06, (196, 164, 36))

    def vyloha(self, A, u, y, w, h, p, ex, nn):
        """Prosklený vchod obchodu: dělené tabule v tmavém rámu, posuvné dveře uprostřed, stříška na táhlech."""
        r, m = (54, 58, 62), max(3, int(round(w / 1.5)) | 1)
        self.deska(A, u - w / 2, u + w / 2, y, y + h, .02, (28, 36, 44))
        for i in range(m + 1):
            q = u - w / 2 + w * i / m
            self.deska(A, q - .035, q + .035, y, y + h, .05, r, "kov")
        for q in (y, y + 2.35, y + h - .07):
            self.deska(A, u - w / 2, u + w / 2, q, q + .07, .055, r, "kov")
        d = w / m
        self.deska(A, u - d * .5 - .05, u + d * .5 + .05, y + 2.32, y + 2.62, .09, (176, 180, 182), "kov")       # kryt pohonu dveří
        self.deska(A, u - .02, u + .02, y + .05, y + 2.3, .06, r, "kov")
        c = p + ex * u + nn * .95
        self.G.b((206, 208, 208), "kov").kvadr([c[0], y + h + .12, c[1]], ex, w + .8, .16, 1.9, dno=True)


    # --- výdejní boxy ---
    def boxy(self):
        dumy = [s[2] for s in vystup("plochy.pkl") if s[0] == "dum"]
        td = STRtree(dumy)
        hot = []
        TON = [((66, 69, 73), (178, 196, 60)), ((222, 222, 218), (186, 38, 44)), ((226, 227, 224), (38, 78, 150)), ((214, 112, 36), (240, 238, 232)), ((236, 208, 48), (60, 62, 66))]
        for u in self.uzly:
            if u["druh"] != "boxy":
                continue
            p = np.array([u["x"], u["z"]])
            if not (X0 + 4 < p[0] < X1 - 4 and Z0 + 4 < p[1] < Z1 - 4):
                continue
            # záda ke zdi, jinak k zeleni; čelem k chodníku
            nej = None
            for i in td.query(shapely.Point(p), predicate="dwithin", distance=7.):
                q = shapely.get_coordinates(shapely.shortest_line(shapely.Point(p), dumy[i].exterior))[1]
                d = np.hypot(*(q - p))
                if nej is None or d < nej[0]:
                    nej = (d, q, p - q if not dumy[i].contains(shapely.Point(p)) else q - p)
            if nej and nej[0] > .05:
                n = nej[2] / np.hypot(*nej[2])
                p = nej[1] + n * .52
            else:
                W = [np.array([np.cos(a), np.sin(a)]) for a in np.arange(16) * np.pi / 8]
                n = max(W, key=lambda e: self.skore(p, e) - self.skore(p, -e))
            ex = np.array([n[1], -n[0]])                 # doprava při pohledu zvenku
            jm = u.get("jmeno", "")
            k = {"Alza": 0, "Zás": 1, "PPL": 2, "Alle": 3}.get(jm[:4] if jm[:4] in ("Alza", "Alle") else jm[:3], 1 if "Direct" in jm else 4)
            w = [2.6, 3.4, 4.2][int(nahoda(*p) * 2.99)]
            for _ in range(8):                           # vedle sebe, ne přes sebe
                z = [h for h in hot if np.hypot(*(h[0] - p)) < (h[1] + w) / 2 + .15 and abs(h[2] @ n) > .8]
                if not z:
                    break
                s = np.sign((p - z[0][0]) @ ex) or 1.
                p = z[0][0] + ex * s * ((z[0][1] + w) / 2 + .2)
            hot.append((p, w, n))
            self.box(p, ex, n, w, *TON[k])
        print("výdejních boxů", len(hot))

    def box(self, p, ex, n, w, telo, pruh):
        G, y = self.G, self.zem(*p)
        H, D = 2.25, .62
        with self.S.zblizka():
            G.b((120, 120, 118), "beton").kvadr([p[0], y - .1, p[1]], ex, w + .16, .18, D + .16)
            G.b(telo, "kov").kvadr([p[0], y + .08, p[1]], ex, w, H, D)
            q = p + n * .10
            G.b(tuple(int(c * .7) for c in telo), "kov").kvadr([q[0], y + .08 + H, q[1]], ex, w + .2, .07, D + .45, dno=True)
            A = self.ramec(p - ex * w / 2 + n * D / 2, ex, n)
            self.deska(A, .02, w - .02, y + H - .12, y + H + .06, .006, pruh, "hladka")
            s = max(2, int(round(w / .46)))
            ob = s // 2                                  # sloupec s obrazovkou
            for i in range(s):
                a, b = w * i / s + .012, w * (i + 1) / s - .012
                if i == ob:
                    self.deska(A, a, b, y + .12, y + H - .15, .008, tuple(int(c * .5) for c in telo), "kov")
                    self.deska(A, a + .06, b - .06, y + 1.22, y + 1.55, .014, (24, 40, 58))
                    continue
                v, j = y + .12, 0
                while v < y + H - .22:
                    h = [.14, .22, .36, .22][int(nahoda(p[0] + i, p[1], j) * 3.99)]
                    h = min(h, y + H - .15 - v)
                    self.deska(A, a, b, v + .008, v + h - .008, .010, tuple(min(255, int(c * 1.10) + 8) for c in telo), "kov")
                    v += h
                    j += 1
        c = [p + ex * a * w / 2 + n * b * D / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
        self.S.prekazka(np.array(c), y - 1, y + H)

    # --- přístřešky a čerpací stanice ---
    def pristresky(self):
        import sys as _s
        from zdroje import SKRYTE, PRUCHOD, Zdroje
        Z = Zdroje()
        S, t = Z.plochy
        fuel = shapely.union_all([g.buffer(25) for g, a in zip(Z.osm["plochy"], Z.osm["p_vl"]) if a.get("amenity") == "fuel"] + [shapely.Point(x, z).buffer(35) for x, z, a in Z.osm["body"] if a.get("amenity") == "fuel"])
        trat = shapely.union_all([s[2] for s in S if s[0] == "trat"]).buffer(9)
        mist, rucni = 0, {i for i, _, _ in rucni_fasady()}
        volne = {"pristresek:%d" % k: d for k, d in strisky.STRISKY.items()}
        for u in self.uzly:
            if u["druh"] != "pristresek" or "OSM" not in u["zdroje"] or u["plocha"] < 30 or u["id"] in rucni:
                continue
            g = shapely.from_wkt(u["obrys"])
            if g.centroid.within(trat) or not (X0 + 30 < g.centroid.x < X1 - 30 and Z0 + 30 < g.centroid.y < Z1 - 30):
                continue                                 # přístřešky stanic tramvaje staví stavby.py
            m = [S[i][2] for i in t.query(g, predicate="intersects") if S[i][0] == "stavba" and S[i][2].intersection(g).area > .4 * min(S[i][2].area, g.area) and S[i][2].area > 20]
            if m and u["id"] not in volne:               # zaměřený obrys má přednost před obkresleným
                g = max(shapely.get_parts(shapely.union_all(m, grid_size=.01)), key=lambda q: q.area)
            dum = [S[i][2] for i in t.query(g, predicate="intersects") if S[i][0] == "dum"]
            if u["id"] not in volne and dum and shapely.union_all(dum).intersection(g).area > .5 * g.area:
                continue
            if volne.get(u["id"]) in ("houpacky", "pergola"):
                getattr(self, volne[u["id"]])(g)
                continue
            b = g.buffer(-.9)
            if b.is_empty:
                continue
            x0, z0, x1, z1 = b.bounds
            X, Y = (a.ravel() for a in np.meshgrid(np.arange(x0, x1, .5), np.arange(z0, z1, .5)))
            i = shapely.contains_xy(b, X, Y)
            if i.sum() < 8:
                continue
            top = float(np.percentile(Z.vyska(X[i], Y[i], True), 60))
            zem = float(np.median(self.S.zem(X[i], Y[i]))) + .02
            if not 2.3 < top - zem < 9:
                continue
            pumpy = volne.get(u["id"]) == "pumpa" or fuel.intersects(g)
            L = [l for _, l in Z.cary(g, set(SKRYTE) | {PRUCHOD})]
            O_ = [q for q in shapely.get_parts(shapely.polygonize([shapely.union_all(L, grid_size=.01)])) if .5 < q.area < 14 and g.contains(q)] if L else []
            if pumpy and not O_:                         # ostrůvky mapa nezná: v řadě podél osy střechy, auta zastavují z obou stran
                O_ = self.ostruvky(g)
            self.strecha(g, zem, top, pumpy, [q for q in O_ if q.area < 14])
            mist += 1
        print("přístřešků", mist)

    @staticmethod
    def ostruvky(g):
        c = np.array(shapely.minimum_rotated_rectangle(g).exterior.coords)
        a, b = c[1] - c[0], c[2] - c[1]
        d, w = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a)
        L, W = np.hypot(*d), np.hypot(*w)
        d, w, s = d / L, w / W, c[:4].mean(0)
        n, r = max(2, int(round(L / 8.5))), max(1, int(round(W / 10.5)))
        o = []
        for i in range(n):
            for j in range(r):
                m = s + d * ((i + .5) / n - .5) * L + w * ((j + .5) / r - .5) * W
                q = shapely.Polygon([m + d * u * 1.6 + w * v * .55 for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).buffer(-.25).buffer(.25, quad_segs=3)
                if g.buffer(-1.).contains(q):
                    o.append(q)
        return o

    def pergola(self, g):
        """Dřevěná pergola se stoly u parkoviště: čtyři bílé rámy, nad nimi latě, v každém ze tří polí stůl a dvě lavice (snímek 5 cm)."""
        G = self.G
        c = np.array(shapely.minimum_rotated_rectangle(g).exterior.coords)
        a, b = c[1] - c[0], c[2] - c[1]
        d, w = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a)
        L, W, s = np.hypot(*d), np.hypot(*w), c[:4].mean(0)
        d, w = d / L, w / W
        y = self.zem(*s) - .12
        B, D = (222, 222, 216), (156, 116, 74)
        for i in range(4):
            m = s + d * (i / 3 - .5) * (L - .3)
            for u in (-1, 1):
                q = m + w * u * (W / 2 - .15)
                G.b(B, "kov").kvadr([q[0], y - .2, q[1]], d, .16, 2.85, .16)
                self.S.prekazka(np.array([q + d * e * .1 + w * f * .1 for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]), y - 1, y + 2.7)
            G.b(B, "kov").kvadr([m[0], y + 2.5, m[1]], w, W, .2, .14, dno=True)
        n = int(L / .55)
        with self.S.zblizka():
            for i in range(n + 1):
                m = s + d * (i / n - .5) * (L - .2)
                G.b(D, "drevo").kvadr([m[0], y + 2.7, m[1]], w, W + .3, .09, .05, dno=True)
            for i in range(3):
                m = s + d * ((i + .5) / 3 - .5) * L
                for u in (-1, 1):
                    q = m + w * u * W * .2
                    G.b(D, "drevo").kvadr([q[0], y + .70, q[1]], w, 1.7, .05, .78, dno=True)
                    for e in (-1, 1):
                        G.b((70, 72, 74), "kov").kvadr([(q + w * e * .6)[0], y, (q + w * e * .6)[1]], d, .06, .70, .06)
                        p = q + d * e * .72
                        G.b(D, "drevo").kvadr([p[0], y + .42, p[1]], w, 1.7, .05, .34, dno=True)
                        for f in (-1, 1):
                            G.b((70, 72, 74), "kov").kvadr([(p + w * f * .6)[0], y, (p + w * f * .6)[1]], d, .06, .42, .3)

    def houpacky(self, g):
        """Park u Kaskád: devět ocelových rámů do oblouku a mezi nimi houpací lavice (snímek 5 cm)."""
        G, s, R = self.G, np.array([-516.4, 1175.]), []
        for i in range(9):
            a = np.radians(211 + 76 * i / 8)
            e = np.array([np.cos(a), np.sin(a)])
            P = []
            for r in (15.9, 19.8):
                q = s + e * r
                P.append([q[0], self.zem(*q) - .1, q[1]])
            t = [(s + e * 17.9)[0], max(P[0][1], P[1][1]) + 2.9, (s + e * 17.9)[1]]
            R.append((e, t))
            G.b((46, 48, 52), "kov").trubka([P[0], [P[0][0] + e[0] * .5, t[1], P[0][2] + e[1] * .5], [P[1][0] - e[0] * .5, t[1], P[1][2] - e[1] * .5], P[1]], .055)
        for (e0, t0), (e1, t1) in zip(R[:-1], R[1:]):
            m, d = (np.array(t0) + t1) / 2, np.array([t1[0] - t0[0], t1[2] - t0[2]])
            L = np.hypot(*d)
            d /= L
            G.b((46, 48, 52), "kov").trubka([t0, t1], .05)
            y = self.zem(m[0], m[2]) + .42
            w = min(1.7, L - .8)
            with self.S.zblizka():
                G.b((150, 104, 62), "drevo").kvadr([m[0], y, m[2]], d, w, .05, .46)
                n = np.array([-d[1], d[0]])
                G.b((150, 104, 62), "drevo").kvadr([m[0] + n[0] * .24, y + .22, m[2] + n[1] * .24], d, w, .32, .04)
                for u in (-1, 1):
                    q = [m[0] + d[0] * u * w / 2, m[2] + d[1] * u * w / 2]
                    G.b((90, 92, 96), "kov").trubka([[q[0], y, q[1]], [q[0], t0[1] / 2 + t1[1] / 2, q[1]]], .012)

    def strecha(self, g, zem, top, pumpy, ostr):
        G = self.G
        tl = .85 if pumpy else .22
        g = shapely.set_precision(g.simplify(.08), .005)
        G.sv = 190
        G.b((214, 214, 210), "plech" if False else "kov").deska(g, top, tl)
        if pumpy:                                        # barevný pás na čele střechy
            G.b((44, 122, 86) if nahoda(*g.centroid.coords[0]) < .5 else (206, 60, 44), "hladka")
            c = shapely.get_coordinates(g.exterior if not g.exterior.is_ccw else shapely.reverse(g.exterior))
            for a, b in zip(c[:-1], c[1:]):
                L = np.hypot(*(b - a))
                if L < .4:
                    continue
                n = np.array([-(b - a)[1], (b - a)[0]]) / L
                n = -n if g.contains(shapely.Point((a + b) / 2 + n * .05)) else n
                a_, b_ = (a, b) if (np.array([n[1], -n[0]]) @ (b - a)) > 0 else (b, a)
                q = lambda p, y: [p[0] + n[0] * .012, y, p[1] + n[1] * .012]
                G.ctyr(q(a_, top - .62), q(b_, top - .62), q(b_, top - .34), q(a_, top - .34))
        G.sv = 255
        R = shapely.minimum_rotated_rectangle(g)
        c = np.array(R.exterior.coords)
        a, b = c[1] - c[0], c[2] - c[1]
        d, w = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a)
        L, W = np.hypot(*d), np.hypot(*w)
        d, w = d / L, w / W
        s = shapely.get_coordinates(R.centroid)[0]
        if ostr:
            sl = [shapely.get_coordinates(q.centroid)[0] for q in ostr]
        else:
            k, r = max(2, int(round((L - 2) / 6)) + 1), (1 if W < 5 else 2)
            sl = [s + d * (i / (k - 1) - .5) * (L - 1.8) + w * (j - (r - 1) / 2) * (W - 1.8 if r > 1 else 0) for i in range(k) for j in range(r)]
        for q in sl:
            if not g.contains(shapely.Point(q)):
                continue
            r = .16 if pumpy else .09
            y = self.zem(*q)
            G.b((226, 226, 222) if pumpy else (96, 100, 104), "kov").kvadr([q[0], y - .3, q[1]], d, r * 2, top - tl - y + .32, r * 2)
            self.S.prekazka(np.array([q - d * r - w * r, q + d * r - w * r, q + d * r + w * r, q - d * r + w * r, q - d * r - w * r]), y - 1, top)
        for q in ostr:                                   # ostrůvky s výdejními stojany
            y = self.zem(*shapely.get_coordinates(q.centroid)[0]) - YO
            G.b((186, 184, 176), "beton").deska(shapely.set_precision(q, .005), y + .16, .3)
            if not pumpy:
                continue
            r = np.array(shapely.minimum_rotated_rectangle(q).exterior.coords)
            e = max((r[1] - r[0], r[2] - r[1]), key=lambda v: np.hypot(*v))
            l = np.hypot(*e)
            e = e / l
            m = shapely.get_coordinates(q.centroid)[0]
            for o in ((-l * .28, l * .28) if l > 2.6 else (0,)):
                p = m + e * o
                with self.S.zblizka():
                    G.b((232, 232, 230), "kov").kvadr([p[0], y + .16, p[1]], e, .82, 1.62, .46)
                    G.b((40, 44, 50), "hladka").kvadr([p[0], y + 1.22, p[1]], e, .66, .34, .48)
                    G.b((44, 122, 86), "hladka").kvadr([p[0], y + 1.78, p[1]], e, .82, .16, .47)
                    for s2 in (-1, 1):
                        f = np.array([-e[1], e[0]]) * s2
                        G.b((24, 24, 26), "hladka").trubka([[p[0] + f[0] * .25 + e[0] * .3, y + 1.3, p[1] + f[1] * .25 + e[1] * .3], [p[0] + f[0] * .36 + e[0] * .34, y + .75, p[1] + f[1] * .36 + e[1] * .34], [p[0] + f[0] * .27 + e[0] * .36, y + 1.0, p[1] + f[1] * .27 + e[1] * .36]], .017, 6)

    # --- stání na nákupní vozíky ---
    def voziky(self):
        G, k = self.G, 0
        for u in self.uzly:
            if u["druh"] != "voziky":
                continue
            g = shapely.from_wkt(u["obrys"])
            c = np.array(shapely.minimum_rotated_rectangle(g).exterior.coords)
            a, b = c[1] - c[0], c[2] - c[1]
            d, w = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a)
            L, W = max(4., np.hypot(*d)), float(np.clip(np.hypot(*w), 1.9, 2.6))
            d, w = d / np.hypot(*d), w / np.hypot(*w)
            s = shapely.get_coordinates(g.centroid)[0]
            y = self.zem(*s)
            q = lambda i, j, h: [s[0] + d[0] * i + w[0] * j, y + h, s[1] + d[1] * i + w[1] * j]
            with self.S.zblizka():
                G.b((150, 154, 156), "kov")
                for i in np.linspace(-L / 2, L / 2, 4):
                    P = [q(i, -W / 2, 0), q(i, -W / 2, 1.75)] + [q(i, W / 2 * np.sin(t), 1.75 + .45 * np.cos(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 9)] + [q(i, W / 2, 1.75), q(i, W / 2, 0)]
                    G.trubka(P, .025, 6)
                for j in (-1, 1):
                    for h in (.35, .8, 1.75):
                        G.trubka([q(-L / 2, j * W / 2, h), q(L / 2, j * W / 2, h)], .02, 6)
                t = np.linspace(-np.pi / 2, np.pi / 2, 9)
                G.b((206, 214, 218), "plexi")
                for t0, t1 in zip(t[:-1], t[1:]):
                    G.ctyr(*(q(i, W / 2 * np.sin(v), 1.76 + .45 * np.cos(v)) for i, v in ((-L / 2, t0), (L / 2, t0), (L / 2, t1), (-L / 2, t1))))
                for j in (-W / 4, W / 4):                # dvě zasunuté řady vozíků
                    for m in range(int((L - 1.2) / .27)):
                        i = -L / 2 + .2 + m * .27
                        self.vozik(q, i, j)
                        k += 1
            for j in (-1, 1):
                p = np.array([q(-L / 2, j * W / 2, 0), q(L / 2, j * W / 2, 0)])[:, [0, 2]]
                self.S.prekazka(p, y - 1, y + 1.8)
        print("vozíků", k)

    def vozik(self, q, i, j):
        G = self.G
        G.b((176, 180, 184), "tahokov")
        w0, w1 = .22, .27
        for s in (-1, 1):
            G.ctyr(q(i + .08, j + s * w0, .52), q(i + .86, j + s * w1, .46), q(i + .92, j + s * w1, 1.0), q(i, j + s * w1, .98))
        G.ctyr(q(i + .08, j - w0, .52), q(i + .86, j - w1, .46), q(i + .86, j + w1, .46), q(i + .08, j + w0, .52))
        G.ctyr(q(i + .08, j - w0, .52), q(i + .08, j + w0, .52), q(i, j + w1, .98), q(i, j - w1, .98))
        G.b((150, 154, 158), "kov").trubka([q(i + .1, j - .2, .12), q(i + .86, j - .24, .16), q(i + .86, j + .24, .16), q(i + .1, j + .2, .12)], .011, 5)
        G.b((190, 40, 38), "hladka").trubka([q(i + .98, j - w1, 1.02), q(i + .98, j + w1, 1.02)], .016, 6)

    def vse(self):
        self.domky()
        self.haly()
        uloz("vrata.pkl", self.vr)
        self.boxy()
        self.pristresky()
        self.voziky()
