# Třetí část vývozu pro Unreal: textury (JPG/PNG/EXR), okolí, okolní stromy, lidé s kostmi v textuře; nakonec srovná orientaci trojúhelníků s normálami
import os, sys, re, glob, json, gzip, struct, math; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import numpy as np, cv2
# Volby: okoli, lide, orient; „tex“ jen poprvé (povrchy, listí, kůra), fotky fasád a země z verze 1 se už nepoužívají
W = '/home/claude/barrandov/web/data/'; Z = os.environ.get('BARRANDOV_UE', '/home/claude/ue/BarrandovUE') + '/Zdroj/'; T = Z + 'tex/'; S = Z + 'site/'; os.makedirs(T, exist_ok=True)
al = lambda x: (x + 3) & ~3
pot = lambda n: 1 << max(6, round(math.log2(n) + .06))
def rd(f): return cv2.imread(f, cv2.IMREAD_UNCHANGED)
def jpg(n, a, q=88): cv2.imwrite(T + n + '.jpg', a, [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_OPTIMIZE, 1])
def png(n, a): cv2.imwrite(T + n + '.png', a, [cv2.IMWRITE_PNG_COMPRESSION, 9])
def write(name, parts):  # [(materiál, P cm, U, I, N, C, E|None)]
    H, off, B = {'dily': []}, 0, []
    for m, P, U, I, N, C, E in parts:
        e = E is not None and bool(np.any(E)); H['dily'].append({'m': m, 'nv': len(P), 'ni': int(I.size), 'o': off, 'e': int(e)}); L = [P.astype('<f4').tobytes(), U.astype('<f4').tobytes(), I.astype('<u4').tobytes(), np.clip(np.round(N * 127), -127, 127).astype('i1').tobytes(), np.clip(np.round(C * 255), 0, 255).astype('u1').tobytes()] + ([E.astype('<f4').tobytes()] if e else [])
        for b in L: b += b'\0' * (al(len(b)) - len(b)); B.append(b); off += len(b)
    h = json.dumps(H).encode(); h += b' ' * (al(len(h)) - len(h)); open(S + name + '.msh.gz', 'wb').write(gzip.compress(struct.pack('<I', len(h)) + h + b''.join(B), 9))
def read(fn):
    b = gzip.open(fn).read(); n = struct.unpack('<I', b[:4])[0]; H = json.loads(b[4:4 + n]); o = 4 + n; R = []
    for d in H['dily']:
        q = o + d['o']; nv, ni = d['nv'], d['ni']; P = np.frombuffer(b, '<f4', nv * 3, q).reshape(-1, 3); q += nv * 12; U = np.frombuffer(b, '<f4', nv * 2, q).reshape(-1, 2); q += nv * 8; I = np.frombuffer(b, '<u4', ni, q).reshape(-1, 3); q += ni * 4; N = np.frombuffer(b, 'i1', nv * 3, q).reshape(-1, 3) / 127; q += al(nv * 3); C = np.frombuffer(b, 'u1', nv * 4, q).reshape(-1, 4) / 255; q += al(nv * 4); E = np.frombuffer(b, '<f4', nv * 4, q).reshape(-1, 4) if d.get('e') else None; R.append((d['m'], P, U, I, N, C, E))
    return R
what = sys.argv[1:] or ['tex', 'okoli', 'lide', 'orient']
if 'tex' in what:
    for f in sorted(glob.glob(W + 'c_*.webp')):
        i, j = re.findall(r'c_(-?\d+)_(-?\d+)', f)[0]; jpg(f'zem_{i}_{j}', rd(f)[:, :, :3], 81)
        a = rd(W + f'm_{i}_{j}.webp'); a = a if a.ndim == 2 else a[:, :, 0]; mk = a[:1024]; _q = ((np.arange(1024) + .5) * 255 / 1024).astype(np.float32); sd = (cv2.remap(a[1024:, :256].astype(np.float32), *np.meshgrid(_q, _q), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 255) / 255 - .502) * 2.55; pv = np.clip(sd / .16 + .5, 0, 1); cl = np.round(a[1024:, 256:512] / 20.).astype(int); lut = np.array([170, 0, 0, 85, 200, 170, 200, 230, 170, 255, 170, 170, 170, 170], np.uint8)[np.clip(cl, 0, 13)]; b = cv2.resize(lut, (1024, 1024), interpolation=cv2.INTER_LINEAR); png(f'zemm_{i}_{j}', np.dstack([b, (pv * 255).astype(np.uint8), mk]))
    dom = set(re.findall(r'dum_(-?\d+)_(-?\d+)', ' '.join(os.listdir(S)))); A0 = None
    for i, j in sorted(dom):  # domy na okraji, kde není podrobná buňka: výřez z celkového ortofota
        if os.path.exists(T + f'zem_{i}_{j}.jpg'): continue
        A0 = rd(W + 'zemA.webp')[:, :, :3] if A0 is None else A0; x, y = (int(i) + 13) * 256, (-(int(j) + 1) * 128 + 768) * 2; jpg(f'zem_{i}_{j}', cv2.resize(A0[y:y + 256, x:x + 256], (512, 512), interpolation=cv2.INTER_CUBIC), 81); print('doplněna', i, j)
    big = 0
    for f in sorted(glob.glob(W + 'f_*.webp')):
        i, j = re.findall(r'f_(-?\d+)_(-?\d+)', f)[0]; a = rd(f)[:, :, :3]; h, w = a.shape[:2]; W2, H2 = pot(w), pot(h); big = max(big, W2, H2); jpg(f'fas_{i}_{j}', cv2.resize(a, (W2, H2), interpolation=cv2.INTER_AREA if W2 * H2 < w * h else cv2.INTER_CUBIC) if (W2, H2) != (w, h) else a, 80)
    print('fasády, největší strana', big)
    D = '/home/claude/barrandov/data/tex/'
    for k, n in enumerate(['asphalt_02', 'concrete_pavers_02', 'leafy_grass', 'forrest_ground_01', 'gravel_floor_02', 'white_plaster_rough_01', 'concrete_floor_02', 'bitumen']):
        d = cv2.resize(cv2.imread(D + n + '_diff.jpg'), (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32); l = d @ np.array([.0722, .7152, .2126], np.float32); b = cv2.GaussianBlur(np.pad(l, 1024, mode='wrap'), (0, 0), 120)[1024:-1024, 1024:-1024]; r = np.clip(l / np.maximum(b, 1), .25, 1.9); r = (r - r.mean()) / max(r.std(), 1e-3) * .17 + .5; nn = cv2.resize(cv2.imread(D + n + '_nor.jpg'), (1024, 1024), interpolation=cv2.INTER_AREA); jpg(f'det_{k}', np.dstack([nn[:, :, 2], nn[:, :, 1], np.clip(r * 255, 0, 255).astype(np.uint8)]), 91)
    for n in ('listi',):
        a = rd(W + n + '.webp'); a[a.shape[0] // 2:, :, 3] = 0; m = a[:, :, 3:] > 40; c = a[:, :, :3].astype(np.float32); w = m.astype(np.float32); cc, ww = c * w, w.copy()
        for _ in range(7): cc = cv2.GaussianBlur(cc, (0, 0), 3); ww = cv2.GaussianBlur(ww[..., 0] if ww.ndim == 3 else ww, (0, 0), 3); f = cc / np.maximum(ww[..., None], 1e-4); cc = np.where(m, c, f) * np.where(m, 1, np.minimum(ww[..., None] * 4, 1)); ww = np.where(m[..., 0], 1, np.minimum(ww * 4, 1))
        a[:, :, :3] = np.where(m, a[:, :, :3], np.clip(cc / np.maximum(ww[..., None], 1e-3), 0, 255)).astype(np.uint8); h = a.shape[0] // 2; png(n, a[:h]); k = rd(W + n + '.webp')[h:, :, :3]; [jpg(f'kura_{q}', k[:, q * 512:q * 512 + 512], 88) for q in range(4)]  # nahoře listí, dole kůra čtyř druhů
    for g, n in (('N', 7), ('F', 14), ('D', 9)):
        for k in range(n): jpg(f'okoli{g}_{k}', rd(W + f'ring{g}_{k}.webp')[:, :, :3], 79)
if 'okoli' in what:
    R = json.load(open(W + 'ring.json')); full = set(R['full']); par = R['par']; cnt = 0
    for key, g in (('near', 'N'), ('far', 'F'), ('fine', 'D')):
        b = open(W + f'ring{g}.bin', 'rb').read(); J = R[key]; G = {}
        for t in J['tiles']:
            i, o, v, n, wide, cx, cz, lay = t[:8]
            if key == 'near' and i in full: continue
            if key == 'fine' and par[str(i)] not in full: continue
            P = np.frombuffer(b, '<i2', v * 4, o).reshape(-1, 4)[:, :3] * J['scale'] + [cx, 0, cz]; N = np.frombuffer(b, 'i1', v * 4, o + v * 8).reshape(-1, 4)[:, :3] / 127; U = np.frombuffer(b, '<u2', v * 2, o + v * 12).reshape(-1, 2) / 65535; I = np.frombuffer(b, '<u4' if wide else '<u2', n, o + v * 16).astype(np.uint32); e = .5 / 512; c, r = lay % 16 % 4, lay % 16 // 4; G.setdefault(lay // 16, []).append((P[:, [0, 2, 1]] * 100, (np.clip(U, e, 1 - e) + [c, r]) / 4, I, N[:, [0, 2, 1]]))
        for pg, L in G.items():
            # uvnitř podrobné oblasti (v2: x −2048…2432, z −1536…1280) okolí nekreslit
            L = [(p_, u_, i_.reshape(-1, 3)[~((lambda c: (c[:, 0] > -203300) & (c[:, 0] < 241700) & (c[:, 1] > -152100) & (c[:, 1] < 126500))(p_[i_.reshape(-1, 3)].mean(1)))].reshape(-1), n_) for p_, u_, i_, n_ in L]; L = [q for q in L if len(q[2])]
            if not L: continue
            of = np.cumsum([0] + [len(x[0]) for x in L]); P = np.concatenate([x[0] for x in L]); I = np.concatenate([x[2] + of[k] for k, x in enumerate(L)]).reshape(-1, 3); write(f'okoli{g}_{pg}', [('okoli', P, np.concatenate([x[1] for x in L]), I, np.concatenate([x[3] for x in L]), np.ones((len(P), 4)), None)]); cnt += len(I)
    print('okolí trojúhelníků', cnt)
    b = np.frombuffer(open(W + 'okolni.bin', 'rb').read(), np.dtype([('x', '<i2'), ('n', '<i2'), ('y', '<i2'), ('h', 'u1'), ('r', 'u1')])); rg = np.random.default_rng(7); V = json.load(open(W + 'strom.json')); x, z, y, h, r = b['x'] / 10, -b['n'] / 10, b['y'] / 50, (b['h'] & 254) / 6, b['r'] / 20; k = np.where(b['h'] & 1, rg.choice([6, 7], len(b), p=[.55, .45]), rg.choice(6, len(b), p=[.18, .19, .17, .11, .19, .16])); yaw = rg.uniform(0, 360, len(b)); A = np.column_stack([x * 100, z * 100, y * 100 - 6, yaw, h, np.clip(r * 2.1, h * .6, h * 1.35)]).astype('<f4'); H = {str(q): int((k == q).sum()) for q in range(8)}; o = np.argsort(k, kind='stable'); h_ = json.dumps(H).encode().ljust(256); open(Z + 'okolni_stromy.f32.gz', 'wb').write(gzip.compress(h_ + A[o].tobytes(), 9)); print('okolní stromy', H)
if 'lide' in what:
    M = json.load(open(W + 'lide.json')); b = open(W + 'lide.bin', 'rb').read(); K = M['kosti']; par = M['par']
    def trs(t, q):
        x, y, z, w = q; m = np.eye(4); m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]; m[:3, 3] = t; return m
    rows, info = [], []
    for ai, p in enumerate(M['lide']):
        s = p['fz']; R0 = np.eye(4); R0[:3, :3] = np.array([[0, 0, s], [0, 1, 0], [-s, 0, 0]]); rest = []
        for i in range(K): l = trs(p['T'][i * 3:i * 3 + 3], p['R'][i * 4:i * 4 + 4]); rest.append(l if par[i] < 0 else rest[par[i]] @ l)
        IB = [np.linalg.inv(m) for m in rest]; clips = []
        for c in M['klipy'][p['g']]:
            Q = np.frombuffer(b, '<i2', c['N'] * K * 4, c['q']).reshape(c['N'], K, 4) / 32767; Pt = np.frombuffer(b, '<f4', c['N'] * 3, c['t']).reshape(-1, 3); k = p['leg'] / c['leg']; clips.append([len(rows), c['N'], round(c['d'], 4), round(c['v'] * k, 3)])
            for f in range(c['N']):
                Wm = []; row = np.zeros((K * 4, 3), np.float32)
                for i in range(K): l = trs(p['T'][i * 3:i * 3 + 3] if i else Pt[f] * k, Q[f, i]); Wm.append(R0 @ l if par[i] < 0 else Wm[par[i]] @ l); s4 = Wm[i] @ IB[i]; row[i * 4:i * 4 + 4] = s4[:3, :].T  # 4 sloupce × 3 řádky
                rows.append(row)
        Lm = []
        for l, (o, nv, ni) in enumerate(p['lod']):
            I16 = np.frombuffer(b, '<i2', nv * 12, o).reshape(-1, 12); B8 = np.frombuffer(b, 'u1', nv * 24, o).reshape(-1, 24); ps = I16[:, :3] / 32767 * 2.18446; hd = (I16[:, 3] > 0).astype(int); nr = B8[:, 8:11].astype('i1') / 127; uv = np.frombuffer(b, '<u2', nv * 12, o).reshape(-1, 12)[:, 6:8] / 65535; jo = B8[:, 16:20].astype(int); we = B8[:, 20:24] / 255.; we = we / np.maximum(we.sum(1, keepdims=True), 1e-3); I = np.frombuffer(b, '<u2', ni, o + nv * 24).astype(np.uint32).reshape(-1, 3)
            lay = ai * 2 + hd; tl = lay % 16; e = .5 / 512; u0 = (np.clip(uv, e, 1 - e) + np.column_stack([tl % 4, tl // 4])) / 4; Lm.append((ps, nr, u0, jo, we, I))
        # vlastní formát: poloha (scéna, m), normála, uv, dvojice kostí, váhy
        parts = []
        for ps, nr, u0, jo, we, I in Lm: parts.append(np.column_stack([ps, nr, u0, jo[:, 0] + 32 * jo[:, 1], jo[:, 2] + 32 * jo[:, 3], we]).astype('<f4'))
        H = {'lod': [{'nv': len(a), 'ni': int(L[5].size)} for a, L in zip(parts, Lm)]}; h = json.dumps(H).encode(); h += b' ' * (al(len(h)) - len(h)); open(S + f'clovek_{ai}.lid.gz', 'wb').write(gzip.compress(struct.pack('<I', len(h)) + h + b''.join(a.tobytes() + L[5].astype('<u4').tobytes() for a, L in zip(parts, Lm)), 9)); info.append({'n': p['n'], 'g': p['g'], 'kind': p['kind'], 'warm': p['warm'], 'h': p['h'], 'tex': ai * 2 // 16, 'klipy': clips})
    per = 8; n = len(rows); HH = math.ceil(n / per); A = np.zeros((HH, per * K * 4, 3), np.float32)
    for r, row in enumerate(rows): A[r // per, (r % per) * K * 4:(r % per + 1) * K * 4] = row
    import OpenEXR; OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': A.astype(np.float16)}).write(T + 'kosti.exr'); json.dump({'kosti': K, 'naradek': per, 'sirka': A.shape[1], 'vyska': HH, 'klipy': ['chuze', 'prochazka', 'svizne', 'beh', 'klid', 'rozhlizi', 'telefon', 'hovor', 'sedi', 'destnik', 'telefonchuze'], 'lide': info}, open(Z + 'lide.json', 'w')); print('kosti', A.shape, 'řádků', n, 'rozsah', A.min(), A.max())
    for k in range(3): a = rd(W + f'lide_{k}.webp'); q = 512; [a.__setitem__((slice(r * q, r * q + q), slice(c * q, c * q + (q if (r * 4 + c) % 2 == 0 else q // 2)), 3), 255) for r in range(4) for c in range(4)]; png(f'lide_{k}', a)
if 'orient' in what:
    nf = 0
    for f in sorted(glob.glob(S + '*.msh.gz')):
        R = read(f); ch = False; O = []
        for m, P, U, I, N, C, E in R:
            if m != 'listi':
                a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; nn = np.cross(c - a, b - a); s = (nn * (N[I[:, 0]] + N[I[:, 1]] + N[I[:, 2]])).sum(1) < -1e-6; ar = (nn ** 2).sum(1) > 1e-6
                if s.any() or not ar.all(): I = I.copy(); I[s] = I[s][:, [0, 2, 1]]; I = I[ar]; ch = True; nf += int(s.sum())
            O.append((m, P, U, I, N, C, E))
        if ch: write(os.path.basename(f)[:-7], O)
    print('otočeno trojúhelníků', nf)
for d in (T, S): print(d, len(os.listdir(d)), 'souborů', round(sum(os.path.getsize(d + x) for x in os.listdir(d)) / 1e6, 1), 'MB')
