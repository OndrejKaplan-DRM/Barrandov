#!/usr/bin/env python3
"""Posouzení vykreslených zvukových situací (test/nahravky.mjs s PCM=1 → /tmp/zv_*.pcm) sítí CLAP: ke každé situaci
deset vět a shoda s každou. Neposlouchá to člověk; ukazuje to jen, jestli celek zní aspoň podle toho, co má představovat.
    python3 posud.py                  tabulka situace × věta"""
import glob
import os
import numpy as np
import scipy.signal as ss
import vyber

VETY = ["birds singing in a quiet residential area in the morning", "cars passing by on a city street", "children playing on a playground",
        "rain falling on the street", "thunder and heavy rain", "a quiet night with crickets", "riding inside a tram with electric motor hum", "an air raid siren",
        "footsteps of a person walking", "static noise and hiss"]

if __name__ == "__main__":
    u = vyber.Ucho()
    T = u.vety(VETY)
    print(" " * 10 + " ".join("%8s" % (v.split()[0][:8]) for v in VETY))
    for f in sorted(glob.glob("/tmp/zv_*.pcm")):
        x = np.frombuffer(open(f, "rb").read(), np.int16).astype(np.float32) / 32768
        x = ss.resample_poly(x, 3, 2).astype(np.float32)                                     # 32 → 48 kHz
        x /= max(1e-6, np.sqrt((x ** 2).mean())) / .06
        E = u.zvuk([x[:480000], x[-480000:]])
        s = (E @ T.T).mean(0)
        print("%-10s" % os.path.basename(f)[3:-4] + " ".join("%8.2f" % v for v in s), "→", VETY[int(np.argmax(s))])
