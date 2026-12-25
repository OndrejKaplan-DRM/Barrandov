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

## Stav 25. 12. 2026, 10:08

Na stránce (artefakt verze `1798189235-5def`, vydaná kopie `/home/claude/w`): rozcestník, celý výkres, panel vrstev, filtr jistoty, tři pohledy, Rentgen jako lupa kolem kurzoru, Pod povrch,
karta domu a parcely, rozložení domu po patrech, panel „Z čeho jsem vycházela“ s podklady po jednom, razítko s měřítkem a souřadnicemi, kóty, turistické značky, síť S-JTSK.
Zkouška `node test/rezimy.mjs` na počítači ✓; na telefonu (`mobil`) klepnutí na dům zatím minulo cíl.

Chybí, v tomto pořadí:

1. **Ověřit přechod výkres → procházka** (zkouška `/tmp/w5.mjs`: `waitForFunction` potřebuje `polling: 1000`, jinak čeká na nahrazený `requestAnimationFrame` a vyprší; běh trvá 5–9 minut) (tlačítko „Virtuální procházka odsud“ a „Podívat se v procházce“, funkce `naMisto` v `src/start.js`). V sandboxu skutečná smyčka zamrzne, zkoušet s nahrazeným `requestAnimationFrame` nebo `window.__TEST`. A cesta zpět: v procházce chybí tlačítko „Technická mapa“ (nabídka v `ui.js` → `struktura({ x, z, roz })` ze `start.js`).
2. Měření vzdáleností a ploch, řez A–A′ s profilem terénu a domů (výšky už jsou v paměti: `S.V.at`, `S.str`).
3. Vodorovné značení (vrstva `znac` je prázdná), počty u vrstev bez čísla (`zast, dstr, dpat, dbal, uskl, trol, nast, bude, cykl`).
4. Telefon: karta a panel projít okem; klepnutí na dům.
5. Rozložený dům: výplně podlah, ať jsou patra čitelná; hrany domu se táhnou přes mezery.
6. Volba barev sítí podle normy, hledání ulice a čísla, tisk nebo uložení obrázku, letecký snímek jako podklad.
7. CREDITS (Routed Gothic OFL, RÚIAN), CHANGELOG, `std map`, `std check --ratchet`, data do větve `data`, vydání pro Windows.
