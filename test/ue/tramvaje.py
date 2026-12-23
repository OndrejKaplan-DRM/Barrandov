"""Celý den tramvají v projektu pro Unreal, bez Unrealu: nikdo nesmí být ve voze před sebou, skákat ani zmizet.

python3 tramvaje.py [krok v sekundách, výchozí 1] ; data čte z /home/claude/ue/BarrandovUE/Zdroj (vyrobí je tools/unreal/export_sit.mjs)
"""
import datetime as dt
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../unreal/BarrandovUE/Content/Python'))
sys.modules.setdefault('unreal', type(sys)('unreal'))                    # jádro simulace Unreal nepotřebuje, balík ho jen načítá
from barrandov.data import Svet, Trat, nacti_json  # noqa: E402
from barrandov.hodiny import Hodiny  # noqa: E402
from barrandov.rozestupy import delka  # noqa: E402
from barrandov.tramvaje import Tramvaje  # noqa: E402

KOREN = os.environ.get('BARRANDOV_UE', '/home/claude/ue/BarrandovUE') + '/Zdroj'
DT = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0


def svet():
    s = Svet.__new__(Svet)
    s.trate, s.jr = {k: Trat(k, v) for k, v in nacti_json(KOREN, 'trat').items()}, nacti_json(KOREN, 'jizdnirad')
    return s


def osa(T, w):
    """Body osy vozu po dvou metrech, metr od čela i od konce (dva vozy metr od sebe jsou ještě v pořádku)."""
    n = 14
    return [q for q in (T.bod(w.p, w.s - 1 - (delka(w) - 2) * i / n) for i in range(n + 1)) if q]


def main():
    T, H = Tramvaje(svet()), Hodiny(dt.datetime(2026, 6, 17, 4, 0))
    t0, prekryv, skok, vmax, posl, zpozd, videne, odjety = time.time(), {}, 0, 0, {}, [], set(), set()
    n = int(21.5 * 3600 / DT)
    for i in range(n):
        H.posun_o(DT)
        L = T.krok(H, DT)
        for w in L:
            a = posl.get(w.id)
            if a and a[0] == w.p and w.s - a[1] > 17.2 * DT + .6: skok += 1
            if a and a[0] == w.p: vmax = max(vmax, (w.s - a[1]) / DT)
            videne.add(w.id)
            if not w.smycka and w.i >= len(w.spoj.o) - 1: odjety.add(w.id)
        posl = {w.id: (w.p, w.s) for w in L}
        if i % max(1, round(5 / DT)): continue
        zpozd += [z.d for z in T.zpozdeni.values()]
        O = [(w, osa(T, w)) for w in L]
        for j, (a, A) in enumerate(O):
            for b, B in O[:j]:
                if not A or not B or math.hypot(A[0][0] - B[0][0], A[0][2] - B[0][2]) > 64: continue
                if min(math.hypot(p[0] - q[0], p[2] - q[2]) for p in A for q in B) < 2.3 and abs(A[0][1] - B[0][1]) < 6:
                    prekryv.setdefault((min(a.id, b.id), max(a.id, b.id)), (H.mistni().strftime('%H:%M:%S'), a.p, round(a.s), b.p, round(b.s)))
    zpozd.sort()
    vse = [('dvojic v sobě', len(prekryv), 0), ('skoků', skok, 0), ('nejvyšší rychlost km/h', round(vmax * 3.6), 62), ('zpoždění 99 % s', round(zpozd[int(len(zpozd) * .99)]) if zpozd else 0, 60)]
    print('spojů na trati %d, dojelo %d, %.1f ms na krok' % (len([v for v in videne if v % 500000 < 100000]), len(odjety), (time.time() - t0) / n * 1000))
    for jm, v, mez in vse: print('✓' if v <= mez else '✗', jm, v, '(mez %s)' % mez)
    for k, v in list(prekryv.items())[:8]: print('  ', k, v)
    return any(v > mez for _, v, mez in vse)


if __name__ == '__main__': sys.exit(main())
