"""Co na jaře kvete: barva korun na dubnovém snímku 5 cm → kvety.json (pořadí stromů a keřů v jejich souborech).

Růžově kvetou sakury a slivoně, žlutě zlatice, bíle třešně, trnky a mirabelky. Snímek je z poloviny dubna, takže místa jsou skutečná, ne náhodná.
Zároveň vyřadí „stromy“, které na snímku nejsou (výškový model v místě stavby, střecha, kontejner): holá světlá plocha bez kresby větví.
"""
import json
import os
import sys

import cv2
import numpy as np

import klin
from spolecne import OUT, T, X0, X1, Z0, Z1
from znaceni5 import orto5

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
STROM = [("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("r", "u1"), ("k", "u1"), ("t", "u1")]
KER = [("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("t", "u1")]
OKOL = [("x", "<i2"), ("n", "<i2"), ("y", "<i2"), ("h", "u1"), ("r", "u1")]


def snimek():
    """Jarní snímek zmenšený na 25 cm."""
    f = OUT + "orto_jaro25.npy"
    if not os.path.exists(f):
        h, w = int((Z1 - Z0) * 4), int((X1 - X0) * 4)
        o = np.lib.format.open_memmap(f, "w+", np.uint8, (h, w, 3))
        for z in range(int(Z0), int(Z1), 128):
            for x in range(int(X0), int(X1), 128):
                im = cv2.resize(orto5(x, z, 2560), (512, 512), interpolation=cv2.INTER_AREA)
                j, i = int((z - Z0) * 4), int((x - X0) * 4)
                o[j:j + 512, i:i + 512] = im[:h - j, :w - i]
        del o
    return np.load(f, mmap_mode="r")


def podily(im):
    """Obrazy 0/1 pro růžovou, bílou a žlutou, světlou plochu a kresbu (rozdíl proti rozmazanému)."""
    c = im.astype(np.int16)
    B, G, R = c[..., 0], c[..., 1], c[..., 2]
    hi, lo = c.max(2), c.min(2)
    j = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    kresba = cv2.boxFilter(cv2.absdiff(j, cv2.GaussianBlur(j, (0, 0), 1.6)).astype(np.float32), -1, (7, 7))
    return dict(ruz=(R - G > 20) & (B - G > 0) & (R > 110), bil=(lo > 118) & (G - B > 4) & (G - B < 34) & (np.abs(G - R) < 11) & (kresba > 11), zlu=(R - B > 75) & (G - B > 52) & (R > 125) & (R - G > -4) & (R - G < 52),
                svet=(lo > 150) & (hi - lo < 48)), kresba


def mer(im, x, z, r, pas=1024, kraj=72):
    """Totéž po pásech, celý snímek by se do paměti nevešel."""
    o, j = {}, ((z - Z0) * 4).astype(int)
    for a in range(0, im.shape[0], pas):
        s = np.flatnonzero((j >= a) & (j < a + pas))
        if len(s):
            b = max(a - kraj, 0)
            for k, v in zmer(*podily(np.array(im[b:a + pas + kraj])), x[s], z[s] - b / 4, r[s]).items():
                o.setdefault(k, np.full(len(x), 99. if k == "kresba" else 0.))[s] = v
    return o


def zmer(M, kresba, x, z, r):
    """Podíl každé masky v kruhu koruny a průměrná kresba."""
    S = {k: cv2.integral(m.astype(np.uint8)) for k, m in M.items()}
    Kr = cv2.integral(kresba, sdepth=cv2.CV_64F)
    H, V = kresba.shape
    i, j, a = ((x - X0) * 4).astype(int), ((z - Z0) * 4).astype(int), np.maximum((r * .7 * 4).astype(int), 1)
    ok = (i - a > 0) & (j - a > 0) & (i + a + 1 < V) & (j + a + 1 < H)
    i, j = np.where(ok, i, 50), np.where(ok, j, 50)
    a = np.where(ok, a, 1)
    def box(q):
        return (q[j + a + 1, i + a + 1] - q[j - a, i + a + 1] - q[j + a + 1, i - a] + q[j - a, i - a]) / (2. * a + 1) ** 2
    o = {k: np.where(ok, box(q.astype(np.float64)), 0) for k, q in S.items()}
    o["kresba"] = np.where(ok, box(Kr), 99)
    return o


def rostle(x, z):
    """Není v místě střecha, vozovka ani dlažba?"""
    t = np.load(OUT + "trida.npy", mmap_mode="r")
    v = t[np.clip(((z - Z0) * 2).astype(int), 0, t.shape[0] - 1), np.clip(((x - X0) * 2).astype(int), 0, t.shape[1] - 1)]
    return ~np.isin(v, [T[k] + 1 for k in ("dum", "vozovka", "parkoviste", "zpevnena", "chodnik", "trat")])


def druhy(q, x, z, mez=(.12, .36, .25)):
    """Pořadí kvetoucích podle barvy; bílá až po růžové, ta je jistější."""
    ro = rostle(x, z)
    r = (q["ruz"] > mez[0]) & ro
    return dict(r=np.flatnonzero(r).tolist(), b=np.flatnonzero((q["bil"] > mez[1]) & (q["svet"] < .55) & ~r & ro).tolist(), z=np.flatnonzero((q["zlu"] > mez[2]) & ~r & ro).tolist())


def main():
    im = snimek()
    ven = {}
    b = np.fromfile(W + "stromy.bin", STROM)
    q = mer(im, b["x"] / 10., -b["n"] / 10., b["r"] / 20.)
    pryc = (q["svet"] > .62) & (q["kresba"] < 5.5) & (q["bil"] < .1)
    if "-n" not in sys.argv:                            # -n = jen změřit
        b[~pryc].tofile(W + "stromy.bin")
    print("stromů", len(b), "na snímku nejsou", int(pryc.sum()))
    b = b[~pryc]
    ven["s"] = druhy({k: v[~pryc] for k, v in q.items()}, b["x"] / 10., -b["n"] / 10.)
    b = np.fromfile(W + "kere.bin", KER)
    q = mer(im, b["x"] / 10., -b["n"] / 10., np.maximum(b["h"] / 100. * .9, 1.3))
    ven["k"] = dict(r=[], b=[], z=druhy(q, b["x"] / 10., -b["n"] / 10., (.30, 1., .30))["z"])      # u keřů je spolehlivá jen žlutá: bílou a růžovou si měření plete s auty a skleníky
    b = np.fromfile(W + "okolni.bin", OKOL)
    x, z = b["x"] / 10., -b["n"] / 10.
    q = mer(im, x, z, b["r"] / 20.)
    ven["o"] = druhy(q, x, z)
    ven["zahrada"] = klin.zahrada()
    json.dump(ven, open(W + "kvety.json", "w"), separators=(",", ":"))
    print({a: {k: len(v) for k, v in d.items()} if isinstance(d, dict) else len(d) for a, d in ven.items()}, os.path.getsize(W + "kvety.json") // 1024, "kB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
