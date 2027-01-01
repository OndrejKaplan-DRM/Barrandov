"""Vyšlapané pěšinky, které žádná mapa nemá → site.json „sl“ [[šířka, x, z, x, z, …], …]: hlína místo trávy (kreslí src/trava.js a src/povrch.js).

Všechny jsou odečtené okem ze snímku 5 cm. Automatické hledání neuspělo (1. 1. 2027, pět pokusů): světlých čar mezi stíny větví je sto tisíc, omezení na zkratky
v síti cest chytá hrany domů a vozovek a z 90 rohů chodníků, které by se „měly“ zkracovat, má na snímku skutečnou pěšinku jediný (914, 512). Nehádat, měřit.
"""
import json
import os
import sys

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
ZMERENE = [(.55, [(294.8, 242), (294, 246.8), (292.2, 252.2), (290.3, 258), (288.4, 263.1), (286.5, 267.6), (285.5, 273.4)]),
           (.6, [(329.2, 156.4), (332.7, 150.3), (335.6, 146.1), (339.4, 140.7), (342.3, 137.8), (346, 135)]),
           (.5, [(349, 137.8), (350.6, 141.6), (352.6, 145.5), (353.8, 150), (354.5, 153.8), (355.4, 156.7)]), (.45, [(346.8, 130.1), (346.8, 127.6), (345.5, 125.3)]),
           (.6, [(-245.4, 18.1), (-247, 22.3), (-248.3, 26.1), (-250.2, 29.3), (-252.5, 31.6), (-254.4, 32.5)]),
           (.6, [(-35, 125), (-31.2, 126.8), (-27.3, 127.6), (-23.5, 128.6), (-20, 129.8)]), (.55, [(-99.4, 17), (-101, 21.5), (-102.6, 26), (-103.9, 29.8)]),
           (.7, [(-309, -32.3), (-302.6, -32.2), (-296.2, -33.4), (-290.4, -34.7), (-288.2, -35.2)]), (.45, [(231, 482.7), (235.5, 483.4), (240, 483.7), (244.8, 483.4)]),
           (.5, [(249.6, 468), (246, 476.3), (244.8, 483.4), (244.4, 493.6), (244.1, 500)]),
           (.45, [(910.6, 514.3), (913.7, 512), (916.7, 509.9)])]


def main():
    d = json.load(open(W + "site.json"))
    d["sl"] = [[w, *(v for p in c for v in p)] for w, c in ZMERENE]
    json.dump(d, open(W + "site.json", "w"), separators=(",", ":"), ensure_ascii=False)
    print("vyšlapané pěšinky:", len(ZMERENE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
