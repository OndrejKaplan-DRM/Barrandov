# Podklady: co, odkud, jak

Všechno se stahuje bez přihlášení. Ze sandboxu fungují přímo `curl`/`urllib`.

| Podklad | Služba | Licence | Skript |
|---|---|---|---|
| **Digitální technická mapa Prahy**: využití ploch (15), budovy (14), linie (10: obrubníky, ploty, zdi, schody…), body (9: sloupy, trakce, patníky) | `gs-pub.praha.eu/arcgis/rest/services/dtmp/dtmp/MapServer/{9,10,14,15}/query` (max 1 000 na dotaz, `outSR=32633`) | © IPR Praha, CC BY 4.0 | `dl_dtm.py` |
| **Uliční snímky** (7 989 ks, 2019–2026, poloha a azimut) | `api.panoramax.xyz/api/search?bbox=…&limit=1000` | CC BY-SA 4.0, autoři u snímku (hlavně Ondřej Lopatka) | `foto.py` |
| Budovy 3D (LOD2) | IPR, ArcGIS Hub | © IPR Praha, CC BY 4.0 | `bud3d.py` |
| 3D síť s texturami (2023) | IPR, I3S | © IPR Praha, CC BY 4.0 | `i3s.py`, `dl_hero.py` |
| Terén DMR 5G, povrch DMP, ortofoto | `ags.cuzk.gov.cz` | © ČÚZK, CC BY 4.0 | `dl_cuzk.py` |
| Ulice, koleje, POI | OpenStreetMap | © OpenStreetMap contributors, ODbL | `dl_osm.py` |
| Jízdní řády PID | `data.pid.cz/PID_GTFS.zip` | ROPID, otevřená data | `gtfs.py` |
| Materiály | Poly Haven | CC0 | `detail.py` |
| Lidé | Microsoft Rocketbox | MIT | `lide/` |
| Stromy | EZ-Tree | MIT | `strom/` |

`foto.py výstup.jpg x z [počet] [min] [max]` složí snímky mířící na zadané místo scény. Je to náhrada Street View pro ověřování.
