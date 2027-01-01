"""Výlohy provozoven z mapy: kde visí nápis (tabule.py podle bodů z OpenStreetMap), tam má přízemí skutečný parter – sklo, rámy, dveře a vnitřek podle druhu.

Nápis už je nad dveřmi správného domu, takže stěna, místo i horní hrana výlohy jsou dané. Délka výlohy je odhad podle druhu provozovny, nejvýš do půlky
vzdálenosti k sousední; skutečné vchody domů (vchody.json) zůstávají volné. Volá vylohy.py; stěny zadané ručně podle fotek mají přednost.
"""
import json
import os

import numpy as np

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
BILA, ANTRACIT, HNEDA, HLINIK, ZELENA = (.66, .655, .63), (.075, .080, .085), (.085, .042, .022), (.40, .41, .42), (.020, .075, .045)
POZADI = ((.72, .71, .68), (.05, .26, .11), (.06, .14, .42), (.50, .03, .03), (.72, .47, .05), (.05, .05, .055), (.20, .10, .05))      # barvy nápisů z tabule.py
# nápis: (druh vnitřku v parter.js, podtyp, délka výlohy [m], barevný pás nad sklem)
DRUH = {
    "SUPERMARKET": (0, 0, 15., 1), "POTRAVINY": (5, 0, 7., 1), "FARMÁŘSKÉ POTRAVINY": (5, 0, 5., 0), "DROGERIE": (3, 0, 9., 1), "LÉKÁRNA": (3, 0, 6.5, 0),
    "ZDRAVOTNICKÉ POTŘEBY": (3, 0, 5., 0), "ZDRAVÁ VÝŽIVA": (5, 0, 4.5, 0), "POTŘEBY PRO ZVÍŘATA": (5, 0, 5.5, 0), "DOMÁCÍ POTŘEBY": (5, 0, 6.5, 1), "PAPÍRNICTVÍ": (5, 0, 4.5, 0),
    "ELEKTRO": (5, 4, 5., 0), "JÍZDNÍ KOLA": (5, 4, 7., 0), "SPORT": (5, 3, 5., 0), "ODĚVY": (5, 3, 6., 0), "OBUV": (5, 0, 5., 0), "OPRAVA OBUVI": (5, 0, 3.5, 0), "DÁRKY": (5, 0, 4., 0),
    "ŽELEZÁŘSTVÍ": (5, 4, 6.5, 0), "BYTOVÉ DOPLŇKY": (5, 3, 5., 0), "OPTIKA": (3, 0, 5., 0), "KVĚTINY": (5, 1, 4.5, 0), "PEKÁRNA": (5, 2, 4.5, 0), "CUKRÁRNA": (5, 2, 5., 0),
    "ZMRZLINA": (5, 2, 3.5, 0), "TISK A TABÁK": (5, 0, 3.5, 1), "VINOTÉKA": (5, 5, 4.5, 0), "KREJČOVSTVÍ": (5, 3, 3.5, 0), "PRÁDELNA": (9, 1, 4.5, 0), "KADEŘNICTVÍ": (9, 0, 4.5, 0),
    "KOSMETIKA": (9, 0, 3.8, 0), "RESTAURACE": (1, 0, 9., 0), "KAVÁRNA": (1, 0, 6., 0), "HOSPODA": (1, 0, 7., 0), "BAR": (1, 0, 5., 0), "OBČERSTVENÍ": (1, 0, 5., 0),
    "BANKA": (4, 0, 7., 0), "POŠTA": (4, 0, 7., 1), "PŮJČOVNA": (4, 0, 4., 0), "ORDINACE": (4, 0, 3.5, 0), "ZUBNÍ ORDINACE": (4, 0, 4., 0), "VETERINA": (4, 0, 4.5, 0),
    "JAZYKOVÁ ŠKOLA": (4, 0, 4.5, 0), "KNIHOVNA": (5, 6, 9., 0), "FITNESS": (2, 0, 8., 0), "BOWLING": (2, 0, 5., 0),
}
DVERE, MIN = .78, 1.5                                       # půl šířky volného místa u skutečného vchodu, nejužší výloha [m]


def _stena(info, x, z, az):
    n = np.array([np.sin(az), np.cos(az)])
    best = None
    for w in info:
        if np.dot(w["n"], n) < .96 or w.get("y0", -999) > w["g"] + 1.2:
            continue
        d, u = abs(np.dot(w["n"], (x, z)) - float(w["d"])), np.dot(w["ex"], (x, z)) - float(w["u0"])
        if d < .4 and -.2 < u < w["sir"] + .2 and (best is None or d < best[0]):
            best = d, w, float(u)
    return best and best[1:]


def _volno(a, b, zavory):
    """Úsek [a, b] bez zakázaných míst."""
    U = [(a, b)]
    for c, d in zavory:
        U = [q for s, e in U for q in ((s, min(e, c)), (max(s, d), e)) if q[1] - q[0] > 0]
    return U


def _okna(w, a, b, hor):
    """Přízemní okna fasády, která úsek protíná jen zčásti: [(od, do)] – výloha je má zakrýt celá, nebo vynechat."""
    o = []
    for q in w["okna"]:
        for k in range(int(w["nk"])):
            if int(q[8]) >> k & 1:
                d = w["yp"] + k * w["P"] - q[2]             # spodní hrana okna pod horní hranou stěny
                if d > hor + .05 and q[1] > a and q[0] < b:
                    o.append((float(q[0]), float(q[1])))
    return o


def vse(info):
    try:
        with open(W + "objekty.json", encoding="utf-8") as f:
            N = json.load(f)["tabule"]["napisy"]
        with open(W + "vchody.json", encoding="utf-8") as f:
            V = json.load(f)["v"]
    except (OSError, KeyError):
        return {}
    S = {}
    for x, y, z, az, sir, vys, text, barva in N:
        q = DRUH.get(text) and _stena(info, x, z, az)
        if q:
            S.setdefault((q[0]["b"], q[0]["w"]), (q[0], []))[1].append((q[1], y - vys / 2, sir, text, barva))
    out, n = {}, 0
    for k, (w, L) in S.items():
        L.sort(key=lambda q: q[0])
        ex, nn, W_ = np.array(w["ex"]), np.array(w["n"]), float(w["sir"])
        vch = [float(np.dot(ex, (v[0], v[1])) - w["u0"]) for v in V if v[8] == k[0] and abs(np.dot(nn, (v[0], v[1])) - w["d"]) < 1.2 and np.dot(nn, (np.sin(v[3]), np.cos(v[3]))) > .9]
        pole = []
        for i, (u, dole, sn, text, barva) in enumerate(L):
            dr, pod, delka, pas = DRUH[text]
            a = max(.12, u - delka / 2, (u + L[i - 1][0]) / 2 + .1 if i else 0)
            b = min(W_ - .12, u + delka / 2, (u + L[i + 1][0]) / 2 - .1 if i + 1 < len(L) else 1e9)
            if b - a < delka * .7:                           # u kraje stěny se výloha natáhne na druhou stranu, kde je místo
                if i == 0 and b - u < delka * .5:
                    a = max(.12, b - delka)
                if i + 1 == len(L) and u - a < delka * .5:
                    b = min(W_ - .12, a + delka)
            hor = float(w["y1"]) - dole + .05                 # horní hrana skla těsně pod nápisem
            zem = float(w["y1"]) - float(w["g"])
            if zem - hor < 1.9:
                continue
            hor = max(hor, zem - 3.3)
            for q in w["okna"]:                               # vyšší okna fasády by nad výlohou vykukovala: sklo sahá až k jejich horní hraně
                for kk in range(int(w["nk"])):
                    d = w["yp"] + kk * w["P"] - q[2]
                    if int(q[8]) >> kk & 1 and q[1] > a and q[0] < b and d > hor + .3 and hor - 1. < d - q[3] < hor + .05:
                        hor = d - q[3] - .06
            ram = (ANTRACIT, BILA, HNEDA, HLINIK, ANTRACIT, ZELENA)[(k[0] + i * 3 + len(text)) % 6] if dr != 1 else (HNEDA, ANTRACIT, ZELENA)[(k[0] + i) % 3]
            kusy = _volno(a, b, [(v - DVERE - .12, v + DVERE + .12) for v in vch if a - 1 < v < b + 1])
            moje = not any(a - .6 < v < b + .6 for v in vch)      # vlastní dveře jen tam, kde na stěně žádné nejsou
            for s, e in kusy:
                for c, d in _okna(w, s, e, hor):
                    if c < s < d:
                        s = c - .06 if d - s > .5 * (d - c) and c - .06 > .1 and not any(c - .9 < v < d + .9 for v in vch) and not pole else min(d + .06, e)
                    if c < e < d:
                        e = d + .06 if e - c > .5 * (d - c) and d + .06 < W_ - .1 and i + 1 == len(L) and not any(c - .9 < v < d + .9 for v in vch) else max(c - .06, s)
                if e - s < MIN:
                    continue
                q = dict(x=(round(s, 2), round(e, 2)), y=hor, d=dr, n=max(1, round((e - s) / 1.45)), ram=ram, pod=pod, sokl=.32 if dr not in (4, 1) or k[0] % 2 else .08)
                if pas and zem - hor > 2.7:
                    q["pas"] = (.42, POZADI[barva])
                if moje and e - s > 2.6:
                    c = min(max(s + .1, u - .5), e - 1.1)
                    q["dv"], moje = (round(c, 2), round(c + 1., 2), 10 + dr), False
                pole.append(q)
                n += 1
        if pole:
            out[k] = dict(zed=(.5, .5, .5), vzor=0, zdi=[], pole=pole)
    print("výloh podle mapy", n, "na stěnách", len(out))
    return out
