# Pět sond: automatická kontrola světa proti skutečnosti

Sonda je skript, který projede celou oblast, změří odchylky od pravidel a od podkladů, vypíše místa a uloží počty do `docs/sondy/<jméno>.json`.
Po opravě generátoru se pustí znovu a vypíše, kolik nálezů bylo předtím. Zadání Ondřeje (22. 12. 2026) je v `docs/ZADANI.md`.

| Sonda | Skript | Stav |
|---|---|---|
| 1 auto: povrch, značení, křižovatky, zastávky, provoz | `tools/sondy/auto.py`, dráhy vozidel `test/provoz.mjs` | běží, opravy rozpracované |
| 2 tramvaj: koleje, troleje, zastávky, tunely, točny | `tools/sondy/tram.py` | čeká |
| 3 chodec: cesty, svahy, vchody, branky, stromy a mobiliář | `tools/sondy/chodec.py` | čeká |
| 4 dron: tvary domů, střechy, balkony | `tools/sondy/dron.py` | první část: domy, které v modelu chybějí |
| 5 architekt: zatřídění, dispozice, garáže | `tools/sondy/architekt.py` | čeká |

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

## Nálezy, které změnily generátor
| Datum | Sonda | Nález | Příčina | Oprava |
|---|---|---|---|---|
| 22. 12. 2026 | auto | 119 úseků ulic, 6,3 km, vede po chodníku nebo po trávě | nepoužité linie obrubníků | `plochy.py` dělí plochy liniemi, `druhy.py` je zařadí podle důkazů |
| 22. 12. 2026 | auto | 51 km čar širokých 0,5 m | šířka měřená na snímku 10 cm | `znaceni5.py`, `retezy.py` |
| 22. 12. 2026 | dron | 93 domů z mapy bez modelu, 5 ha | podklady starší než zástavba | `zastavba.py` (rozpracováno) |
