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
BILA_N = np.array([1.01, 1., .975])
STROP = .80                                              # víc světla než čerstvá bílá žádný nátěr neodrazí


def hk(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def pestrost(c):
    l = np.log(np.maximum(c, .008))
    return np.abs(l - l.mean(-1, keepdims=True)).max(-1)


def syte(pal, rucni=()):
    """Paleta lineárních barev s vrácenou sytostí; šedé a bílé stěny se nemění (jen vyvážení bílé), barvy zapsané ručně vůbec."""
    c0 = np.maximum(np.asarray(pal, float), .008)
    c = c0 * (BILA_N + (BILA - BILA_N) * hk(.02, .12, pestrost(c0))[:, None])      # bílá omítka je na uličních fotkách neutrální, teplý posun patří jen barvám
    y = c @ LW
    ch = pestrost(c)
    jasne = hk(.85, 1.35, ch)                                 # sytý pruh na bílé stěně (oranžový, červený) přečetla textura skoro správně
    g = 1 + 1.15 * hk(.15, .32, ch) * (1 - .45 * hk(.35, .95, ch)) * (1 - .82 * jasne)
    q = (c / y[:, None]) ** g[:, None]
    cerv = hk(.28, .50, (c[:, 0] - c[:, 1]) / c[:, 0]) * hk(.12, .30, ch) * (1 - jasne)       # cihlové, starorůžové a oranžové stěny vyšly na leteckém snímku na slunci dvakrát světlejší
    q *= (y * (1 - .48 * cerv) / (q @ LW))[:, None]
    q[:, 2] *= np.where((q[:, 1] > q[:, 0] * 1.25) & (q[:, 1] > q[:, 2] * 1.2), .5, 1)      # do zelené se modrá ze vzduchu přimíchá nejvíc
    q = np.clip(q * np.minimum(1, STROP / q.max(1))[:, None], .012, STROP)
    for r in rucni:
        m = np.abs(np.asarray(pal, float) - r).max(1) < 1e-6
        q[m] = r
    return q


def mladsi(steny, rok):
    """Dům z doby po panelácích: patro má aspoň 2,9 m (panelové 2,8 m). Rok sám nestačí, v registru mají i paneláky z 80. let rok 2000."""
    P = [(w["sir"] * w["vys"], w["P"]) for w in steny.values() if len(w["okna"]) and w.get("sir") and w.get("vys", 0) > 6 and w["P"] < 3.4]
    if not P or rok is not None and rok < 1995:
        return False
    P.sort(key=lambda a: a[1])
    c = np.cumsum([a for a, _ in P])
    return P[int(np.searchsorted(c, c[-1] / 2))][1] >= (2.88 if rok else 2.93)


def zatepleny(k):
    """Stáří nátěru zatepleného domu: 0,01 = dávno, 0,09 = nedávno (do shaderu jako zlomek čísla povrchu)."""
    return .01 + .08 * np.random.RandomState((abs(int(k)) + 11) % 2**31).rand()


def syrovy(pal, rucni=(), J=None):
    """Nezateplený panel: na snímku stěny je na slunci přepálený do béžova a ve stínu skoro černý. Skutečná odrazivost podle uliční fotky
    pod mrakem (věžák 170246: průčelí .28, hnědý štít .12) leží v užším rozsahu; poměr složek přečetl snímek správně, sytost se nepřidává."""
    o = np.array(pal, float)
    lum = o @ (.2126, .7152, .0722)
    n = np.bincount(np.concatenate([np.ravel(q) for q in J.values()]), minlength=len(o)) if J else np.ones(len(o))
    L0 = lum[np.argmax(n * (lum > .05))]                 # pole průčelí; tmavší díly jsou na všech třech uličních fotkách cihlově hnědé (štíty, atika, svislé pruhy)
    for i, c in enumerate(o):
        L = float(lum[i])
        if L > .02 and not any(np.abs(np.asarray(r) - c).max() < .004 for r in rucni):
            teply = np.log(max(c[0], 1e-3) / max(c[2], 1e-3))
            if L < .66 * L0 and teply > -.08:
                h = np.array([.238, .121, .100]) * np.clip((L / (.5 * L0)) ** .35, .75, 1.25)
                o[i] = np.clip(h, .03, .5)
            else:
                h = c / L
                if teply > -.25:                         # vymývaný beton je béžový, ne šedý
                    h = .35 * h + .65 * np.array([1.145, 1., .785])
                o[i] = np.clip(h * .276 * (L / .597) ** .44, .03, .5)
    return o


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
