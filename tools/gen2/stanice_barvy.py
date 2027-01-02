"""Barvy oceli a obkladů na zastávkách tramvaje a dva pomocné tvary, které sdílejí stanice_foto.py, stanice_list.py a stanice_zebra.py."""
import numpy as np

from stanice_tvary import CH, GE, KB, PO, SB
from stavby_zaklad import G

CERVENA, RUZOVA, MODRA, ZELENA, TMZEL, ZLUTA, BILA = (164, 30, 36), (196, 112, 116), (30, 80, 170), (120, 192, 50), (20, 88, 78), (222, 148, 28), (228, 230, 228)
NEREZ, ZULA, PANEL, DLAZBA = (196, 198, 200), (40, 40, 43), (222, 219, 208), (150, 149, 143)
BARVA = {CH: CERVENA, KB: MODRA, PO: ZELENA, SB: BILA, GE: ZLUTA}


def plocha_ocel(P, t3, w, s):
    """Plochá ocel podél lomené čáry P: výška w v rovině čáry, tloušťka s ve směru t3."""
    P, t3 = np.asarray(P, float), np.asarray(t3, float)
    q = np.gradient(P, axis=0)
    q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    R = np.cross(q, t3)
    R /= np.maximum(np.linalg.norm(R, axis=1, keepdims=True), 1e-9)
    w = np.broadcast_to(np.asarray(w, float), len(P))[:, None] / 2
    A = [P + R * w + t3 * s / 2, P - R * w + t3 * s / 2, P - R * w - t3 * s / 2, P + R * w - t3 * s / 2]
    for a, b in zip(A, A[1:] + A[:1]):
        G.ctyrky(a[:-1], a[1:], b[1:], b[:-1])
    for i in (0, -1):
        G.ctyr(*(a[i] for a in A))


def hladce(P, n):
    """Hladká křivka danými body (Catmull–Rom)."""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    o = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1:i + 3]
        o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack([*o, P[-1:]])
