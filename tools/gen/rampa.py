# Nájezdy na mosty: DMR 5G násypy a rampy u mostů vyhlazuje; tam, kde povrch 2023 plynule navazuje na most, převezme trať výšku povrchu. Spouští se před tunely.py.
import sys, json, os, shutil, numpy as np, geo
from hero import *
D = '/home/claude/barrandov/data/'; Z = D + 'tram_puvodni0.json'
if not os.path.exists(Z): shutil.copy(D + 'tram_puvodni.json', Z)
T = json.load(open(Z)); DS = np.load(geo.D + 'mesh_dsm_05.npy', mmap_mode='r'); X0 = CORE[0] - O[0]; N1 = CORE[3] - O[1]
def dsm(x, n):
    i, j = int((N1 - n) * 2), int((x - X0) * 2)
    return float(np.median(DS[i - 1:i + 2, j - 1:j + 2])) - 300 if 2 < i < DS.shape[0] - 3 and 2 < j < DS.shape[1] - 3 else np.nan
for k, p in T['paths'].items():
    n = len(p['x']); y = np.array(p['y'], float); t = p['t']; S = np.array([dsm(a, b) for a, b in zip(p['x'], p['n'])]); ds = np.hypot(np.diff(p['x']), np.diff(p['n'])); M = np.array([c == 'M' for c in t]); use = np.zeros(n, bool)
    for i in range(n - 1):
        if M[i] == M[i + 1] or 'T' in t[max(0, i - 3):i + 4]: continue
        q = 1 if M[i] else -1; j = i + 1 if M[i] else i; last = y[i] if M[i] else y[i + 1]; s = 0
        while 0 <= j < n and s < 160:   # od konce mostu ven, dokud povrch klesá plynule a drží se nad terénem
            if not np.isfinite(S[j]) or abs(S[j] - last) > .9 or (S[j] - y[j] < .18 and s > 12): break
            use[j] = True; last = S[j]; s += 2; j += q
    if use.any():
        w = np.convolve(use.astype(float), np.ones(9) / 9, 'same'); base = np.where(use | (w > 0), np.where(np.isfinite(S), S, y), y); y2 = y * (1 - w) + base * w; sm = np.convolve(np.pad(y2, 6, mode='edge'), np.ones(13) / 13, 'valid'); w2 = np.clip(np.convolve(use.astype(float), np.ones(25) / 9, 'same'), 0, 1); y3 = y2 * (1 - w2) + sm * w2
    else: y3 = y
    # poslední pojistka: sklon nejvýš 8 % mimo tunely (vyhlazením)
    for _ in range(400):
        g = np.abs(np.diff(y3)) / np.maximum(ds, .2); b = np.where(g > .08)[0]; b = [i for i in b if t[i] != 'T' and t[i + 1] != 'T']
        if not b: break
        for i in b: a, c = max(0, i - 4), min(n, i + 6); y3[a:c] = np.convolve(np.pad(y3[a:c], 1, mode='edge'), [.25, .5, .25], 'valid')
    g = (y3[3:] - y3[:-3]) / np.maximum(.1, ds[:-2] + ds[1:-1] + ds[2:]) if n > 4 else [0]; print(k, 'rampy', int(use.sum()), 'změna', round(float(np.abs(y3 - y).max()), 2), 'm, největší sklon', round(float(np.abs(g).max()), 3), 'oprav', _); p['y'] = [round(float(v), 3) for v in y3]
json.dump(T, open(D + 'tram_puvodni.json', 'w'), separators=(',', ':'))
