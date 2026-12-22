# Po tunely.py: odstraní zbylé schody ve výšce trati (sklon nad 7,5 % mimo tunely) místním vyhlazením
import json, numpy as np
F = '/home/claude/barrandov/web/data/tram.json'; T = json.load(open(F))
for k, p in T['paths'].items():
    y = np.array(p['y'], float); ds = np.maximum(np.hypot(np.diff(p['x']), np.diff(p['n'])), .2); n = len(y); o = y.copy()
    for it in range(300):
        g = np.abs(np.diff(y)) / ds; b = [i for i in np.where(g > .075)[0] if 'T' not in p['t'][max(0, i - 1):i + 3]]
        if not b: break
        for i in b: a, c = max(1, i - 9), min(n - 1, i + 11); y[a:c] = (y[a - 1:c - 1] + 2 * y[a:c] + y[a + 1:c + 1]) / 4
    print(k, 'kol', it, 'změna', round(float(np.abs(y - o).max()), 2)); p['y'] = [round(float(v), 3) for v in y]
# C a D vedou po stejných kolejích jako A a B: výšku i značky (tunel, most) převzít, jinak by vozy končící na Barrandově jely pod kolejí
for c, a in (('C', 'A'), ('D', 'B')):
    p, q = T['paths'][c], T['paths'][a]; Q = np.c_[q['x'], q['n']].astype(float); R = np.diff(Q, axis=0); L2 = (R ** 2).sum(1) + 1e-9; Y = np.array(q['y'], float); nej, y, t, o = 0, [], [], list(p['y'])
    for i, (x, n) in enumerate(zip(p['x'], p['n'])):
        v = np.array([x, n]); w = np.clip(((v - Q[:-1]) * R).sum(1) / L2, 0, 1); d = np.hypot(*(Q[:-1] + R * w[:, None] - v).T); k = int(d.argmin())
        if d[k] < 1: y.append(round(float(Y[k] + (Y[k + 1] - Y[k]) * w[k]), 3)); t.append(q['t'][k + (w[k] > .5)])
        else: y.append(p['y'][i]); t.append(p['t'][i])
    print(c, 'převzato z', a, 'největší změna', round(max(abs(m - n) for m, n in zip(o, y)), 2), 'm, značek', sum(m != n for m, n in zip(p['t'], t))); p['y'] = y; p['t'] = ''.join(t) if isinstance(p['t'], str) else t
json.dump(T, open(F, 'w'), ensure_ascii=False, separators=(',', ':'))
