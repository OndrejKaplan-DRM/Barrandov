"""Obchodní parter: výlohy, dveře, pilíře a barevné pásy → web/data/vylohy.json (pouštět po budovy.py; kreslí src/parter.js jako vlastní vrstvu před stěnou).

VYLOHY[(dům, stěna)] = seznam polí zleva při pohledu zvenku, míry v metrech, výšky shora od horní hrany stěny (f.y fasády):
    dict(x=(od, do), y=horní hrana, d=druh, n=sloupců skla, rada=vodorovných dílů navíc, pas=(výška, barva) nebo None, dv=(x od, x do) dveře uvnitř pole, ram=barva rámu)
Druhy: 0 samoobsluha, 1 restaurace, 2 posilovna (tmavá fólie), 3 drogerie nebo lékárna, 4 kancelář nebo služba, 5 malý obchod, 6 prázdný (zakrytý papírem), 7 plné dveře, 8 temný vestibul, 9 kadeřnictví nebo prádelna; +10 = prosklené dveře.
Míry jsou z kolmých pohledů do fotogrammetrie (tools/sondy/dvojice.py pruceli), členění a barvy z uličních snímků Panoramax (CC BY-SA 4.0).
"""
import json
import os

import numpy as np

import vylohy_mista
from spolecne import vystup
from rozvrh import zem

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
ZELENA, CIHLA, ZLUTA, CERVENA, BILA, SEDA = (.010, .085, .070), (.27, .108, .072), (.72, .49, .145), (.30, .018, .035), (.70, .69, .66), (.16, .165, .17)
KONEC = 999.


def lamacova(y_t, y_n, pole, sirka, zdi=CIHLA):
    """Ulice Lamačova: cihlové pilíře a překlad, mezi nimi zelené ocelové rámy; y_t = horní hrana výloh přes dvě podlaží, y_n = nízkých, zdi = [x od, x do, horní, dolní hrana] vystouplého cihlového obkladu."""
    o, z = [], []
    for a, b, t, *q in pole:
        q = dict(zip(("d", "n", "pas", "dv"), q))
        if t == "v":                                     # skleněná stěna přes dvě podlaží: horní díl, pod ním výloha s pásem
            o.append(dict(x=(a, b), y=y_t, yd=y_n, d=4, n=4, rada=1, ram=ZELENA, sokl=0.))
        o.append(dict(x=(a, b), y=y_n, d=q["d"], n=q.get("n", 3), pas=(.72, q.get("pas")), dv=q.get("dv"), ram=ZELENA))
        y = y_t if t == "v" else y_n
        z.append([a, b, y - .24, y])
    for (a, b, t, *_), (c, d, u, *_) in zip([(-.0, 0., "n")] + pole, pole + [(sirka, sirka, "n")]):
        if c - b > .04:
            z.append([b, c, min(y_t if q == "v" else y_n for q in (t, u)) - .24, -1])
    return dict(zed=zdi, vzor=1, zdi=z, pole=o)


KORTEN, TMAVY_PANEL = (.140, .058, .037), (.055, .060, .070)


def korten(sirka, vchod, druhy, krok=3.05, sklo=2.5, x0=.55):
    """Dům s pilastry z rezavého plechu u Štěpařské (foto 586b2f73): mezi nimi výlohy až k zemi, tmavý panel a okna patra v tmavých rámech."""
    o, z, kraj = [], [[0., sirka, 0., .6]], 0.
    for i, d in enumerate(druhy):
        a, b = x0 + krok * i, x0 + krok * i + sklo
        if b > sirka - .1:
            break
        z.append([kraj, a, .6, -1])
        o.append(dict(x=(a, b), y=.6, yd=2.9, d=4, n=2, ram=TMAVY_PANEL, sokl=0.))
        if a - .2 < vchod < b + .2:                      # dveře domu: kolem nich plech, nahoře tmavý panel
            z.append([a, b, 2.9, -1])
        else:
            o.append(dict(x=(a, b), y=2.9, d=d[0], pod=d[1], n=2, pas=(1.95, TMAVY_PANEL), ram=TMAVY_PANEL, sokl=.06))
        kraj = b
    z.append([kraj, sirka, .6, -1])
    return dict(zed=KORTEN, vzor=2, zdi=z, pole=o)


VYLOHY = {
    (800035, 0): korten(31.2, 22.9, [(4, 0), (4, 0), (4, 0), (2, 0), (2, 0), (2, 0), (5, 2), (4, 0), (9, 0), (9, 0)]),
    (170325, 0): lamacova(9.7, 13.3, [(.35, 5.95, "n", 4, 3, SEDA), (6.45, 12.05, "v", 3, 4, None, (9.2, 11.2, 7)), (12.45, 18.15, "v", 5, 4, None, (13.9, 15.7, 15)), (18.75, 24.25, "v", 0, 4, ZLUTA), (24.65, 30.2, "n", 0, 3, ZLUTA)], 30.5),
    (170325, 1): lamacova(9.7, 13.3, [(.35, 5.95, "n", 6, 3, None), (6.45, 12.05, "v", 6, 4, None, (9.2, 11.2, 7)), (12.45, 18.15, "v", 2, 4, CERVENA), (18.75, 24.25, "v", 2, 4, CERVENA), (24.65, 30.2, "n", 2, 3, CERVENA, (27.1, 28.9, 12))], 30.5),
    (890000, 1): lamacova(9.75, 13.65, [(.05, 1.45, "n", 0, 1, ZLUTA), (2.1, 7.4, "n", 0, 3, ZLUTA, (3.3, 6.0, 10)), (8.1, 13.4, "n", 0, 3, ZLUTA), (14.1, 19.4, "v", 0, 4, ZLUTA), (20.1, 25.3, "v", 3, 4, None, (21.2, 22.6, 13))], 27.2),
}


def zaznam(w, v):
    """Jedna stěna pro prohlížeč: levý horní roh, směr podél stěny, směr ven a pole. Podlaha prodejny je vodorovná ve výšce chodníku uprostřed pole."""
    ex, n3 = np.array(w["ex"]), np.array(w["n"])
    r0 = ex * w["u0"] + n3 * w["d"]
    P = []
    for i, q in enumerate(v["pole"]):
        a, b = q["x"]
        m = r0 + ex * (a + b) / 2 + n3 * .8
        pod = w["y1"] - float(zem(np.array([m[0]]), np.array([m[1]]))[0])
        nah = (w["b"] * 7 + w["w"] * 31 + i * 17) % 997 / 997 * 40
        vp, pas = q.get("pas") or (0., None)
        kusy = [(a, b, q["d"], q["n"])]
        if q.get("dv"):
            c, d, dd = q["dv"]
            podil = (b - a) / q["n"]
            kusy = [(s, e, q["d"], max(1, round((e - s) / podil))) for s, e in ((a, c), (d, b)) if e - s > .25] + [(c, d, dd, 2)]
        for s, e, dr, sl in kusy:
            P.append([round(float(x), 3) for x in (s, e, q["y"], q.get("yd", -1), dr, sl, q.get("rada", 0), vp, q.get("sokl", .32 if dr < 10 and dr != 7 else .05), pod, nah, *q["ram"], *(pas or (-1, -1, -1)), q.get("pod", 0))])
    return dict(r=[round(float(x), 3) for x in (r0[0], w["y1"], r0[1], *ex, *n3)], zed=v["zed"], vzor=v["vzor"], zdi=[[round(float(x), 3) for x in z] for z in v["zdi"]], p=P, d=[w["b"], w["w"]])


def main():
    info = vystup("budovy.pkl")["info"]
    vse = {**vylohy_mista.vse(info), **VYLOHY}           # zbylé obchody čtvrti podle bodů z mapy
    o = [zaznam(w, vse[w["b"], w["w"]]) for w in info if (w["b"], w["w"]) in vse]
    json.dump(o, open(W + "vylohy.json", "w"), separators=(",", ":"))
    print("stěn s výlohami", len(o), "polí", sum(len(q["p"]) for q in o))


if __name__ == "__main__":
    main()
