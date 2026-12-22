"""Barrandov pro Unreal Engine 5: stavba světa a živá simulace, vše z Pythonu v editoru.

V konzoli editoru (Output Log → Python):  import barrandov as b;  b.postav();  b.start();  b.cas(20.5);  b.pocasi('dest')
"""


_SIM = None


def _s():
    global _SIM
    if _SIM is None:
        from . import jadro
        _SIM = jadro.Simulace()
    return _SIM


def postav():
    from . import stavba
    stop()
    return stavba.postav()


def start():
    _s().start()


def stop():
    if _SIM is not None: _SIM.stop()


def cas(hodina=None, mesic=None, den=None):
    _s().hod.nastav(hodina, mesic, den)


def rychlost(k):
    s = _s()
    s.hod.pauza, s.hod.rychlost = k == 0, k or s.hod.rychlost


def pocasi(jmeno, hned=False):
    _s().obloha.nastav_pocasi(jmeno, hned)


def kamera(jak):
    _s().nastav_kameru(jak)


def adresa(text):
    """Třeba adresa('Lamačova 862'): pohled na vchod domu s tímhle číslem."""
    r = _s().adresa(text)
    print(r)
    return r


def hustota(aut=150, lidi=240):
    s = _s()
    s.provoz.pocet, s.chodci.pocet = aut, lidi


def stav():
    return _s().zprava()
