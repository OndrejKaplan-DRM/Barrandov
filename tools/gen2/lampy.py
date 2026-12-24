"""Lampy podle stínů na leteckém snímku 5 cm: délka stínu dá výšku stožáru, tvar jeho konce počet ramen a jejich směr.

Zaměření zná jen polohu svítidla; výška se do té doby odhadovala podle šířky ulice. Vstup v2/objekty0.json, výstup v2/lampy.pkl: druh a výška ve stejném
pořadí jako lampy v objekty0.json a k tomu lampy_navic.json (stíny prohlédnuté zrakem 2026-12-24): lampy, které zaměření nezná, a místa, kde pravidlo
„mezi dvěma pásy jsou dvě ramena“ (tools/uzly/predmety.py) neplatí. Nové měření: python3 lampy.py -r (150 s).
"""
import json
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

import znaceni5 as Z5
from spolecne import OUT, uloz, vystup
from strecha_veci import STIN

KROK = .05
SMER = np.degrees(np.arctan2(STIN[0], -STIN[1]))           # odchylka stínu od severu k východu (záporná = k západu)
NA_METR = float(np.hypot(*STIN))                          # metrů stínu na metr výšky
SIR, ZACATEK, KONEC = 4., -2., 19.                         # výřez: do stran, před patou a za ní (m)
_T = {}


def vyrez(x, z, uhel):
    """Výřez natočený tak, že stín běží svisle nahoru (řádek 0 je nejdál): jas a sytost."""
    n = int(2 * 21 / KROK)
    im = Z5.orto5(x - 21, z - 21, n)
    a = np.radians(uhel)
    u = np.arange(-SIR, SIR, KROK, np.float32)
    s = np.arange(ZACATEK, KONEC, KROK, np.float32)
    U, S = np.meshgrid(u, s)
    X = 21 + U * np.cos(a) + S * np.sin(a)
    Z = 21 + U * np.sin(a) - S * np.cos(a)
    return cv2.remap(im, (X / KROK - .5).astype(np.float32), (Z / KROK - .5).astype(np.float32), cv2.INTER_LINEAR), u, s


def cara(g):
    """Kontrast tenké tmavé čáry podél sloupců proti oběma stranám (poměrný)."""
    p = cv2.blur(g, (3, 5))
    v = cv2.blur(g, (5, 9))
    k, j = 7, 12
    L, R = np.roll(v, k, 1), np.roll(v, -k, 1)
    L2, R2 = np.roll(v, j, 1), np.roll(v, -j, 1)
    o = np.minimum(np.minimum(L, R), np.maximum(np.minimum(L2, R2), 1))
    c = (o - p) / np.maximum(o, 12)
    c[:, :j + 1] = c[:, -j - 1:] = -.05
    return c


def nejdelsi(c, s, i0, i1):
    """Pro každý sloupec nejlepší souvislý úsek od paty: (součet, konec)."""
    q = np.clip(c, -.03, .16) - .035
    z = np.searchsorted(s, .4)
    C = np.cumsum(q[z:], 0)
    e = C.argmax(0)
    b = C[e, np.arange(C.shape[1])]
    k = i0 + int(np.argmax(b[i0:i1]))
    return float(b[k]), k, z + int(e[k])


def stozar(x, z):
    """Stín stožáru u zaměřené paty: (skóre, úhel, posun do strany, délka stínu)."""
    n = None
    for d in range(-7, 8, 1):
        im, u, s = vyrez(x, z, SMER + d)
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
        if g.min() == 0 and (g == 0).mean() > .2:
            return None
        c = cara(g)
        i0, i1 = np.searchsorted(u, (-.75, .8))
        b, k, e = nejdelsi(c, s, i0, i1)
        if n is None or b > n[0]:
            n = (b, SMER + d, float(u[k]), float(s[e]))
    return n


def hlavy(x, z, uhel, k, e):
    """Stíny svítidel kolem konce stínu stožáru: [(do strany, podél, plocha m2)] proti konci stožáru, v metrech."""
    im, u, s = vyrez(x, z, uhel)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    p = cv2.medianBlur(g, 41).astype(np.float32)
    t = (p - cv2.blur(g.astype(np.float32), (3, 3))) / np.maximum(p, 14)
    m = cv2.morphologyEx((t > .17).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, _, st, c = cv2.connectedComponentsWithStats(m, connectivity=8)
    o = []
    for i in range(1, n):
        a = st[i, 4] * KROK * KROK
        du, ds = c[i, 0] * KROK - SIR - k, c[i, 1] * KROK + ZACATEK - e
        if .05 < a < .75 and max(st[i, 2], st[i, 3]) < 1.6 / KROK and np.hypot(du, ds) < 3.6 and -1.6 < ds < 3.4:
            o.append((float(du), float(ds), float(a)))
    return sorted(o, key=lambda q: -q[2])


def ramena(H, e, uhel):
    """Z polohy hlavic: (ramen, směr ramene ve scéně, délka). Konec souvislé čáry bývá pod ohybem, proto smí konec o metr a půl dál."""
    if not H or len(H) > 5:
        return None
    n = None
    for a in range(len(H)):                                  # dvojice proti sobě: střed leží na ose stožáru
        for b in range(a + 1, len(H)):
            p, q = np.array(H[a][:2]), np.array(H[b][:2])
            st, l = (p + q) / 2, np.hypot(*(p - q))
            if abs(st[0]) < .45 and -.5 < st[1] < 2.6 and 1.6 < l < 6.2 and min(H[a][2], H[b][2]) > .35 * max(H[a][2], H[b][2]):
                v = abs(st[0]) + abs(l - 3.6) * .1
                if n is None or v < n[0]:
                    n = (v, 2, p - q, l / 2, st[1])
    if n is None:
        p = np.array(H[0][:2])
        if np.hypot(*p) > 3.4 or p[1] > 2.4:
            return None
        n = (0, 1, p * (1, 0) + (0, max(0., p[1] - .5)) if abs(p[0]) > .5 else p * 0, float(abs(p[0])), p[1])
    a = np.radians(uhel)
    v = n[2]
    X, Z = v[0] * np.cos(a) + v[1] * np.sin(a), v[0] * np.sin(a) - v[1] * np.cos(a)
    return n[1], float(np.arctan2(-Z, X)), float(n[3]), float(e + max(0., n[4]))


def jeden(q):
    i, x, z = q
    r = stozar(x, z)
    if not r or r[0] < 7:
        return i, r, None, None
    H = hlavy(x, z, *r[1:])
    return i, r, H, ramena(H, r[3], r[1])


TRIDA = (5., 9.5, 11., 12.5)                              # běžná výška podle druhu: park, ulice, hlavní ulice, rychlostní silnice (medián měření)
MEZE = ((3.8, 7.6), (6.5, 13.5), (8., 15.), (9., 16.))


def vysky(O, R):
    """Druh a výška každé lampy: vlastní měření, jinak medián nejbližších změřených téhož druhu, jinak běžná výška."""
    T = np.load(OUT + "dmr_dnes.npy", mmap_mode="r")
    z = lambda x, y: float(T[int(np.clip(y + 1792, 0, T.shape[0] - 1)), int(np.clip(x + 2304, 0, T.shape[1] - 1))])
    X = np.array([[l[0], -l[1]] for l in O], float)
    t = np.array([l[3] for l in O])
    H = np.full(len(O), np.nan)
    for i, (m, _, _) in R.items():
        if not m or m[0] < (6.5 if t[i] == 0 and m[3] < 6.2 else 12):
            continue
        a = np.radians(m[1])
        k = [X[i, 0] + np.sin(a) * m[3], X[i, 1] - np.cos(a) * m[3]]
        h = m[3] / NA_METR + np.clip(z(*k) - z(*X[i]), -3, 3) + .4          # čára končí pod ohybem ramene
        if t[i] == 0 and h > 7.8:                            # „parková“ lampa s devítimetrovým stožárem je uliční, jen stojí dál od silnice
            t[i] = 1
        if MEZE[t[i]][0] <= h <= MEZE[t[i]][1]:
            H[i] = h
    mer = np.isfinite(H)
    for i in np.flatnonzero(~mer):
        d = np.where(mer & (t == t[i]), np.hypot(*(X - X[i]).T), 1e9)
        k = np.argsort(d)[:5]
        k = k[d[k] < 160]
        H[i] = np.median(H[k]) if len(k) > 1 else TRIDA[t[i]]
    return t, H, mer


def main():
    O = json.load(open(OUT + "objekty0.json", encoding="utf-8"))["lampy"]
    if "-r" in sys.argv or not os.path.exists(OUT + "lampy_mereni.pkl"):
        with Pool(2) as p:
            R = {q[0]: q[1:] for q in p.imap_unordered(jeden, [(i, l[0], -l[1]) for i, l in enumerate(O)], 16)}
        uloz("lampy_mereni.pkl", R)
    R = vystup("lampy_mereni.pkl")
    t, H, mer = vysky(O, R)
    N = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lampy_navic.json"), encoding="utf-8"))
    uloz("lampy.pkl", dict(druh=t, vyska=H, **N))
    for d in range(4):
        m = t == d
        print("druh", d, "lamp", int(m.sum()), "změřeno", int((m & mer).sum()), "výšky", np.percentile(H[m], [5, 25, 50, 75, 95]).round(1))
    print("lampy, které zaměření nezná:", len(N["navic"]))


if __name__ == "__main__":
    sys.exit(main())
