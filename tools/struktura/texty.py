"""Texty a údaje technické mapy: vrstvy, zdroje, popisky, parcely → vykres_texty.bin (JSON)."""
import json
import os
import sys

from vrstvy import SKUPINY, seznam
from vykres import OUT, WEB, ZDE


def main():
    J = json.load(open(OUT + "vykres_mapa.json", encoding="utf-8"))
    pismo = json.load(open(os.path.join(ZDE, "pismo.json"), encoding="utf-8"))
    T = dict(skupiny=SKUPINY, vrstvy=seznam(), mapa=J, pismo=pismo)
    with open(WEB + "vykres_texty.bin", "w", encoding="utf-8") as f:
        json.dump(T, f, ensure_ascii=False, separators=(",", ":"))
    print("vykres_texty.bin %.2f MB" % (os.path.getsize(WEB + "vykres_texty.bin") / 1e6))


if __name__ == "__main__":
    sys.exit(main())
