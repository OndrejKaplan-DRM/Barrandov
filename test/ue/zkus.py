"""Projde celou stavbu a minutu simulace proti náhražce modulu unreal; hlásí neexistující jména a špatné typy."""
import sys, os, time, math; os.environ['UE_PROJEKT'] = '/home/claude/ue/BarrandovUE'; sys.path[:0] = ['/home/claude/repo/Barrandov/test/ue/mock', '/home/claude/ue/BarrandovUE/Content/Python']
import unreal; rychle = '--rychle' in sys.argv
import barrandov as b; from barrandov import stavba, nabidka, geometrie, textury, spolecne
if rychle:
    o = stavba.soubory; stavba.soubory = lambda v: (lambda L: L if v.startswith('clovek') else L[:2] + [x for x in L if x.startswith('strom_') or x.startswith('auto_') or x.startswith('tram_')])(o(v)); textury.seznam = (lambda f: lambda: f()[:20])(textury.seznam); textury.tex = lambda j: unreal.Texture2D() if os.path.exists(textury.soubor(j)) else 1 / 0
exec(compile(open('/home/claude/ue/BarrandovUE/Content/Python/init_unreal.py').read(), 'init', 'exec')); time.sleep(3.1); t = time.time(); unreal._CH['cb'][0](.016)
print('stavba', round(time.time() - t), 's, chyb', len(spolecne.CHYBY), spolecne.CHYBY[:12]); print('trojúhelníků', unreal.TRI, 'assetů', len(unreal._CH['assety']), 'aktérů', len(unreal._CH['akteri'])); print('varování', len(unreal._CH['varovani']), list(dict.fromkeys(unreal._CH['varovani']))[:10]); print([x for x in unreal._CH['log'] if x.startswith('OKNO')][:3])
S = b._s(); unreal._CH['volani'].clear(); t = time.time(); N = 60 * 30
for k in range(N):
    [c(1 / 30) for c in list(unreal._CH['cb'])]
    if k == 300: b.pocasi('bourka'); b.cas(21.5)
    if k == 600: b.pocasi('snezeni', True); b.cas(7.5, 1, 14)
    if k == 900: b.kamera('kabina')
    if k == 1200: b.kamera('prohlidka'); b.rychlost(60)
print('adresa:', b.adresa('Voskovcova 1130/26'), '|', b.adresa('lamacova'), '|', b.adresa('Nesmysl 5'), {k: round(getattr(unreal.KAM['l'], k)) for k in 'xyz'}, round(unreal.KAM['r'].yaw))
print('simulace', round((time.time() - t) / N * 1000, 2), 'ms na snímek (s režií náhražky)', b.stav()); print('volání', sorted(unreal._CH['volani'].items(), key=lambda q: -q[1])[:9]); print('chyby v simulaci', [x[:300] for x in unreal._CH['log'] if 'CHYBA' in x][:4]); print('kamera', {k: round(getattr(unreal.KAM['l'], k)) for k in 'xyz'}, round(unreal.KAM['r'].yaw), round(unreal.KAM['r'].pitch)); print('špatná jména', list(dict.fromkeys(unreal.CHYBY))[:20])
