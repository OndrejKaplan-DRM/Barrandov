"""Skutečný odstín nátěru a poznání panelu bez zateplení.

Barvy odečtené z leteckého a uličního snímkování jsou zředěné: vzduch mezi letadlem a domem, rozmazaná textura a okolní omítka v témže poli
z limetkové udělaly šedozelenou. Srovnání se sedmi domy na uličních fotkách (Panoramax): v logaritmu poměru složek k jasu chybí činitel 1,7–2,4
a stěny jsou proti fotkám o 7 % modřejší.
"""
import numpy as np
import shapely
from shapely import STRtree

LW = np.array([.2126, .7152, .0722])
BILA = np.array([1.05, 1.0, .94])                        # vyvážení bílé letecké textury podle šedých stěn na fotkách
STROP = .80                                              # víc světla než čerstvá bílá žádný nátěr neodrazí


def hk(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def pestrost(c):
    l = np.log(np.maximum(c, .008))
    return np.abs(l - l.mean(-1, keepdims=True)).max(-1)


def syte(pal):
    """Paleta lineárních barev s vrácenou sytostí; šedé a bílé stěny se nemění (jen vyvážení bílé)."""
    c = np.maximum(np.asarray(pal, float) * BILA, .008)
    y = c @ LW
    ch = pestrost(c)
    g = 1 + 1.15 * hk(.15, .32, ch) * (1 - .45 * hk(.35, .95, ch))
    q = (c / y[:, None]) ** g[:, None]
    cerv = hk(.28, .50, (c[:, 0] - c[:, 1]) / c[:, 0]) * hk(.12, .30, ch)       # cihlové, starorůžové a oranžové stěny vyšly na leteckém snímku na slunci dvakrát světlejší
    q *= (y * (1 - .48 * cerv) / (q @ LW))[:, None]
    q[:, 2] *= np.where((q[:, 1] > q[:, 0] * 1.25) & (q[:, 1] > q[:, 2] * 1.2), .5, 1)      # do zelené se modrá ze vzduchu přimíchá nejvíc
    return np.clip(q * np.minimum(1, STROP / q.max(1))[:, None], .012, STROP)


def holy_panel(domy, soused=.8):
    """Domy bez zateplení: řada je celá šedá, nebo má původní okrové a hnědé pole vedle šedého panelu. Zateplené domy mají bílou nebo sytý nátěr.

    domy = {id: (půdorys, výška, indexy stěn, paleta)}"""
    ids = list(domy)
    P = np.array([domy[k][0] for k in ids], object)
    v = np.array([domy[k][1] for k in ids])
    otec = list(range(len(ids)))

    def koren(i):
        while otec[i] != i:
            i = otec[i]
        return i

    t = STRtree(P)
    for i in range(len(ids)):
        for j in t.query(shapely.buffer(P[i], soused), predicate="intersects"):
            if abs(v[i] - v[j]) < 14:
                otec[koren(i)] = koren(int(j))
    G = {}
    for i in range(len(ids)):
        G.setdefault(koren(i), []).append(i)
    out, sede, okrove = set(), 0, 0
    for g in G.values():
        C, w = [], []
        for i in g:
            _, _, J, pal = domy[ids[i]]
            n = np.bincount(np.concatenate([q.ravel() for q in J.values()]), minlength=len(pal)).astype(float)
            C.append(pal)
            w.append(n / n.sum() * shapely.area(P[i]) * v[i])
        C, w = np.concatenate(C), np.concatenate(w)
        w /= w.sum()
        ch, y = pestrost(C), C @ LW
        zemita = (ch > .25) & (C[:, 0] > C[:, 1]) & (C[:, 1] > C[:, 2] * 1.12) & (C[:, 1] > .40 * C[:, 0])
        seda = (ch < .24) & (y > .08) & (y < .64)
        if w[seda].sum() > .93 and (w * y).sum() < .42:
            sede += len(g)
        elif w[zemita].sum() > .22 and w[seda].sum() > .25 and w[zemita | seda].sum() > .88:
            okrove += len(g)
        else:
            continue
        out |= {ids[i] for i in g}
    print("bez zateplení: šedých", sede, "okrových", okrove, "z", len(ids))
    return out
