# Barrandov pro Unreal Engine 5

Stejný svět jako ve verzi 2.3.1 pro prohlížeč (4,5 × 2,8 km, domy jako čisté tvary s otvory oken, mosty, podchody a průchody), ale kreslený Unrealem: Lumen, Nanite, objemové mraky a mlha, skutečné stíny lamp a slunce. Dodávají se data a program, který si svět v editoru sám postaví.

**Poctivě předem:** Unreal jsem k dispozici neměla, takže projekt v něm ještě nikdy neběžel. Ověřila jsem, co šlo bez něj (oddíl Co je ověřené). Při prvním otevření se proto může něco nepovést. Stavba se u chyby nezastaví, zapíše ji a pokračuje; pošli mi pak soubory `Saved/Barrandov/vysledek.txt` a `zaznam.txt` a opravím to.

## Co potřebuješ

- Unreal Engine 5.8 (z Epic Games Launcheru). Mělo by stačit i 5.5 a novější.
- Windows 10/11 a grafiku s DirectX 12, rozumně od RTX 2070 nebo RX 6700. Na notebooku s integrovanou grafikou to plynule nepojede, tam je lepší verze v prohlížeči.
- 32 GB paměti a zhruba 20 GB místa. Visual Studio ani překlad není potřeba.

## Jak začít

1. Rozbal zip do krátké cesty, třeba `C:\Barrandov`. Vznikne složka `BarrandovUE`.
2. Otevři `BarrandovUE.uproject`. Když se editor zeptá na jinou verzi, vyber svoji (pravé tlačítko na souboru → Switch Unreal Engine version).
3. Editor se zeptá, jestli má svět postavit. Potvrď. Importuje se asi 50 textur a 2 000 modelů, počítej s 30 až 90 minutami podle počítače (odhad). Jde to přerušit; příště se naváže.
4. Simulace se pak spustí sama. První minuty se ještě překládají shadery, obraz se postupně zlepšuje.

## Ovládání

- Pohyb: pravé tlačítko myši a WASD, kolečko mění rychlost. Klávesa **G** skryje značky editoru, **F11** celá obrazovka.
- Nabídka **Barrandov** v horní liště: čas, rychlost, roční období, počasí, hustota provozu, kabina tramvaje a prohlídka z výšky.
- Funguje i tlačítko Play; simulaci dál řídí Python v editoru, takže samostatný `.exe` z projektu zatím udělat nejde.
- Z konzole Pythonu: `import barrandov as b; b.cas(20.5); b.pocasi('dest'); b.kamera('kabina'); b.rychlost(60); b.hustota(210, 300)`
- Před konkrétní dům tě postaví `b.adresa('Voskovcova 1130/26')`. Stačí i kus názvu ulice.

## Co je uvnitř

| Složka | Obsah |
|---|---|
| `Zdroj/site` | povrch se skutečnými obrubníky, domy s vyříznutými otvory oken, mosty, schodiště, podchody, zdi, koleje, vozidla, stromy, lidé (vlastní formát, cm, osy Unrealu) |
| `Zdroj/tex` | materiály povrchů, okolí za hranicí oblasti, oblečení, kosti postav (`kosti.exr`) |
| `Zdroj/*.json` | síť ulic a chodníků, trať, jízdní řády, rozmístění, adresy 2 660 vchodů |
| `Content/Python/barrandov` | `stavba` (import), `materialy` a `shadery` (HLSL), `obloha`, `tramvaje` a `rozestupy` (tramvaje drží odstup, smyčky mají tři koleje), `provoz`, `chodci`, `jadro` (běh), `nabidka` |

Tramvaje a autobusy jedou podle jízdního řádu PID, auta podle modelu IDM se skutečnými přednostmi, chodci po skutečných chodnících. Postavy se hýbou přímo ve vertex shaderu z kostí uložených v textuře. V každém rozsvíceném okně je spočítaný pokoj. **Co je jen ve verzi pro prohlížeč a v programu pro Windows:** chůze z pohledu chodce se srážkami, nastupování otevřenými dveřmi, baterka, fotoaparát, dron, vlaky, psi a kočárky, zvuky, nové schody a podesty u vchodů a karty domů. Tady se svět prohlíží kamerou editoru.

Semafory řídí v simulaci jednu křižovatku; na ostatních světla jen blikají oranžově a auta si dávají přednost podle značek.

## Co je ověřené

- Všechna volání Unrealu proti popisu jeho rozhraní pro Python (existence tříd, funkcí, vlastností a výčtů). Geometry Script v tom popisu není, jeho funkce a parametry jsem porovnala s dokumentací Epicu.
- Celá stavba a minuta simulace (den, bouřka, sníh, noc, kabina, zrychlení) proti náhradnímu modulu: 0 chyb, 2 291 modelů, textur a materiálů, 4 369 objektů ve světě.
- Geometrie, orientace stěn, UV a materiály vykreslené mimo Unreal; všechny shadery (36) se po převodu do GLSL přeložily.
- Tramvaje: celý den podle jízdního řádu (947 spojů), nikdy nejsou dvě v sobě, zpoždění 99 % vozů do 41 s, nejvýš 61 km/h.
- Provoz: 16 běhů po 400 s se 160 auty. V patnácti se nic nezaseklo, v jednom se tvořila pomalá fronta, která se ale hýbala.

Neověřené: skutečný překlad shaderů a import v enginu, vzhled světla, výkon na grafice, doba stavby.

## Když něco nejde

| Co vidíš | Co s tím |
|---|---|
| Nabídka Barrandov chybí | Edit → Plugins: zapni Python Editor Script Plugin a Geometry Script, restartuj editor |
| Šedá mřížka místo materiálu | Shadery se ještě překládají (ukazatel vpravo dole). Když to zůstane, pošli `zaznam.txt` |
| Stavba spadla v půlce | Otevři projekt znovu a potvrď stavbu, hotové věci přeskočí |
| Sekání | Provoz → Klidný; Settings → Engine Scalability → High; vypni mraky (aktér Mraky) |
| Po překliknutí jinam se simulace zpomalí | Editor Preferences → Performance → vypni Use Less CPU when in Background |
| Máš RTX a chceš víc | Project Settings → Rendering: Support Hardware Ray Tracing a Use Hardware Ray Tracing when available |

## Zdroje a licence

Skutečné jsou půdorysy, výšky a patra domů, ulice a jejich povrch (technická mapa Prahy), koleje, mosty, schody, zastávky, stromy, adresy a jízdní řád. Okna, lodžie a barvy 404 domů sídliště jsou odečtené z leteckých snímků a srovnané do typových modulů; zbytek domů má okna dopočítaná podle druhu a počtu pater. Vymyšlené jsou auta a lidé, pokoje za okny, obsazenost a čísla vozů. Vozidla jsou vlastní tvary bez značek.

- © ČÚZK: DMR 5G, DMP, Ortofoto ČR
- datový podklad © IPR Praha, CC BY 4.0: 3D model a mesh, mosty 3D, technická mapa, geoportalpraha.cz
- © OpenStreetMap contributors, ODbL: ulice, chodníky, koleje, adresy (z RÚIAN)
- PID/ROPID: jízdní řády GTFS (platnost 21. 12. 2026 – 3. 1. 2027, použité celý rok)
- Poly Haven (CC0): povrchy; EZ-Tree (MIT): stromy; Microsoft Rocketbox (MIT): postavy a pohyby
