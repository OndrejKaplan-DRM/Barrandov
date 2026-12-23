"""Společné cesty, souřadnice a pomocné funkce pro výrobu dat druhé verze."""
import json
import os
import pickle

import numpy as np

DATA = os.environ.get("BARRANDOV_DATA", "/home/claude/barrandov/data") + "/"
OUT = os.environ.get("BARRANDOV_OUT", "/home/claude/barrandov/v2") + "/"
O = (455400.0, 5542500.0)          # počátek scény v UTM 33N
BUNKA = 128.0                      # hrana buňky v metrech
# oblast podrobného povrchu: x od–do, z od–do (z = jih), násobky buňky
X0, X1, Z0, Z1 = -2048.0, 2432.0, -1536.0, 1280.0
os.makedirs(OUT, exist_ok=True)


def nacti(jmeno):
    with open(DATA + jmeno, "rb") as f:
        return pickle.load(f)


def uloz(jmeno, data):
    with open(OUT + jmeno, "wb") as f:
        pickle.dump(data, f)


def vystup(jmeno):
    with open(OUT + jmeno, "rb") as f:
        return pickle.load(f)


def mosty3d():
    """Mosty z 3D modelu města a k nim ty, které v něm chybějí (mosty_navic.py)."""
    return nacti("mosty3d.pkl") + (vystup("mosty_navic.pkl") if os.path.exists(OUT + "mosty_navic.pkl") else [])


def uloz_json(jmeno, data):
    with open(OUT + jmeno, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def scena(a):
    """UTM (E, N) → scéna (x, z)."""
    a = np.asarray(a, float)
    return np.stack([a[..., 0] - O[0], O[1] - a[..., 1]], -1)


# Třídy povrchu (číslo jde do shaderu, neměnit pořadí)
TRIDY = ["trava", "les", "pole", "vozovka", "chodnik", "parkoviste", "trat", "zpevnena", "hriste", "piskoviste",
         "voda", "dum", "ostatni", "obrubnik", "lem", "zeleznice", "cesta", "stavba"]
T = {n: i for i, n in enumerate(TRIDY)}
KOD = {100: "pole", 200: "les", 300: "trava", 400: "trava", 401: "trava", 402: "trava", 403: "trava", 500: "voda", 501: "voda", 502: "voda",
       503: "zpevnena", 504: "voda", 600: "stavba", 601: "dum", 602: "stavba", 603: "zpevnena", 604: "dum", 700: "vozovka", 701: "vozovka",
       702: "chodnik", 703: "chodnik", 704: "parkoviste", 705: "trat", 900: "hriste", 901: "hriste", 902: "hriste", 1000: "trava",
       1001: "zpevnena", 1002: "zpevnena", 1003: "zpevnena", 1100: "zeleznice"}


def rucni_fasady():
    """Velké stavby, jejichž vzhled dávají uliční snímky: [(uzel, druh fasády, půdorys)] z tools/uzly/posudky.json."""
    import shapely
    zde = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly", "posudky.json")
    J = {k: v["fasada"] for k, v in json.load(open(zde, encoding="utf-8")).items() if v.get("fasada")}
    U = json.load(open(OUT + "uzly/uzly.json", encoding="utf-8"))
    o = [(u["id"], J[u["id"]], shapely.from_wkt(u["obrys"])) for u in U if u["id"] in J]
    domy = {int(k[4:]): v for k, v in J.items() if k.startswith("dum:")}         # domy z modelu města podle čísla
    if domy:
        from budovy0 import pudorys
        B, _ = nacti("bud3d.pkl")
        for k, v in domy.items():
            q = B[k]
            o.append(("dum:%d" % k, v, pudorys(np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1))))
    return o
