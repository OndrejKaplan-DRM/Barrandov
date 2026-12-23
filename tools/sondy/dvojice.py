"""Šikmý pohled na dům v aplikaci vedle téhož pohledu do fotogrammetrie: nejrychlejší hledač vad tvaru, střech a barev domů.

python3 tools/sondy/dvojice.py výstup.jpg [šířka záběru v metrech] náhodně:SEMÍNKO:POČET[:1 = rodinné domy] | x,z,azimut …      (azimut = odkud se kouká; sklon 38°, bez stromů)
python3 tools/sondy/dvojice.py výstup.jpg pruceli x z azimut šířka y0 y1 [dům]      kolmý pohled na průčelí s metrovou mřížkou a kraji stěn modelu

První dvě minuty stojí víc než hodina čísel: osm náhodných domů ukázalo škvíry v zaoblené zdi, střechy rozsekané na schody a šedé jehlany.
"""
import json
import os
import pickle
import subprocess
import sys
import tempfile

import cv2
import numpy as np

ZDE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = ["/home/claude/barrandov/gen", os.path.join(ZDE, "..", "gen2")]
import meshview as mv  # noqa: E402
from spolecne import DATA, O, OUT, X0, Z0, vystup  # noqa: E402

SKLON, DALKA, SI, VY = 38., 700., 768, 512


def pohled(x, y, z, az, sklon, sirka, vyska, mer, pred=400.):
    """Rovnoběžný pohled do fotogrammetrie; y = výška scény ve středu, pred = kolik metrů před středem se ještě kreslí."""
    a, s = np.radians(az), np.radians(sklon)
    c = np.array([O[0] + x, O[1] - z, 300 + y])
    ez = np.array([np.sin(a) * np.cos(s), np.cos(a) * np.cos(s), np.sin(s)])
    ex = np.cross([0, 0, 1], ez)
    ex /= np.linalg.norm(ex)
    ey = -np.cross(ez, ex)
    R = max(sirka, vyska) * .75 + 25
    ids = mv.leaves((c[0] - R, c[1] - R, c[0] + R, c[1] + R))
    mv.fetch(ids)
    r = mv.view(ids, c - ex * sirka / 2 - ey * vyska / 2, ex, ey, ez, int(sirka * mer), int(vyska * mer), 1 / mer, -400, pred)
    return (r[0] if isinstance(r, tuple) else r), np.array([ex[0], -ex[1]])


def nahodne(sem, n, male=0):
    """Náhodné domy podle plochy; male = 1 jen rodinné domy v celé oblasti."""
    r = np.random.RandomState(sem)
    S = [p for d, _, p in vystup("plochy.pkl") if d == "dum" and (60 < p.area < 240 and abs(p.centroid.x) < 1900 if male else p.area > 260 and -1500 < p.centroid.x < 1150 and -480 < p.centroid.y < 1000)]
    w = np.array([p.area for p in S])
    return [(round(S[i].centroid.x), round(S[i].centroid.y), int(r.choice([20, 70, 120, 160, 200, 250, 300, 340]))) for i in r.choice(len(S), n, replace=False, p=w / w.sum())]


def dvojice(ven, sirka, mista):
    H = np.load(OUT + "vyska.npy", mmap_mode="r")
    vyska = sirka * VY / SI
    t = tempfile.mkdtemp()
    spec, Y = {}, []
    for i, (x, z, a) in enumerate(mista):
        y = float(H[int(z - Z0), int(x - X0)]) + 9
        A, B = np.radians(a), np.radians(SKLON)
        e = np.array([np.sin(A) * np.cos(B), np.sin(B), -np.cos(A) * np.cos(B)]) * DALKA
        spec["dv%d" % i] = dict(pos=[float(x + e[0]), float(y + e[1]), float(z + e[2])], look=[float(x), y, float(z)], fov=float(np.degrees(2 * np.arctan(vyska / 2 / DALKA))),
                                time=[2026, 6, 10, 13.0], w="jasno")
        Y.append(y)
    json.dump(spec, open(t + "/s.json", "w"))
    subprocess.run(["node", os.path.join(ZDE, "..", "..", "test", "v.mjs"), "vysoka", ",".join(spec), t + "/s.json"], env=dict(os.environ, BEZ="1", W=str(SI), H=str(VY)), stdout=subprocess.DEVNULL, check=False)
    R = []
    for i, (x, z, a) in enumerate(mista):
        A = cv2.resize(pohled(x, Y[i], z, a, SKLON, sirka, vyska, 8)[0], (SI, VY))
        B = cv2.imread("/tmp/v_dv%d.jpg" % i)
        B = np.zeros_like(A) if B is None else cv2.resize(B, (SI, VY))
        for w, c in ((3, (0, 0, 0)), (1, (0, 255, 255))):
            cv2.putText(A, "%d: %d,%d,%d" % (i, x, z, a), (6, 18), 0, .55, c, w, 16)
        R.append(np.hstack([A, B, np.zeros((VY, 6, 3), np.uint8)]))
    R += [np.zeros_like(R[0])] * (len(R) % 2)
    M = np.vstack([np.hstack(R[k:k + 2]) for k in range(0, len(R), 2)])
    s = 1850 / M.shape[1]
    cv2.imwrite(ven, cv2.resize(M, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), [1, 86])


def pruceli(ven, x, z, az, sirka, y0, y1, dum=0, mer=24., pred=14.):
    """Kolmý pohled na průčelí se zesvětlenými stíny; mřížka po metru (vodorovně od středu, svisle výška scény), fialově stěny domu z fas/<dům>.pkl."""
    I, ex = pohled(x, (y0 + y1) / 2, z, az, 3., sirka, y1 - y0, mer, pred)
    I = np.uint8(np.clip((I / 255.) ** .6 * 255, 0, 255))
    tlusta, tenka = (0, 255, 255), (90, 150, 150)
    for m in range(int(-sirka // 2), int(sirka // 2) + 1):
        X = int((m + sirka / 2) * mer)
        cv2.line(I, (X, 0), (X, I.shape[0]), tenka if m % 5 else tlusta, 1)
        if m % 5 == 0:
            cv2.putText(I, str(m), (X + 2, 12), 0, .42, (0, 0, 255), 1, 16)
    for m in range(int(np.ceil(y0)), int(y1) + 1):
        Y = int((y1 - m) * mer)
        cv2.line(I, (0, Y), (I.shape[1], Y), tenka if m % 5 else tlusta, 1)
        if m % 5 == 0:
            cv2.putText(I, str(m), (2, Y - 2), 0, .42, (0, 0, 255), 1, 16)
    if dum:
        with open(DATA + "fas/%d.pkl" % dum, "rb") as f:
            W = pickle.load(f)["walls"]
        a = np.radians(az)
        for i, q in enumerate(W):
            if q["n"][0] * np.sin(a) + q["n"][1] * np.cos(a) < .45 or q["area"] < 18:
                continue
            t = q["tri"].reshape(-1, 3)
            u, v = np.c_[t[:, 0] - O[0] - x, O[1] - t[:, 1] - z] @ ex, t[:, 2] - 300
            A, B, C, D = (int(q_) for q_ in ((u.min() + sirka / 2) * mer, (u.max() + sirka / 2) * mer, (y1 - v.max()) * mer, (y1 - v.min()) * mer))
            cv2.rectangle(I, (A, C), (B, D), (255, 0, 255), 1)
            cv2.putText(I, str(i), ((A + B) // 2 - 6, min(D, I.shape[0]) - 6), 0, .5, (255, 0, 255), 1, 16)
    cv2.imwrite(ven, I, [1, 90])


def main():
    ven, a = sys.argv[1], sys.argv[2:]
    if a[0] == "pruceli":
        x, z, az, s, y0, y1 = map(float, a[1:7])
        return pruceli(ven, x, z, az, s, y0, y1, int(a[7]) if len(a) > 7 else 0)
    sirka = float(a.pop(0)) if "," not in a[0] and ":" not in a[0] else 96.
    mista = nahodne(*map(int, a[0].split(":")[1:])) if ":" in a[0] else [tuple(float(v) for v in q.split(",")) for q in a]
    dvojice(ven, sirka, mista)


if __name__ == "__main__":
    sys.exit(main())
