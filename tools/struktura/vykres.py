"""Společné věci pro technickou mapu („výkres“): souřadnice, výšky, zápis balíků a lomených čar.

Balík web/data/vykres_*.bin: délka hlavičky (uint32), hlavička JSON {pole: {jméno: [typ, od, počet]}, …} a za ní čísla.
Čáry na zemi se ukládají jen v půdorysu (0,1 m); výšku jim dá aplikace ze stejné sítě terénu, kterou kreslí.
"""
import json
import os
import struct
import sys

import numpy as np

ZDE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(ZDE, "..", "gen2"))
from spolecne import DATA, O, OUT, X0, X1, Z0, Z1, nacti, vystup  # noqa: E402,F401

WEB = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data") + "/"
KATASTR = DATA + "struktura/"
KROK = .1                                                # půdorys čar na zemi [m]
KROK3 = .02                                              # čáry v prostoru uvnitř bloku 256 m [m]
BLOK = 256.
# jistota: 0 změřeno nebo úřední evidence, 1 dopočítáno z měření, 2 přečteno z fotografií a map, 3 odhad podle zvyklostí
MERENO, DOPOCET, FOTKY, ODHAD = range(4)
TYPY = {"uint8": "u1", "int8": "i1", "uint16": "u2", "int16": "i2", "uint32": "u4", "float32": "f4"}


def v_oblasti(x, z, okraj=0.):
    return (x > X0 - okraj) & (x < X1 + okraj) & (z > Z0 - okraj) & (z < Z1 + okraj)


class Vysky:
    """Výška terénu ve scéně (m, Bpv − 300) z pole po 1 m."""

    def __init__(self, soubor="vyska.npy", x0=X0, z0=Z0):
        self.h, self.x0, self.z0 = np.load(soubor if soubor.startswith("/") else OUT + soubor, mmap_mode="r"), x0, z0

    def __call__(self, x, z):
        a, b = np.asarray(x, float) - self.x0 - .5, np.asarray(z, float) - self.z0 - .5
        n, m = self.h.shape
        a, b = np.clip(a, 0, m - 1.001), np.clip(b, 0, n - 1.001)
        i, j = a.astype(int), b.astype(int)
        f, g = a - i, b - j
        h = self.h
        return (h[j, i] * (1 - f) + h[j, i + 1] * f) * (1 - g) + (h[j + 1, i] * (1 - f) + h[j + 1, i + 1] * f) * g


class Balik:
    """Pojmenovaná pole čísel v jednom souboru."""

    def __init__(self, **udaje):
        self.u, self.p = udaje, []

    def pole(self, jmeno, a, typ=None):
        a = np.ascontiguousarray(a if typ is None else np.asarray(a).astype(typ))
        assert a.dtype.name in TYPY, (jmeno, a.dtype)
        self.p.append((jmeno, a.ravel()))
        return self

    def uloz(self, jmeno):
        H, od, C = {}, 0, []
        for j, a in self.p:
            od += -od % 4
            H[j] = [a.dtype.name, od, int(a.size)]
            C.append((od, a.tobytes()))
            od += a.nbytes
        h = json.dumps(dict(self.u, pole=H), ensure_ascii=False, separators=(",", ":")).encode()
        h += b" " * (-(4 + len(h)) % 4)
        o = bytearray(od)
        for p, b in C:
            o[p:p + len(b)] = b
        with open(WEB + jmeno, "wb") as f:
            f.write(struct.pack("<I", len(h)) + h + bytes(o))
        print("%-20s %.2f MB" % (jmeno, (len(h) + od) / 1e6), {j: a.size for j, a in self.p}, flush=True)


def rozdil(a, typ=np.uint16):
    """Rozdíly sousedních hodnot s přetečením (dobře se komprimují); zpět součtem ve stejném typu."""
    a = np.asarray(a).astype(typ)
    return np.diff(a, prepend=typ(0)).astype(typ)


def lomene(cary):
    """[(druh, jistota, pole (n, 2) x z)] → pole pro balík: druh a jistota na čáru, počty vrcholů, rozdíly souřadnic."""
    C = []
    for d, j, p in cary:
        q = np.round((np.asarray(p, float) - (X0, Z0)) / KROK).astype(np.int64)
        if len(q) < 2:
            continue
        ven = (q < 0).any(1) | (q[:, 0] > (X1 - X0) / KROK) | (q[:, 1] > (Z1 - Z0) / KROK)
        if ven.any():                                    # jen souvislé úseky uvnitř oblasti
            i = np.flatnonzero(np.diff(np.r_[True, ven, True].astype(int)))
            U = [q[a:b] for a, b in zip(i[::2], i[1::2])]
        else:
            U = [q]
        for q in U:
            q = q[np.r_[True, (np.diff(q, axis=0) != 0).any(1)]]
            if len(q) > 1:
                C.append((d, j, q))
    C.sort(key=lambda c: (c[0], int(c[2][0, 1] // 640), int(c[2][0, 0])))
    n = np.array([len(c[2]) for c in C])
    assert n.max() < 65536
    a = np.concatenate([c[2] for c in C])
    return dict(druh=np.array([c[0] for c in C], np.uint8), jist=np.array([c[1] for c in C], np.uint8), n=n.astype(np.uint16), x=rozdil(a[:, 0]), z=rozdil(a[:, 1])), int(n.sum() - len(n))
