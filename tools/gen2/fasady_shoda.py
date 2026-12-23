"""Jak dobře rozvržení oken a lodžií odpovídá snímku stěny, a výběr lepšího z několika čtení téže stěny.

První čtení bere průměr stejných sekcí (fasady1–3). Kde se do skupiny dostala jiná stěna, dostala lodžie tam, kde má okna: takový „výklenek“
nemá ve fotogrammetrii žádnou hloubku. Tady se ploché lodžie znovu přečtou jako okna a ze všech verzí zůstane ta, jejíž mapa oken
se nejlíp kryje s tím, co se na snímku liší od zdi.
"""
import cv2
import numpy as np

import fasada as F
import fasady3
import fasady4
import okna
from fasada import LW, RES


def maska(r, H, W):
    """Kde se má stěna lišit od zdi: okno 1, otvor lodžie .8, zábradlí .5."""
    M = np.zeros((H, W), np.float32)

    def kus(x0, x1, y0, y1, v):
        a, b, c, d = max(0, int(x0 / RES)), min(W, int(x1 / RES)), max(0, int(y0 / RES)), min(H, int(y1 / RES))
        if a < b and c < d:
            M[c:d, a:b] = v
    for k in range(r["nk"]):
        f = r["yp"] + k * r["P"]
        for q in r["lod"]:
            if q.get("patra", -1) >> k & 1:
                kus(q["x0"], q["x1"], f - 2.5, f - 1.05, .8)
                kus(q["x0"], q["x1"], f - 1.05, f, .5)
        for o in r["okna"]:
            if o["m"][k] >= 0 and o.get("patra", -1) >> k & 1:
                s = f - r["par"] + o["r"]
                kus(o["x0"], o["x1"], s - o["h"], s, 1.)
    return M


class Snimek:
    """Odstíněný snímek stěny připravený na opakované porovnání."""

    def __init__(self, s):
        im, d = okna.load(s)
        a, _, _ = okna.delight(im, d, s["n"])
        self.d, self.dat = d, d > -2.4
        self.a = np.log(np.maximum(a, .012)).astype(np.float32)
        L = np.log(np.maximum(a @ LW, .02)).astype(np.float32)
        self.L = np.where(self.dat, L, -3.2)             # díra v modelu je hluboký výklenek
        k = self.dat.any(1)
        k[:max(1, int(.3 / RES))] = False
        k[-int(3.5 / RES):] = False                      # přízemí bývá jiné
        self.k = k

    def shoda(self, r):
        """Korelace mapy oken s kontrastem proti zdi; 0 = bez vztahu, u čistě přečtené panelové stěny 0,5 až 0,7."""
        H, W = self.L.shape
        M, k = maska(r, H, W), self.k
        if not M.any() or k.sum() < 20:
            return 0.
        L, Z, b = self.L[k], M[k] <= 0, int(4 / RES)
        X = np.arange(0, W, 6)
        zed = [np.median(L[:, max(0, x - b):x + b + 1][Z[:, max(0, x - b):x + b + 1]]) if Z[:, max(0, x - b):x + b + 1].any() else np.median(L) for x in X]
        zed = np.interp(np.arange(W), X, zed).astype(np.float32)
        o = int(6 / RES) | 1
        g = cv2.GaussianBlur(np.minimum(np.abs(self.L - zed[None]), 1.2), (0, 0), 2.2)
        h = cv2.GaussianBlur(M, (0, 0), 2.2)
        g, h = (g - cv2.blur(g, (o, o)))[k], (h - cv2.blur(h, (o, o)))[k]
        return float((g * h).sum() / np.sqrt((g * g).sum() * (h * h).sum() + 1e-9))

    def plocha(self, q, l):
        """Lodžie bez hloubky: výklenek není za zdí ani zábradlí před ní."""
        y0, y1 = max(0, int((q["yp"] - 2.4) / RES)), int((q["yp"] + max(0, q["nk"] - 2) * q["P"]) / RES)
        x0 = int((l["x0"] + .2) / RES)
        k = self.d[y0:y1, x0:max(int((l["x1"] - .2) / RES), x0 + 1)]
        r = (k > -2.4).any(1) if k.size else np.zeros(1, bool)
        return bool(r.any() and (k[r] < -.3).mean() < .1 and (k[r] > .3).mean() < .25) and self.parapet(q, l) < .2

    def parapet(self, q, l):
        """O kolik se pruh pod otvorem liší od zdi okolo: u balkonu a zasklené lodžie je to výplň zábradlí, pod oknem táž omítka."""
        H, W = self.L.shape
        x0, x1 = max(0, int((l["x0"] + .3) / RES)), min(W, int((l["x1"] - .3) / RES))
        Z = maska(q, H, W) <= 0
        P, O = [], []
        for k in range(q["nk"] - 1):
            f = q["yp"] + k * q["P"]
            y0, y1 = max(0, int((f - .95) / RES)), min(H, int((f - .15) / RES))
            if y1 - y0 < 4 or x1 - x0 < 4:
                continue
            m = self.dat[y0:y1, x0:x1]
            P.append(self.a[y0:y1, x0:x1][m])
            m = (self.dat & Z)[y0:y1]
            O.append(self.a[y0:y1][m])
        P, O = (np.concatenate(v) if v else np.zeros((0, 3)) for v in (P, O))
        if len(P) < 60 or len(O) < 60:
            return 1.
        return float(np.abs(np.median(P, 0) - np.median(O, 0)).max())


def okna_misto(s, q, ploche):
    """Okna ve sloupcích, kde stála plochá lodžie."""
    r = F.rozbor(s, q["P"])
    if r is None:
        return []
    n, W, P = r["n"], r["W"], q["P"]
    i0, k, z = fasady4.pas_zdi(r["M"], n)
    out = []
    for x0, x1, y0, y1, _, _ in fasady4.okna(fasady4.rozdil(r["M"], z), i0, k, n, W):
        c = (x0 + x1) / 2
        if any(l["x0"] - .2 < c < l["x1"] + .2 for l in ploche) and .55 < x1 - x0 < 4.5 and .6 < y1 - y0 < 2.4:
            e = (y1 - q["yp"] + q["par"] + P / 2) % P - P / 2
            kus = max(1, int(round((x1 - x0) / 2.2))) if x1 - x0 > 3.2 else 1
            m = np.linspace(x0, x1, kus + 1)
            h = 1.5 if 1.25 < y1 - y0 < 1.8 else float(np.clip(y1 - y0 - .06, .6, 2.2))
            out += [dict(x0=float(a), x1=float(b), r=0. if abs(e) < .3 else float(e), h=h, m=[2.] * q["nk"], vid=[1.] * q["nk"]) for a, b in zip(m[:-1], m[1:])]
    return out


def podesty(S, q):
    """Skoro souvislý svislý pás skla: buď prosklené schodiště, nebo slitá okna na podestách. Rozhodne snímek."""
    o = [w for w in q["okna"] if w["h"] > q["P"] - .95 and w["x1"] - w["x0"] < 3]
    if not o:
        return q
    v = dict(q, opravene=1, okna=[dict(w, h=1.5, r=w["r"] - (w["h"] - 1.5) / 2) if any(w is t for t in o) else w for w in q["okna"]])
    return v if S.shoda(v) > S.shoda(q) - .01 else q


def lepsi(b, i, s, q, P0, vyskyt, jine=None):
    """Nejlepší z čtení jedné stěny: (zápis, shoda před, shoda po). Původní zůstane, když jiné není zřetelně lepší.
    vyskyt(s, zápis) vyřadí okna, která se po patrech neopakují. jine = zápis téže stěny z jiné sady čtení (rozvržení se vezme, barvy se přečtou znovu)."""
    S = Snimek(s)
    if S.dat.mean() < .3:
        return q, 0., 0.
    q0 = S.shoda(q)
    if jine is not None and (jine["okna"] or jine["lod"]):
        n = fasady3.rozepis_steny(s, jine["P"], jine["yp"], jine["h"], [{k: o[k] for k in ("x0", "x1", "r", "h")} for o in jine["okna"]],
                                  [{k: l[k] for k in ("x0", "x1", "lo", "hi")} for l in jine["lod"]], jine["typ"], jine["sila"])
        n["par"] = jine["par"]
        h = S.shoda(n)
        if h > q0 + .03:
            q, q0 = dict(n, opravene=1), h
    q = podesty(S, q)
    q0 = S.shoda(q)
    if q0 > .62:
        return q, q0, q0
    ploche = [l for l in q["lod"] if S.plocha(q, l)]
    hluboke = [l for l in q["lod"] if not any(l is p for p in ploche)]
    V = []
    if ploche:
        o = okna_misto(s, q, ploche)
        if o:
            V.append(dict(q, lod=hluboke, okna=sorted(q["okna"] + o, key=lambda o: o["x0"])))
    for P in {q["P"], P0} - {None}:
        c = fasady4.cti(s, P, hluboke, S.dat.mean() < .6)
        if c:
            V.append(fasady3.dum((b, {i: dict(c[2], typ=(b, i))}))[1].get(i))
    U = []
    for v in V:
        n = len(v["okna"]) if v else 0
        v = vyskyt(s, dict(v, okna=[dict(o) for o in v["okna"]], lod=[dict(o) for o in v["lod"]]), True) if v else None
        if v and (v["okna"] or v["lod"]) and len(v["okna"]) > .7 * n:
            U.append(v)
    V = U
    if not V:
        return q, q0, q0
    h = [S.shoda(v) for v in V]
    j = int(np.argmax(h))
    return (podesty(S, dict(V[j], opravene=1)), q0, h[j]) if h[j] > q0 + (.05 if ploche else .12) and h[j] > .3 else (q, q0, q0)
