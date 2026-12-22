# Architektura (zatím stav první verze)

`index.html` → `src/start.js` (volba kvality, smyčka) → `src/main.js` (`boot`, `frame`, `simulate`).

| Oblast | Moduly |
|---|---|
| Svět | `world.js` (terén, domy, okolí), `props.js` (lampy, koleje, tunely, zastávky, zdi), `voda.js`, `vchody.js`, `semafory.js`, `veg.js` |
| Obloha a světlo | `env.js` (čas, počasí, expozice), `sky.js`, `shadow.js`, `glsl.js` (společné osvětlení), `post.js` |
| Pohyb | `trams.js` (poloha = funkce času podle jízdního řádu), `traffic.js`, `walkers.js`, `people.js`, `vehicles.js`, `parked.js` |
| Rozhraní | `ui.js`, `mapa.js`, `kamera.js`, `prohlidka.js`, `zvuk.js` |
| Data | `assets.js`, `worker.js` |

Pořadí výroby dat první verze: `docs/STAV_v1.md`.
