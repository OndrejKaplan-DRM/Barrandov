# TODO: co zbývá

## Kde přesně pokračovat (25. 12. 2026, 15:00)
Zadání a stav připomínek: `docs/ZADANI.md`. Co je hotové, je v `CHANGELOG.md` u 2.2.0. Technická mapa: `docs/VYKRES.md`. Stránka běží ve verzi `1798207077-7857`, stejné soubory jsou v `/home/claude/w`.
1. **Program 2.2.0 pro Windows:** sestavuje se na GitHubu (větev `vydani`, workflow `program-pro-windows`, běh 51795848965). Zkontrolovat `gh run list`, `ci-results` (snímek a `ci-snimek.json`) a Releases v2.2.0.
   Postup příště: `sh tools/data_vetev.sh` (dlaždice po jedné!), pak push `main` do větve `vydani`.
2. **Zkoušky, které po technikách obrazu neběžely:** `odkaz.mjs`, `vlaky.mjs`, `provoz.mjs`, `tools/sondy/diry.py`, `svet.py automaty`, pět sond. Prošly: kvality 24/24, obraz 13/13, rozcestník, přechod, hra, chodec, srážky.
3. **Techniky, co ještě vylepšit:** stejná hloubka spár i na nástupištích (`stavby.js`, druh 23 a 22 mají kreslené spáry), kůra stromů z výškové mapy, víc listí na chodnících koncem října, můry u lamp.
4. Artefakt: `python3 tools/sestav.py --cil /home/claude/w2`, porovnat s `/home/claude/w` (`/tmp/davky.py`) a poslat jen změněné soubory (nejvýš 256 a 64 MB najednou).
5. Průběh potrubí a kabelů: server města od 24. 12. neodpovídá (`python3 -P tools/struktura/stahni_site.py 115`); až odpoví, nahradit odhadnuté spojnice.
6. Unreal: `sh tools/unreal/sestav_ue.sh` nad hotovým světem, doplnit `unreal/BarrandovUE/PRECTI_ME.md`.
7. Chodec: psi a kočárky, zvuky blízkých lidí, vchody (`docs/ZADANI.md`).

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
