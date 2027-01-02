# Paměť projektu: co se jinde v repu nedočteš

Převedeno z dlouhé sešny 22. 12. 2026 až 2. 1. 2027. Stav a plán: `TODO.md`. Lekce: `.std/lessons.md`. Proč je co jak: `DECISIONS.md`. Celý průběh: `docs/predavky/2027-01-02.md`.

## 1. Co Ondřej chce a co nerozbít
- Cíl: co nejvěrnější Barrandov, žádné zjevné chyby. Velkou změnu vzhledu dělat **po fázích**, každá s vlastní verzí, měřením, obrázkem a krátkou zprávou („nikoli v jedné iteraci, ale ve více“).
- Dva extrémy, které odmítl: domy oblepené zkomolenou fotkou, a sterilní „studiové fotky paneláků z roku 1990“ bez stínu a reliéfu. Chce šeď, špínu, nepravidelnost, hrubé zrno.
- Pochválil a má zůstat: čísla popisná, názvy ulic, tramvaje, jízdní řády, provoz, půdorys a vrstevnice, denní doba, tvary stromů, keřů a aut, nastavení kvality, technická mapa.
- Chyby hledá okem v prvních minutách (kočárek ve vzduchu, průchod člověkem, létání šipkou). Před vydáním proto projít aplikaci jako chodec, ne jen pustit zkoušky.
- Chce průběžný zápis do deníku bez připomínání.

## 2. Pracovní prostředí v kontejneru
| Složka | K čemu |
|---|---|
| `/home/claude/barrandov` | `web/` (data, `js` → `src/`), `v2/` mezivýsledky, `data/` podklady (11 GB), `gen/` pracovní kopie s přeloženými knihovnami |
| `/home/claude/w` | přesně to, co je na stránce; `w2` připravovaná verze |
| `/home/claude/w3` | zkušební web se zmrazenými daty a živým `src/`: shadery jdou ladit, i když se data přepočítávají. Data do ní kopírovat z `barrandov/web/data`, ne z `w2` (tam jsou zabalená) |
| `/home/claude/fotky_vetev` | zásobník fotek (`docs/FOTKY.md`) |

- Dvě jádra, 8 GB, žádná grafika: **nikdy dva prohlížeče naráz**. První snímek po změně shaderu trvá asi 65 s (překlad), další 5 až 15 s.
- Kontejner se restartuje i několikrát za den: běžící úlohy končí, soubory zůstávají. Ukládat před každým přepočtem delším než 10 minut.
- Po ruční změně `.bin` v `web/data` pustit `cd /home/claude/barrandov/gen && python3 pack.py`, aplikace čte zabalené `.bin.txt`. Po samotném `stavby.py` ještě `node daleko.mjs`.
- Přepočet jen od určitého kroku: `OD=strechy sh tools/gen2/sestav_svet.sh` (asi 15 minut), celý asi 40 minut.

## 3. Větve repa
| Větev | Obsah | Jak obnovit |
|---|---|---|
| `main` | kód, dokumenty, deník | — |
| `data` | běhová data pro program i stránku | `sh tools/data_vetev.sh` |
| `vydani` | push sem spustí sestavení programu (6 až 7 minut) | `git push origin HEAD:refs/heads/vydani` |
| `mezivysledky` | složka `v2` bez surových čtení; záloha z 2. 1. 2027 | `sh tools/vydani/zaloha_mezi.sh` po každém větším přepočtu |
| `fotky` | fotky skutečného Barrandova | `tools/fotky/sestav.py`, `tools/vydani/vetev.sh` |
| `vykres-data` | data technické mapy z 25. 12. 2026 | vyrobí `tools/struktura/` |
| `ci-results` | snímek a zpráva ze zkoušky programu ve Windows | dělá ji `windows.yml` |

## 4. Kódování, které není z kódu poznat
- Instance stromu: `iB.x = k + .01*(druh + 5*květy) + .4` pro břízu, `iB.z > 50` = vyvětvený nad chodníkem.
- Předměty: `iP.w` + 62,83·n = náklon n; druh materiálu 6 = vybledlý plast.
- `objekty.json`, `site.json` (body sítě) a `p.pkl` mají druhou souřadnici na sever (z = −n). `domy_info.json` ji má rovnou jako z scény.
- V `stavby.json` jsou odjezdové tabule (`odjezdy`) a cedule vlaků; polohy tramvajových zastávek jsou v `tram.json` jako staničení po 2 m.
- Poznámka `//` za kódem nesmí obsahovat kód (`node tools/komentare.mjs`): třikrát umlčela zbytek dlouhého řádku.
- Ve vertex shaderu není `h21`; vlastní hash psát do něj.

## 5. Obraz: co je naladěné podle skutečnosti
- Expozice: `oblohaE()` v `src/env.js` s tabulkou `SOUMRAK` podle skutečných luxů (600 lx při západu, 55 lx při −3°, 3,6 lx při −6°, lampy asi 10 lx).
- Opar po barvách `T = exp(−a·(.84, 1, 1.30))`, dohlednost podle 2 % kontrastu (`beta = 4,6 / dohled`).
- Mokro: asfalt ztmavne na polovinu a neodráží oblohu u obzoru naplno; kaluže ano. Počasí „po dešti“ má `mokro .8` po skvrnách.
- Zatažená obloha modrošedá s kresbou, bez hladkých děr; pod mrakem dostávají lidé a psi měkký stín u nohou (`src/kontakt.js`).
- ACES je výchozí, AgX volba. Jas proti fotkám do 12 % na 15 z 21 míst.
- Meze na celý snímek (nejhorší z 25 míst `docs/vykon/mista.json`): úsporná 340 kreslení a 1,25 mil. △, střední 640 a 3,1, vysoká 750 a 5,2; hlídá `test/vykon.mjs`. Verze 3.1.0: 298 / 1,07, 552 / 2,70, 649 / 4,48.
- Co se kreslí, rozhoduje jen `src/vid/viditelnost.js`. Nová vrstva světa = kvádr pro každý kus a dotaz tam; kdo si zahazuje po svém, rozbije počty i zmrazený záběr. Po změně hmot domů nebo terénu se musí znovu vyrobit `zaslona.bin` (`tools/gen2/zaslona.mjs`, poslední krok `sestav_svet.sh`), jinak by nová věc za starou hmotou zmizela.
- Cena shaderu na HD 520 se dá odhadnout i bez karty: `tools/shader/README.md` (překladač skutečného ovladače Mesa). Dva prohlížeče naráz v kontejneru se 4 jádry a 15 GB projdou, ve starém s 8 GB ne.

## 6. Pravidla pro cizí věci
- Google, Mapy.cz ani jiné mapy nepřekreslovat. Loga, reklamní grafika, maskoti, umělecké plastiky a texty firem se nekopírují: na stejném místě a ve stejné velikosti je vlastní motiv.
- V katastru nikdy vlastníci. SPZ v modelu je „0B0 2026“. Kočárek se nedá srazit, krev není.
- Do veřejného repa jen zvuky CC0. U uliční fotky vždy „Panoramax, CC BY-SA 4.0“.
- Kód s licencí pro nekomerční užití nepoužívat.

## 7. Pomůcky
| Příkaz | Co dělá |
|---|---|
| `W=960 H=540 WEB=/home/claude/w2 sh tools/sondy/snimky.sh '[{"pos":[x,1.7,z],"look":[x,1,z],"fov":60,"time":[2026,9,20,13],"w":"podesti"}]'` | snímky z libovolných míst do `/tmp/sk.jpg`; výšky nad zemí, `"abs":true` výšky scény, měsíc od nuly |
| `node tools/sondy/lide.mjs vysoka '[{"x":…,"z":…,"time":[…],"w":"jasno","svah":1}]'` | nejbližší chodec u místa zblízka |
| `STARY=… WEB=… sh tools/vydani/dvojice.sh kvalita` | všech 25 míst, staré a nové vydání vedle sebe; projít očima po každém zásahu do shaderu |
| `node test/trasa.mjs kvalita` | čtyři zátěžové trasy (estakáda, svah, bloky, otočka); `WEB=` jiná verze |
| `node test/shoda.mjs kvalita 24` | nechybí něco? obraz se zahazováním a bez něj bod po bodu na náhodných místech |
| `python3 -P tools/sondy/faze.py jméno kvalita` | 21 míst proti fotkám, rozpočet; bez jména se ukončí |
| `from uprav import uprav` (`tools/uprav.py`) | bezpečná náhrada v souboru: spadne, když text nenajde přesně tolikrát |
| `sh tools/vydani/denik.sh` | deník do STANDARDS |
| `sh tools/vydani/zkousky.sh [jména]` | zkoušky nad `WEB`; hlásí i zkoušku, která vypíše ✗ a skončí nulou |
