"""Seznam vrstev technické mapy: jediné místo, kde má vrstva jméno, skupinu, zdroj, jistotu a tloušťku čáry.

Číslo vrstvy (pořadí v seznamu) jde do dat i do shaderu. Meze „dal“ = největší měřítko [m na bod obrazu], při kterém se vrstva ještě kreslí.
"""
from vykres import DOPOCET, FOTKY, MERENO, ODHAD

SKUPINY = [("teren", "Terén"), ("kat", "Katastr"), ("ul", "Ulice a čísla"), ("pov", "Povrch"), ("dom", "Domy"), ("vni", "Uvnitř domů"), ("dop", "Doprava a stavby"),
           ("sit", "Inženýrské sítě"), ("pri", "Zeleň a příroda"), ("tur", "Turistická mapa"), ("kot", "Kóty"), ("pod", "Podklady")]

# klíč, skupina, jméno, zdroj, jistota, tloušťka [px], čárkování [m čára, m mezera], dal [m/px], zapnuto, poznámka
_V = [
    ("vrs1", "teren", "Vrstevnice po 1 m", "dmr", DOPOCET, .8, None, .85, 1, "Spočítané z výškového modelu po 2 m."),
    ("vrs5", "teren", "Vrstevnice po 5 m", "dmr", DOPOCET, 1.5, None, 9., 1, "Každá pátá je silnější a má popis výšky."),
    ("svah", "teren", "Hrany a paty svahů", "dtm", MERENO, .9, None, .7, 1, "Krátké čárky ukazují ze svahu dolů."),
    ("vkot", "teren", "Výškové kóty", "dmr", DOPOCET, 1., None, 1.6, 1, "Metry nad mořem, systém Balt po vyrovnání."),
    ("parc", "kat", "Hranice parcel", "ruian", MERENO, 1., None, 1.3, 1, ""),
    ("pcis", "kat", "Parcelní čísla", "ruian", MERENO, 1., None, .5, 1, ""),
    ("kuze", "kat", "Katastrální území", "ruian", MERENO, 2.6, (14, 4), 30., 1, ""),
    ("body", "kat", "Body bodového pole", "ruian", MERENO, 1.2, None, 1.6, 1, "Měřické značky, podle kterých se čtvrť zaměřuje."),
    ("ulna", "ul", "Názvy ulic", "ruian", MERENO, 1., None, 6., 1, ""),
    ("ulos", "ul", "Osy ulic", "ruian", MERENO, .9, (9, 2.5), 3.2, 0, "Definiční čáry ulic v registru adres."),
    ("cpco", "ul", "Čísla domů", "ruian", MERENO, 1., None, .8, 1, "Číslo popisné, u vchodu i orientační."),
    ("zast", "ul", "Zastávky", "pid", MERENO, 1., None, 8., 1, ""),
    ("vozo", "pov", "Vozovky a obrubníky", "dtm", MERENO, 1.1, None, 1.7, 1, ""),
    ("chod", "pov", "Chodníky a cesty", "dtm", MERENO, .8, None, 1.1, 1, ""),
    ("scho", "pov", "Schody, šachty a rampy", "dtm", MERENO, .7, None, .42, 1, ""),
    ("plot", "pov", "Ploty a zdi", "dtm", MERENO, .8, (2.4, .7), .7, 1, ""),
    ("oper", "pov", "Opěrné zdi", "dtm", MERENO, 1.6, None, 1.5, 1, ""),
    ("zabr", "pov", "Zábradlí a svodidla", "dtm", MERENO, .8, (1.1, .5), .55, 1, ""),
    ("znac", "pov", "Vodorovné značení", "orto", FOTKY, .8, None, .34, 1, "Přečtené z leteckého snímku po 5 cm."),
    ("voda", "pov", "Voda: břehy, žlaby, propusti", "dtm", MERENO, 1.2, None, 2., 1, ""),
    ("drob", "pov", "Vjezdy, živé ploty a drobnosti", "dtm", MERENO, .7, (.9, .5), .5, 1, ""),
    ("ztop", "pov", "Doplněno ze snímků", "dtm", FOTKY, .8, None, .9, 1, "Čáry, které v technické mapě nejsou zaměřené, ale obkreslené z leteckého snímku."),
    ("dobr", "dom", "Obrysy a hrany", "bud3d", MERENO, 1.3, None, 5., 1, ""),
    ("dtmo", "dom", "Obrys v technické mapě", "dtm", MERENO, 1.2, None, 1.4, 1, "Zaměřený průnik domu s terénem."),
    ("dstr", "dom", "Střechy", "bud3d", MERENO, .8, None, 1.1, 1, "Atiky, strojovny výtahů, nástavby a šikmé střechy."),
    ("dpat", "dom", "Podlahy pater", "ruian", DOPOCET, .7, None, .55, 1, "Počet podlaží z registru, výška patra z rozestupu oken."),
    ("dokn", "dom", "Okna", "panoramax", FOTKY, .7, None, .3, 1, "Tmavší jsou přečtená z fotek, světlá odhadnutá podle druhu domu."),
    ("dbal", "dom", "Balkony a lodžie", "panoramax", FOTKY, .7, None, .34, 1, ""),
    ("dvch", "dom", "Vchody", "ruian", MERENO, 1.3, None, .6, 1, ""),
    ("ujad", "vni", "Schodiště a výtahy", "odhad", ODHAD, .8, None, .4, 1, "Poloha podle vchodů a schodišťových oken."),
    ("ubyt", "vni", "Byty a místnosti", "odhad", ODHAD, .7, None, .2, 1, "Dispozice podle půdorysu, počtu bytů a obvyklých velikostí na Barrandově."),
    ("uskl", "vni", "Sklepy a suterény", "odhad", ODHAD, .7, (1.2, .6), .4, 1, ""),
    ("ugar", "vni", "Podzemní garáže", "odhad", ODHAD, .9, (1.6, .8), .8, 1, "Počet stání podle počtu bytů a roku stavby."),
    ("kole", "dop", "Koleje tramvají", "dtm", MERENO, 1.1, None, 3.2, 1, ""),
    ("trol", "dop", "Troleje a stožáry", "dtm", MERENO, .7, None, .5, 1, "Stožáry zaměřené, průběh drátů dopočítaný."),
    ("nast", "dop", "Zastávky a stanice", "dtm", MERENO, .85, None, 1.2, 1, ""),
    ("most", "dop", "Mosty, lávky a zdi", "mosty", MERENO, .85, None, 1.8, 1, ""),
    ("podc", "dop", "Podchody a průchody", "dtm", MERENO, 1., (1.8, .7), 1.6, 1, "Tvar uvnitř je odhad podle vstupů a délky."),
    ("tune", "dop", "Tunely", "dtm", DOPOCET, 1.2, (4, 1.6), 4., 1, "Průběh z technické mapy, výška ze sklonu trati."),
    ("zele", "dop", "Železnice", "dtm", MERENO, 1.1, None, 3.2, 1, ""),
    ("bude", "dop", "Drobné stavby", "bud3d", MERENO, .75, None, .7, 1, "Přístřešky, komíny, boxy, branky."),
    ("skan", "sit", "Kanalizace", "dtm", MERENO, 1., None, 1., 1, ""),
    ("svod", "sit", "Vodovod", "dtm", MERENO, 1., None, 1., 1, ""),
    ("sply", "sit", "Plyn", "dtm", MERENO, 1., None, 1., 1, ""),
    ("sele", "sit", "Elektřina", "dtm", MERENO, 1., None, 1., 1, ""),
    ("sosv", "sit", "Veřejné osvětlení", "dtm", MERENO, 1., None, 1., 1, ""),
    ("ssde", "sit", "Sdělovací kabely", "dtm", MERENO, 1., None, 1., 1, ""),
    ("step", "sit", "Teplo a kolektory", "dtm", MERENO, 1., None, 1., 1, ""),
    ("stro", "pri", "Stromy", "dtm", MERENO, .9, None, .7, 1, "Černé jsou zaměřené, šedé dopočítané z výšky korun."),
    ("chra", "pri", "Chráněná území", "ruian", MERENO, 2.2, (6, 2, ), 20., 1, "Přírodní rezervace, památky a evropsky významné lokality."),
    ("tzna", "tur", "Turistické značky", "osm", MERENO, 2., None, 9., 1, "Pěší trasy Klubu českých turistů a naučné stezky."),
    ("cykl", "tur", "Cyklotrasy", "osm", MERENO, 1.6, (5, 3), 9., 0, ""),
    ("mist", "tur", "Místa", "osm", MERENO, 1., None, 5., 1, "Školy, úřady, hřiště, památky, vyhlídky."),
    ("kdom", "kot", "Rozměry domů", "bud3d", DOPOCET, .8, None, .32, 1, "Délka, šířka a výška nad terénem v metrech."),
    ("kuli", "kot", "Šířky ulic", "dtm", DOPOCET, .8, None, .4, 1, "Mezi obrubníky."),
    ("fota", "pod", "Odkud jsou fotky", "panoramax", MERENO, 1., None, 2., 0, "Místa a směry uličních snímků, které jsem použila."),
    ("jtsk", "pod", "Síť S-JTSK po 100 m", "jtsk", MERENO, 1., None, 6., 1, "Souřadnice českých katastrálních map."),
]
KLICE = [v[0] for v in _V]
ID = {k: i for i, k in enumerate(KLICE)}


# barvy pro přepínač: sítě podle zvyklostí technických map (voda modrá, kanalizace hnědá, plyn žlutá, elektřina červená, sdělovací zelená, teplo fialová)
BARVY = dict(skan="#7a4a1e", svod="#1f62c4", sply="#c79400", sele="#c62222", sosv="#e07b00", ssde="#2c8a3a", step="#8b2fa0", voda="#1f62c4", chra="#2c8a3a", cykl="#8b2fa0")


def rgb(k):
    b = BARVY.get(k)
    return [round(int(b[i:i + 2], 16) / 255, 3) for i in (1, 3, 5)] if b else None


def seznam():
    return [dict(k=k, barva=rgb(k), sk=s, jm=j, zd=z, ji=ji, w=w, ca=c, dal=d, zap=o, po=p) for k, s, j, z, ji, w, c, d, o, p in _V]
