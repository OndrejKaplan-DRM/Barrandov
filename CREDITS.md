# Cizí data a díla

Strojově v `credits.json`. Vozidla, výdejní boxy a čerpací stanice jsou vlastní tvary bez značek.

| Co | Autor | Licence | Zdroj | K čemu |
|---|---|---|---|---|
| Digitální technická mapa Prahy, 3D model budov a mostů, fotogrammetrická síť 2023, protihlukové stěny | IPR Praha | CC BY 4.0 | https://geoportalpraha.cz | obrubníky, vozovky, půdorysy, tvary domů, mostovky; ze sítě jen odečty oken, lodžií a barev |
| DMR 5G, DMP 1G, Ortofoto ČR, RÚIAN | © ČÚZK | CC BY 4.0 | https://geoportal.cuzk.cz | terén, výšky stromů, barvy střech, adresy, stáří a druh staveb; v technické mapě vrstevnice, parcely, údaje o stavbách, ulice, chráněná území a měřické body |
| OpenStreetMap | přispěvatelé OpenStreetMap | ODbL 1.0 | https://www.openstreetmap.org/copyright | síť ulic a cest, místa, podchody, turistické značky a cyklotrasy |
| Jízdní řády PID (GTFS) | ROPID | otevřená data | https://pid.cz/o-systemu/opendata/ | tramvaje a autobusy |
| Uliční snímky Panoramax | autoři u snímků, hlavně Ondřej Lopatka | CC BY-SA 4.0 | https://panoramax.xyz | jen k ověření tvarů a měření barev, snímky nejsou součástí programu; 907 kopií beze změny s autorem a odkazem u každé je ve větvi `fotky`, dvojice fotka × model v `docs/faze/` |
| Fotografie zastávek a tramvají na Wikimedia Commons | autoři u snímků (seznam v docs/PREDLOHY.md) | CC BY-SA, CC BY | https://commons.wikimedia.org | jen předloha pro tvary a barvy zastávek, lávek a tramvají, snímky nejsou součástí programu; 41 odkazů s autorem a licencí v `tools/fotky/commons.csv` |
| Rocketbox | Microsoft | MIT | https://github.com/microsoft/Microsoft-Rocketbox | postavy a jejich pohyb |
| EZ-Tree | Daniel Greenheck | MIT | https://github.com/dgreenheck/ez-tree | tvary stromů |
| Materiály povrchů | Poly Haven | CC0 | https://polyhaven.com | asfalt, dlažba, omítka, tráva: barva, sklon a drsnost |
| Křivka ACES (vstupní a výstupní matice a její lomená náhrada) | Stephen Hill, BakingLab (Matt Pettineo) | MIT | https://github.com/TheRealMJP/BakingLab | filmové převedení jasů v `src/post.js` |
| Three.js r188 | autoři three.js | MIT | https://threejs.org | vykreslování |
| Barlow Semi Condensed | Jeremy Tribby | OFL 1.1 | https://github.com/jpt/barlow | písmo |
| Routed Gothic (upravené jako „Barrandov Výkres“) | Darren Embry | OFL 1.1 | https://webonastick.com/fonts/routed-gothic/ | písmo a popisky technické mapy; doplněná písmena ď ť, znaky △ ▽ ≈ ⌀ a čitelnější jednička |
| Zvuky: 126 nahrávek (kroky, ptáci, psi, děti, vozidla, tramvaj, počasí, zvony, siréna) | 97 autorů na Freesound, seznam v `docs/zvuky_autori.csv` | CC0 1.0 | https://huggingface.co/datasets/benjamin-paine/freesound-laion-640k | `src/nahravky.js`; výřezy, srovnaná hlasitost, smyčky |
| Fotografie psů na Wikimedia Commons | autoři v `docs/CHODCI.md` | CC BY-SA, CC BY | https://commons.wikimedia.org | jen kontrola poměrů těla, snímky nejsou součástí programu |
| CLAP, Whisper, Silero VAD | LAION; OpenAI a SYSTRAN; Silero | Apache 2.0; MIT; MIT | https://github.com/SYSTRAN/faster-whisper | jen při výrobě dat: výběr zvuků a kontrola, že v nich není řeč; v programu nejsou |
| Ultralytics YOLO11s-OBB | Ultralytics | AGPL-3.0 | https://github.com/ultralytics/ultralytics | jen při výrobě dat: poloha zaparkovaných aut ze snímku; v programu není |
| Electron | OpenJS Foundation | MIT | https://www.electronjs.org | obal pro Windows |
