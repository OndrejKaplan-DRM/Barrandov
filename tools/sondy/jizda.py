"""Pohledy po trase „jako Street View“: python3 jizda.py auto|parkoviste|tram|chodec počet výstup.json [seed]

auto = z místa řidiče po pojmenovaných ulicích, parkoviste = z dronu nad stáními, tram = před vozem, chodec = po chodnících a pěšinách.
Pak: BEZ= node test/v.mjs stredni jm,jm… výstup.json a složit přes mrizka.py."""
import json
import random
import sys

import numpy as np

import zaklad as z

HOD = (9.5, 11., 13., 14.5, 16.)


def projdi(P, krok, faze=0.):
    """Body po kroku s jednotkovým směrem: [(x, z, směr)]."""
    P = np.asarray(P, float)
    d = np.hypot(*np.diff(P, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    o = []
    for u in np.arange(faze, s[-1], krok):
        i = min(np.searchsorted(s, u, "right") - 1, len(d) - 1)
        t = (P[i + 1] - P[i]) / max(d[i], 1e-6)
        o.append((*(P[i] + t * (u - s[i])), t))
    return o


def auto(n, r):
    S = z.Svet().sit
    B = []
    for e in S["edges"]:
        if e[2] < 2 or not S["names"][e[6]] and e[2] < 3:
            continue
        P = np.array(e[7], float)[:, :2] * (1, -1)
        for x, zz, t in projdi(P, 14., 7.):
            if -1300 < x < 1200:
                B.append((e[2], x, zz, t, S["names"][e[6]], e[4], e[3]))
    B.sort(key=lambda q: -q[0])
    o = []
    for kl, x, zz, t, jm, jedn, pruhu in sorted(B, key=lambda q: r.random() - q[0] * .12):
        if all(np.hypot(x - q[0], zz - q[1]) > 85 for q in o):
            if not jedn and r.random() < .5:
                t = -t
            o.append((x, zz, t, jm, jedn))
        if len(o) >= n:
            break
    V = {}
    for i, (x, zz, t, jm, jedn) in enumerate(o):
        vp = np.array([-t[1], t[0]]) * (0 if jedn else 1.7)  # jede se vpravo
        V["a%d" % i] = dict(eye=[round(float(x + vp[0]), 2), round(float(zz + vp[1]), 2), 1.5], look=[round(float(x + vp[0] + t[0] * 22), 2), .7, round(float(zz + vp[1] + t[1] * 22), 2)],
                            fov=68, time=[2026, 5, 18, HOD[i % 5]], w="polojasno", n=2, ulice=jm)
    return V


def chodec(n, r):
    S = z.Svet().sit
    o, V = [], {}
    for e in r.sample(S["pe"], len(S["pe"])):
        P = np.array(e[3], float)[:, :2] * (1, -1)
        q = projdi(P, 9., r.uniform(2, 9))
        if not q:
            continue
        x, zz, t = r.choice(q)
        if -1300 < x < 1200 and all(np.hypot(x - a[0], zz - a[1]) > 80 for a in o):
            o.append((x, zz))
            t = t if r.random() < .5 else -t
            V["c%d" % len(V)] = dict(eye=[round(x, 2), round(zz, 2), 1.7], look=[round(float(x + t[0] * 16), 2), 1.1, round(float(zz + t[1] * 16), 2)], fov=68, time=[2026, 5, 18, HOD[len(V) % 5]], w="polojasno", n=2)
        if len(V) >= n:
            break
    return V


if __name__ == "__main__":
    V = globals()[sys.argv[1]](int(sys.argv[2]), random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1))
    json.dump(V, open(sys.argv[3], "w"), ensure_ascii=False)
    print(len(V), sorted({q.get("ulice", "") for q in V.values()}))
