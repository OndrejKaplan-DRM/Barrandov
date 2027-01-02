# Vykreslování: co se kreslí, proč a kolik to stojí (od verze 3.1.0)

Zadání: kreslit jen to, co v tomhle záběru přispívá k obrazu, a přitom nesmí nic zmizet. Cílový stroj je ThinkPad T460 (Intel HD 520) v úsporné kvalitě.

## Výsledek
Stejných 25 míst a stejné trasy, verze 3.0.0 proti 3.1.0. Počty jsou z `test/vykon.mjs` a `test/trasa.mjs`; snímky za sekundu na skutečné kartě tu nejsou, v sandboxu žádná není.

| Průměr 25 míst | Obraz: kreslení | Obraz: mil. △ | Stíny: kreslení | Stíny: mil. △ | Celý snímek: kreslení | Celý snímek: mil. △ |
|---|---|---|---|---|---|---|
| úsporná | 259 → **109** | 1,19 → **0,37** | 456 → **105** | 1,20 → **0,36** | 734 → **233** | 2,39 → **0,74** |
| střední | 422 → **171** | 2,46 → **0,92** | 586 → **139** | 1,61 → **0,53** | 1 085 → **360** | 4,30 → **1,54** |
| vysoká | 493 → **194** | 3,90 → **1,79** | 648 → **149** | 1,83 → **0,58** | 1 228 → **398** | 6,02 → **2,48** |

| Trasa (celý snímek, průměr a nejvíc) | úsporná: mil. △ | úsporná: kreslení | střední: mil. △ | střední: kreslení |
|---|---|---|---|---|
| estakáda z kabiny tramvaje | 0,96 (1,96) → **0,34 (0,86)** | 233 → **118** | 2,34 (4,96) → **1,02 (2,31)** | 461 → **242** |
| pohled ze svahu na sídliště | 1,52 (1,92) → **0,59 (0,80)** | 297 → **151** | 3,08 (3,56) → **1,42 (1,72)** | 489 → **270** |
| chůze mezi bloky | 1,55 (1,98) → **0,51 (0,90)** | 370 → **201** | 2,89 (3,40) → **1,17 (1,58)** | 566 → **307** |
| rychlé otočení na náměstí | 1,50 (2,24) → **0,39 (0,61)** | 394 → **191** | 2,74 (3,26) → **0,96 (1,21)** | 631 → **295** |

**Procesor** je zhruba stejný jako dřív: výběr stojí 1 až 3 ms na snímek a o podobně tolik se ušetří na zeleni a odesílání. Tam, kde se dřív nedělalo skoro nic (pohled ze svahu), je o 1 až 2 ms dražší.

**Shadery** (odhad pro HD 520 ze skutečného ovladače Mesa, `tools/shader/`, na celou obrazovku 0,75 mil. bodů): povrch 37,7 → 16,4 ms, stavby 27,2 → 10,9 ms, výlohy 37,6 → 24,4 ms.
Fasády měly 66 tisíc instrukcí a přes pět tisíc odkládání registrů do paměti, teď 3 700 a žádné. Zlehčení povrchu a fasád platí jen pro úspornou kvalitu (`LITE`), šum z tabulky, výlohy a hledání spáry pro všechny.
Proti 3.0.0 se ve všech kvalitách přesunuly nahodilé skvrny a opadaná omítka (šum z tabulky), v úsporné i stopy po pneumatikách; jinak je obraz na všech 25 místech stejný (úsporná a střední, dvojice vedle sebe). Mříže a věci na lodžiích verze 3.1.0 omylem vynechala, 3.1.1 je vrátila za 0,7 ms. Po každém zásahu do shaderu: `sh tools/vydani/dvojice.sh`.

## Jak se rozhoduje
Všechno jde přes jedno místo, `src/vid/viditelnost.js`. Pořadí od nejlevnějšího:

1. **Dálka** – každá vrstva má svůj dosah; co je za ním, se ani nezkouší (`culled_distance`).
2. **Záběr** – kvádr proti šesti rovinám kamery (`culled_frustum`). Odraz na hladině má vlastní záběr a co je vidět v něm, zůstává.
3. **Menší než 1,2 bodu obrazu** – zahodí se (`culled_subpixel`).
4. **Zakrytí** – je celý kvádr za domem, skálou nebo kopcem? (`culled_occlusion`), viz níže.

Co je vidět, se kreslí odpředu dozadu, takže grafika zakryté body pozná dřív, než je začne počítat.

| Modul | Co dělá |
|---|---|
| `vid/obzor.js` | zakrývání: 4 096 paprsků z oka, u každého nejvyšší úhel plné hmoty ve 20 vzdálenostech |
| `vid/viditelnost.js` | rozhodnutí o kvádru, počty a důvody, hlášení vadných obalů |
| `vid/kusy.js` | velká síť rozdělená na kusy, seznam viditelných jedním voláním (`WEBGL_multi_draw`) |
| `vid/rozmisteni.js` | předměty v mřížce 32 m: buňka, potom kus po kusu; zvlášť seznam pro obraz a pro stín |
| `vid/pevne.js` | značky, tabule, hřiště, čísla domů: jednotlivé velké sítě po čtvercích |
| `vid/panel.js`, `vid/ramecky.js`, `vid/trasy.js` | panel měření, rámečky a zmrazený záběr, pevné trasy |
| `tools/gen2/zaslona.mjs` → `data/zaslona.bin` | plné hmoty světa po 2 m, zmenšené o metr do stran |

Kusy: domy podle obrysu, povrch 512 → 128 → 32 m, stavby a balkony 32 m, pražce po pásech 16 m, stromy 64 m a potom strom po stromu, okolí po dlaždicích, auta, lidé a psi po jednom.
**Podrobnost** (bližší a vzdálenější podoba) má mrtvou zónu 5 až 12 %: co se jednou přepnulo, se přepne zpátky až o kus dál, takže na hranici nic nebliká.
**Stíny** mají pro každou kaskádu vlastní seznam podle záběru slunce, ne podle kamery: dům za zády dál vrhá stín do ulice. Nejvzdálenější kaskáda (bod stínu přes metr) nedostává lidi, předměty ani zábradlí.

### Proč obzor, a ne dotazy na grafiku nebo zmenšená hloubka
- **Dotazy** (`ANY_SAMPLES_PASSED`) vracejí výsledek o jeden až tři snímky později. Při rychlé otočce by v obraze byly díry a na HD 520 stojí každý dotaz další kreslení.
- **Zmenšená hloubka** (Hi-Z) se ve WebGL 2 musí číst zpátky do procesoru, což kartu zastaví, a potřebuje nejdřív něco nakreslit.
- **Obzor** se počítá ve stejném snímku jen z místa oka. Nezávisí na otočení hlavy, proto otočka nic nestojí a nic při ní nemizí. Město je výškové pole, takže to jde.

### Ochrana proti falešnému zakrytí
1. Hmota je zmenšená o metr do stran a počítá se jen to, co je plné **bez přerušení od země**. Průchod, podloubí, tunel a podchod jsou v ní otevřené; bere se z kreslené sítě domů, ne ze snímku shora.
2. Výsledek platí v okolí 0,5 m od místa výpočtu. Při chůzi se střed výpočtu posune po směru pohybu.
3. Neznámá nebo vynechaná hodnota zakrytí jen ubere, nikdy nepřidá.
4. Když je oko uvnitř hmoty (garáž, podchod, kamera ve zdi), paprsek ji nejdřív opustí a zakrývat začne až potom.
5. Vadný obal (NaN, obrácený) se **nakreslí**, započítá do `vadné obaly` a jednou ohlásí. Zahazování se kvůli němu nevypne.

### Když něco chybí
| Chybí | Co se stane |
|---|---|
| `zaslona.bin` nebo se nepřečte | kreslí se bez zakrývání, záběr, dálka a drobnosti běží dál; panel i konzole to řeknou |
| `WEBGL_multi_draw` | three.js kusy nakreslí po jednom: stejný obraz, víc volání |
| `EXT_disjoint_timer_query_webgl2` | panel u času grafiky napíše „není k dispozici“, nic neodhaduje |

## Hraniční případy a jak je vyzkoušet
| Případ | Proč je ošidný | Zkouška |
|---|---|---|
| rychlá otočka | výsledek z minulého snímku by nechal díry | trasa `otocka`; obzor nemá zpoždění, počítá se znovu v témže snímku |
| odraz na hladině | v odrazu je vidět i to, co je mimo záběr | `node test/shoda.mjs stredni D3,20` (u Vltavy a u potoka) |
| průhled průchodem, pod mostem, z podchodu | pohled shora hlásí plnou hmotu | každé čtvrté místo `test/shoda.mjs` je v podchodu nebo u mostu |
| sklo, závoj korun, zábradlí | průhledné věci nesmějí zakrývat a řadí se odzadu | v hmotě nejsou vůbec; `vyber(…, -1)` |
| dron těsně nad střechami, kamera ve zdi | oko v hmotě nebo nad ní | `shoda.mjs` (každé čtvrté místo je 15 až 85 m nad zemí), `obzor.mjs` |
| věc za zády, která vrhá stín do záběru | výběr podle kamery by stín smazal | stínové seznamy jdou podle slunce; místo 06 ráno |
| hranice podrobnosti | přepínání sem a tam bliká | mrtvá zóna; trasa `bloky` s krokem 7 m |
| dům, který v datech přibyl | stará hmota by zakryla nebo nezakryla | `zaslona.mjs` běží na konci každého přepočtu světa |

Zkoušky: `node test/obzor.mjs 500` (výpočet proti přesným přímkám, 0 falešných), `node test/shoda.mjs kvalita 24` (obraz se zahazováním a bez něj bod po bodu),
`node test/vykon.mjs kvalita` (počty proti mezím), `node test/trasa.mjs kvalita` (trasy; `WEB=` jiná verze), `node test/mereni.mjs` (panel), `node test/shora.mjs` (obrázek shora).

## Panel v aplikaci
Nastavení → **Měření vykreslování** (nebo adresa s `#dev`). Ukazuje všechna čísla, umí vypnout zakrývání a drobnosti, zapnout rámečky (zelené se kreslí, červené jsou zakryté)
a **zmrazit záběr**: výběr zůstane podle kamery z té chvíle a dá se na něj podívat odjinud. **Změřit rychlost** projede čtyři trasy a dá výsledek ke zkopírování.

## Meze
Nejhorší z 25 míst, celý snímek: úsporná 340 kreslení a 1,25 mil. △, střední 640 a 3,1, vysoká 750 a 5,2. Hlídá `test/vykon.mjs`, smějí jen klesat.

## Co ještě jde
- Proutky holých korun (v úsporné 0,07, ve vysoké 0,35 mil. △) počítají osvětlení v každém vrcholu.
- Tráva ve vysoké kvalitě je jedno kreslení s 0,96 mil. △ bez výběru po kouscích.
- Obzor při chůzi stojí 2 až 3 ms; při rychlé jízdě by stačila polovina paprsků.
