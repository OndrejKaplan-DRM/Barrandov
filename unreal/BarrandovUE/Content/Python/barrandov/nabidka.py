"""Nabídka „Barrandov“ v hlavní liště editoru a uvítání při prvním otevření projektu."""
import os

import unreal

from .spolecne import CHYBY, HRA, KOREN, je, zapis

POLOZKY = (
    ('Svět', (('Postavit svět', 'b.nabidka.postavit()', 'Naimportuje data a postaví mapu. Poprvé to trvá desítky minut, příště jen doplní, co chybí.'), ('Otevřít mapu', 'b.nabidka.otevrit()', ''), ('Spustit simulaci', 'b.start()', 'Tramvaje, auta, lidé, počasí a čas'), ('Zastavit simulaci', 'b.stop()', 'Před ukládáním mapy je dobré simulaci zastavit'))),
    ('Čas', (('Ráno 7:30', 'b.cas(7.5)', ''), ('Poledne', 'b.cas(12.5)', ''), ('Podvečer 19:30', 'b.cas(19.5)', ''), ('Večer 21:30', 'b.cas(21.5)', ''), ('Noc 1:00', 'b.cas(1)', ''), ('Pauza', 'b.rychlost(0)', ''), ('Rychlost 1×', 'b.rychlost(1)', ''), ('Rychlost 10×', 'b.rychlost(10)', ''), ('Rychlost 60×', 'b.rychlost(60)', ''), ('Rychlost 600×', 'b.rychlost(600)', ''))),
    ('Období', (('Jaro', 'b.cas(None, 4, 25)', ''), ('Léto', 'b.cas(None, 6, 18)', ''), ('Podzim', 'b.cas(None, 10, 18)', ''), ('Zima', 'b.cas(None, 1, 14)', ''))),
    ('Počasí', (('Jasno', "b.pocasi('jasno')", ''), ('Polojasno', "b.pocasi('polojasno')", ''), ('Zataženo', "b.pocasi('zatazeno')", ''), ('Déšť', "b.pocasi('dest')", ''), ('Bouřka', "b.pocasi('bourka')", ''), ('Sněžení', "b.pocasi('snezeni')", ''), ('Napadlý sníh hned', "b.pocasi('snezeni', True)", ''), ('Mlha', "b.pocasi('mlha')", ''))),
    ('Kamera', (('Volná kamera', "b.kamera('volna')", 'Pravé tlačítko myši a WASD'), ('Kabina tramvaje', "b.kamera('kabina')", ''), ('Prohlídka z výšky', "b.kamera('prohlidka')", ''))),
    ('Provoz', (('Klidný', 'b.hustota(60, 90)', ''), ('Běžný', 'b.hustota(150, 240)', ''), ('Hustý', 'b.hustota(210, 300)', ''))),
    ('Informace', (('Co se právě děje', 'b.nabidka.stav()', ''), ('Výsledek poslední stavby', 'b.nabidka.vysledek()', ''))))


def zaloz():
    M = unreal.ToolMenus.get()
    hlavni = M.find_menu('LevelEditor.MainMenu')
    if not hlavni:
        zapis('hlavní nabídku editoru se nepodařilo najít, použij příkazy v konzoli', '!')
        return
    m = hlavni.add_sub_menu('Barrandov', 'Barrandov', 'Barrandov', 'Barrandov', 'Živý model pražského sídliště')
    for i, (oddil, L) in enumerate(POLOZKY):
        s = 'B%d' % i
        m.add_section(s, oddil)
        for j, (jm, prikaz, popis) in enumerate(L):
            e = unreal.ToolMenuEntry(name='B%d_%d' % (i, j), type=unreal.MultiBlockType.MENU_ENTRY)
            e.set_label(jm)
            if popis: e.set_tool_tip(popis)
            e.set_string_command(unreal.ToolMenuStringCommandType.PYTHON, '', 'import barrandov as b; import barrandov.nabidka; ' + prikaz)
            m.add_menu_entry(s, e)
    M.refresh_all_widgets()


def okno(text, druh=unreal.AppMsgType.OK):
    return unreal.EditorDialog.show_message('Barrandov', text, druh)


def postavit():
    from . import postav, start
    n = postav()
    if n: okno('Stavba skončila, ale %d věcí se nepovedlo:\n\n%s\n\nCelý záznam je v Saved/Barrandov/zaznam.txt.' % (n, '\n'.join('• ' + c[:160] for c in CHYBY[:12])))
    else: okno('Hotovo. Simulace se teď spustí.\n\nPohyb: pravé tlačítko myši a WASD. Čas, počasí a kamery jsou v nabídce Barrandov. Čistý obraz: klávesa G, celá obrazovka: F11.')
    start()


def otevrit():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(HRA + '/Barrandov')


def stav():
    from . import stav as s
    okno(s())


def vysledek():
    f = os.path.join(KOREN, 'Saved', 'Barrandov', 'vysledek.txt')
    okno(open(f, encoding='utf-8').read()[:2500] if os.path.exists(f) else 'Svět ještě nebyl postavený.')


def uvitani():
    """Zavolá se jednou po startu editoru."""
    from . import start
    if je(HRA + '/Barrandov'):
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        if w is None or w.get_name() != 'Barrandov': otevrit()
        start()
    elif okno('Svět Barrandova ještě není postavený.\n\nPostavit ho teď? Naimportuje se asi 50 textur a 2 000 modelů; podle počítače to trvá zhruba 30 až 90 minut (odhad). Jde to přerušit a příště navázat.', unreal.AppMsgType.YES_NO) == unreal.AppReturnType.YES:
        postavit()
