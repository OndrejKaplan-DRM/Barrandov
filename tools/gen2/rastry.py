"""Rastry pro aplikaci: výšky 2 m, třídy 1 m, viditelnost oblohy 2 m, popis oblasti."""
import ctypes
import json
import os
import subprocess
import sys

import cv2
import numpy as np

from spolecne import DATA, OUT, T, X0, X1, Z0, Z1

W = "/home/claude/barrandov/web/data/"


def dsm():
    """Povrch s domy (bez stromů) v síti 1 m oblasti; výška − 300."""
    H = np.load(OUT + "vyska.npy")
    a = np.load(OUT + "trida.npy")[1::2, 1::2]
    fn = DATA + "vysky_dmp_05m.npy"
    if not os.path.exists(fn):
        return H, H
    d = np.load(fn, mmap_mode="r")
    x, z = int((X0 + 2304) * 2), int((Z0 + 1792) * 2)
    d = np.asarray(d[z:z + 2 * H.shape[0], x:x + 2 * H.shape[1]], np.float32)
    d = np.nan_to_num(cv2.resize(d, (H.shape[1], H.shape[0]), interpolation=cv2.INTER_AREA) - 300, nan=-999)
    m = cv2.erode((a == T["dum"] + 1).astype(np.uint8), np.ones((3, 3)))
    d = cv2.medianBlur(d, 5)
    v = np.where(m > 0, np.maximum(d, H), H)
    v = np.where(a == T["dum"] + 1, np.maximum(v, cv2.dilate(np.where(m > 0, v, -999).astype(np.float32), np.ones((3, 3)))), v)
    return np.where(v < -900, H, v).astype(np.float32), H


def main():
    H = np.load(OUT + "vyska.npy")
    P = np.pad(H, 1, mode="edge")
    c = (P[:-1, :-1] + P[1:, :-1] + P[:-1, 1:] + P[1:, 1:]) / 4            # rohy metrové sítě
    g = c[::2, ::2]
    q = np.round((g + 50) / .02).astype(np.int64)
    d = q.copy()
    d[:, 1:] = np.diff(q, axis=1)
    d[1:, 0] = np.diff(q[:, 0])
    d[0, 0] = q[0, 0]
    assert np.abs(d).max() < 32768
    d.astype(np.int16).tofile(W + "vyska.bin")
    a = np.load(OUT + "trida.npy")[1::2, 1::2]
    cv2.imwrite(W + "tridy.webp", a * 8, [cv2.IMWRITE_WEBP_QUALITY, 101])
    S, G = dsm()
    subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", "/tmp/obzor.so", "obzor.c", "-lm"])
    L = ctypes.CDLL("/tmp/obzor.so")
    F = np.ctypeslib.ndpointer(np.float32, flags="C")
    L.obzor.argtypes = [F, F, ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_float, F]
    h2 = cv2.resize(S, (S.shape[1] // 2, S.shape[0] // 2), interpolation=cv2.INTER_AREA)
    g2 = cv2.resize(G, (S.shape[1] // 2, S.shape[0] // 2), interpolation=cv2.INTER_AREA)
    o = np.zeros_like(h2)
    L.obzor(np.ascontiguousarray(h2), np.ascontiguousarray(g2), h2.shape[1], h2.shape[0], 2, 90, o)
    # pod domy převzít hodnotu z okolí, ať se nepropisuje ven
    m = (cv2.resize((a == T["dum"] + 1).astype(np.float32), (h2.shape[1], h2.shape[0]), interpolation=cv2.INTER_AREA) < .3).astype(np.float32)
    n = cv2.GaussianBlur(o * m, (0, 0), 1.2) / np.maximum(cv2.GaussianBlur(m, (0, 0), 1.2), 1e-3)
    o = np.where(m > 0, o, n)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
    import zastineni
    o = o * zastineni.main_faktor(o.shape[1], o.shape[0])   # pod mosty, v podloubí a v rampách
    cv2.imwrite(W + "obloha.webp", np.round(np.clip(o, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88])
    json.dump(dict(x0=X0, z0=Z0, w=X1 - X0, h=Z1 - Z0, tw=g.shape[1], th=g.shape[0]), open(W + "oblast.json", "w"))
    print("výšky", g.shape, "obloha", np.percentile(o, [1, 10, 50, 90]).round(2), [(f, os.path.getsize(W + f) // 1024) for f in ("vyska.bin", "tridy.webp", "obloha.webp")])


def strechy():
    """Výška střech nad terénem po 1 m (0,25 m na stupeň) – překážky letu, klikání do scény."""
    j = json.load(open(W + "domy.json"))
    b = np.fromfile(W + "domy.bin", np.uint8)
    w, h = int(X1 - X0), int(Z1 - Z0)
    Y = np.full((h, w), -999., np.float32)
    n = 0
    for i, jj, o, nv, ni, wide, *_ in j["bunky"]:
        P = b[o:o + nv * 8].view(np.uint16).reshape(-1, 4)
        N = b[o + nv * 12:o + nv * 16].view(np.int8).reshape(-1, 4)
        I = b[o + nv * 16:o + nv * 16 + ni * (4 if wide else 2)].view(np.uint32 if wide else np.uint16).reshape(-1, 3)
        t = I[(N[I[:, 0], 3] > 0) & (N[I[:, 0], 1] > 20)]
        q = P[t][:, :, :3] / 200. + [i * 128 - 100 - X0, -163.84, jj * 128 - 100 - Z0]
        for a in q[np.argsort(q[:, :, 1].mean(1))]:
            cv2.fillConvexPoly(Y, np.round((a[:, [0, 2]] - .5) * 16).astype(np.int32), float(a[:, 1].mean()), 8, 4)
            n += 1
    H = np.load(OUT + "vyska.npy")[:h, :w]
    v = np.where(Y > -900, np.clip((Y - H) * 4, 1, 255), 0).astype(np.uint8)
    cv2.imwrite(W + "strechy.webp", v, [cv2.IMWRITE_WEBP_QUALITY, 101])
    print("střech", n, "%.0f kB" % (os.path.getsize(W + "strechy.webp") / 1e3))


def mapa():
    """Podklad mapy v aplikaci: čisté plochy a domy z technické mapy, 1 m na bod."""
    import shapely
    from spolecne import vystup
    k = 2
    w, h = int(X1 - X0), int(Z1 - Z0)
    im = np.full((h * k, w * k, 3), (196, 222, 208), np.uint8)
    BAR = {"trava": (196, 222, 208), "les": (170, 203, 180), "pole": (200, 226, 232), "vozovka": (255, 255, 255), "parkoviste": (238, 238, 240), "chodnik": (222, 230, 238),
           "zpevnena": (226, 230, 232), "trat": (206, 208, 214), "zeleznice": (206, 208, 214), "voda": (226, 206, 168), "hriste": (188, 222, 190), "stavba": (214, 216, 218)}
    S = vystup("plochy0.pkl")                             # mapa je pohled shora: i s mosty
    f = lambda c: np.round((np.asarray(c)[:, :2] - (X0, Z0)) * k * 8).astype(np.int32)
    for t in ("trava", "les", "pole", "hriste", "voda", "zpevnena", "stavba", "chodnik", "parkoviste", "vozovka", "trat", "zeleznice"):
        for p in S:
            if p[0] == t:
                for g in shapely.get_parts(p[2]):
                    cv2.fillPoly(im, [f(r.coords) for r in (g.exterior, *g.interiors)], BAR[t], cv2.LINE_AA, 3)
    for p in S:
        if p[0] == "vozovka":
            for g in shapely.get_parts(p[2]):
                cv2.polylines(im, [f(r.coords) for r in (g.exterior, *g.interiors)], True, (178, 184, 190), 1, cv2.LINE_AA, 3)
    st = cv2.resize(cv2.imread(W + "strechy.webp", 0), (w * k, h * k), interpolation=cv2.INTER_NEAREST).astype(np.float32) / 4
    m = st > 0
    c = np.stack([a + (b - a) * np.clip(st / 38, 0, 1) for a, b in ((196, 116), (206, 146), (214, 196))], -1)
    im[m] = c[m]
    e = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) - m.astype(np.uint8)
    im[e > 0] = (120, 124, 132)
    im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    cv2.imwrite(W + "mapa.webp", im, [cv2.IMWRITE_WEBP_QUALITY, 80])
    print("mapa %.0f kB" % (os.path.getsize(W + "mapa.webp") / 1e3))


def cisla():
    """Číslo budovy v síti 2 m a údaje o budovách (IPR, RÚIAN): [id, x, z, pata, střecha, podlaží, druh]."""
    import shapely
    from shapely import STRtree
    from budovy0 import nacti_b, pudorys
    from spolecne import vystup
    B, A = nacti_b()
    K = [k for k in B if X0 < B[k][..., 0].mean() < X1 and Z0 < B[k][..., 2].mean() < Z1]
    P = [pudorys(B[k]) for k in K]
    t = STRtree(P)
    D = [g for p in vystup("plochy0.pkl") if p[0] == "dum" for g in shapely.get_parts(p[2]) if g.area > 6]
    w, h = int(X1 - X0) // 2, int(Z1 - Z0) // 2
    R = np.zeros((h, w), np.int32)
    st = cv2.imread(W + "strechy.webp", 0) / 4.
    H = np.load(OUT + "vyska.npy")
    L = []
    for n, g in enumerate(sorted(D, key=lambda q: -q.area)):
        c = np.round((shapely.get_coordinates(g.exterior) - (X0, Z0)) / 2 * 16 - 8).astype(np.int32)
        cv2.fillPoly(R, [c], n + 1, 8, 4)
        q = g.representative_point()
        j = t.query(g, predicate="intersects")
        k = max(j, key=lambda a: P[a].intersection(g).area) if len(j) else None
        a = A.get(K[k], {}) if k is not None else {}
        while isinstance(a, (list, tuple)):
            a = a[0] if a else {}
        i_, j_ = int(np.clip(q.x - X0, 0, H.shape[1] - 1)), int(np.clip(q.y - Z0, 0, H.shape[0] - 1))
        x0, z0, x1, z1 = (np.array(g.bounds) - (X0, Z0, X0, Z0)).astype(int)
        v = st[max(0, z0):z1 + 1, max(0, x0):x1 + 1]
        v = float(np.percentile(v[v > 0], 80)) if (v > 0).any() else 3.
        L.append([int(K[k]) if k is not None else 0, round(q.x), round(q.y), round(float(H[j_, i_]), 1), round(float(H[j_, i_]) + v, 1), int(a.get("POCET_PODLAZI") or 0), (a.get("KOD_label") or "").lower()])
    cv2.imwrite(W + "cisla.webp", np.stack([R * 0, R >> 8, R & 255], -1).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 101])
    json.dump(L, open(W + "domy_info.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("budov", len(L), "%.0f kB" % (os.path.getsize(W + "cisla.webp") / 1e3), L[0], L[100])


if __name__ == "__main__":
    main()
    strechy()
    mapa()
    cisla()
