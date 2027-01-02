# Fotky skutečného Barrandova

Zásobník leží ve větvi **`fotky`** (346 MB, jeden commit, přepisuje se). Nikdy z něj nebrat texturu domu ani předmětu: slouží k měření barev, tvarů, rozmístění a ke kontrole, že model vypadá jako skutečnost.

```sh
sh tools/fotky/obnov.sh                                                   # stáhne větev a napojí ji na foto.py a faze.py
python3 -P tools/fotky/hledej.py zastavka=Poliklinika mesic=10..11 razeni=ostrost list=/tmp/v.jpg
python3 -P tools/fotky/hledej.py blizko=128,-166,40 vse=1                 # kolem místa scény, i nestažené
python3 -P tools/fotky/hledej.py domy_v_zaberu=168427                     # snímky, na kterých je určitý dům
python3 tools/gen/foto.py vystup.jpg x z 6 8 70                           # snímky mířící na místo, chybějící stáhne
```

| Složka | Obsah | Licence |
|---|---|---|
| `ulice/` + `ulice.csv` | 907 uličních snímků (šířka 2 048 bodů, část v plném rozlišení); popis má všech 7 989 snímků oblasti | Panoramax, CC BY-SA 4.0 |
| `prehled/` | 31 listů po 30 náhledech podle ulic: prohlédnout list je levnější než otevírat snímky | totéž |
| `fasady/` + `fasady.json` | kolmé obrazy stěn 1 539 domů, 1 bod = 8 cm, stav 2023 | © IPR Praha, CC BY 4.0 |
| `commons/` + `commons.csv` | 14 zmenšených fotek zastávek, lávky a tramvají; 41 odkazů na originály až 5 184 bodů | u každého řádku |

**Sloupce `ulice.csv`:** poloha ve scéně (`x`, `z`), `azimut` (opravený podle pohybu mezi snímky), datum a čas, ulice, zastávka do 90 m, `domy_v_zaberu` (čísla domů technické mapy), `misto_mereni` (01 až 21 z `tools/sondy/faze.py`),
počasí, jas, sytost, ostrost (pod 100 bývá rozmazané), expozice, clona, ISO, ohnisko, autor, odkaz.

## K čemu se co hodí
| Úkol | Kde začít |
|---|---|
| **Předměty** (lampy, zábradlí, přístřešky, automaty, skříně, kontejnery) | `prehled/`, potom `hledej.py zastavka=…`; rozměry z fotky podle rozchodu kolejí 1,435 m a úběžníku (`tools/gen2/prejezd.py`) |
| **Zastávky** | `commons.csv` (každá zastávka zblízka) a snímky z kabiny tramvaje: 323 záběrů z 3. 3. 2026 po celé trati do Hlubočep |
| **Domy**: patra, okna, lodžie, barvy | `fasady/<číslo domu>.webp`; barvu ověřit na uliční fotce, obraz stěny bývá přepálený nebo ve stínu |
| **Věrohodnost obrazu** | `tools/sondy/faze.py`: 21 míst fotka × model, jas, sytost, kontrast |
| **Povrchy a špína** | uliční snímky z října a března: asfalt, obrubníky, dlažba, stékance |
| **Roční období** | 10 a 11 podzim, 1 až 3 holé stromy a mokro, 8 a 9 léto; duben jen ze snímku 5 cm (`tools/sondy/dl_orto5.py`) |

## Pasti
- Poloha snímku má chybu až 8 m a azimut v metadatech bývá posunutý; `foto.py` ho opravuje podle pohybu, u stojícího fotografa ne.
- Mobil a autokamera jas samy upravují: proti obloze je ulice tmavá. Podle expozice ve sloupcích jde jas srovnat.
- Fotky z auta mají dole palubní desku a na skle odlesky; na měření barev je vyřadit.
- Z Commons jsou místní jen fotky, u kterých je jistý autor. Dalších 14 pracovních kopií (vnitřky tramvají, K Barrandovu, Chaplinovo náměstí) autora jistého nemá, proto ve větvi nejsou; originály jsou v `commons.csv`.
  Wikimedia ze sandboxu často vrací 429, pomáhá jeden dotaz na API se všemi názvy najednou.
- Tváře a značky rozmazal Panoramax už při nahrání (ověřeno na výřezech ze 3 snímků). Nový zdroj fotek nejdřív zkontrolovat.

Znovu sestavit: `python3 -P tools/fotky/sestav.py` (2 minuty, potřebuje stažené snímky, `polozky.json` a složku `fas`), pak doplnit `README.md`, `commons/` a odeslat `sh tools/vydani/vetev.sh /home/claude/fotky_vetev fotky "zpráva"`.
