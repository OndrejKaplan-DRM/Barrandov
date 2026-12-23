# Víceúrovňová místa („uzly“): mosty, podchody, průchody, garáže, drobné stavby

Podnět (Ondřej, 22. 12. 2026): pod mostem přes Štěpařskou vedla falešná příčná cesta a jelo po ní auto; ve skutečnosti tam jsou jen schody
k zastávce. **Příčina:** technická mapa je pohled shora. Dlažba mostovky se proto otiskla i na zem pod mostem, a to u všech 48 mostů a lávek.

## Postup nástroje (`tools/uzly/`)
```text
najdi.py      kde: hledá uzly ve 4 zdrojích (3D mosty, technická mapa, OSM, RÚIAN) → v2/uzly/uzly.json
spis.py       spis uzlu: ortofoto | technická mapa se skrytými hranami | terén a vrstevnice | řezy | uliční snímky
posudky.json  co rozhodl člověk nebo AI při pohledu na spis (vynechat, výška, druh fasády) i s důvodem
resic.py      geometrie všech uzlů → plochy.pkl (povrch na zemi), reseni.pkl, web/data/uzly.json
kontrola.py   9 měřitelných pravidel, návratový kód 1 při porušení; -v vypíše i místa v kulisách
```
`python3 spis.py most:1000163`, přehled `python3 spis.py prehled list.jpg id id …`. Skript sám žádný jazykový model nevolá: počítá, skládá
spisy a hlídá pravidla. Posouzení spisu dělá ten, kdo s nástrojem pracuje (Claude, člověk), a jeho závěr se ukládá do `posudky.json`,
takže další běh rozhoduje stejně.

## Odkud se ví, co je pod mostem
1. **Skryté hrany** technické mapy: geodeti zaměřili i hrany shora neviditelné (kódy 71810 okraj vozovky, 81810 okraj chodníku, 60409 schody,
   71430 opěra, 61810 podchod nebo průjezd). To je nejsilnější důkaz.
2. **Protilehlá ústí:** silnice, chodník a trať na krajích mostovky se spojí pásem stejné šířky; co má ústí jen na jedné straně, je svah.
3. **Výškopis:** světlost pod 1,9 m nebo slepá vozovka znamená zpevněný svah, ne cestu.
4. **Uliční snímky** (Panoramax) jen na ověření. Google Earth a Street View se nepoužívají: podmínky zakazují obkreslování do vlastních modelů.

## Druhy a řešení
| Druh | Řešení | Modul |
|---|---|---|
| mosty, lávky (48 z 3D modelu města, 23 z mapy: `gen2/mosty_navic.py`) | povrch pod mostem, srovnaná cesta, pilíře s příčníky, schody k zastávce, zábradlí na mostovce | `mostni.py`, `gen2/stavby_uzly.py` |
| dvory na střeše podzemní garáže (2) | rovina ve výšce naměřeného povrchu, opěrná zeď, zábradlí, schody | `resic.py dvory()`, `gen2/stavby_uzly.py` |
| podchody (12) | tubus s obkladem a světly, zapuštěná rampa nebo ramena, zdi, portál v náspu | `podchody.py` |
| průchody, průjezdy, podloubí, výklenky (126) | otvor ve stěně domu, strop, sloupy, dlažba, zákryt oblohy | `pruchody.py`, `gen2/budovy.py` `Otvory` |
| schodiště (450 ramen) | ramena a soustavy se společným sklonem, podesty, madla | `schodiste.py` |
| garáže, trafostanice, kůlny | druh podle RÚIAN, čelo podle toho, kam vede cesta; vrata běžných rozměrů, za vraty není okno | `gen2/drobne.py` |
| výdejní boxy, čerpací stanice, stání na vozíky, přístřešky | běžné rozměry výrobků, bez značek | `gen2/drobne.py` |
| velké garáže a protihlukové stěny | tvar podle uličních snímků; garáž s auty na střeše je sjízdná plocha | `gen2/velke.py`, `gen2/auta_park.py` |
| zastávka K Barrandovu | textilní plachta z výškového modelu, sloupy a lana | `gen2/velke.py` `membrana` |
| nové ulice (2,7 km) a chodníky (5 km) | OSM potvrzené ortofotem tam, kde technická mapa ještě kreslí staveniště | `doplnky.py` |

## Pravidla kontroly
vozovka pod mostem má dvě napojení · světlá výška · rozměry stupňů · auta po vozovce a plynule · předměty mimo schody a rampy ·
vchody dosažitelné z terénu · rampy podchodů vycházejí na povrch · stěny domů míří ven · na mostech nerostou stromy.

Meze nejsou nulové tam, kde se zdroje rozcházejí o decimetry (stupně 12 ze ~450, vchody 5 z 2 305). Kulisy za hranicí oblasti (x ≥ 1 240 m) se počítají zvlášť.

## Poučení
- Než se začne kreslit, zeptat se u každé vrstvy: **je to pohled shora, nebo stav na zemi?** Rastr výšek, třídy povrchu, značení i stromy
  musí každý použít tu správnou (`plochy0.pkl` shora, `plochy.pkl` na zemi). Koruny stromů se hledají z pohledu shora, jinak se mostovka tváří jako strom.
- Stěny 3D modelu města mimo sídliště míří normálou dovnitř (2 728 domů). Pozná se to paritou průsečíků paprsku (`budovy0.orientuj`).
- Strop průchodu se srovnává s podlahou prvního patra domu nad ním (`resic.stropy_podle_pater`), jinak rám zakryje spodek oken.
- Lávka jen pro pěší je v grafu cest obyčejná hrana: chodec potřebuje výšku z mostovky (`pe[5]`), ne z terénu.
