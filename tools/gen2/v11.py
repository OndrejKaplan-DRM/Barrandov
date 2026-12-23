"""Vodorovná značka V 11a „zastávka autobusu“: klikatá čára mezi rámečky s nápisem BUS.

Rohy odečteny z narovnaných pásů snímku 5 cm (březen 2025); u ostatních zastávek na Barrandově značka není (zálivy dlážděné kostkami, sjetý nátěr).
Čtyři rohy v pořadí: vzadu u jízdního pruhu, vzadu u obrubníku, vpředu u pruhu, vpředu u obrubníku (vpředu = ve směru jízdy) a počet zubů.
"""
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

SIRKA, RAMEC = .15, 1.9
MISTA = [
    ("Stará Holyně", (-1453.62, 364.71), (-1452.15, 366.61), (-1443.87, 357.2), (-1442.41, 359.1), 2),
    ("Stará Holyně", (-1457.4, 366.58), (-1458.89, 364.51), (-1467.16, 373.58), (-1468.64, 371.51), 2),
    ("Nový Slivenec", (-265.69, 729.69), (-264.27, 732.21), (-242.99, 716.93), (-241.57, 719.45), 4),
    ("V Remízku", (-602.15, 792.59), (-601.58, 789.75), (-629.54, 787.11), (-628.97, 784.26), 4),
    ("Smaragdová", (-1155.92, 730.35), (-1156.45, 727.45), (-1195.02, 736.99), (-1195.55, 734.14), 4),
    ("Nový Slivenec", (-261.14, 704.37), (-262.25, 702.07), (-285.2, 718.49), (-286.48, 715.83), 4),
    ("Záhorského", (-485.76, 316.37), (-487.0, 313.89), (-510.2, 328.55), (-511.43, 326.07), 4),
    ("Záhorského", (-429.94, 292.16), (-428.67, 294.7), (-407.13, 280.75), (-405.86, 283.29), 4),
    ("Slavínského", (638.41, -36.1), (641.48, -35.11), (643.72, -52.64), (646.79, -51.65), 2),
    ("Geologická", (716.85, -278.36), (719.57, -277.09), (720.78, -288.89), (723.58, -287.58), 1),
    ("Geologická", (698.75, -345.84), (698.47, -343.16), (726.75, -344.32), (726.45, -341.56), 4),
    ("Geologická", (725.74, -364.8), (725.72, -367.56), (699.83, -365.97), (699.81, -368.75), 4),
    ("K Barrandovu", (338.69, 97.95), (341.14, 99.02), (353.96, 65.39), (356.41, 66.58), 4),
    ("Pražská čtvrť", (-757.67, 531.87), (-760.35, 532.21), (-749.51, 594.9), (-752.19, 595.24), 4),
]
# tahy písmen ve čtverci 1 × 1 (x doprava, y nahoru)
PISMENA = {
    "B": [[(0, 0), (0, 1), (.65, 1), (1, .86), (1, .66), (.65, .53), (0, .53)], [(.65, .53), (1, .39), (1, .14), (.65, 0), (0, 0)]],
    "U": [[(0, 1), (0, .2), (.22, 0), (.78, 0), (1, .2), (1, 1)]],
    "S": [[(1, .82), (.8, 1), (.2, 1), (0, .82), (0, .66), (.2, .53), (.8, .47), (1, .34), (1, .18), (.8, 0), (.2, 0), (0, .18)]],
}


PISMENA["P"] = [[(0, 0), (0, 1), (.65, 1), (1, .87), (1, .6), (.65, .46), (0, .46)]]
PISMENA["R"] = [[(0, 0), (0, 1), (.65, 1), (1, .87), (1, .62), (.65, .5), (0, .5)], [(.55, .5), (1, 0)]]
PISMENA["O"] = [[(.25, 0), (.75, 0), (1, .13), (1, .87), (.75, 1), (.25, 1), (0, .87), (0, .13), (.25, 0)]]
PISMENA["Z"] = [[(0, 1), (1, 1), (0, 0), (1, 0)]]
# V 15 nápis na vozovce: text, levý dolní roh prvního písmene, směr jízdy, šířka a výška nápisu
NAPISY = [("POZOR", (-559.2, 353.8), (.905, -.43), 3.35, 2.5), ("POZOR", (-513.3, 330.7), (-.894, .447), 3., 2.45)]


def cara(P, w=SIRKA):
    return LineString(P).buffer(w / 2, cap_style="flat", join_style="mitre", mitre_limit=2)


def napis(text, o, e, n, sirka, vyska=1.25):
    """Text napříč pruhem: čte se zleva (u pruhu) doprava (k obrubníku), vršek písmen míří ve směru jízdy e; o = levý dolní roh."""
    p = sirka / (len(text) + .32 * (len(text) - 1))
    return [cara([o + n * (i * 1.32 + x) * p + e * y * vyska for x, y in t], .14) for i, z in enumerate(text) for t in PISMENA[z]]


def zastavky():
    """[(čtyřúhelník značky, polygony nátěru)]."""
    out = []
    for _, *R, zubu in MISTA:
        A, B, C, D = (np.array(r, float) for r in R)
        L = np.hypot(*(C - A))
        e = (C - A) / L
        a, c = RAMEC / L, 1 - RAMEC / L
        h, d = (lambda u: A + (C - A) * u), (lambda u: B + (D - B) * u)      # hrana u pruhu a u obrubníku
        G = [cara([h(0) - e * SIRKA / 2, h(1) + e * SIRKA / 2])] + [cara([h(u), d(u)]) for u in (0, a, c, 1)]
        k = np.linspace(a, c, 2 * zubu + 1)
        G.append(cara([h(u) if i % 2 == 0 else d(u) for i, u in enumerate(k)]))
        for u in (0, c):
            n = (d(u) - h(u)) / np.hypot(*(d(u) - h(u)))
            s = np.hypot(*(d(u) - h(u)))
            G += napis("BUS", h(u) + e * (RAMEC - 1.25) / 2 + n * .3, e, n, s - .55)
        out.append((Polygon([A, B, D, C]), [g for g in G if not g.is_empty]))
    return out


def napisy():
    """[(čtyřúhelník nápisu, polygony písmen)]."""
    out = []
    for text, o, e, w, h in NAPISY:
        o, e = np.array(o), np.array(e) / np.hypot(*e)
        n = np.array([-e[1], e[0]])
        out.append((Polygon([o, o + n * w, o + n * w + e * h, o + e * h]), napis(text, o, e, n, w, h)))
    return out


# stání zájezdových autobusů u parkoviště: rámečky BUS (vlevo nahoře, vlevo dole, vpravo nahoře, vpravo dole), mezi nimi kříž; souřadnice z výřezu 5 cm s rohem (-745, 650)
AUTOBUSY = [((583, 170), (590, 232), (623, 165), (633, 229)), ((872, 136), (876, 200), (913, 131), (922, 196)), ((1158, 102), (1163, 166), (1199, 98), (1208, 162)), ((1400, 72), (1404, 137), (1441, 68), (1447, 133))]


def stani_autobusu():
    b = lambda q: np.array([-745 + q[0] * .05, 650 + q[1] * .05])
    R = [[b(q) for q in r] for r in AUTOBUSY]
    G = []
    for (tl, bl, tr, br) in R:
        G += [cara([tl, bl]), cara([tr, br]), cara([bl - (br - bl) * .06, br + (br - bl) * .06])]
        e = tl - tr                                      # vršky písmen míří k předchozímu rámečku (jezdí se doleva)
        L = np.hypot(*e)
        n = (tr - br) / np.hypot(*(tr - br))
        G += napis("BUS", br + n * .55 + e / L * .35, e / L, n, np.hypot(*(tr - br)) - .95, 1.3)
    for (_, _, tr, br), (tl, bl, _, _) in zip(R, R[1:]):
        e = (bl - br) / np.hypot(*(bl - br)) * .3
        G += [cara([tr + e, bl - e]), cara([br + e, tl - e])]
    tl, bl = R[0][:2]                                    # šrafa před prvním stáním
    sp = b((437, 183))
    T = Polygon([sp, tl, bl])
    G.append(cara([sp, bl]))
    d = np.array([1, -1]) / 2 ** .5
    for k in range(12):
        m = sp + np.array([.75 + k * 1.41, 0])
        q = LineString([m - d * 6, m + d * 6]).buffer(.25, cap_style="flat").intersection(T.buffer(-.12))
        if q.area > .1:
            G.append(q)
    G = [shapely.intersection(g, shapely.union(T.buffer(.2), Polygon([R[0][0], R[0][1], R[-1][3], R[-1][2]]).buffer(.6))) for g in G]
    return [(Polygon([sp, bl, R[-1][3], R[-1][2], tl]).buffer(.3), [g for g in G if g.geom_type == "Polygon" and not g.is_empty])]


if __name__ == "__main__":
    for q, G in zastavky():
        print(round(q.area, 1), len(G), round(float(shapely.area(shapely.union_all(np.array(G, object)))), 1))
