# Architektura (verze 2)

`web/index.html` → `src/start.js` (volba kvality, postup načítání, smyčka; nastavení má schéma v `src/nastaveni.js`, klávesy v `src/klavesy.js`) → `src/main.js` (`boot`, `frame`, `simulate`; objekt aplikace `window.__B`).

## Aplikace (`src/`)
| Oblast | Moduly |
|---|---|
| Povrch a domy | `world.js` (výšky, třídy, prstence okolí, výběr plochy pod nohama), `povrch.js` (síť povrchu po buňkách 128 m a její shader), `domy.js` (analytická fasáda: okna, ostění, lodžie, parapety z tabulky panelů), `balkony.js`, `stavby.js` (mosty, stanice, zdi, ploty, garáže, drobné stavby), `uzly.js` (zakázaná místa, světla podchodů), `vchody.js`, `voda.js` |
| Zeleň | `veg.js` (stromy, keře, úrovně detailu), `proutky.js` (holé koruny zblízka jako čáry; vzniknou až v bezlistém období), `trava.js` |
| Obloha a světlo | `env.js` (čas, počasí, expozice), `sky.js` (mraky, řasy, hvězdy, záře města), `shadow.js` (kaskády, polostín), `glsl.js` (společné osvětlení, tunely), `objem.js` (objemová mlha se stíny), `zrcadlo.js` (odraz na hladině, která na obraze zabírá nejvíc), `pocasi.js`, `post.js` (zastínění, záře, měření expozice, ACES), `techniky.js` (dvanáct přepínačů v nastavení) |
| Pohyb | `trams.js` (poloha = funkce času podle jízdního řádu + zpoždění), `rozestupy.js` (vozy na společné koleji, výhybky, tři odstavné koleje smyček, druhé místo v zastávce), `traffic.js`, `srazky.js` (skříně vozů a jejich dveře, brzdění před lidmi, sražení, úhyby chodců), `vlaky.js`, `walkers.js`, `people.js`, `vehicles.js` (tvary vozů a vnitřek za okny), `interier.js`, `interier_tram.js` (15T a T3R.P podle fotek), `parked.js`, `zivot.js`, `semafory.js` (stožáry s výložníkem; fáze má `traffic.js`: `sigN`, `sigO`) |
| Hráč a rozhraní | `kamera.js` (chůze, skok, let, chůze jedoucím vozem, pád po srážce), `kolize.js` (zdi, ploty, stromy, sloupy, vozy jako obdélníky), `ui.js`, `mapa.js`, `prohlidka.js`, `zvuk.js` |
| Viditelnost | `vid/viditelnost.js` (jedno místo, které rozhoduje, co se kreslí, a počítá proč ne), `vid/obzor.js` (zakrývání), `vid/kusy.js`, `vid/rozmisteni.js`, `vid/pevne.js` (velké sítě a předměty po kusech), `vid/panel.js` (měření, zmrazený záběr), `vid/trasy.js`; popis, čísla a hraniční případy `docs/vykon/README.md` |
| Data a výkon | `assets.js`, `worker.js`, `rozbal.js` (rozdílové kódování sítí, společné s nástroji), `slij.js` (slévání vzdálených dávek), `spolecne.js`, `props.js` (koše, sloupy), `lampy.js` (šest typů lamp a mapa jejich světla), `tabule.js` (nápisy provozoven, malby na štítech, billboardy, portály) |

**Srážky.** `srazky.js` nesahá na jízdní řád: tramvaji před překážkou jen přičte zpoždění (`trams.zp`), `rozestupy.js` ho potom rozdělí na další vozy a postupně dožene.
Srážky hráče platí při čase 1× a jdou vypnout v nastavení. Chodci čtou dráhu vozu na 4 s dopředu (`vyhled`), ne jeho směr, jinak je srazí auto v zatáčce.

Kvality `usporna`, `stredni`, `vysoka`, `ultra`; rozlišení se samo snižuje, když snímek trvá přes 25 ms.

## Výroba dat (`tools/`, výstup do `$BARRANDOV_OUT`, výchozí `/home/claude/barrandov/v2`, a do `web/data`)
1. Stažení a první zpracování: `gen/dl_*.py`, `gen/dtm.py`, `gen/bud3d.py`, `gen/tram.py`, `gen/gtfs.py`, `gen/net.py`, `gen/foto.py`.
2. Fasády sídliště: `gen2/fasady1–3.py` (odečet pater, oken a lodžií ze sítě 2023), `fasady4.py` (druhé čtení stěn, kde první okna nenašlo),
   `pasy.py` (průčelí předsazená před ustoupené patro, domy 890000+), `fasady5.py` (třetí čtení: jediné viditelné patro, zakryté stěny, výběr lepšího čtení
   podle `fasady_shoda.py`), `fasady_rucne.py` (tabulka průčelí odečtených okem), `foto_barvy*.py`, `barvy.py` (barvy ze sítě, odstín ověřený uličním snímkem),
   `vlozky.py` (barevné výplně mezi okny, falešná okna na sytých stěnách).
   Pořadí: fasady1 → 3 → 4 → pasy → fasady5 → barvy → vlozky (~10 min); potom svět od `OD=budovy`.
3. Pohled shora: `gen2/plochy.py` → `plochy0.pkl`; značení: `znaceni*.py`, `retezy.py` (řetězy), `overeni.py` (vzor proti jasu na snímku).
4. **Celý svět jedním příkazem:** `gen2/sestav_svet.sh` (~40 min): `teren_dnes` → `domy_dnes` (+ `hmoty`) → `nastavby` → `dvory` → `ostrovy` → `bile_kraje` → `uzly/resic` (povrch na zemi `plochy.pkl`, řešení uzlů; místa překreslená podle snímku `rucne_plochy`, `dopravni_hriste`, `areal`, `namesti`) →
   `znaceni2` (+ `rucne_znaceni`) → `zbytky` (nátěr, který žádný řetěz nevysvětlil) → `stani` → `vyska` → `zdi_navic` (opěrné zdi, které mapa nevede jako zeď) →
   `koleje` (+ `smycky`: tři koleje obou smyček ze zaměřených os) → `uzly/teren` → `povrchy` → `tin` (síť povrchu s obrubníky) → `exp_povrch` → `budovy` (+ `sousede`, `opora`: společné stěny podle výšky střechy v místě styku; `slouceni`: klíny jedné stěny k sobě) → `vchody2` → `strecha_veci` → `kominy`, `stresni_okna`, `ploche_panely` (komíny, okna a panely na střechách; kreslí `stavby`) → `rastry` →
   `stavby` (+ `stavby_uzly`, `drobne`, `velke`, `dominanty`, `pamatky`, `dopravni_hriste`, `namesti`, `kulisy_film`, `zeleznice`, `nadrazi`, `strisky`: volné střechy, které model města vede jako domy) → `vlaky` (jízdy vlaků) → `stromy` (+ `telesa`: co by stálo uvnitř kresleného domu, jde ven) → `uzly/site` → `uzly/predmety` → `mobiliar`, `tabule` → `uzly/kontrola` → `laky` (barva auta dělená barvou země vedle něj) → `auta_park` → `pocty` → `daleko.mjs` (zjednodušení hrubé úrovně a bloky pro velkou dálku) → `gen/pack`.
   Okna vynechává `budovy.py` podle dveří a vrat z předchozího běhu, po změně půdorysů proto pustit dvakrát.
5. Vozidla: `gen2/auta.py` (pole vzdáleností) a `auta_lod.mjs`; lidé `gen/lide/`, stromy `gen/strom/`; holé koruny do atlasu `gen2/vetve.py`; barva, sklon a drsnost povrchů `gen2/textury.py`.

## Formáty (`web/data`)
Binární soubory jsou gzip v base64 (`.bin.txt`), protože hostitel stránky jiné binární typy nepodává. Úrovně povrchu: `t0` do 60–380 m, `t1` do 300–1 150 m, `povrch2` dál, `p_dalka` (bloky 512 m) za hranicí `dalka` v `KVALITA`. Buňky po 128 m: `p_i_j.txt` povrch,
`s_i_j.txt` stavby (sklad: 1. řádek JSON s odkazy, dál data). `domy.bin` všechny domy, `zaslona.bin` plné hmoty pro zakrývání (výška po 2 m, zmenšená o metr do stran; vyrábí ji `gen2/zaslona.mjs` po `pack.py`), `site.json` síť pro auta a chodce, `tram.json`, `bus.json`.

## Výstupy
`tools/sestav.py` složí `dist/` (jen čtené soubory) pro web, artefakt a program; `shell/` + `.github/workflows/windows.yml` z něj udělá `Barrandov.exe`.
Vývoz do Unreal Engine: `tools/unreal/`, popis `docs/unreal/POZNATKY.md`. První verze: `docs/STAV_v1.md`.
