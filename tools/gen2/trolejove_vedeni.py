"""Trolejové vedení: trolejový drát, nosné lano s průvěsem mezi podporami a věšáky mezi nimi.

Drát je mezi podporami rovný, na přímé se u podpor střídá vlevo a vpravo o 0,18 m (aby se sběrač opotřeboval rovnoměrně), v oblouku ho
drží přídavná závěsná lana tak, aby se od osy koleje neodchýlil o víc než 0,3 m. Výška 5,5 m nad kolejnicí, v tunelu a v jeho ústí pod překladem 4,25 m.
"""
import numpy as np

from smycky import KOLEJE

VYSKA, TUNEL, LANO = 5.5, 4.25, 6.2


def jedna_kolej(o, podpory, nejvic=58.):
    """Dráty nad jednou kolejí. o = osa (P, y, s, t), podpory = body (x, z) sloupů a oblouků; vrací dict(W, N, vesaky, podpory)."""
    s = np.arange(0, o["s"][-1], 1.)
    P = np.c_[np.interp(s, o["s"], o["P"][:, 0]), np.interp(s, o["s"], o["P"][:, 1])]
    y = np.interp(s, o["s"], o["y"]) + .10
    tun = np.array([str(x) for x in o["t"]])[np.clip(np.searchsorted(o["s"], s), 0, len(o["s"]) - 1)] == "T"
    tun = np.convolve(tun, np.ones(7), "same") > 0       # i tři metry před ústím: překlad je 4,35 m nad kolejí
    t = np.gradient(P, axis=0)
    t /= np.maximum(np.hypot(*t.T)[:, None], 1e-9)
    n = np.c_[-t[:, 1], t[:, 0]]
    S = [0, len(s) - 1]
    usti = np.array([int(i) + int(tun[i + 1]) for i in np.flatnonzero(np.diff(tun.astype(int)))], int)
    if len(podpory):
        for p in np.asarray(podpory):
            d = np.hypot(*(P - p).T)
            i = int(np.argmin(d))
            if d[i] < 10.5:
                S.append(i)
    S = np.unique(S)
    S = S[np.r_[True, np.diff(S) > 6]]
    if len(usti):                                        # u ústí tunelu drží drát vždy
        S = np.unique(np.r_[S[np.abs(S[:, None] - usti).min(1) > 6], usti])
    skutecne = {int(i) for i in S}
    while True:                                          # dlouhé rozpětí a tunel: doplnit závěsy v pravidelném kroku
        r = np.diff(S)
        k = [i for i in range(len(r)) if r[i] > (13 if tun[(S[i] + S[i + 1]) // 2] else nejvic)]
        if not k:
            break
        nove = []
        for i in k:
            m = int(np.ceil(r[i] / (12. if tun[(S[i] + S[i + 1]) // 2] else 40.)))
            nove += [int(S[i] + r[i] * q / m) for q in range(1, m)]
        if not nove:
            break
        skutecne |= set(nove)
        S = np.unique(np.r_[S, nove])
    while True:                                          # oblouk: přídavný bod tam, kde by se drát odchýlil od osy
        nove = []
        for a, b in zip(S[:-1], S[1:]):
            if b - a < 5:
                continue
            e = (P[b] - P[a]) / max(np.hypot(*(P[b] - P[a])), 1e-9)
            q = P[a:b + 1] - P[a]
            d = np.abs(q[:, 0] * -e[1] + q[:, 1] * e[0])
            if d.max() > .30:
                nove.append(int(a + np.argmax(d)))
        if not nove:
            break
        S = np.unique(np.r_[S, nove])
    kriv = np.zeros(len(s))
    kriv[6:-6] = np.abs((t[12:] * n[:-12]).sum(1)) / 12
    bok = np.array([0. if kriv[i] > 1 / 600 or tun[i] else (.18 if j % 2 else -.18) for j, i in enumerate(S)])
    H = np.where(tun[S], TUNEL, VYSKA)
    Z = np.c_[P[S, 0] + n[S, 0] * bok, y[S] + H, P[S, 1] + n[S, 1] * bok]      # body, kde drát drží
    W, N, V = [], [], []
    pevne = [j for j, i in enumerate(S) if int(i) in skutecne]
    for a, b in zip(pevne[:-1], pevne[1:]):
        u0, u1 = S[a], S[b]
        k = max(2, int((u1 - u0) / 7) + 1)
        u = np.linspace(u0, u1, k + 1)
        q = np.stack([np.interp(u, S[a:b + 1], Z[a:b + 1, c]) for c in range(3)], 1)
        q[:, 1] = np.interp(u, s, y) * .5 + np.interp(u, S[a:b + 1], y[S[a:b + 1]]) * .5 + np.interp(u, S[a:b + 1], H[a:b + 1])
        W += list(q[:-1])
        if tun[int((u0 + u1) // 2)]:
            continue
        f = (u - u0) / max(u1 - u0, 1)
        pruves = min(.42, (u1 - u0) ** 2 / 4200.)
        l = q.copy()
        l[:, 1] = q[:, 1] + (LANO - VYSKA) - pruves * 4 * f * (1 - f)
        N.append(l)
        V += [(q[i], l[i]) for i in range(1, k)]
    W.append(Z[-1])
    return dict(W=np.array(W), N=N, vesaky=V, podpory=np.array([s[S[j]] for j in pevne], float))


def postav(G, T, podpory, kov=(40, 38, 36)):
    """Vloží dráty do sítě stavitele G a vrátí jejich tvar (pro sondu tramvaj a pro Unreal)."""
    out = {}
    G.blizko = True
    G.b(kov, "drat")
    for k in KOLEJE:
        d = out[k] = jedna_kolej(T.o[k], podpory)
        G.trubka(d["W"], .011, 4)
        for l in d["N"]:
            G.trubka(l, .008, 4)
        for a, b in d["vesaky"]:
            G.trubka(np.array([a, b]), .004, 3)
    G.blizko = False
    return out
