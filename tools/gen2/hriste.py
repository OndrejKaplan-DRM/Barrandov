"""Vybavení dětských hřišť, cvičišť a sportovišť → objekty.json „mob“ (klíče h_…).

Prvky dětských hřišť jsou odečtené okem ze snímku 5 cm (tabulka PRVKY, 23. 12. 2026): výškový model houpačku nezachytí. Sportoviště z OSM dostanou
branky, koše a sítě podle druhu sportu a velikosti. Souřadnice prvků jsou v metrech od středu hřiště (x na východ, z na jih), úhel ve stupních v mapě
po směru hodin (0 = na východ, 90 = na jih).
"""
import json
import os
import sys

import numpy as np
import shapely
from shapely.geometry import LineString

from hriste_povrch import ovalu
from spolecne import OUT, vystup

WEB = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
# H houpačky, N hnízdo, S věž se skluzavkou, P pružinové houpadlo, V vahadlo, K kolotoč, L lanová pyramida, D domeček, B prolézačka, T kláda (délka),
# M pískoviště (šířka, hloubka), W hrazdy, R trenažér, G stůl na stolní tenis
PRVKY = {
    (-10, -844): "S -5 -9.3 180; H -5.2 -6.3 90; V -2.7 .3 90; P -6.3 .7; T 12.4 2.6 90 6",
    (-1196, -682): "B 13.5 -18.5 -10; S -8.6 -5.2 -30; T -2.1 -9.2 60 2.5; T 3.8 -5 0 2.4; T 6 -7 0 2.2; T 6.4 -13 70 3.2; V -15.7 3.3 60; V -13.7 2 60; T -14.5 -9.8 -38 6",
    (-461, -706): "T -3 -2.7 -7 6; T -4.2 .3 10 3; P 2.2 -2.3",
    (-178, -553): "S -12 -4 200; P -7.3 -3.7; P 2.2 -3.2; H -1.8 -1.5 90; M 7.4 -.8 8 4.3 4; P -6.3 3.5",
    (-90, -540): "M -1.2 -2.4 8 4 3.6; B 3.4 -1 80; B 4.4 -2.7 80; S 3.2 4.3 180; P 2.7 7.6",
    (-503, -454): "D 5.3 4.1 0; V 11.4 3.2 0; S -21.5 3.5 90",
    (-253, -410): "B -6.2 -1.5 90; M 2.3 2.2 14 5 4; P -2.2 1; P -1.1 1.3; P .2 5.5; P 1.2 3.6",
    (-208, -392): "W -2.8 -6.4 110; B -2.9 -3.6 110; W -3.8 -.4 110; T -7.6 -7.4 15 2; G 6 -.9 15; G 3.9 4.3 15",
    (128, -510): "H -3 -4.7 15; N 2.9 -3.8 90; S .4 3.2 200; K .7 4.9; P 4.6 1.5",
    (328, -426): "M -3 -8 -28 5 2.8; N -6.7 -5 -25; P -.2 -5.2; P -2.4 -3.6; V 3.7 -1 58; S -2.4 2.2 65; K 5.7 5.3; D 1.5 8.8 20",
    (-379, -301): "M -9 -2.3 14 4.2 4; K -2.3 .5; H 4.7 2.5 100",
    (-241, -271): "P 1.4 -4.9; D .4 1.8 0; P -2.5 -3; P 3 -1.2",
    (138, -275): "B -5.2 -5.2 90; P -.1 -1.5; D 2.8 -2.8 20; P 1.1 4; P -4.9 -.2",
    (300, -231): "H -2.9 -5.3 22; S -7 -.3 -70; P -4.7 4.5",
    (428, -314): "H -.7 -6.3 -25; V -5.4 -3.7 -35; S -2.7 .2 65; P 2.2 -.6; H 5 3.5 -40",
    (-118, -219): "N 6.5 -1 90; P 0 -2.7; M -8 0 6 4 4",
    (826, -147): "S .4 -6.2 80; K 0 -2.4; P -1.2 -3.7; V -1.6 2.2 60",
    (932, -133): "M -.7 .8 -5 4.8 4.6",
    (-200, 52): "S -5.6 1.4 100; P -3.2 3.3; P -1.5 .5; M 1.9 .2 -25 2.4 1.5; P -.2 -2.3",
    (-104, 8): "S -11.4 3.4 5; H -4.5 4 90; P -.2 .6; D .7 2.2 0; P 4.6 1.8; M 5 -5.6 -25 2.3 1.6; P 5.9 -3.2; P 6.7 -1.3",
    (-31, 20): "P 5 -9; P 1.5 -6.1; K -10.5 .4; V -4.7 -1.8 70",
    (-410, 192): "M 0 -3.8 -28 3.8 2.8; P -1.2 -4; P -2.4 -2.8; K -1.4 1.3; P 3.1 3.4; P 6.2 2.6; B -5.6 -6.9 60",
    (-130, 80): "H -4.9 -2.4 75; M -9.5 1.5 -28 4.5 4",
    (1156, 104): "V 1.8 2.8 -40; P -1.9 1.6; P -2.7 4.8; T -4.4 -1.7 -15 2.4",
    (-714, 262): "K -20 -9; B -7 -12.6 0; S -4.9 -11 85; L 13.3 -2.5; S -4.5 -.8 0; P -.4 .7; P -1.9 5.8; T -5.6 2.1 0 2.2; T -5.6 4.6 0 1.6; S -17.9 1.5 90; D -17.4 5.6 90; P -14.2 5.5",
    (-265, 289): "D 13.2 -10.6 30; S 2 -6.2 180; B 3.6 -6.2 0; S 5.2 -6.3 0; S 2.7 -2.3 90; N 8.8 -1.3 60; H -3.2 -1.2 -5; V 2.7 2.7 10; S -7.4 2.9 45; D -12.8 2.9 0; M -9.6 8.6 35 2.8 2.7; P -9.4 -.4; P -6.9 -.6; B 17.2 -3.5 80",
    (-260, 323): "W 3 -6 65; W 4 -3.4 65; W 5 -.8 65; W -4.4 -4 65; W -3.6 -1.4 65; W -1.6 -7.5 -25; R -6.6 -2.9 60; R -5.2 0 -25; R 1.1 1.6 65; R 0 7.8 65; R 2.2 12 60; "
                  "R 9.5 7 90; R 8.5 9.5 130; R 6 10.6 180; R 3.6 9.5 220; R 2.6 7 270; R 3.6 4.5 310; R 6 3.5 0; R 8.5 4.5 50",
    (-1739, 496): "S .3 1.5 80; B 3.2 .2 20; N -6 -2.2 0; K 1.2 -7; K 5.3 -5.7; M .9 9.7 -20 2.4 2; P -1 6.7; P 7 4.5",
    (-1640, 465): "P -9.5 -.3; P -4 -9",
    (-1419, 399): "S -7.5 -19.6 120; B -4.2 -20.5 15; D 6.1 -8.9 0; T 7 -6.3 5 2.2; T -4 -7.2 0 3; P -8 -10.5; B -3.8 2.2 0; K 8.2 4.2; L -1.5 12.5; P 4.3 17; H 8.7 18.7 0; S -3.6 22.3 150; S .2 22.3 0; P -5.3 17.4",
    (-988, 490): "M -3.5 4.3 0 2.4 2.2; D 3.4 -3.4 0; P -4 .8; H 0 5.3 0; P -5 4.8; P -1.6 3.8",
    (-985, 517): "B -5.3 -14.3 90; S -.3 -14.2 80; S 2.4 -2 70; K 2 7.3; N -13.4 15 90",
    (-680, 450): "K -1 -6.6; M -2.5 -1.8 8 3.6 1.8; P -3.4 -4.5",
    (-669, 553): "H -2.3 -10 5; H -1.2 -4.5 0; B 1.8 -8 30; V -1.8 -.6 20; P .3 4; M 4.8 5.6 45 3.8 3.2",
    (-372, 549): "K -4 -10; P 4.2 4.8; M 2.3 5.8 -15 3.2 3; P 2.2 9.7",
    (504, 1177): "T -1.9 3.2 70 3",
    (732, 1155): "P -5.6 -3; D 17.6 -1 0",
    (-430, 156): "H -2.7 -9.7 60; H -3 -3.3 60; V 0 4.7 40; P 2 7.7",
    (-69, -350): "M 2.3 -3.7 15 5 4.6",
}
# zahrady mateřských škol (odečet ze snímku 23. 12. 2026), souřadnice rovnou v mapě; A = pergola nebo altán (šířka, hloubka)
SKOLKY = ("B 170.2 -317.6 30; S 182.7 -328 50; D 175.9 -318.8 -28; M 176.5 -309.6 28 4.4 4.4; P 171.3 -308.8; P 172.9 -305.5; P 173.8 -302.4; B 160 -301.5 62; V 162.2 -298.4 62; "
          "M 155.5 -295.6 -28 4.6 3.8; S 161.6 -291.4 8; A 172.1 -295.4 -28 3.2 3; M 180.5 -297.4 62 5 4; A 193.6 -318.9 -28 4.2 3.2; K 187.6 -305.3; "
          "S -240.3 -447.7 195; M -242.9 -442.6 20 4 3.6; M -256.9 -439.4 20 4 4.4; A -255.6 -440.2 20 2.6 2.6; B -267 -440 20; P -247.5 -428.5; P -246 -425; M -232.3 -430.4 22 4.2 4.2; "
          "P -238.4 -428.2; M -221 -428 22 4.2 4.2; A -223.7 -426 22 3 3; D -240.4 -421.6 18; D -233.6 -418.9 18; D -242.9 -431 110; "
          "S -52.2 -389.2 100; N -50.3 -395 20; M -74.5 -388.2 20 4 4.2; A -74.5 -389.3 20 4.6 5; M -68.2 -382.4 20 4 4.2; A -68.4 -383.6 20 4.6 5; M -44.8 -373.8 20 4 4.2; A -45.1 -375 20 4.6 5; "
          "M -34.9 -371.9 20 4 4.2; A -35.2 -373.1 20 4.6 5; H -72 -372.6 22; S -69 -364.4 110; D -52.2 -373 15; P -58.5 -376.2; P -62.4 -377; P -57 -369; P -61.5 -368.5; P -54.5 -367.5; "
          "S -140.5 -59 70; N -131.6 -64.2 45; A -104.3 -83.5 45 5.2 5.2; A -110 -70.5 45 5.2 5.2; A -129.5 -50.5 45 5.2 5.2; A -147.5 -44 45 5.2 5.2; D -110.8 -91 100; V -125.6 -70.2 45; "
          "D -116 -67 90; P -111.6 -64; D -138.5 -44.5 -20; K -118.5 -58; "
          "B -276.3 418.2 30; S -257.6 404.2 140; P -262.5 389.5; P -261 392.8; P -259.2 395.8; P -266.7 397.2; D -275.8 404.2 -30; M -270.4 400.2 -30 4 4; A -270.4 400 -30 4.6 4.6; "
          "M -262.6 412.7 -30 4 4; A -262.6 412.5 -30 4.6 4.6; V -269.6 410.6 -20; D -261.4 386.1 60; K -295.8 430; "
          "M -481 270.2 -30 4.4 4.2; D -473.5 282.2 -20; D -431.6 267.2 -20; D -429 265.7 -20; M -473.3 291.2 -30 4.6 4.6; A -473.3 290.6 -30 5.2 5.2; M -412.4 263.6 -30 4.6 4.6; "
          "A -412.6 263 -30 5.2 5.2; K -438.2 272.2; B -456 282.4 -25; S -449.6 278.6 60; M -404.6 259 -30 4.8 3.8; P -466 276; P -470 279")
DRUH = dict(H="h_houpacky", N="h_hnizdo", S="h_skluzavka", P="h_pruzina", V="h_vahadlo", K="h_kolotoc", L="h_lano", D="h_domek", B="h_prolezacka", T="h_klada", M="h_piskoviste", W="h_hrazda",
            R="h_trenazer", G="h_stul", A="h_pergola")


def uhel(st):
    """Úhel v mapě (0 = na východ, po směru hodin) → natočení kolem svislice, při kterém osa x prvku míří tím směrem."""
    return round(-np.radians(st) % (2 * np.pi), 3)


# minigolf u Tréglovy: dráhy odečtené ze snímku, body lomené osy od středu (-334, 196); k = kruhové doskokové pole, m = modrá překážka
GOLF = ("-3.3 -9.2 -.3 -10.9 .6 -9.2 k; -5.9 -7.4 -10.2 -4.8 k; -5 -5.9 -8.7 -2.2 k; -4.6 -4.1 -7.4 .4 k; -6.4 2 -3.4 -2.4 k; -2.5 -.3 -5.4 4.1 k; -4.3 6.1 -1.6 1.7 k; "
        "-3.2 -6.4 -2.1 -3.7 -1.3 -5.9 -.2 -3.2; -.8 -8 1.7 -3.4 k; 1.7 -7.3 4.3 -2.6 k; -1.35 -1.7 1.25 2.9 k m; .7 -1.4 3.2 3.2 k; 3 -1.1 5.5 3.55 k m; 5.35 -.75 7.95 3.9 k m; "
        "0 4.6 5.1 5.5 k; 3.2 7 -1.9 6.25 k m; 9 5.5 4.55 8.05 k m")


def oblouk(c, r, a, b, n=18):
    t = np.radians(np.linspace(a, b, n))
    return np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)]


def obdelnik(x0, x1, y0, y1):
    return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], float)


def lajny(sp, L, S):
    """Čáry hřiště v místních souřadnicích (osa x podél delší strany), pravidla podle sportu a skutečné velikosti plochy."""
    o = []
    zrc = lambda q: o.extend([q, q * (-1, 1)])
    if sp == "tennis":
        a, b = 11.885, 5.485
        o += [obdelnik(-a, a, -b, b), np.array([(-6.4, 0), (6.4, 0)])]
        for s in (1, -1):
            o += [np.array([(-a, s * 4.115), (a, s * 4.115)]), np.array([(s * 6.4, -4.115), (s * 6.4, 4.115)])]
    elif sp == "volleyball":
        o += [obdelnik(-9, 9, -4.5, 4.5), *[np.array([(x, -4.5), (x, 4.5)]) for x in (-3, 0, 3)]]
    elif sp == "soccer" and L > 60:
        a, b = L / 2 - 2.4, S / 2 - 1.6
        k = min(1., b / 32)
        o += [obdelnik(-a, a, -b, b), np.array([(0, -b), (0, b)]), oblouk((0, 0), 9.15 * k, 0, 360, 48)]
        zrc(np.array([(-a, -20.15 * k), (-a + 16.5 * k, -20.15 * k), (-a + 16.5 * k, 20.15 * k), (-a, 20.15 * k)]))
        zrc(np.array([(-a, -9.16 * k), (-a + 5.5 * k, -9.16 * k), (-a + 5.5 * k, 9.16 * k), (-a, 9.16 * k)]))
        zrc(oblouk((-a + 11 * k, 0), 9.15 * k, -53, 53))
    elif L > 18:
        a, b = L / 2 - 1.2, S / 2 - .9
        o += [obdelnik(-a, a, -b, b), np.array([(0, -b), (0, b)]), oblouk((0, 0), min(3., .16 * S), 0, 360, 36)]
        if sp == "soccer":
            zrc(np.r_[[(-a, -min(7.5, b - .4))], oblouk((-a, 0), min(6., b - 1.), -78, 78, 20), [(-a, min(7.5, b - .4))]])
        else:
            zrc(np.array([(-a, -2.45), (-a + 5.8, -2.45), (-a + 5.8, 2.45), (-a, 2.45)]))
            zrc(oblouk((-a + 5.8, 0), 1.8, -90, 90, 16))
            r = min(6.75, b - .5)
            zrc(np.r_[[(-a, -r)], oblouk((-a + 1.575, 0), r, -88, 88, 26), [(-a, r)]])
    return o


def sportoviste(M):
    """Branky, koše, sítě, stoly, rampy a čáry podle druhu sportu a skutečného tvaru (hriste_povrch.py)."""
    D = vystup("sporty.pkl")
    cary = M.setdefault("h_cary", [])

    def cara(P, sire, jas):                                # po dvou metrech, aby kopírovala terén
        g = LineString(P)
        n = max(1, int(np.ceil(g.length / 2)))
        Q = np.asarray(g.simplify(.02).coords) if len(P) > 6 else np.array([g.interpolate(k / n, normalized=True).coords[0] for k in range(n + 1)]) if len(P) == 2 else np.asarray(g.segmentize(2.).coords)
        cary.append([sire, jas, *[round(float(v), 2) for x, z in Q for v in (x, -z)]])

    for p, t, mat in D["sporty"]:
        r = np.asarray(p.minimum_rotated_rectangle.exterior.coords)[:4]
        a, b = r[1] - r[0], r[2] - r[1]
        if np.hypot(*a) < np.hypot(*b):
            a, b = b, a
        L, S = float(np.hypot(*a)), float(np.hypot(*b))
        e, f, c = a / L, b / S, r.mean(0)
        st = float(np.degrees(np.arctan2(e[1], e[0])))
        sp, krytina = t.get("sport", ""), mat in ("umela", "tartan", "antuka", "chodnik", "beton", "guma_okr")
        kulisa = c[0] > 1240
        dej = lambda k, x, uh, *v: M.setdefault(k, []).append([round(float(x[0]), 2), round(float(-x[1]), 2), uhel(uh), *[round(float(q), 2) for q in v]])
        sv = lambda P: c + np.asarray(P)[:, :1] * e + np.asarray(P)[:, 1:] * f
        druh = "tennis" if sp == "tennis" else "beach" if "beach" in sp else "volleyball" if "volleyball" in sp else "soccer" if sp == "soccer" else "kos" if "basketball" in sp or sp in ("multi", "") else sp
        if sp == "table_tennis":
            dej("h_stul", c, st)
            continue
        if sp == "skateboard":
            for k, (d, o, w, h, l) in enumerate(((-.34, 0, 3.6, 1.2, 2.4), (.34, 180, 3.6, 1.2, 2.4), (0, 0, 2.4, .5, 3.0))):
                dej("h_rampa", c + e * d * L + f * (0 if k < 2 else .12 * S), st + o, w, h, l)
            continue
        if druh == "tennis" and L > 26 and S > 11.5:
            n = max(1, round(S / 17)) if S > 25 else 1     # víc kurtů vedle sebe
            for k in range(n):
                q = c + f * (k - (n - 1) / 2) * S / n
                dej("h_sit", q, st + 90, 12.8, .95, 0)
                for l in lajny("tennis", L, S):
                    cara(q + l[:, :1] * e + l[:, 1:] * f, .06, .72)
            continue
        if druh in ("beach", "volleyball"):
            dej("h_sit", c, st + 90, min(9.6, S - .6), 2.35, 1)
            if druh == "volleyball" and krytina and L > 18.5 and S > 9.5:
                for l in lajny("volleyball", L, S):
                    cara(sv(l), .05, .72)
            continue
        if druh not in ("soccer", "kos") or L < 12 or S < 7:
            continue
        if druh == "kos" and krytina:
            for s in (1, -1):
                dej("h_kos", c + e * s * (L / 2 - .9), st + (180 if s > 0 else 0))
        if druh == "soccer" or krytina and L > 24:
            w, h, d = (7.32, 2.44, 2.) if L > 80 else (5., 2., 1.6) if L > 45 else (3., 2., 1.)
            for s in (1, -1):
                dej("h_branka", c + e * s * (L / 2 - (2.4 if L > 60 else 1.2) + (.0 if druh == "soccer" else .3)), st + (180 if s > 0 else 0), w, h, d)
        if krytina or druh == "soccer" and L > 60 and not kulisa:
            for l in lajny("soccer" if druh == "soccer" else "kos", L, S):
                cara(sv(l), .10 if L > 60 else .05, .70 if mat in ("umela", "tartan") else .42 if L > 60 else .46)
    for v, n in D["drahy"]:                                # atletický ovál: čáry drah po 1,22 m a cílová rovinka
        for k in range(n + 1):
            cara(np.asarray(ovalu(v, v[4] + v[5] * k / n).exterior.coords), .05 if 0 < k < n else .08, .74)
        ca, sa = np.cos(v[2]), np.sin(v[2])
        for x in (v[3] - 2, -v[3] + 2):
            q = np.array([(x, v[4]), (x, v[4] + v[5])])
            cara(np.c_[v[0] + q[:, 0] * ca - q[:, 1] * sa, v[1] + q[:, 0] * sa + q[:, 1] * ca], .05, .74)
    for q in GOLF.split(";"):
        w = q.split()
        kr, mo = "k" in w, "m" in w
        u = np.array([float(v) for v in w if v not in "km"]).reshape(-1, 2) + (-334, 196)
        M.setdefault("h_golf", []).append([int(kr), int(mo), *[round(float(v), 2) for x, z in u for v in (x, -z)]])
    return len(D["sporty"])


def main():
    with open(WEB + "objekty.json", encoding="utf-8") as f:
        J = json.load(f)
    M = {k: v for k, v in J.setdefault("mob", {}).items() if not k.startswith("h_")}
    dumy = shapely.STRtree([q[2] for q in vystup("plochy.pkl") if q[0] in ("dum", "stavba")])
    for (x, z), s in [*PRVKY.items(), ((0, 0), SKOLKY)]:
        for q in s.split(";"):
            k, *v = q.split()
            dx, dz, *r = map(float, v)
            if k in "AD" and len(dumy.query(shapely.Point(x + dx, z + dz), predicate="within")):
                continue                                 # altán, který mapa vede jako dům, už stojí
            M.setdefault(DRUH[k], []).append([round(x + dx, 2), round(-(z + dz), 2), uhel(r[0] if r else (x * 37 + z * 11 + dx * 50) % 360), *r[1:]])
    n = sportoviste(M)
    if os.path.exists(OUT + "bazeny.json"):
        with open(OUT + "bazeny.json", encoding="utf-8") as f:
            M["h_bazen"] = json.load(f)
    J["mob"] = M
    with open(WEB + "objekty.json", "w", encoding="utf-8") as f:
        json.dump(J, f, ensure_ascii=False, separators=(",", ":"))
    print("hřišť", len(PRVKY), "sportovišť", n, {k[2:]: len(v) for k, v in M.items() if k.startswith("h_")})


if __name__ == "__main__":
    sys.exit(main())
