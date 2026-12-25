# TODO: co zbývá

## Rozdělané (25. 12. 2026, 10:08): technická 3D mapa je na stránce, zbývá sedm kroků

Popis, výroba dat a přesný seznam zbývajících kroků: [docs/VYKRES.md](docs/VYKRES.md). Po ní: rozcestník, zesílit šest technik obrazu
(Procedural Noise, Normal Mapping, Ambient Occlusion, Fresnel Rim Light, Volumetric Fog, Emissive Bloom), návrh úprav skillů, zkoušky po chodci (kvality, obraz, odkaz, vlaky, provoz, sondy).


## Kde přesně pokračovat (24. 12. 2026, večer)
Zadání a stav připomínek: `docs/ZADANI.md`. Co je hotové, je v `CHANGELOG.md` u 2.2.0.
1. Artefakt: `python3 tools/sestav.py --cil /home/claude/w2`, porovnat s vydanou složkou `/home/claude/w` a poslat jen změněné soubory (nejvýš 256 a 64 MB najednou).
2. Program 2.2.0 pro Windows: `python3 tools/sestav.py --cil /home/claude/dist`, `sh tools/data_vetev.sh`, push do větve `vydani`.
3. Unreal: `sh tools/unreal/sestav_ue.sh` nad hotovým světem, doplnit `unreal/BarrandovUE/PRECTI_ME.md`.
4. Skill `mesto-z-dat`: poznatky z 23. a 24. 12. (zdi ze skoku výškopisu, laky aut, holé koruny, semafory, volné střechy, obloha podle fotek, předměty u zdí).

Připomínky a jejich stav: `docs/ZADANI.md`. Důvody rozhodnutí: `DECISIONS.md`. Historie: `CHANGELOG.md`.

## Co musí ověřit člověk (v sandboxu není grafika, zvuk ani Unreal)
- [ ] Program na skutečném počítači s grafikou: plynulost v kvalitách Vysoká a Ultra, zámek myši, celá obrazovka
- [ ] Zvuk poslechem (tramvaj, déšť, ruch ulice)
- [ ] Telefon a dotykové ovládání na skutečném zařízení
- [ ] Unreal: první otevření `BarrandovUE.uproject`, překlad HLSL, import, výkon; poslat `Saved/Barrandov/vysledek.txt`

## Pět sond (docs/SONDY.md): co zbývá
- [ ] Zebra bez chodníku na druhé straně: v některých ulicích chodník nezná ani mapa, ani technická mapa
- [ ] Ochranné ostrůvky přechodů jsou zadané ručně (`ostrovy.py RUCNE`, 6 kusů); další hledat podle vyvýšení a barvy
- [ ] Strmé pěšiny v údolí (nad 22 %) mají hladký povrch; skutečné mají kořeny a dřevěné stupně
- [ ] Jízda vlakem zevnitř (hráč je vidí, slyší a mohou ho srazit, nastoupit nejde); provoz aut v Hlubočepích (síť ulic pro auta končí na hranici Barrandova)
- [ ] Průčelí s bílými okny za roletami a s obloukovým parterem (166921, 332732) čtení nepozná
- [ ] Narovnaný pás (`tools/sondy/pas.py`) projít i pro zbylé ulice; hotová je celá trať, Lamačova, Štěpařská, Voskovcova a Werichova

## Známé vady a dluhy
- [ ] Vnitřek vozů viděný zvenku je kreslený v shaderu (ploché profily cestujících), uvnitř vozu je jiný model s jiným rozmístěním lidí
- [ ] Automaty na jízdenky mimo barevné zastávky a Hlubočepy nejsou; parkovací automaty mají jeden obecný tvar
- [ ] Dveře autobusů a tramvají jsou jen vpravo; obousměrné vozy 15T4 mají ve skutečnosti dveře po obou stranách
- [ ] Cyklisté ani psi se srážek neúčastní (nejsou v modelu)
- [ ] Zídka u nástupiště K Barrandovu je lehce zvlněná podle bodů zaměření
- [ ] Okna rodinných domů a domů za řekou jsou odhad podle druhu domu a počtu pater z RÚIAN (barva omítky je skutečná do x = 1 700 m)
- [ ] Hala 173788 se světlíky tvaru M, pruhy na střeše ateliérů, čtyři haly u východního kraje (x 2 371–2 419), požární nádrž (1839, 1154) bez vody
- [ ] Dvory 170325 zelené jen zčásti; štít 167594/5; dům 162359 je celý vínový, skutečný je šedobéžový s vínovými parapety

## Nápady na další verzi
- [ ] Srovnání se starými snímky (třeba 2008): které stromy a domy přibyly a zmizely, jako posuvník času
- [ ] Vnitřek stanic a obchodů u průchodů (Lidl, poliklinika, OC Barrandov)
- [ ] Autobusy podle jízdního řádu i za hranicí Barrandova
- [ ] Stránky na GitHub Pages (repo je veřejné; zapnout jen po dohodě s Ondřejem)
