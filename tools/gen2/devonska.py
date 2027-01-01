"""Čtyři nové bytové domy v Devonské (900023 až 900026), postavené po leteckém měření: průčelí podle uliční fotky (Panoramax, 9. 10. 2025).

Bílá omítka, v každém patře antracitová okna spojená šedými výplněmi do pásů, sloupce lodžií s mléčným sklem, na koncích domu balkony s plným šedým nebo béžovým
parapetem, dvě nejvyšší podlaží v tmavší šedé a jižní terasa béžová. Míry z fotky: výška podlaží 3,05 m, střecha 25,7 m nad zemí (registr počítá i podzemní podlaží)."""
import numpy as np

DOMY = (900023, 900024, 900025, 900026)
P = 3.05
BILA, SEDA, PAS_S, BEZ, SKLO, SOKL = (.74, .74, .73), (.205, .205, .215), (.235, .235, .245), (.66, .50, .38), (.42, .50, .50), (.20, .20, .205)
# jedno průčelí od jižního konce: (od, do, druh), W = okno, w = úzké okno, v = šedá výplň, L = lodžie
DLOUHE = ((1., 3.1, "W"), (3.1, 5.1, "v"), (5.1, 6.4, "w"), (7.6, 8.9, "w"), (8.9, 10.8, "v"), (10.8, 12.9, "W"), (14.6, 17.5, "L"), (19.1, 21.2, "W"), (21.2, 23.1, "v"), (23.1, 24.4, "w"),
          (25.7, 27., "w"), (27., 28.9, "v"), (28.9, 31., "W"), (32.6, 35.5, "L"), (37.1, 39.2, "W"), (39.2, 41., "v"), (41., 42.3, "w"))
CELO = ((.5, 3.6, "B"), (5.2, 7.3, "W"), (7.3, 8.9, "v"), (8.9, 10.2, "w"), (11.6, 13.7, "W"), (16.9, 20., "B"))


def fasada(W, V, ex, T):
    """Popis stěny šířky W a výšky V: P, yp, počet pater, otvory, pole barev a balkony {pořadí otvoru: (předsazení, barvy po patrech)}."""
    nk, yp = 8, P + .7
    i = {k: T.barva(c) for k, c in dict(b=BILA, s=SEDA, v=PAS_S, z=BEZ, g=SKLO, k=SOKL).items()}
    pole = np.full((2 * nk + 2, max(1, int(np.ceil(W / .3)))), i["b"], int)
    dl = W > 30
    jih = (lambda a, b: (W - b, W - a)) if ex[1] > 0 else (lambda a, b: (a, b))      # popis začíná na jižním (u čel na západním) konci
    if not dl:
        jih = (lambda a, b: (a, b)) if ex[0] > 0 else (lambda a, b: (W - b, W - a))
    pole[:2] = i["s"]
    if dl:
        a, b = (int(round(u / .3)) for u in jih(0., 10.))
        pole[2:4] = i["s"]
        pole[2:4, a:b] = i["z"]
    else:
        pole[2:4] = i["z"]
    pole[-1:] = i["k"]
    vse, byt = (1 << nk) - 1, (1 << nk) - 4
    O_, balk = [], {}
    for a, b, d in DLOUHE if dl else CELO:
        if b > W - .2:
            continue
        a, b = jih(a, b)
        if d in "Ww":
            O_.append([a, b, .85, 1.5, 0, .17, 2 if d == "W" else 1, 0., vse, 2, 0])
        elif d == "v":
            O_.append([a, b, .85, 1.5, 6, .03, 0, 0., byt, 0, i["v"]])
        else:
            O_.append([a, b, 0., 2.45, 1, 1.35 if d == "L" else .16, 0, 0., vse & ~1 & ~(1 << nk - 1), 0, i["g"]])
            balk[len(O_) - 1] = (0., [i["g"]] * nk, 0) if d == "L" else (.9, [i["z"] if k % 3 == 2 else i["v"] for k in range(nk)], 200)
    return P, yp, nk, O_, pole, balk
