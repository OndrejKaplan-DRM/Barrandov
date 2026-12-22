"""Šířka ulice ze snímku 5 cm: příčný řez podél osy, medián přes délku (auta, stíny a stromy se tím ztratí) a hrany obrubníků."""
import cv2
import numpy as np

import znaceni5 as Z5


def rovnomerne(c, krok):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    n = max(2, int(round(s[-1] / krok)))
    u = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(u, s, c[:, 0]), np.interp(u, s, c[:, 1])], 1)


def normaly(c):
    t = np.gradient(c, axis=0)
    t /= np.maximum(np.hypot(*t.T)[:, None], 1e-9)
    return np.stack([-t[:, 1], t[:, 0]], 1)


def pas(c, pul=11., krok=.1):
    """Rozvinutý pruh snímku podél čáry c (body po 1 m): [bodů podél, příčně, Lab]; kladná strana je vpravo po směru."""
    n = normaly(c)
    o = np.arange(-pul, pul + krok / 2, krok)
    P = c[:, None] + n[:, None] * o[None, :, None]
    x0, z0 = P.reshape(-1, 2).min(0) - 1
    x1, z1 = P.reshape(-1, 2).max(0) + 1
    R = np.zeros((*P.shape[:2], 3), np.uint8)
    st = 100.                                            # dlouhá ulice po kusech, ať se nenačítá čtvereční kilometr najednou
    for u in np.arange(x0, x1, st):
        for v in np.arange(z0, z1, st):
            m = (P[..., 0] >= u) & (P[..., 0] < u + st) & (P[..., 1] >= v) & (P[..., 1] < v + st)
            if not m.any():
                continue
            im = cv2.GaussianBlur(Z5.orto5(u - 1, v - 1, int((st + 2) * 20)), (0, 0), 1.2)
            q = np.round((P[m] - (u - 1, v - 1)) * 20 - .5).astype(int)
            R[m] = im[np.clip(q[:, 1], 0, im.shape[0] - 1), np.clip(q[:, 0], 0, im.shape[1] - 1)]
    return cv2.cvtColor(R, cv2.COLOR_BGR2LAB).astype(np.float32), o


def cesta(E, o, mez, skok=3, tuh=.6):
    """Dynamické programování: souvislá čára s největším součtem hran E[s, o] v rozmezí mez; vrací index sloupce pro každý řádek."""
    a, b = np.searchsorted(o, mez[0]), np.searchsorted(o, mez[1])
    W = E[:, a:b]
    n, m = W.shape
    S = W[0].copy()
    Z = np.zeros((n, m), np.int16)
    for i in range(1, n):
        nej, kde = np.full(m, -1e9), np.zeros(m, int)
        for d in range(-skok, skok + 1):
            q = np.full(m, -1e9)
            u, v = max(0, d), min(m, m + d)
            q[u:v] = S[u - d:v - d] - tuh * d * d
            k = q > nej
            nej[k], kde[k] = q[k], np.arange(m)[k] - d
        S = nej + W[i]
        Z[i] = kde
    r = np.zeros(n, int)
    r[-1] = int(np.argmax(S))
    for i in range(n - 1, 0, -1):
        r[i - 1] = Z[i, r[i]]
    return r + a


def kraje(L, o, ceka=3.2):
    """Obrubníky vlevo a vpravo: chodník je světlejší než asfalt a mezi nimi je světlá linka. Vrátí posuny (vlevo záporné) a síly hran."""
    J = cv2.blur(cv2.medianBlur(np.clip(L[..., 0], 0, 255).astype(np.uint8), 5).astype(np.float32), (1, 7))
    k = np.cumsum(np.pad(J, ((0, 0), (1, 0))), 1)

    def stred(a, b):                                     # průměr jasu v pásu posunutém o a..b dlaždic
        n = J.shape[1]
        i = np.clip(np.arange(n) + a, 0, n)
        j = np.clip(np.arange(n) + b, 0, n)
        return (k[:, j] - k[:, i]) / np.maximum(j - i, 1)
    out = []
    for s in (-1, 1):
        ven, dov = (stred(3, 10), stred(-10, -3)) if s > 0 else (stred(-9, -2), stred(4, 11))
        hr = stred(-1, 2) - np.maximum(ven, dov)
        E = np.clip(ven - dov, -4, 16) + .7 * np.clip(hr, 0, 8) - 1.1 * np.abs(np.abs(o) - ceka)
        r = cesta(E, o, (-6.4, -1.7) if s < 0 else (1.7, 6.4))
        sila = np.clip(ven - dov, -4, 16)[np.arange(len(r)), r]
        out.append((o[r], sila))
    return out


if __name__ == "__main__":
    import json
    import sys

    from spolecne import OUT  # noqa: F401
    E = json.load(open("/home/claude/barrandov/web/data/site.json", encoding="utf-8"))["edges"]
    V = []
    for i in map(int, sys.argv[2:]):
        q = np.array([[a[0], -a[1]] for a in E[i][7]], float)
        c = rovnomerne(q, 1.)
        L, o = pas(c)
        m = np.median(L, 0)
        g = np.abs(np.gradient(m[:, 0]))
        print(i, "délka", len(c), "největší hrany jasu:", sorted([(round(float(o[k]), 1), round(float(g[k]), 1)) for k in np.argsort(-g)[:14]]))
        im = cv2.cvtColor(L[:300].astype(np.uint8), cv2.COLOR_LAB2BGR)
        im = cv2.resize(im, (660, 440))
        for p, h in kraje(L, o):
            print("   kraj medián %.1f m, síla %.1f, kladných %.0f %%" % (np.median(p), np.median(h), 100 * (h > 4).mean()))
            cv2.polylines(im, [np.int32(np.c_[(p[:300] + 11) * 30, np.arange(min(300, len(p))) * 440 / min(300, len(p))])], False, (0, 255, 0) if np.median(h) > 4 else (0, 140, 255), 1, cv2.LINE_AA)
        for a in range(-10, 11, 2):
            x = int((a + 11) * 30)
            cv2.line(im, (x, 0), (x, 8), (0, 0, 255), 1)
            cv2.putText(im, str(a), (x + 2, 14), 0, .4, (0, 255, 255), 1)
        V.append(im)
    s = 3
    V += [np.zeros_like(V[0])] * (-len(V) % s)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(V[k:k + s]) for k in range(0, len(V), s)]), [1, 86])
