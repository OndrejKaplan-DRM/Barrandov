"""Hlubočepy a Nádražní: trolej visí na převěsech mezi černými sloupy po obou stranách ulice (snímky z kabiny tramvaje, Panoramax 3. 3. 2026).

Technická mapa tam většinu sloupů vede jen jako „sloup bez vedení“; dvojice proti sobě přes trať jsou trakční."""
import numpy as np

OD, DO, CERNA = 4790., 5330., (40, 40, 43)


def dvojice(T, B):
    """B = [(kód, staničení, stranově, x, z)] → dvojice sloupů naproti sobě."""
    L, P = [], []
    for q in B:
        if OD < q[1] < DO:
            eb = float(np.interp(q[1], T.s, T.eb))
            (L if -12. < q[2] < eb - 1.5 else P if 1.5 < q[2] < 15.5 else []).append(q)
    out, pouz = [], set()
    for a in sorted(L, key=lambda q: q[1]):
        k = [(abs(b[1] - a[1]) + .15 * abs(b[2] - 9), j) for j, b in enumerate(P) if j not in pouz and abs(b[1] - a[1]) < 5.5]
        if k:
            j = min(k)[1]
            pouz.add(j)
            out.append((a, P[j]))
    return out


def postav(G, T, D):
    """Sloupy, převěsné lano s průvěsem a krátké závěsy k oběma trolejím; vrací body podpor pro trolejové vedení."""
    podpory = []
    for a, b in D:
        y = float(T.bod((a[1] + b[1]) / 2, 0.)[1])
        for q in (a, b):
            G.b(CERNA, "kov").trubka([[q[3], y - .6, q[4]], [q[3], y + 1.2, q[4]], [q[3], y + 8.4, q[4]]], [.17, .155, .11], 10)
            G.kvadr([q[3], y + 7.3, q[4]], (1, 0), .30, .10, .30)
        p, r = np.array([a[3], a[4]]), np.array([b[3], b[4]])
        u = np.linspace(0, 1, 13)
        h = y + 7.35 - 1.05 * (1 - (2 * u - 1) ** 2)
        G.b((46, 46, 48), "drat").trubka(np.c_[p[0] + (r[0] - p[0]) * u, h, p[1] + (r[1] - p[1]) * u], .011, 4)
        for e in (0., float(np.interp((a[1] + b[1]) / 2, T.s, T.eb))):
            k = float(np.clip((e - a[2]) / (b[2] - a[2]), .05, .95))
            m = p + (r - p) * k
            G.trubka([[m[0], float(np.interp(k, u, h)), m[1]], [m[0], y + 5.62, m[1]]], .008, 4)
            podpory.append(m)
    return podpory
