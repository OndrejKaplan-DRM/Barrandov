"""Společné věci pro práci s editorem: cesty, záznam, bezpečné kroky, továrna na assety."""
import os
import time
import traceback

import unreal

KOREN = os.path.normpath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
ZDROJ = os.path.join(KOREN, 'Zdroj')
HRA = '/Game/Barrandov'
VERZE = '1'                      # při změně obsahu assetů zvýšit, stavba je pak vyrobí znovu
ZAZNAM = os.path.join(KOREN, 'Saved', 'Barrandov', 'zaznam.txt')
CHYBY = []


def zapis(text, druh=''):
    (unreal.log_warning if druh == '!' else unreal.log_error if druh == 'x' else unreal.log)('[Barrandov] ' + text)
    try:
        os.makedirs(os.path.dirname(ZAZNAM), exist_ok=True)
        with open(ZAZNAM, 'a', encoding='utf-8') as f:
            f.write(time.strftime('%H:%M:%S ') + druh + ' ' + text + '\n')
    except OSError:
        pass


class Krok:
    """Kus práce, který nesmí shodit zbytek: chybu zapíše i s místem a pokračuje se dál."""

    def __init__(self, nazev):
        self.nazev, self.ok = nazev, True

    def __enter__(self):
        self.t = time.time()
        return self

    def __exit__(self, typ, e, tb):
        if typ is None or issubclass(typ, (KeyboardInterrupt, SystemExit)): return False
        self.ok = False
        CHYBY.append('%s: %s: %s' % (self.nazev, typ.__name__, e))
        zapis('%s selhalo: %s\n%s' % (self.nazev, e, ''.join(traceback.format_tb(tb)[-3:])), 'x')
        return True


def sub(cls):
    return unreal.get_editor_subsystem(cls)


def nastroje():
    return unreal.AssetToolsHelpers.get_asset_tools()


def je(cesta):
    return unreal.EditorAssetLibrary.does_asset_exist(cesta)


def nacti(cesta):
    return unreal.EditorAssetLibrary.load_asset(cesta)


def aktualni(cesta):
    """Asset existuje a je z této verze projektu."""
    if not je(cesta): return False
    a = nacti(cesta)
    return a is not None and str(unreal.EditorAssetLibrary.get_metadata_tag(a, 'Barrandov')) == VERZE


def oznac(asset):
    unreal.EditorAssetLibrary.set_metadata_tag(asset, 'Barrandov', VERZE)


def vyrob(jmeno, slozka, trida, tovarna):
    cesta = '%s/%s/%s' % (HRA, slozka, jmeno)
    if je(cesta): unreal.EditorAssetLibrary.delete_asset(cesta)
    a = nastroje().create_asset(jmeno, HRA + '/' + slozka, trida, tovarna)
    if a is None: raise RuntimeError('asset %s se nepodařilo vytvořit' % cesta)
    return a


def nastav(o, **hodnoty):
    """Nastaví vlastnosti jednu po druhé; co tahle verze enginu nezná, přeskočí a zapíše."""
    for k, v in hodnoty.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa: BLE001 – jména vlastností se mezi verzemi liší
            zapis('%s.%s nejde nastavit: %s' % (type(o).__name__, k, e), '!')
    return o


def uloz():
    unreal.EditorAssetLibrary.save_directory(HRA, True, True)


def uklid():
    unreal.SystemLibrary.collect_garbage()
