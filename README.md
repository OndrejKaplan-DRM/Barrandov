# Barrandov

Chodicí a jezdicí 3D model pražského sídliště Barrandov z otevřených dat: domy, ulice, tramvaje podle jízdního řádu, auta, lidé, počasí, den a noc.
Běží v prohlížeči (Three.js) a jako program pro Windows; stejný svět se vyváží do Unreal Engine 5.

**Program pro Windows:** [Releases](https://github.com/OndrejKaplan-DRM/Barrandov/releases) → `Barrandov-….exe`, jeden soubor bez instalace a bez internetu.

![Sídliště Barrandov v podvečer](docs/obr/sidliste.jpg)

## Ovládání
W A S D chůze, myš rozhlížení, mezerník skok, Shift běh, pravé tlačítko přiblíží, kolečko vybírá nástroj (ruka, dalekohled, fotoaparát, baterka,
dron), dvojklik skočí na místo, E nastoupí a vystoupí (nebo projdi otevřenými dveřmi), M mapa, `,` a `.` rychlost času, H skryje ovládání, F1 nápověda.
Pozor na auta a tramvaje: brzdí jako skutečné a můžou tě srazit; jde to vypnout v nastavení (F10).

## Spuštění ze zdrojů
```text
git clone --branch data --depth 1 https://github.com/OndrejKaplan-DRM/Barrandov beh     # běhová data (150 MB)
python3 tools/sestav.py --data beh/data --cil dist                                      # stránka do dist/
python3 -m http.server -d dist 8000                                                     # http://localhost:8000
```
Program pro Windows sestavuje `.github/workflows/windows.yml` (zatlačení do větve `vydani`). Data se vyrábějí skripty v `tools/`, pořadí
popisuje `ARCHITECTURE.md`.

## Struktura
```text
src/        aplikace (ES moduly), vstup src/start.js
web/        stránka a styl
shell/      obal pro Windows (Electron)
tools/gen   stažení podkladů a první zpracování     tools/gen2   povrchy, domy, stavby, stromy, rastry
tools/uzly  mosty, podchody, průchody, garáže…      tools/unreal vývoz pro Unreal
unreal/     projekt Unreal Engine 5
test/       zkoušky v prohlížeči bez grafické karty
docs/       zadání, podklady, uzly, Unreal
```

## Data a licence
Kód MIT (`LICENSE`), cizí díla a data v `CREDITS.md`. Datový podklad © IPR Praha (CC BY 4.0), © ČÚZK, © přispěvatelé OpenStreetMap (ODbL),
jízdní řády © ROPID. Vytvořeno s pomocí AI (Claude).
