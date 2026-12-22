"""Odečty z uličních snímků → odrazivost polí na stěnách: srovnání expozic přes společné stěny, absolutní jas podle asfaltu."""
import sys

import numpy as np

from spolecne import uloz, vystup

AF = np.array([.137, .128, .121])                        # odrazivost staršího suchého asfaltu (odstín proti bílé zatažené obloze na snímcích)


def main():
    V = vystup("foto_odecty.pkl")
    S, R = V["steny"], [r for r in V["odecty"] if r[1] is not None]
    np_, ns = len(R), len(S)
    jas = np.array([(r[4][2] - r[4][0]) / max(r[4][2], .01) for r in R])     # modrost oblohy: jasno × zataženo
    zat = jas < .22
    print("snímků", np_, "při zatažené obloze", int(zat.sum()))
    P, J, M, W = [], [], [], []
    for p, r in enumerate(R):
        for j, rr, cc, v, w in r[3]:
            if len(rr) < 10:
                continue
            l = np.log(np.maximum(v, .004))
            P.append(p)
            J.append(j)
            M.append(np.median(l, 0))
            W.append(min(1., len(rr) / 60) * float(np.clip(np.median(w) / 25, .2, 1)) * (1. if zat[p] else .22))
    P, J, M, W = map(np.array, (P, J, M, W))
    g, a = np.zeros((np_, 3)), np.zeros((ns, 3))
    sil = np.array([np.log(np.maximum(r[5], .004)) if r[5] is not None else [np.nan] * 3 for r in R])
    ok = np.isfinite(sil[:, 0])
    g[ok] = sil[ok] - np.log(AF) + np.log(.43)            # svislá stěna dostane pod zataženou oblohou asi 43 % světla vozovky
    g[~ok] = np.median(g[ok], 0)
    g0, w0 = g.copy(), np.where(ok & zat, .25, .02)
    u = np.ones(len(P))
    for k in range(60):
        w = W * u
        s = np.zeros((ns, 3))
        q = np.zeros(ns)
        np.add.at(s, J, (M - g[P]) * w[:, None])
        np.add.at(q, J, w)
        a = (s + np.log(.40) * .02) / (q + .02)[:, None]
        s = np.zeros((np_, 3))
        q = np.zeros(np_)
        np.add.at(s, P, (M - a[J]) * w[:, None])
        np.add.at(q, P, w)
        g = (s + g0 * w0[:, None]) / (q + w0)[:, None]
        e = np.abs(M - g[P] - a[J]).max(1)
        u = 1 / (1 + (e / .18) ** 2)
    print("zbytková odchylka (medián) %.3f, zataženo %.3f" % (np.median(e), np.median(e[zat[P]])))
    # posun celku: asfalt v zatažených snímcích
    d = np.median((sil - g - np.log(AF) + np.log(.43))[ok & zat], 0)
    print("posun podle asfaltu", d.round(3))
    a = a + 0 * d
    # pole po stěnách
    N = {}
    for p, r in enumerate(R):
        for j, rr, cc, v, w in r[3]:
            if len(rr) < 10:
                continue
            l = np.log(np.maximum(v, .004))
            N.setdefault(j, []).append((rr, cc, l - np.median(l, 0), w * (1. if zat[p] else .5)))
    out, pl, cel = {}, 0, 0
    for j, (b, i, Rr, C) in enumerate(S):
        cel += Rr * C
        if j not in N:
            continue
        L = [[[] for _ in range(C // 2)] for _ in range(Rr)]
        for rr, cc, l, w in N[j]:
            for x, y, q, z in zip(rr, cc, l, w):
                L[x][y].append((*q, z))
        F, WW = np.full((Rr, C, 3), np.nan, np.float32), np.zeros((Rr, C), np.float32)
        for x in range(Rr):
            for y in range(C // 2):
                if L[x][y]:
                    q = np.array(L[x][y])
                    o = np.argsort(q[:, :3].mean(1))
                    q = q[o]
                    c = np.cumsum(q[:, 3])
                    k = np.searchsorted(c, c[-1] / 2)
                    F[x, y * 2:y * 2 + 2] = np.exp(q[k, :3] + a[j])
                    WW[x, y * 2:y * 2 + 2] = min(1., c[-1] / 20)
        pl += int((WW > 0).sum())
        out[b, i] = (F, WW)
    uloz("foto_barvy.pkl", out)
    v = np.exp(a[np.unique(J)])
    print("stěn", len(out), "podíl plochy %.2f" % (pl / cel), "jas stěn: 5 % 50 % 95 %", np.percentile(v.mean(1), [5, 50, 95]).round(2))


if __name__ == "__main__":
    sys.exit(main())
