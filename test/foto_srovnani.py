"""Porovnání s uličním snímkem ze stejného místa: python3 foto_srovnani.py pohledy | slozit výstup.jpg číslo[:x0,y0,x1,y1] …"""
import json, math, pickle, sys
import cv2, numpy as np
sys.path.insert(0, '/home/claude/barrandov/gen'); a = sys.argv[:]; sys.argv = ['x']
import foto as F
V = pickle.load(open('/tmp/fotV.pkl', 'rb'))
if a[1] == 'pohledy':
    O = {}
    for i, p in enumerate(V):
        az = math.radians(p[3]); h = p[4] or 66; f = 2 * math.degrees(math.atan(math.tan(math.radians(h) / 2) * .75)); t = [int(x) for x in p[5][:10].split('-')]; c = p[5][11:16]
        hod = int(c[:2]) + int(c[3:5]) / 60 + (2 if 3 < t[1] < 11 else 1) if len(c) == 5 else 13
        O['f%d' % i] = dict(eye=[p[1], -p[2], 1.45], look=[p[1] + math.sin(az) * 40, 1.45, -p[2] - math.cos(az) * 40], fov=round(f, 1), time=[t[0], t[1], t[2], round(hod, 2)], w='jasno', n=3, rovne=1)
        print(i, p[5], 'fov', round(h), 'az', round(p[3]))
    json.dump(O, open('/tmp/fot.json', 'w'))
else:
    R = []
    for s in a[3:]:
        n, *v = s.split(':'); v = [float(x) for x in v[0].split(',')] if v else [0, 0, 1, 1]; f = cv2.imread(F.soubor(V[int(n)], 'hd')); r = cv2.imread('/tmp/v_f%s.jpg' % n); L = []
        for m in (f, r):
            H, W = m.shape[:2]; c = m[int(v[1] * H):int(v[3] * H), int(v[0] * W):int(v[2] * W)]; w = 900; L.append(cv2.resize(c, (w, int(w * c.shape[0] / c.shape[1] * 1)), interpolation=cv2.INTER_AREA if c.shape[1] > w else cv2.INTER_CUBIC))
        h = min(L[0].shape[0], L[1].shape[0]); R.append(np.hstack([L[0][:h], np.zeros((h, 6, 3), np.uint8), L[1][:h]]))
    cv2.imwrite(a[2], np.vstack(R), [1, 88])
