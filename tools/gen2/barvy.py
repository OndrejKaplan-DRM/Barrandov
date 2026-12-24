"""Barvy fasád: šumové vzorky polí → čisté svislé pásy a vodorovné pruhy s několika barvami na dům.

Barva sloupce je medián přes patra (stíny stromů a domů tak vypadnou); odchylka patra se uzná jen u souvislého
obdélníku s jiným odstínem. Výstup barvy.pkl: {dům: ({stěna: index polí}, paleta lineárních barev)}.
"""
import math
import pickle
import sys
from collections import defaultdict
from multiprocessing import Pool

import numpy as np

from fasada import LW, okna
from spolecne import DATA, uloz, vystup


def rozdil(a, b, jas=.34, odst=.085):
    d = a - b
    j = d.mean(-1)
    c = np.abs(d - j[..., None]).max(-1)
    return np.maximum(np.abs(j) / jas, c / odst)


def vmed(x, w):
    """Vážený medián po složkách."""
    if len(x) == 0:
        return np.full(3, np.nan)
    o = np.zeros(3)
    for c in range(3):
        i = np.argsort(x[:, c])
        s = np.cumsum(w[i])
        o[c] = x[i[np.searchsorted(s, s[-1] / 2)], c]
    return o


def sloupce(l, v, b):
    """Barva každého svislého pásku pro pás b (0 okenní, 1 parapet), pak spojení do úseků stálé barvy."""
    R, C = l.shape[:2]
    r = np.arange(b, R, 2)
    vys = np.ones(len(r))
    if len(r) > 4:
        vys[-2:] = .15                                   # spodní patra bývají ve stínu keřů
        vys[-1:] = .05
    k = np.full((C, 3), np.nan)
    w = np.zeros(C)
    for x in range(C):
        m = v[r, x] > 0
        if m.any():
            k[x] = vmed(l[r[m], x], v[r[m], x] * vys[m] + 1e-6)
            w[x] = (v[r[m], x] * vys[m]).sum()
    return k, w


def useky1d(k, w, minw):
    """Spojování sousedů podle podobnosti (hladově od nejpodobnějších)."""
    U = [[x, x + 1, (float(k[x][0]), float(k[x][1]), float(k[x][2])), float(w[x])] for x in range(len(k)) if k[x][0] == k[x][0]]
    if not U:
        return []

    def r(p, q):
        a, b = p[2], q[2]
        d0, d1, d2 = a[0] - b[0], a[1] - b[1], a[2] - b[2]
        j = (d0 + d1 + d2) / 3
        v = max(abs(j) / .34, max(abs(d0 - j), abs(d1 - j), abs(d2 - j)) / .085)
        return v * .45 if min(p[1] - p[0], q[1] - q[0]) < minw else v
    d = [r(U[i], U[i + 1]) for i in range(len(U) - 1)]
    while d:
        m = min(d)
        if m > 1:
            break
        i = d.index(m)
        a, b = U[i], U[i + 1]
        s = a[3] + b[3] + 1e-9
        U[i:i + 2] = [[a[0], b[1], tuple((x * a[3] + y * b[3]) / s for x, y in zip(a[2], b[2])), s]]
        del d[i]
        if i > 0:
            d[i - 1] = r(U[i - 1], U[i])
        if i < len(U) - 1:
            d[i] = r(U[i], U[i + 1])
    return [[a, b, np.array(q), s] for a, b, q, s in U]


def stena(r):
    """Pole barev stěny (řádky × pásky × 3, log) bez šumu + váha."""
    p, v = r["pole"], np.where(np.isfinite(r["pole"][..., 0]), r["vaha"], 0)
    l = np.log(np.maximum(np.nan_to_num(p, nan=.1), .015))
    R, C = v.shape
    out = np.full((R, C, 3), np.nan)
    if v.sum() < 30:
        return None
    k, w = sloupce(l, v, 1)
    k0, w0 = sloupce(l, v, 0)
    if not np.isfinite(k[:, 0]).any():
        k, w = k0, w0
    U = useky1d(k, w, 3)
    if not U:
        return None
    x_ = np.full((C, 3), np.nan)
    for a, c, q, s in U:
        x_[a:c] = q
    m = np.isfinite(x_[:, 0])
    if not m.all():                                      # zakrytá místa převezmou barvu nejbližšího pásku
        i = np.flatnonzero(m)
        x_ = x_[i[np.abs(np.arange(C)[:, None] - i[None]).argmin(1)]]
    out[1::2] = x_[None]
    # okenní pás: jinak barevné jen celé meziokenní pilíře s výrazně jiným odstínem
    y_ = x_.copy()
    zn = np.isfinite(k0[:, 0]) & (w0 > 0)
    z = np.flatnonzero(np.diff(np.r_[0, zn.astype(int), 0]))
    for a, c in zip(z[::2], z[1::2]):
        q = vmed(k0[a:c], w0[a:c] + 1e-9)
        if rozdil(q, vmed(x_[a:c], np.ones(c - a))) > 2.1 and w0[a:c].sum() > 60:
            y_[max(0, a - 1):c + 1] = q
    out[0::2] = y_[None]
    # barevné pruhy a pole po patrech: v řádku souvislý úsek s jiným odstínem než má sloupec; osamělá skvrna se neuzná
    kand = []
    for x in range(R):
        i = np.flatnonzero(v[x] > 6)
        if len(i) < 4:
            continue
        nb = i[np.abs(np.arange(C)[:, None] - i[None]).argmin(1)]
        for a, c, q, s in useky1d(l[x, nb], v[x, nb] + 1., 3):
            if (c - a) * .3 < 1.7 or len(np.intersect1d(i, np.arange(a, c))) < 3:
                continue
            d = q - np.average(out[x, a:c], 0)
            j = d.mean()
            ch = np.abs(d - j).max()
            dole = x >= R - 6
            if ch > (.34 if dole else .17) and not (dole and q[1] > q[0] + .05 and q[1] > q[2]) or abs(j) > .85 and not dole:
                kand.append((x, a, c, q))
    for n, (x, a, c, q) in enumerate(kand):
        stejne = [(y, e, f) for m, (y, e, f, z) in enumerate(kand) if m != n and rozdil(q, z) < 1.25]
        svisle = {y for y, e, f in stejne if min(c, f) - max(a, e) > .6 * min(c - a, f - e)}
        if (c - a) > .62 * C or len({y // 2 for y, _, _ in stejne} - {x // 2}) >= 2 or len(svisle) >= 2:
            out[x, a:c] = q
    return out


def zelene(l):
    """Žlutozelená listí v log RGB."""
    return (l[..., 1] - l[..., 0] > .10) & (l[..., 1] - l[..., 2] > .40)


def _modre(l):
    """Modrý nádech v log RGB."""
    return (l[..., 0] - l[..., 1] < -.10) & (l[..., 2] - l[..., 1] > .08)


def globalne(l):
    """Průměrný převod barev leteckého modelu na skutečné: sytější a teplejší (změřeno na 547 stěnách s uličními snímky), jas beze změny.
    Do 23. 12. se světlé omítky tmavily na 0,4–0,45; na snímcích ze stejných domů mají 0,6–0,65, takže bílé domy byly šedé."""
    j = l.mean(-1, keepdims=True)
    c = l - l[..., 1:2]
    k = np.exp(-(np.abs(c).max(-1) / .55) ** 2)          # zesílení platí pro bledé omítky; cihla a oranžová jsou syté už na snímku
    c = np.stack([c[..., 0] * (1 + .45 * k) + .035 * k, 0 * c[..., 1], c[..., 2] * (1 + .2 * k) - .045 * k], -1)
    c = c - c.mean(-1, keepdims=True)
    return np.minimum(1.05 * j - .06, np.log(.72)) + c


SVETLO = np.array([-.50, -.05, .55])                     # směr od oranžové k modré: světlo oblohy ve stínu


def bez_nadechu(o, m, k):
    """Místo, které bylo ve stínu méně modré než zbytek stěny, by po odečtu modré (k) bylo oranžové: rozdíl v mezích odečtu je světlo, ne barva."""
    d = o - m
    c = ((d - d.mean(-1, keepdims=True)) @ SVETLO / (SVETLO @ SVETLO))[..., None]
    return np.where((c < .1) & (c > -max(k, 0) - .15), o - c * SVETLO, o)


MODRE = (165435,)                                        # světle modré domy ověřené pohledem
MOZAIKA = {173869}                                       # hala ateliérů s oranžovým skvrnitým pláštěm
TMAVE = (171337,)                                        # otevřený přístřešek: tmavé průčelí je skutečné, ne koruny stromů


def dum(S, foto=None, modry=False, hladit=False, skvrnity=False):
    O, hl = {}, {}
    for i, r in S.items():
        o = stena(r)
        if o is None:
            continue
        O[i] = o
        x = o.reshape(-1, 3)
        x = x if len(x) < 700 else x[np.random.RandomState(1).choice(len(x), 700, replace=False)]
        s = (rozdil(x[:, None], x[None]) < .7).sum(1)
        k = rozdil(x[s.argmax()], x) < .7
        hl[i] = (x[k].mean(0), r["slunce"], r["vaha"].sum(), k.mean())
    if not O:
        return None
    # modrá, kterou nepotvrdí žádná skutečně osluněná stěna, je světlo oblohy ve stínu (i ve vrženém stínu na jižní straně), ne nátěr;
    # stín barvu jen ztmaví a zamodří, proto je u domu s bílými stěnami tmavší modrá stěna bílá stěna ve stínu
    bile = [h for h in hl.values() if not _modre(h[0])]
    zaklad = max(bile, key=lambda h: h[2] * (.4 + h[1]), default=None)
    if modry or sum(h[2] for h in bile) < .3 * sum(h[2] for h in hl.values()):
        zaklad = None
    svetle = {i for i, h in hl.items() if h[1] > .6 and h[0].mean() > np.log(.3) and not (zaklad is not None and _modre(h[0]) and h[0].mean() < zaklad[0].mean() - .25)}
    jista = [_modre(O[i]).mean() for i in svetle]
    for i in O if zaklad is not None or not svetle and not modry else ():
        m, su, v, q = hl[i]
        if i in svetle or not _modre(m):
            continue
        cil = zaklad[0] if zaklad is not None else np.array([.01, 0., -.01]) + m.mean()
        d = cil - m
        d = d if su > .6 else d - d.mean()               # vržený stín srovnat i jasem
        O[i] = bez_nadechu(O[i] + d, m + d, float(-(d - d.mean()) @ SVETLO / (SVETLO @ SVETLO)))
        hl[i] = (m + d, min(su, .5), v, q)
    t = SVETLO
    # stinná stěna, která se od některé osluněné liší jen tmavostí a nádechem oblohy, má tutéž omítku (bílý dům není na severu modrošedý)
    slu, hotove = [(h[0], h[2]) for h in hl.values() if h[1] > .6 and h[2] > 800], set()
    vse = sum(q[1] for q in slu)
    for i in O:
        m, su, v, q = hl[i]
        nej = None
        for s, vaha in slu if su <= .6 else ():
            d = s - m
            j = d.mean()
            k = float(-(d - j) @ t / (t @ t))
            r = np.abs(d - j + k * t).max()
            # hluboký stín vnitřního rohu je až pětkrát tmavší a jeho modrou už odečet jednou přehnal; z víc stejně dobrých platí hlavní omítka
            hluboky, cena = su < .3 and vaha > .4 * vse, r - .06 * vaha / vse
            if (-.3 if hluboky else 0) <= k <= .75 and -.2 <= j <= (1.7 if hluboky else 1.1) and r < (.11 if hluboky else .09) and (nej is None or cena < nej[3]):
                nej = r, j, k, cena
        if nej:
            O[i] = O[i] + nej[1] - nej[2] * t
            hl[i] = (m + nej[1] - nej[2] * t, su, v, q)
            hotove.add(i)
            O[i] = bez_nadechu(O[i], hl[i][0], nej[2])
        if hladit and zelene(O[i]).mean() > .3:           # koruny stromů před zdí
            zak = next((h[0] for j_, h in sorted(hl.items(), key=lambda q_: -q_[1][2]) if not zelene(h[0]) and j_ != i), np.log([.55, .53, .49]))
            O[i] = np.where(zelene(O[i])[..., None], zak, O[i])
            hl[i] = (zak if zelene(hl[i][0]) else hl[i][0], su, v, q)
        if hladit and su < .35:                          # skvrny ve stínu, které se od omítky liší jen osvětlením, jsou omítka; v tmavém stínu není barva vůbec
            zak = hl[i][0]
            d = O[i] - zak
            j = d.mean(-1, keepdims=True)
            O[i] = np.where((np.abs(d - j).max(-1, keepdims=True) < .38) & (np.abs(j) < .55) | (S[i].get("jas", 1.) < .035), zak, O[i])
    # namodralý nádech stinných stěn je světlo oblohy, ne omítka: odečíst směr modrá–oranžová podle osluněné stěny, jinak k šedé
    sl = [h for h in hl.values() if h[1] > .6]
    rc = np.average([h[0] - h[0].mean() for h in sl], 0, [h[2] for h in sl]) if sl else None
    for i in O:
        m, su, v, q = hl[i]
        cv = m - m.mean()
        if su > .6 or i in hotove or cv[2] - cv[0] < .04:
            continue
        cil = rc if rc is not None else np.array([.03, .005, -.035])
        k = float(np.clip((cv - cil) @ t / (t @ t), 0, 1.1))
        if np.abs(cv - k * t).max() > np.abs(cv).max() + .04:
            continue
        if np.abs(cv - k * t - cil).max() < .15 or rc is None and np.abs(cv).max() < .3:
            O[i] = O[i] - k * t
            hl[i] = (m - k * t, su, v, q)
    # růžový nádech stinné stěny je přehnaně odečtený stín (u stinných stěn 12 % plochy, u osluněných 3 %), ne omítka
    ruz = lambda a, c: .08 < a < .35 and c > -.5 * a
    osl = max((h for h in hl.values() if h[1] > .6 and h[2] > 300), key=lambda h: h[2], default=None)
    for i in O:
        m, su, v, q = hl[i]
        a, c = m[0] - m[1], m[2] - m[1]
        if su > .3 or not ruz(a, c):
            continue
        if osl is not None:
            a1, c1 = osl[0][0] - osl[0][1], osl[0][2] - osl[0][1]
            if ruz(a1, c1):
                continue                                 # dům je růžový i na slunci
        else:
            a1, c1 = .4 * a, c - .06
        d = np.array([a1 - a, 0., c1 - c])
        O[i] = O[i] + d - d.mean()
        hl[i] = (m + d - d.mean(), su, v, q)
    ref = max(hl.values(), key=lambda t: (.2 + t[1]) * t[2])[0].copy()
    # jas podle většiny stěn (jedna přesvětlená stěna nesmí dům vybělit)
    js = np.array([[h[0].mean(), (.3 + h[1]) * h[2]] for h in hl.values()])
    o_ = np.argsort(js[:, 0])
    ref += js[o_, 0][np.searchsorted(np.cumsum(js[o_, 1]), js[:, 1].sum() / 2)] - ref.mean()
    for i in O:                                          # srovnat osvětlení stěn na nejlépe osvětlenou
        if i in hotove:
            continue
        d = ref - hl[i][0]
        j = d.mean()
        c = np.abs(d - j).max()
        if c < .06:
            O[i] = O[i] + (d if abs(j) < .5 else d - j + .5 * np.sign(j))
    # paleta domu
    A = np.concatenate([o.reshape(-1, 3) for o in O.values()])
    u, cn = np.unique(A.round(3), axis=0, return_counts=True)
    G = []
    for q in np.argsort(-cn):
        for g in G:
            if rozdil(u[q], g[0]) < 1.05:
                g[0] = (g[0] * g[1] + u[q] * cn[q]) / (g[1] + cn[q])
                g[1] += cn[q]
                break
        else:
            G.append([u[q], cn[q]])
    G.sort(key=lambda g: -g[1])
    celk = sum(g[1] for g in G)
    H = []
    for g in G:                                          # malé podíly jen tehdy, když jde o výrazný jiný odstín
        blizko = min((rozdil(g[0], h[0]) for h in H), default=9)
        if len(H) < 6 and (g[1] / celk > .05 and blizko > 1.05 or g[1] / celk > .015 and blizko > 2.2) or not H:
            H.append(g)
    P = np.array([g[0] for g in H])
    if max(jista, default=0) < .05 and not modry:
        P[_modre(P)] = P[0] if not _modre(P[0]) else P[0].mean() + np.array([.01, 0., -.01])
    I = {i: rozdil(o[:, :, None], P[None, None]).argmin(-1).astype(np.uint8) for i, o in O.items()}
    if not modry:
        P = nedolozene(P, I, {i for i, r in S.items() if r["slunce"] > .6})
    P = cervene(P, I, {i for i, r in S.items() if r["slunce"] > .6})
    if not skvrnity:
        I, P = teple(S, I, P)
    return I, np.exp(syte(S, I, skutecne(P, I, foto or {})))


def nedolozene(P, I, slunne):
    """Tyrkysová, modrá a šedozelená, kterou dům nemá na žádné osluněné stěně, je světlo oblohy a lesa ve stínu: dostane barvu omítky domu."""
    P = P.copy()
    stud = (P[:, 0] - P[:, 1] < -.10) & (P[:, 2] - P[:, 1] > -.24)
    n = np.array([[(x == j).sum() for i, x in I.items() if (i in slunne) == s] for s in (0, 1) for j in range(len(P))], object)
    n = np.array([sum(q) for q in n], float).reshape(2, -1)
    dolozeno = n[1] / np.maximum(n.sum(0), 1)
    zakl = next((P[j] for j in np.argsort(-(n[1] + .15 * n[0])) if not stud[j]), None)       # omítka podle slunce: ve stínu vychází krémová i z šedé
    mez = float(np.clip(.4 * n[1].sum() / max(n.sum(), 1), .08, .2))      # skutečná barva je na slunci zhruba tak často jako celý dům
    for j in np.flatnonzero(stud & (dolozeno < mez)):
        k = [m for m in np.flatnonzero(stud) if dolozeno[m] > .3 and (dolozeno[j] < .08 or abs(P[m].mean() - P[j].mean()) < .45)]
        if k:                                            # dům studenou barvu opravdu má, ve stínu jen vypadá sytější
            P[j] = P[min(k, key=lambda m: abs(P[m].mean() - P[j].mean()))]
        elif zakl is not None and abs(zakl.mean() - P[j].mean()) < .6:
            P[j] = zakl
        else:
            o = zakl - zakl.mean() if zakl is not None else np.array([.02, 0., -.02])
            P[j] = P[j].mean() + o * min(1., .12 / max(np.abs(o).max(), 1e-6))
    return P


def cervene(P, I, slunne):
    """Cihlová ze stínu vychází světlejší, sytější a dofialova; má-li dům tutéž barvu doloženou na slunci, platí ta."""
    P = P.copy()
    cr, b = P[:, 0] - P[:, 1] > .45, P[:, 2] - P[:, 1]
    n = np.array([[sum(int((x == j).sum()) for i, x in I.items() if (i in slunne) == s) for j in range(len(P))] for s in (False, True)], float)
    d = n[1] / np.maximum(n.sum(0), 1)
    vzor = [j for j in np.flatnonzero(cr & (d > .3) & (b < .12)) if n[1][j] > 12]
    for j in np.flatnonzero(cr) if vzor else ():
        k = min(vzor, key=lambda v: abs(P[v].mean() - P[j].mean()) + abs(P[v, 0] - P[v, 1] - P[j, 0] + P[j, 1]))
        if j not in vzor and (d[j] < .2 or b[j] > .2) and abs(P[k].mean() - P[j].mean()) < 1.1 and abs(P[k, 0] - P[k, 1] - P[j, 0] + P[j, 1]) < .7:
            P[j] = P[k]
    return P


def teple(S, I, P):
    """Krémová, růžová a okrová na stěně, která je na snímku i před odečtem oblohy modravá, je bílá nebo šedá ve stínu: pole dostanou omítku domu.
    Skutečně krémová stěna má ve stínu červenou aspoň vyrovnanou s modrou, bílá je o třetinu modřejší. Stín posouvá barvu po ose denního světla
    (log R/G ≈ 0,55 · log R/B); co se od ní odchyluje k červené, je červená stěna v hlubokém stínu."""
    n = np.zeros(len(P))
    for i, x in I.items():
        n += np.bincount(x.ravel(), minlength=len(P)) * (1. if S[i]["slunce"] > .6 else .15)
    t = P[:, 0] - P[:, 2]
    bile = [j for j in np.argsort(-n) if abs(t[j]) < .2 and n[j] > 0]
    I, P = dict(I), list(P)
    for i, x in I.items():
        p = np.log(np.maximum(S[i]["pole"][:len(x)], .01))
        vidi = np.isfinite(p[..., 0]) & (np.nan_to_num(S[i]["vaha"])[:len(x)] > .3)
        for k in np.flatnonzero((t > .3) & (np.bincount(x.ravel(), minlength=len(t)) > 0)):
            m = (x[:len(p)] == k) & vidi
            rb, rg = np.median(p[m][:, [0]] - p[m][:, [2, 1]], 0) if m.sum() > 7 else (0., 0.)
            if rb > -.25 or rg - .55 * rb > .085:
                continue
            j = next((j for j in bile if abs(P[j].mean() - P[k].mean()) < .6), None)
            if j is None:                                # dům žádnou neutrální barvu podobného jasu nemá
                j = len(P)
                bile.append(j)
                P.append(P[k].mean() + np.array([.02, 0., -.02]))
            I[i] = x = np.where(x == k, j, x).astype(np.uint8)
    return I, np.array(P)


def syte(S, I, P):
    """Sytá barva z palety proti polím, ze kterých vznikla: slučování podobných odstínů z různě osvětlených stěn udělalo z oranžových pruhů vínové.
    Rozhoduje medián na osluněných stěnách; bledé omítky řeší uliční snímky (skutecne)."""
    P = P.copy()
    for k in range(len(P)):
        A = [np.log(np.maximum(r["pole"][:len(I[i])][m], .015)) for i, r in S.items() if i in I and r["slunce"] > .6
             for m in ((I[i][:len(r["pole"])] == k) & (np.nan_to_num(r["vaha"])[:len(I[i])] > .3) & np.isfinite(r["pole"][:len(I[i]), :, 0]),) if m.any()]
        A = np.concatenate(A) if A else np.zeros((0, 3))
        if len(A) < 10 or np.median(A[:, 0] - A[:, 2]) < .6:
            continue
        A = A[A[:, 0] - A[:, 2] >= np.median(A[:, 0] - A[:, 2])]       # kraje pruhu se míchají s bílou zdí: platí sytější polovina
        m = np.median(A, 0)
        c, p = m - m.mean(), P[k] - P[k].mean()
        # jen červená a oranžová: žlutohnědý odečet bývá strom, a barva, kterou paleta vede jako bledou, zůstane bledá
        if c[0] > .85 and m[1] - m[0] < -.7 and P[k, 0] - P[k, 1] > .4 and np.abs(A - m).mean() < .45 and np.abs(c - p).max() > .30:
            P[k] = globalne(m)
    return P


def modus(X):
    """Nejčastější barva (okna a stíny jsou menšina rozházená kolem)."""
    q = X if len(X) < 500 else X[np.random.RandomState(2).choice(len(X), 500, replace=False)]
    D = np.sqrt(((q[:, None] - q[None]) ** 2).sum(-1))
    k = D[(np.exp(-(D / .16) ** 2)).sum(1).argmax()] < .20
    return np.median(q[k], 0)


ODSTIN, JAS = .24, .85                                   # o kolik se smí barva ze snímku lišit od modelu (log RGB)


def skutecne(P, I, foto):
    """Paleta z leteckého modelu → skutečné barvy. Vzor (kde která barva je) drží model, odstín dá uliční snímek.

    Hlavní barva je medián snímku na jejích polích. U vedlejší barvy se kvůli posunu snímku o půl patra hledá v okolních
    řádcích barva, která se od hlavní liší stejným směrem jako v modelu; když tam žádná taková není, šlo o vadu modelu."""
    A = [[] for _ in P]                                  # odečty na polích barvy (jen parapetní řádky)
    Z = [[] for _ in P]                                  # odečty na polích a o řádek vedle
    for i, (f, w) in foto.items():
        if i not in I:
            continue
        l = np.log(np.clip(np.nan_to_num(f, nan=.1), .015, .86))
        m = w > .1
        m[-3:] = False
        x = I[i]
        R = min(len(x), len(l))
        for k in range(len(P)):
            q = x[:R] == k
            p = q & m[:R]
            p[0::2] = False
            A[k].append(l[:R][p])
            e = q.copy()
            e[1:] |= q[:-1]
            e[:-1] |= q[1:]
            Z[k].append(l[:R][e & m[:R]])
    A = [np.concatenate(a) if a else np.zeros((0, 3)) for a in A]
    Z = [np.concatenate(a) if a else np.zeros((0, 3)) for a in Z]
    G = globalne(P)
    n = np.array([len(a) for a in A])
    if n.max() < 18:
        return G
    # hlavní barva domu = nejčastější odstín parapetních řádků na všech vyfocených stěnách bez prosvítající oblohy
    X = np.concatenate(A)
    X = X[~((X.mean(1) > np.log(.6)) & (X[:, 2] > X[:, 0] + .03)) & (X.mean(1) > np.log(.05))]
    if len(X) < 18:
        return G
    hl = modus(X)
    hl = hl - max(0, hl.max() - np.log(.68))             # ani bílá omítka neodráží víc než asi 70 %
    od = np.abs((G - G.mean(1, keepdims=True)) - (hl - hl.mean())).max(1)
    h = int((n * np.exp(-(od / .12) ** 2)).argmax()) if (od < .2).any() else int(n.argmax())
    posun = hl - G[h]
    out = G + posun
    out[h] = hl
    for k in range(len(P)):
        if k == h or len(Z[k]) < 14:
            continue
        d = P[k] - P[h]
        if np.abs(d).max() < 1e-6:                       # nedoložená barva, která dostala barvu omítky
            out[k] = hl
            continue
        c = d - d.mean()
        v = Z[k] - hl
        if np.linalg.norm(c) > .11:                      # barevný rozdíl: hledat podle odstínu, ne podle jasu
            d, v = c, v - v.mean(1, keepdims=True)
            podil, mez = 88, max(.10, .55 * np.linalg.norm(c))
        else:
            podil, mez = 72, max(.13, .30 * np.linalg.norm(d))
        pr = v @ d / np.linalg.norm(d)
        top = pr >= np.percentile(pr, podil)
        if np.median(pr[top]) > mez:
            out[k] = np.median(Z[k][top], 0)
        elif len(Z[k]) > 40:
            out[k] = hl                                  # snímky barvu nepotvrdily
    # uliční snímek občas trefí korunu stromu, auto nebo sousední dům: odstín, který letecký model z osluněné strany vylučuje, neplatí
    ods = np.abs((out - out.mean(1, keepdims=True)) - (G - G.mean(1, keepdims=True))).max(1)
    jas = np.abs(out.mean(1) - G.mean(1))
    if ods[h] > ODSTIN or jas[h] > JAS:
        return G
    zle = (ods > ODSTIN) | (jas > JAS)
    out[zle] = G[zle]
    # vyvážení bílé uličního snímku i leteckého modelu kolísá, chyby mají opačná znaménka: odstín je průměr obou odečtů
    c, g = (v - v.mean(1, keepdims=True) for v in (out, G))
    ruzne = np.abs(c - g).max(1) > .05
    out[ruzne] += ((g - c) / 2)[ruzne]
    return out - np.maximum(0, out.max(1, keepdims=True) - np.log(.76))


def predepsane(V, D):
    """Barvy polí zapsané v tabulce fasady_rucne.py: "hlavni" = celá stěna barvou domu, jinak [(x od, x do, y od, y do, barva)] přes základ."""
    I, pal = V if V else ({}, np.zeros((0, 3)))
    R = {i: r for i, r in D.items() if r.get("barvy") is not None}
    ostatni = [x.ravel() for i, x in I.items() if i not in R]
    n = np.bincount(np.concatenate(ostatni), minlength=len(pal)) if ostatni else np.zeros(max(len(pal), 1))
    for i, r in R.items():
        X = np.full(r["pole"].shape[:2], int(n.argmax()), np.uint8)
        P, yp = r["P"], r["yp"]
        for x0, x1, y0, y1, c in r["barvy"] if r["barvy"] != "hlavni" else ():
            j = np.flatnonzero((np.abs(pal - np.asarray(c, float)).max(1) < 1e-6)) if len(pal) else []
            if not len(j):
                pal = np.concatenate([pal, np.asarray(c, float)[None]])
                j = [len(pal) - 1]
            for k in range(len(X)):                      # řádek = okenní pás patra, nebo parapet pod ním
                f = yp + (k >> 1) * P
                s = f - P / 2 - .45 if k % 2 == 0 else f - .45
                if y0 <= s < y1:
                    X[k, max(0, int(round(x0 / .3))):int(round(x1 / .3))] = j[0]
        I[i] = X
    return (I, pal) if len(pal) else None


def omitka(I, P):
    """Hlavní barva domu: nejčastější na mapě stěn; tmavá (okna, stín) jen tehdy, když jiná nemá aspoň třetinu jejího zastoupení."""
    c = np.bincount(np.concatenate([J.ravel() for J in I.values()]), minlength=len(P)).astype(float)
    P = np.asarray(P, float)
    c[(P @ LW < .12) & (c.max() > 0)] /= 3.
    return P[int(c.argmax())]


OMITKA = (.66, .65, .62)                                 # světlá omítka, když o barvě domu nic nevíme
SLUNCE = 108.                                            # azimut slunce při leteckém snímkování


def osluneni(b, S):
    """Tmavě červená stěna na slunci má stejný jas jako bílá ve stínu a odečet ji sedmkrát zesvětlil. Prozradí se dvakrát: je natočená ke slunci
    a ve stínu by musela odrážet přes 80 % světla, což omítka neumí. Takové stěně se odečet stínu vrátí."""
    K = [i for i, r in S.items() if r["slunce"] < .6 and np.isfinite(r["pole"]).any() and np.nanpercentile(r["pole"].max(-1), 70) > .8]
    if not K:
        return S
    with open(DATA + "fas/%d.pkl" % b, "rb") as f:
        W = pickle.load(f)["walls"]
    S = dict(S)
    for i in K:
        n, r = W[i % 10000]["n"], S[i]
        if math.cos(math.atan2(n[0], n[1]) - math.radians(SLUNCE)) > .15:
            S[i] = dict(r, slunce=1., pole=(r["pole"] * (np.asarray(okna.GS) / np.asarray(okna.GL)) ** (1 - r["slunce"]) / .92).astype(np.float32))
    return S


def stromy_ve_stinu(S, I, P):
    """Stinná stěna přečtená z větší části jako tmavá, když má dům jinde světlou omítku, jsou koruny stromů před zdí (dům 176305 měl celé křídlo černé)."""
    jas = np.asarray(P, float) @ LW
    h = int(np.abs(np.asarray(P, float) - omitka(I, P)).sum(1).argmin())
    if jas[h] < .25:
        return I
    I = dict(I)
    for i, r in S.items():
        if i in I and r["slunce"] < .35 and (jas[I[i][1::2]] < .05).mean() > .5:
            I[i] = np.where(jas[I[i]] < .05, h, I[i]).astype(np.uint8)
    return I


def jeden(a):
    a = (a[0], osluneni(a[0], a[1]), *a[2:])
    V = dum(a[1], a[2], a[0] in MODRE, len(a) > 3 and a[3], a[0] in MOZAIKA)
    if V:                                                # žádná omítka neodráží víc než 76 %
        P = np.asarray(V[1], float)
        P = P * np.minimum(1, .76 / np.maximum(P.max(1, keepdims=True), 1e-6))
        V = (V[0] if a[0] in TMAVE else stromy_ve_stinu(a[1], V[0], P), P)
    # stěna celá z lodžií nemá volnou zeď, ze které by se dala přečíst barva; bez barvy by se nakreslila slepá
    bez = {i: r["pole"].shape[:2] for i, r in a[1].items() if (r["okna"] or r["lod"]) and not (V and i in V[0])}
    if bez:
        I, P = V or ({}, np.array([OMITKA]))
        h = int(np.bincount(np.concatenate([x.ravel() for x in I.values()])).argmax()) if I else 0
        V = {**I, **{i: np.full(t, h, np.uint8) for i, t in bez.items()}}, P
    return a[0], predepsane(V, a[1]) if any(r.get("barvy") is not None for r in a[1].values()) else V


def main():
    R = vystup("fasady3.pkl")
    D = defaultdict(dict)
    for (b, i), r in R.items():
        D[b][i] = r
    V, n = {}, []
    foto = defaultdict(dict)
    for (b, i), q in vystup("foto_barvy.pkl").items():
        foto[b][i] = q
    with Pool(2) as p:
        for b, q in p.imap_unordered(jeden, [(b, d, foto.get(b), any(r.get("nove") for r in d.values())) for b, d in D.items()], chunksize=4):
            if q:
                V[b] = q
                n.append(len(q[1]))
    uloz("barvy.pkl", V)
    print("domů", len(V), "barev na dům", np.bincount(n))


if __name__ == "__main__":
    sys.exit(main())
