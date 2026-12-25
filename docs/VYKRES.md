# Technická 3D mapa („Barrandov - Architektonická 3D struktura“)

Druhý režim stránky podle zadání z 25. 12. 2026 (docs/ZADANI.md, body 16–17): celý Barrandov jen jako výkres. Turistická a katastrální mapa,
vrstevnice, sítě, čísla, kóty a vnitřky domů. **Čím tmavší čára, tím jistější údaj.** Realistická grafika se v tomto režimu nenačítá.

## Jistota (4 odstíny)

| Stupeň | Odstín | Význam |
|---|---|---|
| 0 | černá | změřeno nebo úřední evidence (technická mapa, RÚIAN, 3D model města, PID) |
| 1 | tmavá šedá | dopočítáno z měření (vrstevnice, výšky, patra) |
| 2 | střední šedá | přečteno z fotek a snímků (okna, balkony) |
| 3 | světlá šedá | odhad podle zvyklostí (byty, sklepy, garáže, průběh vedení mezi poklopy) |

## Výroba dat (`tools/struktura/`, pouštět v této složce, celé asi 3 minuty)

```text
python3 stahni_katastr.py      # parcely, území, ulice, body (jednou) → data/struktura/*.pkl
python3 stahni_site.py 115     # průběh sítí z IPR; server od 24. 12. zavírá spojení bez odpovědi
python3 pismo.py               # písmo a tabulka znaků (Routed Gothic, OFL) → font/vykres.woff2, vykres_pismo.webp, pismo.json
python3 mapa.py                # vrstevnice, parcely, technická mapa, ulice, území → vykres_mapa.bin, v2/vykres_mapa.json
python3 domy.py                # plochy a hrany domů, patra, okna, balkony → vykres_domy.bin, v2/vykres_domy.pkl (číslování domů)
python3 registr.py             # RÚIAN pro karty, číslo parcely po metru → vykres_registr.bin, vykres_parc.webp
python3 vnitrky.py             # sekce, schodiště u vchodů, garáže → doplní vykres_registr.bin (vždy po registr.py)
python3 stavby.py              # mosty, stanice, tunely, koleje, stožáry, lampy → vykres_stavby.bin
python3 body.py                # stromy, znaky sítí, odhad vedení, měřické body, fotky → vykres_body.bin
python3 texty.py               # vrstvy, popisky → vykres_texty.bin (vždy po mapa.py a po změně vrstvy.py)
cd /home/claude/barrandov/gen && python3 pack.py
```

Seznam vrstev (jméno, zdroj, jistota, tloušťka, čárkování, měřítko) je jen v `tools/struktura/vrstvy.py`; pořadí = číslo vrstvy v datech, po změně pořadí vyrobit vše znovu.
Hotová data jsou i ve větvi `vykres-data`.

## Kód (`src/struktura/`)

| Soubor | Co dělá |
|---|---|
| `hlavni.js` | třída `Struktura`: načtení po částech, ořez bloků 256 m, kreslení jen při změně, druhý průchod skrytých hran |
| `cary.js` | čáry stálé tloušťky (instance 8 × uint16), tabulka vrstev v textuře, jistota → odstín, čárkování, lupa Rentgenu, rozložený dům |
| `teren.js` | papír ve tvaru terénu, 4 hustoty, tóny druhů povrchu z `tridy.webp` |
| `domy.js` | plochy domů, hrany, podlahy pater, okna a balkony z tabulek stěn, průchod s čísly domů pro výběr (`MI`) |
| `popisky.js`, `texty.js` | písmo z tabulky vzdáleností; co se kam píše |
| `znaky.js` | stromy, znaky sítí, měřické body, místa fotek |
| `vnitrek.js`, `../dispozice.js` | byty, schodiště, výtahy, sklepy, garáže; typické patro přes střechu při pohledu shora |
| `kamera.js` | posun, otáčení, přiblížení ke kurzoru, WASD; Perspektiva, Axonometrie, Půdorys (dlouhé ohnisko) |

Zkouška: `W=1400 H=860 node test/vykres.mjs pohledy.json a,b` → `/tmp/k_*.jpg` (stránka `web/dev_vykres.html`), snímek 0,3–1,5 s i bez grafické karty.

## Stav 25. 12. 2026, 9:55

Hotové a prohlédnuté okem: vše výše. Chybí, v tomto pořadí:

1. `koty.py` + kreslení: rozměry a výšky domů, šířky ulic, výškové kóty na křižovatkách, schody (počet × výška / šířka stupně z `reseni.pkl`), mosty; turistické značky a cyklotrasy (OSM relace v `data/osm.json`), místa (`site.json` poi), síť S-JTSK po 100 m (pyproj EPSG:5514 → 32633). Vrstvy `vkot`, `kdom`, `kuli`, `tzna`, `cykl`, `mist`, `jtsk`, `znac`, `dvch` jsou v seznamu, ale zatím prázdné.
2. Rentgen: střed lupy = první zásah pod kurzorem (terén nebo dům; výšky střech `strechy.webp`), ne bod na zemi uprostřed obrazu. Teď se u vysokého domu lupa ztratí za ním.
3. Rozložená axonometrie vybraného domu (`uRozl` je v shaderech hotové): spustit z karty domu.
4. Obsluha: panel vrstev s ukázkou čáry, počtem a zdrojem; legenda jistoty jako filtr; Rentgen, Pod povrch; karta domu, parcely, ulice; měření; řez A–A′; panel „Z čeho jsem vycházela“; razítko s měřítkem a souřadnicemi; telefon.
5. Rozcestník na začátku stránky: „Barrandov - Architektonická 3D struktura“ a „Barrandov - virtuální procházka“; přepínání zachová místo; `#struktura` a `#prochazka` v odkazu; v `test/h.mjs` doplnit `#prochazka`.
6. `tools/sestav.py`: moduly v podsložce `js/struktura` (cesta ke knihovně), data `vykres_*`; zkouška sestavené stránky, artefakt.
7. Zdroje do CREDITS (Routed Gothic, RÚIAN parcely), CHANGELOG, `std map`.
