"""Ověření přerušovaných čar proti snímku 5 cm: jas podél čáry se porovná s ideálním střídáním čárka × mezera.

Řetězení kousků (retezy.py) umí z pěti náhodných úlomků složit pravidelnou řadu půlmetrových čárek. Skutečná řada má s jasem na snímku shodu
(korelaci) 0,5–0,98, vymyšlená kolem nuly. Když jiný vzor sedí výrazně lépe, čáru přepíše; když nesedí žádný, vynechá ji.
"""
import cv2
import numpy as np

import retezy as RZ
import znaceni5 as Z5

DOSAH = 1238.                                                # východněji snímek 5 cm není
DROBNE = ((.5, .5), (1., 1.), (3., 3.))                      # vzory, které se dají složit z náhodných úlomků


def profil(K, s, a, b, krok=.05):
    """Jas podél čáry proti jejímu okolí: (délky, kontrast) nebo None."""
    t = np.arange(a, b, krok)
    if len(t) < 20:
        return None
    P = np.stack([np.interp(t, s, K[:, 0]), np.interp(t, s, K[:, 1])], -1)
    D = np.gradient(P, axis=0)
    D /= np.hypot(*D.T)[:, None] + 1e-9
    x0, z0 = P.min(0) - 1.5
    n = int(max(P[:, 0].max() + 1.5 - x0, P[:, 1].max() + 1.5 - z0) * 20) + 2
    if n > 6000:
        return None
    g = cv2.cvtColor(Z5.orto5(x0, z0, n), cv2.COLOR_BGR2GRAY).astype(np.float32)

    def f(o):
        return cv2.remap(g, ((P[:, 0] - D[:, 1] * o - x0) * 20 - .5).astype(np.float32), ((P[:, 1] + D[:, 0] * o - z0) * 20 - .5).astype(np.float32), cv2.INTER_LINEAR).ravel()
    st, ok = np.mean([f(o) for o in (-.08, 0, .08)], 0), np.mean([f(o) for o in (-.45, -.38, .38, .45)], 0)
    return t, (st - ok) / (ok + 20)


def shoda(t, p, V):
    """Korelace jasu s řadou čárek V a rozdíl jasu čárky a mezery; pásmo 7 cm u konců čárek se nepočítá."""
    m, g = np.zeros(len(t)), np.ones(len(t), bool)
    for v in V:
        m[(t >= v[0]) & (t <= v[1])] = 1
        g &= np.minimum(np.abs(t - v[0]), np.abs(t - v[1])) > .07
    if g.sum() < 10 or m[g].std() < .1 or p[g].std() < 1e-4:
        return 0., 0.
    return float(np.corrcoef(m[g], p[g])[0, 1]), float(p[g & (m > 0)].mean() - p[g & (m == 0)].mean())


def nejlepsi(t, p):
    """Vzor a posun, které jasu odpovídají nejlépe: (shoda, rozdíl, vzor, čárky)."""
    o = (0., 0., None, [])
    for L, G, _ in RZ.VZORY:
        for f in np.arange(0, L + G, .1):
            W = [(q, q + L, (L, G)) for q in np.arange(t[0] + f - L - G, t[-1], L + G)]
            cele = [w for w in W if w[0] > t[0] - .3 and w[1] < t[-1] + .3]
            if len(cele) < 2:
                continue
            c, d = shoda(t, p, W)
            if c > o[0]:
                o = (c, d, (L, G), cele)
    return o


def behy(V):
    """Souvislé řady čárek stejného vzoru."""
    R = []
    for v in sorted((v for v in V if not isinstance(v[2], str)), key=lambda v: v[0]):
        if R and v[2] == R[-1][-1][2] and v[0] - R[-1][-1][1] < v[2][1] * 1.6 + .4:
            R[-1].append(v)
        else:
            R.append([v])
    return R


def oprav(K, s, V, pocty):
    """Čáry V podél křivky K s ověřenými vzory; pocty = počitadlo výsledků."""
    K = np.asarray(K)
    ven = [v for v in V if isinstance(v[2], str)]
    for r in behy(V):
        a, b, vz = r[0][0], r[-1][1], r[0][2]
        x = np.interp((a + b) / 2, s, K[:, 0])
        k = min(1., vz[1] / 2)
        pr = profil(K, s, max(0., a - k), min(s[-1], b + k)) if len(r) > 1 and x < DOSAH else None
        if pr is None:
            if x < DOSAH and vz in DROBNE:
                pocty["bez dokladu"] += 1
            else:
                ven += r
            continue
        c = shoda(*pr, r)[0]
        if c >= ((.45 if len(r) > 9 else .62) if vz in DROBNE else .2):
            ven += r
            pocty["potvrzeno"] += 1
            continue
        n = nejlepsi(*pr)
        if n[0] > .75 and n[1] > .04 and n[2] not in DROBNE:
            ven += [[q0, q1, vz_] for q0, q1, vz_ in n[3]]
            pocty["jiný vzor"] += 1
        else:
            pocty["vyřazeno"] += 1
    ven.sort(key=lambda q: q[0])
    return ven
