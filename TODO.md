# TODO: co zbývá

## Kde přesně pokračovat (2. 1. 2027)
**Grafická přestavba po fázích** podle `docs/SPEC.md` (pokyn Ondřeje z 1. 1. 2027). Hotové: fáze 0 (2.4.0), fáze 1 (2.5.0), fáze 2 (2.6.0), fáze 3 (2.7.0), fáze 4 (2.8.0), fáze 5 (2.9.0) a fáze 6 (3.0.0). **Všechny fáze jsou hotové a 3.0.0 je vydaná** (stránka 2. 1. 2027 4:23, program z větve `vydani`); další práci určí Ondřejova kontrola (`docs/KONTROLA.md`). Ondřej 2. 1. 2027: „Tohle bude náš výchozí materiál, který budeme dál vylepšovat.“
**3.1.1 (2. 1. 2027 odpoledne): rychlost vykreslování** (3.1.1 vrací úsporné kvalitě mříže a věci na lodžiích). Kreslí se jen to, co je z místa oka vidět; celý snímek v úsporné 2,39 → 0,74 mil. trojúhelníků a 734 → 233 kreslení (průměr 25 míst). Popis, čísla, hraniční případy a co ještě jde: `docs/vykon/README.md`.
Vydáno 2. 1. 2027 v 16:53 (stránka, verze artefaktu `1798905222-6f86`; program z větve `vydani`).
**Čeká na Ondřeje:** Nastavení → Měření vykreslování → Změřit rychlost na T460 a poslat text. Podle něj určit, co brzdí doopravdy (procesor, počet kreslení, nebo body obrazu), a teprve potom ladit dál.
**Nová sešna:** `CLAUDE.md` → tento soubor → `docs/PAMET.md`; průběh dosavadní práce je v `docs/predavky/2027-01-02.md`, čti ho jen při nejasnosti. Co je ve verzích, je v `CHANGELOG.md`; stejné soubory jako stránka jsou v `/home/claude/w`.
1. **Nálezy z Ondřejovy kontroly** mají přednost před vším ostatním.
   Z porovnání s fotkami zbývá: jas do 12 % sedí na 15 z 21 míst; 07, 08 a 09 jsou na fotce tmavší (telefon ztlumil kvůli nebi, 08 je focená zevnitř auta), 18 a 19 v Hlubočepích má model o 20 % světlejší; sytost pod mrakem je nižší než na fotkách (02, 03, 08, 12).
2. **Vrstvy:** `node test/vrstvy.mjs` hlásí 188 střetů (mez 190 smí jen klesat): auta v autech 12, skříně hluboko ve zdi 15, stromy ve vozovce 14, lampy ve vozovce 8, zbytek po jednotkách. Opravovat ve výrobě dat.
   Povrch a rastr tříd se místy liší: u Krškovy 790 (−103, −124) se kreslí dlažba, rastr má trávu. Šedé zuby terénu u opěrné zdi pod Chaplinovým náměstím (74–92, −188 až −180): výškový skok 7,6 → 14 m rozložený do dvou metrů před zdí; patří do výroby povrchu.
3. **Mez na hraně:** lidé v Lamačově se překrývají 0,31 % času (mez 0,30). Šest známých schůdků pod mostem (34, −241) hlásí `test/uzly.mjs`. Psi už drží zem (mimo 0,03 % vzorků, 2. 1. 2027).
4. **Unreal:** balík ze světa 2.3.1 je hotový (`/home/claude/ue/BarrandovUE.zip`, `sh tools/unreal/sestav_ue.sh`, asi 5 minut), ve skutečném Unrealu nikdy neběžel. Chybí v něm psi, kočárky, zvuky, nové schody a podesty vchodů. Po každé přestavbě `src/` pustit aspoň `node tools/unreal/export_vozy.mjs`.
5. **Technická mapa** má ještě staré polohy tří lamp (`tools/struktura/vrstvy.py`, pak `texty.py`).
6. Průběh potrubí a kabelů, až server města odpoví (`python3 -P tools/struktura/stahni_site.py 1`).
7. Techniky: kůra stromů z výškové mapy, víc listí koncem října, můry u lamp.

Vydání: `python3 tools/sestav.py --cil /home/claude/w2`, `WEB=/home/claude/w2 sh tools/vydani/zkousky.sh` (vždy až nad hotovou složkou: po posledním přepočtu dat; `nahravky.mjs` navíc ukáže chybějící soubor), `python3 tools/vydani/davky.py`, poslat změněné soubory.
Program: `sh tools/data_vetev.sh`, pak push `main` do větve `vydani` (asi 6 minut).

Připomínky a jejich stav: `docs/ZADANI.md`. Důvody rozhodnutí: `DECISIONS.md`. Historie: `CHANGELOG.md`.

## Co musí ověřit člověk (v sandboxu není grafika, zvuk ani Unreal)
- [ ] Program na skutečném počítači s grafikou: plynulost v kvalitách Vysoká a Ultra, zámek myši, celá obrazovka
- [ ] Zvuk poslechem (tramvaj, déšť, ruch ulice)
- [ ] Telefon a dotykové ovládání na skutečném zařízení
- [ ] Unreal: první otevření `BarrandovUE.uproject`, překlad HLSL, import, výkon; poslat `Saved/Barrandov/vysledek.txt`

## Standardy (kontrola 2. 1. 2027: etapa S2 splněna, průměr 0,82)
- [ ] F2: změřit dobu snímku na T460 (jen Ondřej, tlačítko Změřit rychlost), zapsat `std attest F2 <ms>`
- [x] F3: úsporná kvalita má v nejhorším z 25 míst 1,07 mil. trojúhelníků na celý snímek (mez standardu 1,5 mil.; `test/vykon.mjs`)
- [ ] B2: `budovy.py main` má 558 řádků, 36 funkcí nad mezí; dělit jen s porovnáním výstupu bajt po bajtu
- [ ] A4: `tools/gen2` má 167 souborů, rozdělit do podsložek (fasády, značení, stavby, stanice); mění cesty v `sestav_svet.sh`
- [ ] C2, E2, K3: sdílená čísla, klávesy technické mapy mimo společný seznam, 51 potichu zahozených chyb
- [ ] B5: nepoužité místní proměnné v nástrojích (importy jsou vyčištěné 2. 1. 2027)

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
- [ ] Cyklisté v modelu nejsou; psi se srážek s auty neúčastní
- [ ] Zídka u nástupiště K Barrandovu je lehce zvlněná podle bodů zaměření
- [ ] Okna rodinných domů a domů za řekou jsou odhad podle druhu domu a počtu pater z RÚIAN (barva omítky je skutečná do x = 1 700 m)
- [ ] Hala 173788 se světlíky tvaru M, pruhy na střeše ateliérů, čtyři haly u východního kraje (x 2 371–2 419), požární nádrž (1839, 1154) bez vody
- [ ] Dvory 170325 zelené jen zčásti; štít 167594/5; dům 162359 je celý vínový, skutečný je šedobéžový s vínovými parapety

## Nápady na další verzi
- [ ] Srovnání se starými snímky (třeba 2008): které stromy a domy přibyly a zmizely, jako posuvník času
- [ ] Vnitřek stanic a obchodů u průchodů (Lidl, poliklinika, OC Barrandov)
- [ ] Autobusy podle jízdního řádu i za hranicí Barrandova
- [ ] Stránky na GitHub Pages (repo je veřejné; zapnout jen po dohodě s Ondřejem)
