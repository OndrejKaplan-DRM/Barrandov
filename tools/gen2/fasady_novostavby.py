"""Skutečná průčelí domů, které první čtení neznalo: domy složené z měření (800000+) a větší domy mimo jádro sídliště.

python3 fasady_novostavby.py [snimky|cteni]   bez argumentu obojí

První čtení mělo 452 domů sídliště. Ostatní dostávaly průčelí podle rázu doby, i když ve fotogrammetrii stojí (tři věže u Štěpařské, dům
s červenými balkony u ateliérů, školy). Tady se jim vyrobí snímky stěn ve stejném tvaru (fas/<dům>.pkl) a přečte je třetí čtení (fasady5.py).
Snímky se přepočítají jen domu, kterému se změnil tvar. Výsledek velkých domů se přidá do fasady3.pkl a barvy.pkl. U rodinných domů je na
stěnách příliš mnoho stromů a bodů na okno málo: z nich se bere jen skutečná barva omítky (omitky.pkl), okna zůstávají podle typu domu.
"""
import hashlib
import os
import pickle
import sys
import time
from collections import defaultdict
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, "/home/claude/barrandov/gen")
import meshview as mv  # noqa: E402
import walls  # noqa: E402

import barvy  # noqa: E402
import fasady1  # noqa: E402
import fasady3  # noqa: E402
import fasady5  # noqa: E402
from budovy0 import nacti_vse, pudorys  # noqa: E402
from fasada import LW, RES  # noqa: E402
from fasady_kontrast import bez_kontrastu  # noqa: E402
from hmoty import K, maska, okno, povrch  # noqa: E402
from spolecne import DATA, O, X0, X1, Z0, Z1, uloz, vystup  # noqa: E402

VYCHOD, PLOCHA, VYSKA = 1700., 45., 2.6                  # za řekou stačí průčelí podle rázu
CELE, CELE_V = 420., 9.                                  # plocha stěn a výška, od kterých se čtou i okna a lodžie
_M = {}


def scena(q):
    return np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)


def vyber(M, T):
    """Domy bez snímků, které stojí i ve fotogrammetrii: {id: trojúhelníky v UTM} a ty z nich, u kterých se čtou i okna."""
    S = np.load(DATA + "mesh_dsm_05.npy", mmap_mode="r")
    B, _ = nacti_vse()
    ctene = {b for (b, _), r in vystup("fasady3.pkl").items() if not r.get("nove")}
    out, cele, nestoji = {}, set(), 0
    for k, q in B.items():
        if k in ctene or 880000 <= k < 900000:
            continue
        t = scena(q)
        c = t.reshape(-1, 3)
        if c[:, 0].min() < X0 + 4 or c[:, 0].max() > min(X1, VYCHOD) or c[:, 2].min() < Z0 + 4 or c[:, 2].max() > Z1 - 4:
            continue
        p = pudorys(t)
        if p.is_empty:
            continue
        a, b, c_, d = okno(p, 1)
        m = maska(p.buffer(-1.), a, b, c_, d) > 0
        if m.sum() < 12:
            continue
        v = float(np.median((M[b:d, a:c_] - T[b:d, a:c_])[m]))
        if v < VYSKA or v * p.length < PLOCHA:
            continue
        j, i = int((Z0 + 1440) * 2) + b, int((X0 + 2160) * 2) + a
        s = np.asarray(S[max(j, 0):j + d - b, max(i, 0):i + c_ - a], np.float32) - 300
        if s.shape != m.shape or np.median(np.abs(s - M[b:d, a:c_])[m]) > 1.6:
            nestoji += 1
            continue
        out[k] = q
        if v * p.length >= CELE or v >= CELE_V:
            cele.add(k)
    print("domů k přečtení", len(cele), "jen barva", len(out) - len(cele), "novějších než fotogrammetrie", nestoji, flush=True)
    return out, cele


def nad(p, z):
    """Je v bodě modelu dům vyšší než z?"""
    M = _M["m"]
    i, j = ((p[..., 0] - O[0] - X0) / K).astype(int), ((O[1] - p[..., 1] - Z0) / K).astype(int)
    return M[np.clip(j, 0, M.shape[0] - 1), np.clip(i, 0, M.shape[1] - 1)] > z + .05


def snimky(a):
    """Narovnané snímky vnějších stěn jednoho domu z fotogrammetrie a hloubka od roviny stěny; normála míří tam, kde je model nižší."""
    k, T, otisk = a
    res = .08
    po = np.array([*T.reshape(-1, 3)[:, :2].mean(0), 0.])
    try:
        W, R, RN = walls.planes(T - po)
        out = []
        for w in W:
            for r in walls.split_runs(w):
                if r["area"] < 1.5 or r["u1"] - r["u0"] < .3:
                    continue
                n, ex, tri = r["n"], r["ex"], r["tri"] + po
                q = np.array([[1, 1, 1], [2.4, .3, .3], [.3, 2.4, .3], [.3, .3, 2.4], [1.35, 1.35, .3], [.3, 1.35, 1.35], [1.35, .3, 1.35]]) / 3
                P = (tri[:, None] * q[None, :, :, None]).sum(2).reshape(-1, 3)
                pl = np.repeat(np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1), len(q))
                s = sum(float((pl * (nad(P - n * e, P[:, 2] - 300).astype(float) - nad(P + n * e, P[:, 2] - 300))).sum()) for e in (.4, .8, 1.4, 2.2)) / max(pl.sum(), 1e-6)
                if abs(s) < .15:                         # stěna mezi dvěma stejně vysokými díly
                    continue
                if s < 0:
                    n, ex = -n, -ex
                d, u = float((tri @ n).mean()), tri @ ex
                u0, u1, z0, z1 = float(u.min()), float(u.max()), float(tri[..., 2].min()), float(tri[..., 2].max())
                wd, hd = max(2, int(round((u1 - u0) / res))), max(2, int(round((z1 - z0) / res)))
                org = ex * u0 + n * d + np.array([0, 0, z1])
                p = np.array([org, org + ex * (u1 - u0)])
                ids = mv.leaves((p[:, 0].min() - 4, p[:, 1].min() - 4, p[:, 0].max() + 4, p[:, 1].max() + 4))
                im, Z = mv.view(ids, org, ex, (0, 0, -1), n, wd, hd, res, -2.6, 1.6)
                zq = np.where(Z < -100, 0, np.clip((Z + 2.6) / 4.2 * 254 + 1, 1, 255)).astype(np.uint8)
                out.append(dict(n=n, d=d, ex=ex, u0=u0, u1=u1, z0=z0, z1=z1, area=r["area"], tri=tri, W=wd, H=hd, im=cv2.imencode(".jpg", im, [1, 96])[1],
                                z=cv2.imencode(".png", zq, [cv2.IMWRITE_PNG_COMPRESSION, 3])[1]))
        with open(DATA + "fas/%d.pkl" % k, "wb") as f:
            pickle.dump(dict(id=k, res=res, walls=out, roof=R + po, roofn=RN, otisk=otisk), f)
        mv.load.cache_clear()
        return k, len(out)
    except Exception as e:                               # jeden vadný tvar nesmí zastavit ostatní
        return k, repr(e)[:120]


def perioda(b):
    """Výška podlaží z opakování vodorovných hran na všech stěnách domu (2,6 až 3,8 m)."""
    with open(DATA + "fas/%d.pkl" % b, "rb") as f:
        S = pickle.load(f)["walls"]
    dl = np.arange(int(2.6 / .08), int(3.8 / .08) + 1)
    A = np.zeros(len(dl))
    for s in S:
        if s["area"] < 45 or s["z1"] - s["z0"] < 7:
            continue
        g = cv2.imdecode(s["im"], 0).astype(np.float32)
        h = np.log(np.maximum(cv2.GaussianBlur(g, (0, 0), 1.2), 8))
        e = np.abs(np.diff(h, axis=0))
        p = np.minimum(e, .25).mean(1)
        p = p - cv2.GaussianBlur(p[:, None], (1, 0), 14.)[:, 0] if len(p) > 60 else p - p.mean()
        for i, k in enumerate(dl):
            if len(p) > k + 20:
                A[i] += s["area"] * float((p[:-k] * p[k:]).mean() / max((p * p).mean(), 1e-9))
    return b, float(dl[A.argmax()] * .08) if A.max() > 0 else None


def tmave_sloupce(R, C):
    """Svislý tmavý pás na barevné mapě stěny je sloupec oken nebo lodžií, který čtení tvarů minulo: doplní se podle ostatních na téže stěně."""
    n = 0
    for b, (I, P) in C.items():
        L = np.asarray(P, float) @ LW
        for i, J in I.items():
            r = R.get((b, i))
            if r is None or r["nk"] < 2:
                continue
            c = np.bincount(J.ravel(), minlength=len(L)).astype(float)
            zakl = int(np.argmax(c * (L > .14)))
            tma = (L < .14) & (L < .45 * L[zakl])
            if not tma.any() or L[zakl] <= .14:
                continue
            D = tma[J]
            E, F = D[0:2 * r["nk"]:2], D[1:2 * r["nk"]:2]
            s = np.r_[0, (E.mean(0) > .55).astype(int), 0]
            for a, z in zip(np.flatnonzero(np.diff(s) == 1), np.flatnonzero(np.diff(s) == -1)):
                x0, x1 = a * fasady3.MODUL_X + .08, min(z * fasady3.MODUL_X, r["sir"]) - .08
                for o in r["okna"] + r["lod"]:           # kus, který už čtení tvarů zná, odříznout
                    if min(x1, o["x1"]) - max(x0, o["x0"]) > .05:
                        x0, x1 = max(((x0, min(x1, o["x0"] - .12)), (max(x0, o["x1"] + .12), x1)), key=lambda q: q[1] - q[0])
                if not .8 < x1 - x0 < 3.4:
                    continue
                patra = sum(1 << kk for kk in range(r["nk"]) if E[kk, a:z].mean() > .5)
                vzor = min(r["lod"], key=lambda l: abs(l["x1"] - l["x0"] - x1 + x0), default=None)
                if vzor is not None and abs(vzor["x1"] - vzor["x0"] - x1 + x0) < .8 and F[:, a:z].mean() > .3:
                    r["lod"].append(dict(vzor, x0=x0, x1=x1, patra=patra))
                else:
                    r["okna"].append(dict(x0=x0, x1=x1, r=0., h=min(max(r["h"], 1.2), 1.7), m=[.6] * r["nk"], vid=[0.] * r["nk"], patra=patra))
                J[:, a:z][D[:, a:z]] = zakl
                n += 1
    return n


def cteni(ids, cele):
    """Třetí čtení nad novými snímky a barvy; velké domy se přidají do fasady3.pkl a barvy.pkl, malým zůstane barva omítky (omitky.pkl)."""
    t0 = time.time()
    R, L, V = {}, [], defaultdict(dict)
    with Pool(2) as p:
        P = dict(p.map(perioda, ids, chunksize=8))
        for b, l, v, _ in p.imap_unordered(fasady5.dum, [(b, {}, P[b], None) for b in ids], chunksize=4):
            L += l
            V[b].update(v)
        for (b, i), v in (fasady3.typy(L, fasady1.spoj(L)) if L else {}).items():
            if fasady5.okenni(v, v["W"] * RES) > .07:
                V[b][i] = v
        for b, o in p.imap_unordered(fasady5.rozepis, [(b, v) for b, v in V.items() if v], chunksize=4):
            R.update({(b, i): q for i, q in o.items()})
        D = defaultdict(dict)
        for (b, i), r in R.items():
            D[b][i] = r
        C = {b: q for b, q in p.imap_unordered(barvy.jeden, [(b, d, None, True) for b, d in D.items()], chunksize=4) if q}
    # hlavní barva tmavší než 12 % je stín pod stromy, ne omítka: takový dům snímek neukázal a dostane průčelí i barvu podle typu
    tma = {b for b, q in C.items() if barvy.omitka(*q) @ LW < .12}
    C = {b: q for b, q in C.items() if b not in tma}
    print("domů jen ve stínu", len(tma))
    uloz("omitky.pkl", {**{b: barvy.omitka(*C[b]) for b in C if b not in cele}, **{b: None for b in tma}})
    C = {b: q for b, q in C.items() if b in cele}
    R = {k: r for k, r in R.items() if k[0] in C}
    print("sloupců doplněných z barev", tmave_sloupce(R, C))
    F, B = bez_kontrastu(vystup("fasady3.pkl")), vystup("barvy.pkl")
    s = set(ids)
    for r in R.values():
        r["nove"] = 1
    F = {k: r for k, r in F.items() if not (k[0] in s or r.get("nove")) or r.get("rucni")}
    F.update({k: r for k, r in R.items() if k not in F})
    B.update(C)
    uloz("fasady3.pkl", F)
    uloz("barvy.pkl", B)
    print("přečteno domů", len(C), "stěn", len(R), "oken na patro", sum(len(r["okna"]) for r in R.values()), "lodžií", sum(len(r["lod"]) for r in R.values()), "%.0f s" % (time.time() - t0))


def main(co="obojí"):
    from nastavby import slozeny
    H, T = povrch()
    _M["m"] = slozeny(H)[0]
    D, cele = vyber(_M["m"], T)
    # číslo hmoty z měření může po přepočtu patřit jinému domu: jeho staré snímky by mu daly cizí stěny o stovky metrů vedle
    for f in os.listdir(DATA + "fas"):
        k = int(f[:-4])
        if k not in D:
            with open(DATA + "fas/" + f, "rb") as g:
                stare = "otisk" in pickle.load(g)
            if stare:
                os.remove(DATA + "fas/" + f)
    puvodni = {int(f[:-4]) for f in os.listdir(DATA + "fas2")}      # snímky z prvního kola, čtení na nich nic nenašlo
    ukol = []
    for k, q in D.items():
        if k in puvodni:
            continue
        o = hashlib.md5(np.round(q - [*O, 0], 2).astype(np.float32).tobytes()).hexdigest()
        f = DATA + "fas/%d.pkl" % k
        if os.path.exists(f):
            with open(f, "rb") as g:
                if pickle.load(g).get("otisk") == o:
                    continue
        ukol.append((k, q, o))
    t0, chyb = time.time(), 0
    if co != "cteni":
        with Pool(2) as p:
            for n, (k, r) in enumerate(p.imap_unordered(snimky, ukol, chunksize=3)):
                if isinstance(r, str):
                    chyb += 1
                    print("CHYBA", k, r, flush=True)
                if n % 50 == 0:
                    print(n, "z", len(ukol), "%.0f s" % (time.time() - t0), flush=True)
        print("snímků domů", len(ukol) - chyb, "%.0f s" % (time.time() - t0), flush=True)
    if co != "snimky":
        cteni([k for k in D if os.path.exists(DATA + "fas/%d.pkl" % k)], cele)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
