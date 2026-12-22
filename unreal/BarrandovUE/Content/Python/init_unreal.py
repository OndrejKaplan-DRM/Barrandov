"""Spouští se samo při otevření projektu: přidá nabídku Barrandov a po naběhnutí editoru nabídne stavbu světa."""
import unreal


def _po_startu():
    import time
    stav = {'t': time.time(), 'h': None}

    def tik(_dt):
        if time.time() - stav['t'] < 3: return
        if unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets(): return
        unreal.unregister_slate_post_tick_callback(stav['h'])
        try:
            from barrandov import nabidka
            nabidka.zaloz()
            if unreal.SystemLibrary.is_unattended(): return      # dávkový běh bez uživatele: jen nabídka
            nabidka.uvitani()
        except Exception as e:  # noqa: BLE001
            unreal.log_error('[Barrandov] start selhal: %s' % e)
            raise
    stav['h'] = unreal.register_slate_post_tick_callback(tik)


_po_startu()
