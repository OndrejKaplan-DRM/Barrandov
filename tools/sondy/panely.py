"""Co je o domu v hotových datech: styl omítky, barva a počet oken každé stěny.   python3 tools/sondy/panely.py <dům> [<dům> …]"""
import json
import pickle
import sys

import numpy as np

W, V = "/home/claude/barrandov/web/data/", "/home/claude/barrandov/v2/"


def main():
    j = json.load(open(W + "domy.json"))
    o, n = j["t"]["P"]
    P = np.frombuffer(open(W + "domy.bin", "rb").read(), np.float32, n, o).reshape(-1, 16)
    info = pickle.load(open(V + "budovy.pkl", "rb"))["info"]
    for b in map(int, sys.argv[1:]):
        for w in info:
            if w["b"] == b and w["sir"] > 2:
                p, N = P[w["pid"]], w["n"]
                s = (np.where(p[12:15] <= .0031308, p[12:15] * 12.92, 1.055 * np.maximum(p[12:15], 1e-6) ** (1 / 2.4) - .055) * 255).astype(int)
                print(b, "stěna", w["w"], "šířka %.1f výška %.1f" % (w["sir"], w["y1"] - w["g"]), "azimut %d" % (np.degrees(np.arctan2(N[0], -N[1])) % 360), "styl %.1f" % p[11], "barva", s.tolist(), "oken", len(w["okna"]), "x %.0f z %.0f" % tuple(np.array(N) * w["d"] + np.array(w["ex"]) * (w["u0"] + w["sir"] / 2)))


if __name__ == "__main__":
    main()
