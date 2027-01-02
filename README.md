# Fotky skutečného Barrandova

Zásobník pro další práci na modelu: předlohy pro předměty, kontrola věrohodnosti, zpřesnění staveb. Návod je v `docs/FOTKY.md` ve větvi `main`, stažení `sh tools/fotky/obnov.sh`.

| Složka | Co v ní je | Zdroj a licence |
|---|---|---|
| `ulice/`, popis `ulice.csv` | 907 uličních snímků 2019 až 2026 s polohou, směrem, ulicí, zastávkou, počasím a expozicí; popis má všech 7 989 snímků oblasti, i nestažených | [Panoramax](https://panoramax.xyz), **CC BY-SA 4.0**; autor a odkaz u každého řádku (hlavně Ondřej Lopatka, 11 snímků stanton). Snímky jsou beze změny, tváře a značky rozmazal už Panoramax. |
| `prehled/` | 31 listů po 30 náhledech, seřazené podle ulic | odvozeno z uličních snímků, **CC BY-SA 4.0** |
| `fasady/`, popis `fasady.json` | kolmé obrazy stěn 1 539 domů, 1 bod = 8 cm | odvozeno z fotogrammetrické sítě 2023, © IPR Praha, **CC BY 4.0** (barvy a tvar nezměněné, stěny jen vyříznuté a narovnané) |
| `commons/`, popis `commons.csv` | 14 zmenšených fotek zastávek, lávky a tramvají; popis má 41 fotek s odkazem na originál | [Wikimedia Commons](https://commons.wikimedia.org), licence a autor u každého řádku (CC BY-SA 2.0 až 4.0, CC BY 4.0, CC0) |

Licence MIT z větve `main` platí jen pro kód, ne pro tyto snímky. Kdo snímek použije dál, uvede autora, licenci a odkaz z popisu; upravené snímky CC BY-SA šíří pod stejnou licencí.
Větev má vždy jediný commit a přepisuje se.
