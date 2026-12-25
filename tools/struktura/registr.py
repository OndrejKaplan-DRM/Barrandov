"""Registr budov a adres pro karty technické mapy → vykres_registr.bin (JSON); čísla parcel po metru → vykres_parc.webp.

Jen věcné údaje o stavbách a pozemcích (RÚIAN, © ČÚZK, CC BY 4.0). Vlastníky mapa nikdy neukazuje.
"""
import collections
import datetime
import json
import os
import pickle
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree

from vykres import KATASTR, O, OUT, WEB, X0, Z0, nacti, v_oblasti

KCE = {1: "cihly a tvárnice", 2: "kámen", 3: "kámen a cihly", 4: "stěnové panely", 6: "dřevo", 7: "kombinace materiálů", 10: "zdivo", 11: "monolitický beton", 41: "železobetonové panely", 42: "dřevěné panely", 62: "dřevěný skelet", 63: "dřevěný skelet"}
TEP = {1: "vlastní kotelna", 2: "dálkové teplo", 3: "kamna nebo kotle v bytech", 4: "jiné", 11: "vlastní plynová kotelna", 12: "vlastní kotel na uhlí", 13: "vlastní kotel na dřevo", 14: "vlastní kotel na pelety", 15: "elektřina", 16: "tepelné čerpadlo",
       17: "solární", 18: "kapalná paliva", 19: "vlastní, jiné", 21: "dálkové teplo z plynu", 22: "dálkové teplo z uhlí"}
KAN = {1: "kanalizace", 2: "vlastní čistírna", 3: "žumpa nebo septik", 4: "bez kanalizace"}
PLY = {1: "plyn z veřejné sítě", 3: "bez plynu", 51: "plyn v domě"}
TYP = {1: "č. p.", 2: "č. ev.", 3: ""}


def xz(r):
    r = np.asarray(r, float)
    return np.c_[r[:, 0] - O[0], O[1] - r[:, 1]]


def main():
    D = pickle.load(open(OUT + "vykres_domy.pkl", "rb"))
    U = json.load(open(WEB + "uvnitr.json", encoding="utf-8"))
    parc = pickle.load(open(KATASTR + "parcely.pkl", "rb"))
    cp = {int(q["attributes"]["id"]): q["attributes"]["cisloparcely"] for q in parc}
    A = collections.defaultdict(list)
    ul = {q["attributes"]["kod"]: q["attributes"]["nazev"] for q in pickle.load(open(KATASTR + "ulice.pkl", "rb"))}
    for a in nacti("ruian_adresy.pkl"):
        t = a["attributes"]
        A[t["stavebniobjekt"]].append([t["cislodomovni"], "%s%s" % (t["cisloorientacni"] or "", t["cisloorientacnipismeno"] or ""), ul.get(t["ulice"], "")])
    S, G = [], []
    for q in nacti("ruian_objekty.pkl"):
        R = q["geometry"].get("rings") or []
        if not R:
            continue
        p = xz(R[0])
        g = shapely.Polygon(p)
        g = g if g.is_valid else g.buffer(0)
        c = g.representative_point() if not g.is_empty else None
        if c is None or not v_oblasti(c.x, c.y):
            continue
        a = q["attributes"]
        k = np.round((np.asarray(g.exterior.coords if g.geom_type == "Polygon" else max(g.geoms, key=lambda e: e.area).exterior.coords)[:-1] - (X0, Z0)) * 10).astype(int)
        d = np.diff(k, axis=0, prepend=np.zeros((1, 2), int))
        rok = datetime.datetime.fromtimestamp(a["dokonceni"] / 1000, datetime.timezone.utc).year if a["dokonceni"] is not None else 0
        ad = sorted(A.get(a["kod"], []), key=lambda e: (e[2], e[0]))
        S.append([round(c.x, 1), round(c.y, 1), round(g.area), a["typstavebnihoobjektukod"], a["zpusobvyuzitikod"] or 0, rok if 1200 < rok < 2027 else 0, KCE.get(a["druhkonstrukcekod"], ""), a["pocetbytu"] or 0, a["pocetpodlazi"] or 0, a["podlahovaplocha"] or 0,
                  KAN.get(a["pripojenikanalizacekod"], ""), PLY.get(a["pripojeniplynkod"], ""), {1: "vodovod", 2: "bez vodovodu"}.get(a["pripojenivodovodkod"], ""), {1: 1, 2: -1}.get(a["vybavenivytahemkod"], 0), TEP.get(a["zpusobvytapenikod"], ""),
                  cp.get(int(a["identifikacniparcela"] or 0), ""), ad, a["cisladomovni"] or "", d.ravel().tolist(), a["kod"], a["obestavenyprostor"] or 0])
        G.append(g)
    # dům modelu, ve kterém objekt leží
    t = STRtree([d["g"] for d in D])
    dg = [d["g"] for d in D]
    i, j = t.query(np.array(G, object), predicate="intersects")
    pl = shapely.area(shapely.intersection(np.array(G, object)[i], np.array(dg, object)[j]))
    nej = {}
    for a, b, p in zip(i, j, pl):
        if p > max(4, .15 * min(G[a].area, dg[b].area)) and p > nej.get(a, (0, 0))[0]:
            nej[a] = (p, int(b))
    for a, s in enumerate(S):
        s.append(nej.get(a, (0, -1))[1])
    print("objektů registru", len(S), "s domem v modelu", len(nej), "s adresou", sum(1 for s in S if s[16]))
    dm = []
    for d in D:
        c = d["g"].representative_point()
        u = U.get(str(d["id"]), {})
        dm.append([d["id"], round(c.x, 1), round(c.y, 1), round(d["zem"], 2), round(d["nah"], 2), round(d["g"].area), u.get("t", ""), u.get("d", {}), u.get("o", {})])
    with open(WEB + "vykres_registr.bin", "w", encoding="utf-8") as f:
        json.dump(dict(obj=S, domy=dm), f, ensure_ascii=False, separators=(",", ":"))
    print("vykres_registr.bin %.2f MB, domů %d" % (os.path.getsize(WEB + "vykres_registr.bin") / 1e6, len(dm)))
    # parcely po metru: číslo v pořadí seznamu ve vykres_mapa.json + 1
    P = json.load(open(OUT + "vykres_mapa.json", encoding="utf-8"))["parcely"]
    kl = {}
    for q in parc:
        a = q["attributes"]
        kl.setdefault((a["cisloparcely"], int(a["katastralniuzemi"])), []).append(q)
    Z = []
    for n, p in enumerate(P):
        for q in kl.get((p[3], p[7]), ()):
            Z.append((n + 1, [np.round((xz(r) - (X0, Z0)) * 16 - 8).astype(np.int32) for r in q["geometry"]["rings"]]))
    Z.sort(key=lambda e: -cv2.contourArea(e[1][0]))
    r = np.zeros((2816, 4480), np.int32)
    for n, R in Z:
        cv2.fillPoly(r, R, n, shift=4)
    print("parcel v rastru", len(np.unique(r)) - 1, "z", len(P))
    im = np.zeros((*r.shape, 3), np.uint8)
    im[..., 2], im[..., 1] = r & 255, r >> 8             # OpenCV má pořadí BGR
    cv2.imwrite(WEB + "vykres_parc.webp", im, [cv2.IMWRITE_WEBP_QUALITY, 101])
    print("vykres_parc.webp %d kB" % (os.path.getsize(WEB + "vykres_parc.webp") // 1024))


if __name__ == "__main__":
    sys.exit(main())
