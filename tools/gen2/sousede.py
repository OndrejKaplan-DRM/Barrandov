"""Zakrývá stěnu soused? Rozhoduje výška jeho střechy v místě styku, ne nejvyšší bod celého domu (strojovna, vyšší sekce): jinak zmizí štít, který je nad ním vidět."""
import numpy as np
import shapely
from shapely import STRtree


class Sousede:
    """ids = jména hmot, P = půdorysy, T = trojúhelníky (n, 3, 3) ve scéně, Y = nejvyšší body."""

    def __init__(self, ids, P, T, Y):
        self.ids, self.Y, self.t = ids, Y, STRtree(P)
        self.pryc = set()
        self.S = []
        for t in T:
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            t = t[np.abs(n[:, 1]) > .1 * np.linalg.norm(n, axis=1)]
            a, b, c = t[:, 0], t[:, 1], t[:, 2]
            d = (b[:, 0] - a[:, 0]) * (c[:, 2] - a[:, 2]) - (c[:, 0] - a[:, 0]) * (b[:, 2] - a[:, 2])
            m = np.abs(d) > 1e-6
            self.S.append((a[m], b[m], c[m], d[m]))

    def v_miste(self, q, x, z, jinak=None):
        """Výška střechy hmoty q v bodě; kde v modelu střecha chybí, její nejvyšší bod (nebo hodnota jinak)."""
        a, b, c, d = self.S[q]
        u = ((x - a[:, 0]) * (c[:, 2] - a[:, 2]) - (c[:, 0] - a[:, 0]) * (z - a[:, 2])) / d
        v = ((b[:, 0] - a[:, 0]) * (z - a[:, 2]) - (x - a[:, 0]) * (b[:, 2] - a[:, 2])) / d
        m = (u > -.002) & (v > -.002) & (u + v < 1.002)
        return float((a[m, 1] + u[m] * (b[m, 1] - a[m, 1]) + v[m] * (c[m, 1] - a[m, 1])).max()) if m.any() else float(self.Y[q]) if jinak is None else jinak

    def vysky(self, x, z, krome):
        """[(číslo hmoty, výška její střechy)] v bodě, bez hmoty krome a bez zbouraných."""
        return [(q, self.v_miste(q, x, z)) for q in self.t.query(shapely.Point(x, z), predicate="within") if self.ids[q] != krome and self.ids[q] not in self.pryc]

    def natoceni(self, q, t, n3, ex):
        """Kam má stěna t hmoty q mířit podle její vlastní střechy: k nižší straně nebo ven. 1 = míří správně, −1 = obrátit, 0 = nejde rozhodnout.
        Stupeň mezi dvěma střechami míří v modelu města často opačně a je jím vidět skrz dům."""
        u = t[..., 0] * ex[0] + t[..., 2] * ex[1]
        d = float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
        h = 0
        for s in (.2, .5, .8):
            b = np.array(ex) * (u.min() + np.ptp(u) * s) + np.array([n3[0], n3[2]]) * d
            v, w = (self.v_miste(q, b[0] + n3[0] * k, b[1] + n3[2] * k, -1e3) for k in (.3, -.3))
            h += int(w > v + .3) - int(v > w + .3)
        return int(np.sign(h)) if abs(h) > 1 else 0

    def pata(self, q, t, n3, ex, y0, krome):
        """O kolik protáhnout spodek stěny, která začíná na nižší střeše: střechy se srovnávají do roviny a zbyla by pod stěnou škvíra."""
        u = t[..., 0] * ex[0] + t[..., 2] * ex[1]
        d = float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
        H = []
        for s in (.05, .3, .5, .7, .95):
            b = np.array(ex) * (u.min() + np.ptp(u) * s) + np.array([n3[0], n3[2]]) * (d + .3)
            h = max([self.v_miste(q, b[0], b[1], -1e3), *(v for _, v in self.vysky(b[0], b[1], krome))])
            if abs(h - y0) < 1.2:
                H.append(h)
        return max(.3, y0 - min(H) + .3) if len(H) > 2 else 0.

    def trn(self, q, t, n3, ex, p):
        """Stěna, která má na obou stranách venek: čára plotu nebo zdi v obrysu, ne dům."""
        u = t[..., 0] * ex[0] + t[..., 2] * ex[1]
        d = float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
        b = np.array(ex)[None] * (u.min() + np.ptp(u) * np.array([.2, .5, .8]))[:, None] + np.array([n3[0], n3[2]])[None] * d
        return not any(shapely.contains_xy(p, *(b + np.array([n3[0], n3[2]]) * k).T).any() for k in (.25, -.25))

    def soused(self, x, z, y, krome):
        """Stojí v bodě jiný dům aspoň tak vysoký?"""
        return any(h > y for _, h in self.vysky(x, z, krome))

    def body(self, m, ex, sir, nx, nz):
        """Body podél stěny (střed m, směr ex, šířka sir) posunuté o (nx, nz), nejvýš po 0,9 m."""
        s = np.linspace(-1, 1, max(3, int(sir / .9) + 2)) * max(0., sir / 2 - .12)
        return np.c_[m[0] + nx + ex[0] * s, m[1] + nz + ex[1] * s]

    def spolecna(self, m, n3, ex, sir, y1, krome):
        """Stěna, před kterou po celé šířce stojí soused aspoň po její horní hranu."""
        return all(self.soused(x, z, y1 - .25, krome) for x, z in self.body(m, ex, sir, n3[0] * .7, n3[2] * .7))

    def dvojita(self, m, n3, ex, sir, y0, y1, krome, Yd):
        """Stěna uvnitř vyšší hmoty, která sahá stejně nízko, nebo v jedné rovině s ní: kreslí ji ta vyšší, dvě přes sebe by problikávaly."""
        return all(any(h > y1 + .05 and Yd[q] < y0 + 1. for q, h in self.vysky(x, z, krome)) for x, z in self.body(m, ex, sir, -n3[0] * .3, -n3[2] * .3))
