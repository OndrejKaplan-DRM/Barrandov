#!/usr/bin/env python3
"""Takty shaderů na Intel HD 520 (Skylake GT2, ThinkPad T460) bez karty: překládá skutečný ovladač Mesa nad napodobenou kartou.

python3 tools/shader/takty.py složka [jméno…] [+uniforma=hodnota …] [@text=>náhrada …]
Složku vyrobí tools/shader/vypis.mjs. Běžný den (sucho, bez mlhy, baterky a vozů) se dosadí napevno, ať čísla vypovídají o cestě, kterou bod opravdu projde,
ne o součtu všech větví. Cena = instrukce na bod (jednotka vydá jednu osmici za takt) a čtení textur na bod; odhad ms je pro 0,75 mil. bodů bez překreslování.
"""
import os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
M = os.environ.get('MESA_TAKTY', '/home/claude/mesa')
DEN = dict(uWet='0.', uPud='0.', uSnow='0.', uSeason='1.', uLampK='0.', uNight='0.', uFlash='0.', uTuN='0.', uSvN='0', uShadowOn='1.', uBat='vec4(0.)', uMlz='vec4(0.)', uEfA='vec4(1.)', uEfB='vec4(1.)')
ENV = dict(os.environ, INTEL_STUB_GPU_PLATFORM='skl', LD_PRELOAD=f'{M}/b/src/intel/tools/libintel_noop_drm_shim.so', LD_LIBRARY_PATH=f'{M}/inst/lib/x86_64-linux-gnu', MESA_LOADER_DRIVER_OVERRIDE='iris', MESA_SHADER_CACHE_DISABLE='1', INTEL_DEBUG='fs,vs')
def uprav(t, den, nahr):
    k = re.search(r'uniform vec4 uEfA,uEfB;[^\n]*\n', t)
    if k: t = t[:k.end()] + ''.join(f'#define {a} {b}\n' for a, b in den.items()) + t[k.end():]
    for a, b in nahr:
        if a in t: t = t.replace(a, b)
    return re.sub(r'#extension GL_ANGLE_multi_draw[^\n]*|#define (gl_DrawID|0 )[^\n]*', '', t).replace('gl_DrawID', '0')
def zmer(D, n, den, nahr):
    with tempfile.TemporaryDirectory() as T:
        for e in ('vert', 'frag'): open(f'{T}/{e}', 'w').write(uprav(open(f'{D}/{n}.{e}').read(), den if e == 'frag' else {}, nahr))
        try: v = subprocess.run([f'{M}/takty', n, f'{T}/vert', f'{T}/frag'], env=ENV, capture_output=True, text=True, timeout=100); t = v.stdout + v.stderr
        except subprocess.TimeoutExpired: return n, None, 'nestihlo se přeložit za 100 s'
    R, st = {}, ''
    for l in t.splitlines():
        m = re.search(r'Native code for .*?(vertex|fragment) shader', l); st = m[1] if m else st
        m = re.match(r'(SIMD(\d+)) shader: (\d+) instructions\. (\d+) loops\. (\d+) cycles\. (\d+):(\d+) spills:fills, (\d+) sends', l)
        if m: R.setdefault(st, {})[int(m[2])] = dict(i=int(m[3]), smycek=int(m[4]), odkl=int(m[6]) + int(m[7]), cteni=int(m[8]))
    c = [l for l in t.splitlines() if l.startswith('CHYBA')]
    return n, R, c[0][:400] if c else ''
def main(a):
    D, jm, den, nahr = a[0], [], dict(DEN), []
    for x in a[1:]:
        if x[0] == '+': k, v = x[1:].split('='); den[k] = v
        elif x[0] == '@': nahr.append(tuple(x[1:].split('=>')))
        else: jm.append(x)
    jm = jm or sorted(f[:-5] for f in os.listdir(D) if f.endswith('.frag'))
    with ThreadPoolExecutor(4) as E: V = list(E.map(lambda n: zmer(D, n, den, nahr), jm))
    print(f"{'část':<18}{'instr./bod':>11}{'čtení/bod':>10}{'odkládání':>10}{'ms/0,75 Mpx':>12}   šířka, smyčky | vrchol instr.")
    for n, R, c in V:
        if not R or 'fragment' not in R: print(f'{n:<18} nepřeloženo {c}'); continue
        w, f = max(R['fragment'].items()); i = f['i'] / w; print(f"{n:<18}{i:>11.0f}{f['cteni']:>10}{f['odkl']:>10}{i * .75e6 / 24e9 * 1e3 + f['cteni'] * .75e6 / 12e9 * 1e3:>12.1f}   {w}, {f['smycek']} | {min(x['i'] for x in R.get('vertex', {0: {'i': 0}}).values())}")
main(sys.argv[1:])
