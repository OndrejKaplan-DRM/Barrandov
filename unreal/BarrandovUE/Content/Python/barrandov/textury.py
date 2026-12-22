"""Import textur ze Zdroj/tex a jejich nastavení."""
import glob
import os

import unreal

from .spolecne import HRA, ZDROJ, aktualni, nastroje, nacti, nastav, oznac, zapis

SLOZKA = HRA + '/Textury'


def druh(j):
    """Barevná fotografie, maska, detail povrchu, listí, kosti."""
    return 'maska' if j.startswith('zemm_') else 'detail' if j.startswith('det_') else 'kosti' if j == 'kosti' else 'barva'


def seznam():
    return sorted(os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(ZDROJ, 'tex', '*.*')))


def soubor(j):
    for p in ('.jpg', '.png', '.exr'):
        f = os.path.join(ZDROJ, 'tex', j + p)
        if os.path.exists(f): return f
    raise FileNotFoundError(j)


def importuj(jmena):
    """Naimportuje dávku textur, které v projektu ještě nejsou."""
    ukoly = []
    for j in jmena:
        if aktualni(SLOZKA + '/' + j): continue
        u = unreal.AssetImportTask()
        nastav(u, filename=soubor(j), destination_path=SLOZKA, destination_name=j, automated=True, replace_existing=True, save=False)
        nastav(u, async_=False)
        ukoly.append((j, u))
    if not ukoly: return 0
    nastroje().import_asset_tasks([u for _, u in ukoly])
    n = 0
    for j, u in ukoly:
        t = nacti(SLOZKA + '/' + j)
        if t is None:
            zapis('textura %s se nenaimportovala' % j, '!')
            continue
        d = druh(j)
        C = unreal.TextureCompressionSettings
        if d == 'maska': nastav(t, srgb=False, compression_settings=C.TC_BC7)
        elif d == 'detail': nastav(t, srgb=False, compression_settings=C.TC_BC7)
        elif d == 'kosti': nastav(t, srgb=False, compression_settings=C.TC_HDR, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS, filter=unreal.TextureFilter.TF_NEAREST, never_stream=True)
        elif j == 'listi': nastav(t, compression_settings=C.TC_BC7)
        nastav(t, virtual_texture_streaming=False)
        oznac(t)
        n += 1
    return n


def tex(j):
    t = nacti(SLOZKA + '/' + j)
    if t is None: raise RuntimeError('chybí textura ' + j)
    return t
