# CLAUDE.md – instrukce pro AI (čte se automaticky)

**Barrandov**: chodicí a jezdicí 3D model pražského sídliště Barrandov z otevřených dat, v prohlížeči (Three.js) a jako program pro Windows;
stejný svět se vyváží do Unreal Engine 5. Zadavatel: Ondřej Kaplan (česky, tyká se, „Ondro“; AI vystupuje jako „Kristína“, ženský rod).
Cíl, na kterém záleží: **co nejvěrnější a nejrealističtější vzhled a žádné zjevné chyby**. Všechny Ondřejovy připomínky: `docs/ZADANI.md`.
**Výchozí materiál je verze 3.0.0** (2. 1. 2027): grafická přestavba po fázích hotová, dál se vylepšuje podle jeho kontroly.

**Než začneš, přečti:** `TODO.md` (stav a plán), `docs/PAMET.md` (co z kódu nepoznáš: prostředí, kódování, naladění obrazu, pomůcky), `.std/lessons.md`, `.std/digest.md` (Varování), `DECISIONS.md` (proč to tak je),
podle úkolu `ARCHITECTURE.md`, `docs/PODKLADY.md` (odkud jsou data a jak je stáhnout), `docs/FOTKY.md` (fotky skutečného Barrandova), `docs/SPEC.md` (fáze a rozpočet), `docs/UZLY.md` (mosty, podchody, průchody, garáže),
`docs/unreal/POZNATKY.md` (Unreal).

## Začátek a konec sešny
1. Připoj `OndrejKaplan-DRM/STANDARDS` (`add_repo`, push) a naklonuj ho; nástroj `python3 <standards>/scripts/std.py`.
2. `git config core.hooksPath tools/hooks` (uložení kódu bez nového záznamu v deníku neprojde).
   `std session start "co dnes" --repo .` → práce → `std log exp|dec|bug|warn|win …` při události, ne na konci a ne v dávce. Ondřej to musel připomenout víc než desetkrát. Po každém hotovém kroku commit a push.
3. Konec: `std session end "shrnutí"`, nové lekce do `.std/lessons.md`, aktualizuj `TODO.md`,
   `sh tools/vydani/denik.sh` (spojí deník do STANDARDS), po přepočtu dat `sh tools/vydani/zaloha_mezi.sh`, commit a push.
4. Commituj a posílej často: kontejner se restartuje a co není v Gitu, je pryč.

## Kde co je
| Co | Kde |
|---|---|
| Aplikace (ES moduly) | `src/`, vstup `src/start.js`, stránka `web/index.html`, zkušební stránka `web/dev.html` |
| Výroba dat (Python, C) | `tools/gen/` (podklady), `tools/gen2/` (svět verze 2, vše naráz `sestav_svet.sh`), `tools/uzly/` (víceúrovňová místa) |
| Sestavení stránky a programu | `tools/sestav.py` → `dist/` |
| Vývoz pro Unreal | `tools/unreal/`, projekt `unreal/BarrandovUE/` |
| Program pro Windows (Electron) | `shell/`, sestavuje `.github/workflows/windows.yml` |
| Sondy (kontrola světa proti skutečnosti) | `tools/sondy/`, popis `docs/SONDY.md`, výsledky `docs/sondy/` |
| Zkoušky | `test/`, svět `test/svet.py` |
| Běhová data (nejsou v `main`) | větev `data` (jeden commit, přepisuje se) |
| Mezivýsledky přepočtu a fotky skutečných míst | větve `mezivysledky` a `fotky`, přehled větví v `docs/PAMET.md` |
| Vydání stránky a programu | `tools/vydani/`, postup v `TODO.md` |
| Pracovní podklady (GB, jen v kontejneru) | `$BARRANDOV_DATA`, výchozí `/home/claude/barrandov/data` |

## Souřadnice
UTM 33N, počátek O = (455400, 5542500). Scéna: x = E − 455400, z = −(N − 5542500) (jih +), y = výška − 300 m. Unreal: X = 100·x, Y = 100·z,
Z = 100·y (cm). Vpravo od směru jízdy (dx, dz) je (−dz, dx). Instance: úhel `a`, místní +z → (sin a, cos a) v (x, z).

## Pracovní složka v kontejneru
`/home/claude/barrandov`: `web/` (`js` → `src/`, `data/` vyrobená data, `lib/`, `font/`), `v2/` mezivýsledky, `data/` podklady (`$BARRANDOV_DATA`). V nové sešně:
`git clone` → data z větve `data` stačí na práci s aplikací; na přepočet světa rozbal do `v2/` větev `mezivysledky` a stáhni podklady,
které krok potřebuje (`docs/PODKLADY.md`, jednotky GB).

## Zkoušky
`test/`: `h.mjs` (server a prohlížeč bez grafické karty), `v.mjs` (snímky z daných pohledů), `hra.mjs` (pohyb, čas, vůz, auto, tunel, rozhraní), `volani.mjs`
(počet kreslení), `prof.mjs`. Změna vzhledu = snímek ze stejného místa před a po, a **podívat se na něj**. Změna světa = `python3 test/svet.py`.
V aplikaci: klávesa `J` zkopíruje odkaz na místo (`#m=x,y,z,směr,sklon`), `#dev` ukáže souřadnice a počty kreslení. Ondřej tak může poslat přesné místo chyby.

## Pravidla
0. U každé vrstvy vědět, jestli popisuje **pohled shora**, nebo **stav na zemi** (pod mosty, v podchodech, v podloubí). Viz `docs/UZLY.md`.
1. Tvary z přesných podkladů a ze stavebních zvyklostí, ne z obrázků. Fotografie slouží k měření barev, typů a rozmístění, nikdy jako textura domu.
2. Google Earth a Street View nepoužívat jako zdroj (podmínky zakazují obkreslování); náhrada: technická mapa, 3D síť IPR, snímky Panoramax.
3. Každý vnější zdroj do `CREDITS.md` a `credits.json`. Vozidla jsou vlastní tvary bez značek.
4. Shadery: žádné derivace ani `texture()` uvnitř podmínek (D3D11 ve Windows pak počítá obě větve); jedno kreslení pod 2 s (TDR).
5. Zkoušet všechny úrovně kvality, hlavně `usporna` (Lenovo T460, HD 520).
6. V sandboxu není grafika ani zvuk: snímky za sekundu a poslech neověříš, napiš to.
7. Repo je veřejné: žádné osobní údaje, žádné klíče.
