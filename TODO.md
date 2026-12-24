# TODO: co zbývá

## Kde přesně pokračovat (24. 12. 2026, 15:25)
Zadání z 24. 12.: `docs/ZADANI.md`. Živá stránka má stav commitu 82fc4dd; všechno pod tím je jen v repu a v datech.
1. **Přepočet domů** (`fasady5.rucne` + `jen_barvy` nad `fasady3.pkl` → `barvy.py` → `budovy.py` → `gen/pack.py`): nové barvy věžáků 169720 (pásy), 168427, syrové panely, bílé terasy 170325. Po něm prohlédnout pohled z ulice K Barrandovu na věžáky (−156, 300 směrem na severozápad) a řadu u Lamačovy.
2. Prohlédnout nové interiéry (`node test/hra.mjs stredni vuz` ukládá snímky do `/tmp/h`), malby a rub tabulí, vysílače zblízka, stojan čerpací stanice (zmenšené písmo).
3. `python3 tools/gen2/pocty.py`, zkoušky (`test/jednotky.py`, `test/svet.py`, `test/uzly.mjs`, `test/hra.mjs stredni`), pět sond.
4. Aktualizovat artefakt: `python3 tools/sestav.py --cil /home/claude/w2`, porovnat s vydanou složkou a poslat jen změněné soubory.
5. Zastávka Poliklinika a K Barrandovu znovu proti fotkám; chůze po schodištích; lesík zblízka; výkon v úsporné kvalitě.
6. Program 2.1.0 pro Windows (větev `data`, pak `vydani`), Unreal export, skill `mesto-z-dat`, obrázek `docs/obr/sidliste.jpg`, `docs/PREDLOHY.md` a CREDITS (čtyři fotky interiérů z Wikimedia Commons).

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
