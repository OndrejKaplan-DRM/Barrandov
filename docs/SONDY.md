# Pět sond: automatická kontrola světa proti skutečnosti

Sonda je skript, který projede celou oblast, změří odchylky od pravidel a od podkladů, vypíše místa a uloží počty do `docs/sondy/<jméno>.json`.
Po opravě generátoru se pustí znovu a vypíše, kolik nálezů bylo předtím. Zadání Ondřeje (22. 12. 2026) je v `docs/ZADANI.md`.

| Sonda | Skript | Co kontroluje |
|---|---|---|
| 1 auto | `tools/sondy/auto.py`, dráhy vozidel `test/provoz.mjs` | kraje a výšky vozovky, ostrůvky, předměty ve vozovce, kola vozidel, čáry, uvázlá vozidla |
| 2 tramvaj | `tools/sondy/tram.py` | zlomy a výšky kolejí, osová vzdálenost, zastávky tam a zpět, průjezdný průřez, povrch na kříženích, trolej |
| 3 chodec | `tools/sondy/chodec.py` | povrch a sklon cest, schody, překážky, vchody, docházka na zastávku, přechody, ploty, stromy v čase, značené trasy |
| 4 dron | `tools/sondy/dron.py`, `vyska3d.c` | chybějící domy, **tvar domů proti měření povrchu**, střechy, řady oken, lodžie, schodiště a strojovny, zvlněné obrysy |
| 5 architekt | `tools/sondy/architekt.py`, `docs/ARCHITEKT.md` | podlaží, počty bytů, lodžie na byt, druhy domů, garáže |

Celek hlídá `python3 test/svet.py`. Čísla posledního běhu jsou v `docs/sondy/*.json`.

## Postup
1. `node test/provoz.mjs` a `python3 tools/sondy/auto.py [kontrola …]` → výpis s místy; podrobně v `v2/sondy/auto.json`.
2. `python3 tools/sondy/nahled.py výstup.jpg auto "druh nálezu"` → mřížka výřezů snímku 5 cm s obrysy modelu. **Podívat se**, než se cokoli opraví.
3. Opravit generátor, ne výsledek. Přepočet `tools/gen2/sestav_svet.sh`.
4. Sondu znovu, porovnat „bylo“. Celek hlídá `python3 test/svet.py`.

## Podklady a co z nich platí
| Podklad | Rozlišení, datum | K čemu |
|---|---|---|
| Technická mapa Prahy, plochy | zaměření 1994–2024 | tvar ploch; **kód 702 není jen chodník**, slučuje i ulici a parkoviště |
| Technická mapa, linie 71800, 81800, 99810, 99812 | dtto | obrubníky a hrany cest; dělí plochy na skutečné dílky |
| Snímek bez listí (IPR) | 5 cm, 5.–10. 3. 2025 | značení, obrubníky, kmeny, co je pod korunami |
| Letní snímek (IPR) | 10 cm, 8. 6. 2024 | druhé datum: nátěr zůstává, auta a stíny se hýbou |
| Infračervený snímek (IPR) | 20 cm | NDVI: živá zeleň |
| OSM | prosinec 2026 | kudy se jezdí a chodí, novostavby |
| RÚIAN | prosinec 2026 | podlaží, byty a rok dokončení |

## Pravidla a naměřené hodnoty
**Značení** (zápis délka/mezera/šířka; ověřeno na snímku a ve výkresu ministerstva dopravy, č. j. MD-44401/2025-940/6):
V 2a 3/6/0,125 m · V 2b 1,5/1,5/0,25 m a 3/1,5/0,125 m · V 4 plná 0,25 nebo 0,125 m, u zálivu 0,5/0,5/0,25 m · V 1a 0,125 m · V 5 0,5 m · V 7 pruhy 0,5 m po metru · V 13 šrafy 0,5/0,5 až 0,5/1,5 m.
Na snímku 5 cm má čára 0,125 m šířku v polovině výšky 0,24–0,28 m a čára 0,25 m 0,32–0,35 m. Kontrast nátěru proti asfaltu je 0,8–1,6, poměr léto ku jaru kolem 1; auta, stíny a obrubníky mají v druhém datu kolem 0.
Šipka V 9a ve městě: 4,85 m, dřík 0,22 → 0,15 m, hrot 0,5 × 2 m.

**Povrch podle snímku** (medián přes celý dílek, okraje 0,4 m se nepočítají): tráva NDVI 0,18 a jarní zeleň 0,47; asfalt a dlažba NDVI −0,03 až −0,08 a jarní zeleň 0; hlína je žlutší (b* nad 7,5). Ve stínu (přes 72 % dílku) jen NDVI.

**Vozovka**: kola každého vozidla stojí na vozovce; ostrůvek musí být vidět na snímku; kraj nemá víc než tři střídavé výchylky přes 12 cm na 6 m; změna sklonu do 11 % na 4 m; příčný sklon do 10 %.

**Zastávka autobusu** (ČSN 73 6425-1): nástupní hrana = součet dvou nejdelších vozidel + 1 m, nejvýš 37 m. Označník na chodníku 0,3–1 m za obrubníkem po pravé ruce řidiče.

**Přechod a stín V 13** vypadají na snímku stejně. Rozhodne úhel pruhů k ulici a posun jejich konců: přechod má pruhy podél jízdy a konce v jedné řadě
(posun do 0,30 délky, tam kde je přechod v OSM do 0,62), stín je má šikmo.

**Povrch trati** ze snímku 5 cm: zrnitost mezi kolejnicemi (směrodatná odchylka jasu / jas) nad 0,055 štěrk, pod 0,047 zpevněný; zeleň nad 5,5 travnatá trať. Křížení s cestou je vždy zpevněné.

**Terén v čase** (`teren_dnes.py`): povrch − terén nad ±0,3 m na hladké souvislé ploše = navezená nebo odkopaná zem. Rovná střecha, kterou mapa nezná, se od navážky pozná
podle kolmé hrany proti skutečnému okolí; ulice zaměřená za stavby jako výkop má dnes okolí ve stejné výšce. V zeleni se nízký kladný rozdíl nebere (tráva, obilí).

**Domy v čase** (`domy_dnes.py`): dům z 3D modelu města platí, když aspoň tři čtvrtiny střechy sedí do 1,5 m. Jinak se složí z rovných ploch v měření, zbouraný zmizí i ze země.
Hrbolatý povrch je les jen tam, kde dům není ani v OSM.

**Stromy v čase**: zaměřený kmen (rok z technické mapy) platí, když je nad ním dnes koruna; 24 % zaměřených stromů už nestojí. Kmen nesmí do cesty ani do průjezdného průřezu.

**Hlavice odvětrání** se hledají podle stínu na snímku: posun 0,85 m na metr výšky ve směru od Slunce; výškový model je o metr rozmazaný.

**Řady oken**: podlaha je v domě společná (podlaha lodžie, nadpraží běžného okna 2,35 m nad ní). Odečet stěny s odchylkou do 0,62 m se dorovná, okna o půl podlaží jinde jsou schodiště.

**Svislé značky** technická mapa nemá. `svisle.py` je umisťuje podle sítě ulic a zásad TP 65 (vpravo, půl metru od kraje, 2,25 m nad zemí). Je to odhad podle pravidel, ne zaměření.

## Nálezy, které změnily generátor
| Datum | Sonda | Nález | Příčina | Oprava |
|---|---|---|---|---|
| 22. 12. 2026 | auto | 119 úseků ulic, 6,3 km, vede po chodníku nebo po trávě | nepoužité linie obrubníků | `plochy.py` dělí plochy liniemi, `druhy.py` je zařadí podle důkazů |
| 22. 12. 2026 | auto | 51 km čar širokých 0,5 m | šířka měřená na snímku 10 cm | `znaceni5.py`, `retezy.py` |
| 22. 12. 2026 | dron | 93 domů z mapy bez modelu, 5 ha | podklady starší než zástavba | `zastavba.py` |
| 22. 12. 2026 | tramvaj | koleje se v tunelech slévaly, zlomy výšky | nejbližší osa místo souvislé | `koleje.py` dynamické programování, `bez_zlomu()` |
| 22. 12. 2026 | tramvaj | panel místo štěrku a naopak na stovkách metrů | ručně psaná tabulka úseků | `svrsek.py` čte povrch trati ze snímku |
| 22. 12. 2026 | chodec | 72 z 94 schodišť v OSM v modelu chybí | technická mapa je nemá | `schody_osm.py` |
| 22. 12. 2026 | chodec | vchody bez cesty a bez branky | mapa vede jen veřejné chodníky | `pristupy.py`, `brany.py` |
| 23. 12. 2026 | chodec | značené trasy do Prokopského a Dalejského údolí vedou mimo síť, po které lidé chodí | síť jen pro sídliště | `site.py rozsir()`, 203 km |
| 23. 12. 2026 | auto | v ulici se 45 auty jedno | rozpoznání podle barvy na 10 cm | `auta5.py` (YOLO-OBB na 5 cm), 7 281 aut |
| 23. 12. 2026 | auto | schody ve vozovce až půl metru | výškový model z doby před stavbou, zdi u silnice | `teren_dnes.py`, `ulice_vyska.py` |
| 23. 12. 2026 | dron | 41 domů má jiný tvar, 52 zbouraných, hala mimo mapu | 3D model města je starší | `domy_dnes.py` |
| 23. 12. 2026 | dron | řady oken a stropy sousedních stěn nenavazují | podlaží se počítalo pro každou stěnu zvlášť | `rady.py`, `radky()` v `budovy.py` |
