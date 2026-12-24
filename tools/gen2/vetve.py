"""Holé koruny listnatých stromů: na kostru větví přidá tisíce tenkých proutků a přepeče zimní políčka atlasu (impostor.webp).

Kostry vypisuje tools/gen/strom/vypis_stromu.mjs (v2/stromy/<druh>.json). Proutek vyrůstá tam, kde má kostra list: prohnutá osa, střídavé postranní
pruty a na nich ještě kratší. V atlasu je průhlednost podíl plochy zakryté pruty, takže koruna má z dálky jemný závoj, ne tečky.
"""
import json
import os
import sys

import cv2
import numpy as np

from spolecne import OUT

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
C, S = 160, 3                                              # políčko atlasu, převzorkování
DRUHY = 6
# délka proutku (výška stromu = 1), náklon vzhůru, hustota
TVAR = [(.085, .30, 1.), (.090, .22, 1.), (.080, .34, 1.), (.110, .30, 1.), (.085, .55, 1.), (.110, .26, 1.)]
BARVA = [(.078, .066, .054), (.074, .062, .050), (.080, .069, .058), (.072, .060, .050), (.074, .056, .050), (.082, .062, .050)]


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def zaklady(k):
    """Místa a směry proutků: spodní hrana každé karty listu leží na větvi."""
    o = json.load(open(OUT + "stromy/%d.json" % k))
    p = np.array(o["lp"], float).reshape(-1, 4, 3) / o["H"]
    b, t = (p[:, 1] + p[:, 2]) / 2, (p[:, 0] + p[:, 3]) / 2
    _, i = np.unique(np.round(b, 5), axis=0, return_index=True)
    i.sort()
    return b[i], norm(t[i] - b[i]), o


def proutky(b, d, r, L, vzhuru):
    """Úsečky (a, b, šířka) všech proutků; osa ve třech dílech, šest postranních po dvou dílech a na každém dva krátké."""
    n = len(b)
    up = np.array([0, 1., 0])
    ven = norm((b - b.mean(0)) * (1, .5, 1))
    t = norm(d * .5 + ven * .35 + up * vzhuru + r.normal(0, .22, (n, 3)))
    l = L * r.uniform(.65, 1.3, n)[:, None]
    A, B, w = [], [], []
    p, osa, sm = b, [b], []
    for i in range(3):
        q = p + t * l / 3
        A.append(p), B.append(q), w.append(np.full(n, (2.6, 1.7, 1.0)[i] * 1e-3))
        sm.append(t)
        t = norm(t + up * .16 + r.normal(0, .13, (n, 3)))
        p = q
        osa.append(q)
    osa = np.stack(osa, 1)
    v0 = norm(np.cross(sm[0], r.normal(0, 1, (n, 3))))
    for i in range(6):
        f = (.10 + .145 * i + r.uniform(0, .05, n)) * 3
        j = np.minimum(f.astype(int), 2)
        u = (f - j)[:, None]
        s0, m = osa[np.arange(n), j] * (1 - u) + osa[np.arange(n), j + 1] * u, np.stack(sm, 1)[np.arange(n), j]
        fi = i * 2.4 + r.normal(0, .35, n)
        vb = norm(np.cross(m, v0))
        bok = norm(vb * np.cos(fi)[:, None] + np.cross(m, vb) * np.sin(fi)[:, None])
        sv = norm(m * .78 + bok * .66 + up * .16)
        ls = l * ((1 - f[:, None] / 3) * .50 + .16) * r.uniform(.75, 1.25, (n, 1))
        s1 = s0 + sv * ls * .55
        s2 = s1 + norm(sv + up * .22 + r.normal(0, .12, (n, 3))) * ls * .45
        A += [s0, s1]
        B += [s1, s2]
        w += [np.full(n, .62e-3), np.full(n, .42e-3)]
        for g in (.38, .72):
            z = s0 + sv * ls * g * .9
            A.append(z)
            B.append(z + norm(sv * .8 + np.cross(sv, bok) * (.6 if g < .5 else -.6) + up * .15) * ls * .36)
            w.append(np.full(n, .34e-3))
    return np.concatenate(A), np.concatenate(B), np.concatenate(w)


def smery():
    for e in (6, 34, 68):
        for a in range(8):
            el, az = np.radians(e), a * np.pi / 4
            z = np.array([np.cos(az) * np.cos(el), np.sin(el), np.sin(az) * np.cos(el)])
            x = norm(np.cross([0, 1., 0], z))
            yield x, np.cross(z, x)


def kryti(A, B, w, x, y, rad):
    """Optická hloubka čar v políčku C × C: vzorky po půl bodu, roznesené do čtyř sousedních bodů."""
    n = C * S
    c = np.array([0, .5, 0])
    k = n / 2 / rad
    a, b = np.c_[(A - c) @ x, -(A - c) @ y] * k + n / 2, np.c_[(B - c) @ x, -(B - c) @ y] * k + n / 2
    l = np.hypot(*(b - a).T)
    m = np.maximum(np.ceil(l * 1.25).astype(int), 1)
    i = np.repeat(np.arange(len(a)), m)
    t = (np.arange(len(i)) - np.repeat(np.cumsum(m) - m, m) + .5) / m[i]
    p = a[i] + (b - a)[i] * t[:, None] - .5
    q = np.floor(p).astype(int)
    f = p - q
    v = (w * k)[i] * (l / m)[i]
    o = np.zeros(n * n)
    for dx in (0, 1):
        for dy in (0, 1):
            u, s = q[:, 0] + dx, q[:, 1] + dy
            ok = (u >= 0) & (u < n) & (s >= 0) & (s < n)
            g = v * (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1])
            o += np.bincount((s * n + u)[ok], g[ok], n * n)
    return cv2.resize(1 - np.exp(-o.reshape(n, n)), (C, C), interpolation=cv2.INTER_AREA)


def main():
    meta = json.load(open(W + "strom.json"))
    zdroj = OUT + "stromy/impostor0.png"
    if not os.path.exists(zdroj):
        cv2.imwrite(zdroj, cv2.imread(W + "impostor.webp", -1))
    T = cv2.imread(zdroj, -1)
    rad_ = T.shape[0] // C
    hustota = float(sys.argv[1]) if len(sys.argv) > 1 else .27
    for k in range(DRUHY):
        b, d, o = zaklady(k)
        L, up, h = TVAR[k]
        A, B, w = proutky(b, d, np.random.default_rng(40 + k), L, up)
        w = w * h * hustota * 4000 / len(b)
        bar = np.array(BARVA[k][::-1]) ** (1 / 2.2) * 255
        K = []
        for i, (x, y) in enumerate(smery()):
            r = k * 6 + 3 + i // 8
            sl = r // rad_ * 8 + i % 8
            u = (slice(r % rad_ * C, r % rad_ * C + C), slice(sl * C, sl * C + C))
            s = T[u].astype(np.float32)
            a0, a1 = s[..., 3] / 255, kryti(A, B, w, x, y, meta[k]["rad"]).astype(np.float32)
            a = 1 - (1 - a0) * (1 - a1)
            p = np.clip(a0 / np.maximum(a, 1e-3), 0, 1)[..., None]
            c = s[..., :3] * p + bar * (1 - p)
            T[u] = np.dstack([np.clip(c, 0, 255), a * 255]).astype(np.uint8)
            K.append(a1.mean())
        nq = len(o["lp"]) // 12
        meta[k]["m"] = round(float(np.clip((nq / min(nq, 1250)) ** .5 * .92, 1, 3.4)), 3)      # zvětšení karet v blízké geometrii (gen.mjs)
        meta[k]["pl"] = round(float((np.linalg.norm(B - A, axis=1) * w).sum()), 4)              # plocha proutků pro src/proutky.js
        print(k, meta[k]["n"], "proutků", len(b), "úseček", len(A), "krytí", round(float(np.mean(K)), 3))
    json.dump(meta, open(W + "strom.json", "w"), separators=(",", ":"))
    cv2.imwrite(W + "impostor.webp", T, [cv2.IMWRITE_WEBP_QUALITY, 84])
    print("impostor.webp", os.path.getsize(W + "impostor.webp") // 1024, "kB")


if __name__ == "__main__":
    main()
