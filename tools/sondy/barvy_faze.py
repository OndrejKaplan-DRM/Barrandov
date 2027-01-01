"""Barva a jas materiálů na uliční fotce a v modelu na témže místě měřidla fází (faze.py): výřezy zadané ručně, podíly obrazu.

python3 tools/sondy/barvy_faze.py f2        → čte docs/faze/f2.jpg (nebo /tmp/_x.jpg, když jméno začíná _) a pořadí míst z .json
Telefon si jas volí sám, proto se porovnává poměr k asfaltu téhož snímku a odstín (R/G, B/G); v lineárních barvách.
"""
import json
import os
import sys

import cv2
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
# místo: {co: (výřez fotky, výřez modelu)}, výřez = x0, x1, y0, y1 v podílech obrazu
V = {
    "01": {"dlažba": ((.25, .75, .80, .95), (.35, .62, .85, .95))},
    "02": {"asfalt": ((.05, .45, .82, .95), (.10, .50, .80, .93))},
    "06": {"asfalt": ((.55, .70, .90, .97), (.40, .70, .80, .95)), "fasáda": ((.72, .97, .25, .55), (.74, .97, .15, .45))},
    "07": {"asfalt": ((.20, .60, .78, .95), (.45, .75, .80, .95)), "fasáda": ((.45, .88, .25, .45), (.60, .97, .20, .42))},
    "08": {"asfalt": ((.35, .60, .55, .68), (.45, .70, .75, .92))},
    "10": {"asfalt": ((.45, .75, .82, .95), (.15, .55, .80, .95)), "fasáda": ((.10, .32, .10, .36), (.16, .34, .10, .42))},
    "11": {"dlažba": ((.05, .35, .82, .95), None), "fasáda": ((.08, .42, .06, .50), (.02, .31, .05, .50))},
    "12": {"asfalt": ((.15, .50, .72, .93), (.15, .45, .75, .93)), "fasáda": ((.68, .98, .30, .48), (.71, .98, .24, .46))},
    "04": {"tráva v trati": ((.47, .60, .80, .95), (.45, .60, .82, .95))},
    "16": {"štěrk": ((.56, .72, .80, .95), (.62, .78, .80, .95))},
    "19": {"asfalt": ((.35, .75, .78, .95), (.35, .70, .80, .95))},
    "20": {"asfalt": ((.35, .60, .80, .95), (.45, .70, .84, .97))},
    "21": {"asfalt": ((.40, .80, .75, .95), (.40, .75, .78, .95)), "beton": ((.605, .655, .27, .38), (.70, .725, .32, .52))},
    "17": {"dlažba": ((.30, .60, .80, .95), (.30, .60, .80, .95))},
}


def stred(a, r):
    h, w = a.shape[:2]
    q = a[int(r[2] * h):int(r[3] * h), int(r[0] * w):int(r[1] * w)].reshape(-1, 3)[:, ::-1] / 255.
    return np.where(q <= .04045, q / 12.92, ((q + .055) / 1.055) ** 2.4).mean(0)


def main():
    jm = sys.argv[1]
    zac = "/tmp/" if jm[0] == "_" else REPO + "/docs/faze/"
    im, M = cv2.imread(zac + jm + ".jpg"), json.load(open(zac + jm + ".json"))["mista"]
    w, h = im.shape[1] // 4, int(im.shape[1] / 4 * .75)
    i = 0
    S = {}
    for m in M:
        n = 2 if "fotka" in m else 1
        if n == 2:
            f, g = (im[(k // 4) * h:(k // 4 + 1) * h, (k % 4) * w:(k % 4 + 1) * w] for k in (i, i + 1))
            r = {co: (stred(f, a), None if b is None else stred(g, b)) for co, (a, b) in V.get(m["k"], {}).items()}
            for co, (a, b) in r.items():
                if b is None:
                    continue
                t = "%s %-7s fotka %s  model %s  odstín R/G %+.0f %% B/G %+.0f %%" % (m["k"], co, np.round(a, 3), np.round(b, 3), 100 * (b[0] / b[1] / (a[0] / a[1]) - 1), 100 * (b[2] / b[1] / (a[2] / a[1]) - 1))
                if co != "asfalt" and "asfalt" in r:
                    k = (b[1] / r["asfalt"][1][1]) / (a[1] / r["asfalt"][0][1])
                    t += "  jas k asfaltu %+.0f %%" % (100 * (k - 1))
                    S.setdefault(co, []).append(k)
                print(t)
        i += n
    for co, k in S.items():
        print(co, "jas proti asfaltu, medián přes místa: %.2f × fotka" % np.median(k))


if __name__ == "__main__":
    main()
