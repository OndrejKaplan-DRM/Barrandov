"""Barevné vložky mezi okny a falešná okna na sytých stěnách.

Čtení průčelí hledá okno jako místo jiné než zeď. Oranžová výplň mezi dvěma okny (typická pro zateplené paneláky) se proto četla jako sklo a dům přišel
o barvy; na oranžovém skvrnitém plechu haly vznikala okna, která tam nejsou. Sklo, závěs ani strom nemá sytou teplou barvu, výplň ano.

python3 vlozky.py  → vlozky.pkl {(dům, stěna): {"pryc": {pořadí oken}, "skla": {pořadí: [(x0, x1), …]}, "vlozky": [(pořadí, x0, x1, barva)]}}
"""
import os
import pickle
from collections import defaultdict
from multiprocessing import Pool

import numpy as np

import fasada
from barvy import globalne
from spolecne import DATA, uloz, vystup

RES = fasada.RES
RAMPA = np.array([.150, .155, .160])                     # krčky nakládacích ramp na nich (12,5 m) mají šedý plech
PLAST = np.array([.47, .115, .040])                       # průměrná barva pláště domů MOZAIKA, vzor kreslí shader (src/domy.js, styl 8)
NEJMENSI, SKLO = .4, .35                                 # nejužší uznaná vložka a nejužší sklo, které má smysl kreslit [m]


def syta(c):
    """Červená, oranžová nebo žlutá, jakou nemá sklo, závěs za sklem ani strom (lineární RGB)."""
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return (r > .13) & (b < .50 * r) & (g < 1.02 * r) & (g > .10 * r) & (r - b > .10)


def odecti(a, zakaz):
    """Části úseku a mimo zakázané úseky."""
    o = [a]
    for z0, z1 in zakaz:
        o = [q for x0, x1 in o for q in ((x0, min(x1, z0)), (max(x0, z1), x1)) if q[1] - q[0] > .02]
    return o


def stena(w, f):
    w, _ = fasada.srovnej(w)
    r = fasada.rozbor(w, f["P"])
    if r is None:
        return None
    M, n, P, zed = r["M"], r["n"], f["P"], r["zed"]
    vl, jako_zed = [], defaultdict(float)
    for k, q in enumerate(f["okna"]):
        s = f["yp"] - f["par"] + q["r"]                  # spodní hrana okna pod horní hranou stěny
        j0, j1 = int(round((s - q["h"] + .15) / P * n)), int(round((s - .15) / P * n))
        c0, c1 = max(0, int(round(q["x0"] / RES))), min(M.shape[1], int(round(q["x1"] / RES)))
        if c1 - c0 < 4:
            continue
        pas = M[np.arange(j0, max(j1, j0 + 3)) % n][:, c0:c1]
        C = np.median(pas, 0)
        for a, e in fasada.useky(syta(C), 1):
            if (e - a) * RES < NEJMENSI:
                continue
            c, z = np.median(C[a:e], 0), np.median(zed[c0 + a:c0 + e], 0)
            d = np.log(np.maximum(c, .01)) - np.log(np.maximum(z, .01))
            if np.abs(d - d.mean()).max() < .35:
                jako_zed[k] += (e - a) * RES             # stejný odstín jako zeď kolem: tady okno není
            elif syta(np.median(pas[:, a:e], 1)).mean() > .7:        # barva po celé výšce okna, ne pruh pod ním
                vl.append((k, (c0 + a) * RES, (c0 + e) * RES, np.minimum(np.exp(globalne(np.log(np.maximum(c, .01)))), .8)))
    pryc = {k for k, s in jako_zed.items() if s > .55 * (f["okna"][k]["x1"] - f["okna"][k]["x0"])}
    vl = [v for v in vl if v[0] not in pryc]
    skla = {}
    for k in {v[0] for v in vl}:
        o, vse = f["okna"][k], [(v[1] - .04, v[2] + .04) for v in vl]
        kusy = []
        for x0, x1 in odecti((float(o["x0"]), float(o["x1"])), vse):
            if x1 - x0 < .7:                             # sklo vedle vložky bývá širší, než se přečetlo: protáhnout ven, kde nic není
                vlevo, vpravo = any(abs(x0 - v[1]) < .06 for v in vse), any(abs(x1 - v[0]) < .06 for v in vse)
                jine = [(q["x0"], q["x1"]) for j, q in enumerate(f["okna"]) if j != k and j not in pryc] + vse
                if vpravo and not vlevo:
                    x0 = max([x1 - .9, .1] + [q[1] + .1 for q in jine if q[1] <= x0 + .05])
                elif vlevo and not vpravo:
                    x1 = min([x0 + .9, M.shape[1] * RES - .1] + [q[0] - .1 for q in jine if q[0] >= x1 - .05])
            if x1 - x0 >= SKLO:
                kusy.append((round(x0, 2), round(x1, 2)))
        skla[k] = kusy
    return dict(pryc=pryc, skla=skla, vlozky=vl) if pryc or vl else None


def dum(a):
    b, S = a
    p = DATA + "fas/%d.pkl" % b
    if not os.path.exists(p):
        return []
    with open(p, "rb") as f:
        W = pickle.load(f)["walls"]
    return [((b, i), v) for i, f in S.items() if i < len(W) for v in (stena(W[i], f),) if v]


def uprav(f, v, mozaika=False):
    """Odečet průčelí s vložkami: okna rozdělená, falešná pryč, výplně jako zvláštní okna s barvou (klíč `vlozka`)."""
    if mozaika:
        return dict(f, okna=[])
    if not v:
        return f
    o = []
    for k, q in enumerate(f["okna"]):
        if k in v["pryc"]:
            continue
        o += [dict(q, x0=x0, x1=x1) for x0, x1 in v["skla"][k]] if k in v["skla"] else [q]
        o += [dict(q, x0=x0, x1=x1, vlozka=c) for j, x0, x1, c in v["vlozky"] if j == k]
    return dict(f, okna=o)


def main():
    G = defaultdict(dict)
    for (b, i), f in vystup("fasady3.pkl").items():
        if i < 10000 and f.get("okna") and not f.get("rucni"):
            G[b][i] = f
    with Pool(2) as p:
        V = dict(x for L in p.imap_unordered(dum, list(G.items()), chunksize=8) for x in L)
    uloz("vlozky.pkl", V)
    print("barevných vložek", sum(len(v["vlozky"]) for v in V.values()), "na", len({k[0] for k, v in V.items() if v["vlozky"]}), "domech; falešných oken na syté stěně",
          sum(len(v["pryc"]) for v in V.values()), "na", len({k[0] for k, v in V.items() if v["pryc"]}), "domech")


if __name__ == "__main__":
    main()
