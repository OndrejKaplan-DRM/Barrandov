"""Orientační body v ulicích: nápisy nad obchody a službami, billboardy, portály se směrovými tabulemi, stojany čerpacích stanic a malby na štítech.

Místa jsou skutečná (OpenStreetMap, štíty podle leteckých snímků stěn, portály podle uličních fotek). Nápis říká jen druh provozovny (POTRAVINY, LÉKÁRNA)
a obrazy jsou vlastní, beze slov: loga ani reklamy skutečných firem se nepřekreslují. Výstup: objekty.json → „tabule“, kreslí src/tabule.js.
"""
import json
import os
import pickle
import sys

import numpy as np
import shapely
from pyproj import Transformer
from shapely import STRtree

from spolecne import DATA, OUT, vystup

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
KLICE = ("shop", "amenity", "healthcare", "craft", "tourism", "leisure")
# druh provozovny → nápis a barva pozadí (0 bílá, 1 zelená, 2 modrá, 3 červená, 4 žlutá, 5 černá, 6 hnědá)
NAPISY = {
    "convenience": ("POTRAVINY", 0), "supermarket": ("SUPERMARKET", 3), "hairdresser": ("KADEŘNICTVÍ", 5), "beauty": ("KOSMETIKA", 0), "bicycle": ("JÍZDNÍ KOLA", 2),
    "car_repair": ("AUTOSERVIS", 2), "bakery": ("PEKÁRNA", 6), "pastry": ("CUKRÁRNA", 6), "florist": ("KVĚTINY", 1), "wine": ("VINOTÉKA", 6), "pet": ("POTŘEBY PRO ZVÍŘATA", 1),
    "tailor": ("KREJČOVSTVÍ", 0), "variety_store": ("DOMÁCÍ POTŘEBY", 4), "houseware": ("DOMÁCÍ POTŘEBY", 4), "kiosk": ("TISK A TABÁK", 2), "tobacco": ("TISK A TABÁK", 2),
    "shoes": ("OBUV", 0), "shoe_repair": ("OPRAVA OBUVI", 0), "doityourself": ("ŽELEZÁŘSTVÍ", 4), "outdoor": ("SPORT", 2), "sports": ("SPORT", 2), "chemist": ("DROGERIE", 2),
    "laundry": ("PRÁDELNA", 2), "stationery": ("PAPÍRNICTVÍ", 0), "stationary,_home_goods": ("PAPÍRNICTVÍ", 0), "clothes": ("ODĚVY", 0), "optician": ("OPTIKA", 2),
    "interior_decoration": ("BYTOVÉ DOPLŇKY", 0), "gift": ("DÁRKY", 3), "herbalist": ("ZDRAVÁ VÝŽIVA", 1), "health_food": ("ZDRAVÁ VÝŽIVA", 1), "electrical": ("ELEKTRO", 4),
    "electronics": ("ELEKTRO", 4), "farm": ("FARMÁŘSKÉ POTRAVINY", 1), "medical_supply": ("ZDRAVOTNICKÉ POTŘEBY", 1), "car": ("AUTOSALON", 5), "rental": ("PŮJČOVNA", 0),
    "restaurant": ("RESTAURACE", 6), "cafe": ("KAVÁRNA", 6), "pub": ("HOSPODA", 1), "bar": ("BAR", 5), "fast_food": ("OBČERSTVENÍ", 4), "pharmacy": ("LÉKÁRNA", 1),
    "doctors;pharmacy": ("LÉKÁRNA", 1), "doctors": ("ORDINACE", 0), "clinic": ("POLIKLINIKA", 0), "dentist": ("ZUBNÍ ORDINACE", 0), "veterinary": ("VETERINA", 1),
    "bank": ("BANKA", 2), "post_office": ("POŠTA", 4), "police": ("POLICIE", 2), "library": ("KNIHOVNA", 0), "kindergarten": ("MATEŘSKÁ ŠKOLA", 4), "school": ("ZÁKLADNÍ ŠKOLA", 0),
    "ice_cream": ("ZMRZLINA", 0), "language_school": ("JAZYKOVÁ ŠKOLA", 2), "arts_centre": ("KULTURNÍ CENTRUM", 3), "community_centre": ("KOMUNITNÍ CENTRUM", 1),
    "car_wash": ("MYČKA", 2), "hotel": ("HOTEL", 5), "guest_house": ("PENZION", 6), "fitness_centre": ("FITNESS", 5), "sports_centre": ("SPORTOVNÍ CENTRUM", 2),
    "sports_hall": ("SPORTOVNÍ HALA", 2), "bowling_alley": ("BOWLING", 5), "carpenter": ("TRUHLÁŘSTVÍ", 6), "key_cutter": ("VÝROBA KLÍČŮ", 4)}
PILIRE = {170325, 890000, 800035}                        # před zdí vystupují pilíře (vylohy.py), nápis visí až před nimi
ZNAK = .24                                               # šířka znaku na metr výšky písma .36
# malby: dům, stěna, od levého kraje, od horní hrany, šířka, výška, motiv (0 váleček, 1 skály a trilobiti, 2 bílá deska)
MALBY = ((171243, 2, 1.0, 1.0, 9.2, 9.2, 0), (172352, 3, 1.3, 1.9, 15.2, 7.6, 1), (168080, 5, .4, 2.1, 5.3, 3.9, 2))
# portály nad silnicí K Barrandovu: bod na ose, tabule na straně jízdy do kopce (1), z kopce (-1), prázdný (0)
PORTALY = ((472.8, -186.5, 1), (-885., 748., 0), (-650., 795., -1))


def mista():
    """Z mapy: obchody a služby, billboardy a stojany čerpacích stanic: ([(x, z, druh)], [(x, z)], [(x, z)])."""
    d = json.load(open(DATA + "osm.json", encoding="utf-8"))
    T = Transformer.from_crs(4326, 32633, always_xy=True)
    N = d["nodes"]
    o = {"": [], "billboard": [], "totem": []}
    for j, D in ((2, N), (1, d["ways"])):
        for v in D.values():
            t = v[j]
            k = t["advertising"] if t.get("advertising") in o else next((t[q] for q in KLICE if t.get(q) in NAPISY), None)
            if not k:
                continue
            if j == 2:
                lo, la = v[0], v[1]
            else:
                q = [N[str(i)] for i in v[0] if str(i) in N]
                if not q:
                    continue
                lo, la = np.mean([a[0] for a in q]), np.mean([a[1] for a in q])
            x, y = T.transform(lo, la)
            o[k if k in o else ""].append((round(x - 455400, 1), round(5542500 - y, 1), k))
    return o[""], [q[:2] for q in o["billboard"]], [q[:2] for q in o["totem"]]


def steny():
    """Stěny domů u země: {dům: [(počátek, směr, šířka, normála, horní hrana, zem)]}."""
    o = {}
    for q in vystup("budovy.pkl")["info"]:
        if q.get("y0", -999) > q["g"] + 1.2:              # stěna nad střechou nižší části domu
            continue
        ex, n = np.array(q["ex"], float), np.array(q["n"], float)
        o.setdefault(q["b"], []).append((ex * q["u0"] + n * float(q["d"]), ex, float(q["sir"]), n, float(q["y1"]), float(q["g"]), q["w"]))
    return o


def obchody(M, S, V):
    """Nápis nad nejbližšími dveřmi domu, ve kterém provozovna je; dva nápisy na téže stěně se rozestoupí."""
    P = [(p, k) for d, k, p in pickle.load(open(OUT + "plochy.pkl", "rb")) if d == "dum"]
    t = STRtree([p for p, _ in P])
    X = np.array([[v[0], v[1]] for v in V])
    hotovo, o, vedle = {}, [], 0
    for x, z, k in sorted(M, key=lambda q: (q[2], q[0])):
        text, barva = NAPISY[k]
        b = shapely.Point(x, z)
        i = t.query_nearest(b, max_distance=14, all_matches=False)
        if not len(i):
            vedle += 1
            continue
        dum = P[int(i[0])][0]
        d = np.hypot(X[:, 0] - x, X[:, 1] - z)
        J = [j for j in np.flatnonzero(d < 40) if dum.distance(shapely.Point(*X[j])) < .8]
        if not J:
            J = list(np.flatnonzero(d < 16))
        if not J:
            vedle += 1
            continue
        for j in sorted(J, key=lambda j: d[j] + (5 if V[j][5] else 0))[:4]:
            v = V[j]
            m = min((w for w in S.get(v[8], ()) if w[3] @ (np.sin(v[3]), np.cos(v[3])) > .96), key=lambda w: abs((np.array(v[:2]) - w[0]) @ w[3]) + max(0, -((np.array(v[:2]) - w[0]) @ w[1])) + max(0, (np.array(v[:2]) - w[0]) @ w[1] - w[2]), default=None)
            if m is None or abs((np.array(v[:2]) - m[0]) @ m[3]) > .9:
                continue
            p0, ex, sir, n, y1, _, w = m
            sirka = len(text) * ZNAK + .55
            if sir < 1.4 or y1 - v[2] < 3.3:
                continue
            mer = min(1., (sir - .2) / sirka)
            sirka, vyska = sirka * mer, .56 * max(.62, mer)
            u = float(np.clip((np.array(v[:2]) - p0) @ ex, sirka / 2 + .1, sir - sirka / 2 - .1))
            L = hotovo.setdefault((v[8], w), [])
            y = v[2] + 2.62 + vyska / 2
            for du in (0, 1, -1, 2, -2, 3, -3):           # vedle už visícího nápisu, ne přes něj
                q = u + du * (sirka + .4)
                if sirka / 2 <= q <= sir - sirka / 2 and all(abs(q - a) > (sirka + c) / 2 + .25 for a, c, t_ in L if t_ != text) and not any(t_ == text for _, _, t_ in L):
                    L.append((q, sirka, text))
                    c = p0 + ex * q + n * (.18 if v[8] in PILIRE else .09)
                    o.append([round(float(c[0]), 2), round(float(y), 2), round(float(c[1]), 2), round(float(np.arctan2(n[0], n[1])), 3), round(sirka, 2), round(vyska, 2), text, barva])
                    break
            else:
                continue
            break
        else:
            vedle += 1
    print("nápisů", len(o), "bez místa", vedle)
    return o


def malby(S):
    o = []
    for b, w, u, y, sir, vys, m in MALBY:
        s = next((q for q in S.get(b, ()) if q[6] == w), None)
        if s is None:
            print("malba: stěna", b, w, "není")
            continue
        c = s[0] + s[1] * (u + sir / 2) + s[3] * .03
        o.append([round(float(c[0]), 2), round(float(s[4] - y - vys / 2), 2), round(float(c[1]), 2), round(float(np.arctan2(s[3][0], s[3][1])), 4), sir, vys, m])
    return o


def billboardy(B, V):
    """Billboardy z mapy: u rychlostní silnice velké na sloupu, jinde na dvou nohách; líc proti směru jízdy."""
    hr = shapely.boundary(V)
    o = []
    for i, (x, z) in enumerate(B):
        if not (-2040 < x < 2420 and -1530 < z < 1270):
            continue
        p = shapely.Point(x, z)
        q = shapely.get_coordinates(shapely.shortest_line(p, hr))
        k = q[1] - q[0]
        l = max(np.hypot(*k), 1e-6)
        if V.contains(p):                                # bod v mapě padl do vozovky: metr a půl za její kraj
            x, z = q[1] + k / l * 1.5
            k = -k
        velky = z > 690 and x < -200
        # tečna silnice je kolmá na nejkratší spojnici s jejím krajem
        t = np.array([-k[1], k[0]]) / l
        o.append([round(float(x), 1), round(float(z), 1), round(float(np.arctan2(t[0], t[1])) + (.22 if i % 2 else -.22), 2), 1 if velky else 0, i % 8, (i * 5 + 3) % 8])
    print("billboardů", len(o))
    return o


def portaly(V):
    o = []
    for x, z, strana in PORTALY:
        p = shapely.Point(x, z)
        hr = shapely.boundary(V)
        q = shapely.get_coordinates(shapely.shortest_line(p, hr))
        k = (q[1] - q[0]) / max(np.hypot(*(q[1] - q[0])), 1e-6)
        r = shapely.LineString([p.coords[0] + k * -16, p.coords[0] + k * 16]).intersection(V)
        c = np.concatenate([(np.asarray(g.coords) - (x, z)) @ k for g in shapely.get_parts(r) if g.length > 3] or [np.array([-9., 9.])])
        a, b = c.min() - 1.4, c.max() + 1.4
        o.append([*(round(float(v), 1) for v in (x + k[0] * a, z + k[1] * a, x + k[0] * b, z + k[1] * b)), strana])
    print("portály", o)
    return o


def main():
    M, B, T = mista()
    O = json.load(open(W + "objekty.json", encoding="utf-8"))
    S = steny()
    V = json.load(open(W + "vchody.json", encoding="utf-8"))["v"]
    vo = shapely.union_all(np.array([p for d, _, p in pickle.load(open(OUT + "plochy.pkl", "rb")) if d == "vozovka"], object), grid_size=.01)
    shapely.prepare(vo)
    O["tabule"] = dict(napisy=obchody(M, S, V), malby=malby(S), billboardy=billboardy(B, vo), portaly=portaly(vo), stojany=T)
    json.dump(O, open(W + "objekty.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
