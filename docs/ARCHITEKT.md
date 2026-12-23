# Co je uvnitř domů: jak se dopočítá sekce, patro, byt a garáž

Skript `tools/gen2/domy_uvnitr.py` → `web/data/uvnitr.json`, kontrola `tools/sondy/architekt.py`, karta domu `src/dum.js`.
V datech i v kartě se drží zvlášť údaje **doložené** (klíč `d`) a **odhad** (klíč `o`).

## Doložené údaje
| Údaj | Zdroj | Poznámka |
|---|---|---|
| počet bytů, podlaží, rok dokončení, výtah, konstrukce | RÚIAN, stavební objekt | objekt má často víc sekcí než jeden dům v 3D modelu; počítá se vždy za celý objekt |
| vchody | RÚIAN, adresní místa | bod leží kolem 1,6 m za zdí přímo u vchodu (medián přes 930 malých a 644 velkých domů) |
| obchody, služby, parkovací domy, vjezdy do garáží | OpenStreetMap | na Barrandově dva parkovací domy po 185 místech a 33 vjezdů do garáží |

Konstrukce v RÚIAN: 4 stěnové panely, 10 cihly a tvárnice, 7 a 11 a 41 železobeton (odvozeno z roků dokončení, číselník jsem neověřila).

## Zatřídění staveb
Pořadí důkazů: počet bytů v RÚIAN → druh budovy a služby v OSM → způsob využití v RÚIAN → okolí. Pro 1 331 staveb, o kterých mapa ani registr nic neříkají, rozhoduje okolí (`Okoli` v `domy_uvnitr.py`):
areál (škola, školka, koupaliště, ateliéry, zahrádky, trafostanice…), dotyk s bytovým domem (vstup, kočárkárna, nebytové prostory) nebo s rodinným domem (přístavba, garáž),
rozměr garáže 2,4–4,6 × 4,4–8,5 m s příjezdem nebo v řadě, jinak zahradní domek, hospodářské stavení, dílna nebo hala. V kartě domu je u nich napsáno, že jde o odhad.

## Dopočet patra
1. Sekce = počet vchodů objektu; když adresy chybí, délka domu dělená 21 m.
2. Zkusí se 0, 1 a 2 podlaží bez bytů (sklepy, kočárkárna, obchody) a vybere se počet, při kterém vychází na patro a sekci celý počet bytů.
3. Plocha pro byty = půdorys sekce − jádro (schodiště, výtah a chodba 19 m², bez výtahu 12 m²), z toho 86 % po odečtení zdí.
4. Vybere se sestava běžných typů, která plochu vyplní na 6 %, je souměrná a typy se v ní na Barrandově opravdu vyskytují.

Typická panelová sekce na Barrandově má 21,1 × 11,2 m a vychází na **tři byty: 2+kk, 3+1 a 3+1**. Dům se dvěma vchody a 8 obytnými patry má podle
registru 46 bytů; dopočet dává 48, dva chybějící zabírá vstup. Soulad (1 = vychází přesně) má medián 0,9 u 338 objektů.

## Velikosti bytů (nabídky z Barrandova, prosinec 2026)
| Období | Doložené příklady | Použité hodnoty |
|---|---|---|
| panelové domy 1981–1995 | Werichova 3+1 84 m² s lodžií 7 m²; Lamačova 3+1 73,4 m² + lodžie 5,1 m² | 1+kk 29, 1+1 39, 2+kk 44, 2+1 57, 3+1 75, 4+1 88 m² |
| malé domy do 4 podlaží | Lamačova 3+1 67,7 m² + lodžie 5,1 m², sklep 4,3 m², 16 bytů v domě | 1+1 37, 2+1 54, 3+1 68, 4+1 84 m² |
| po roce 1996 | Trnkovo náměstí 2+kk 45 m²; Kaskády Barrandov 2+kk 51,7 m²; Silurská 3+kk 62,3 m²; Miloše Havla 3+kk 73 m² a garáž; Devonská 3+kk 75 m²; Vítové 4+kk 91,7 m² | 1+kk 33, 2+kk 52, 3+kk 74, 4+kk 95, 5+kk 122 m² |

Zdroje: expats.cz (nabídky 337834, 330734, 333531, 330827, 307756, 274789), bezrealitky.cz (882448, 873484, 850446).

## Garáže
Podzemní stání se u domů dokončených po roce 1996 s 12 a více byty odhaduje na 0,95 na byt; dům s vjezdem v mapě má garáž doloženou.
Panelové domy z 80. let garáže pod sebou nemají, auta stojí na ulici a ve dvou parkovacích domech.
Bilance: počet bytů, aut na snímku a odhad stání vypisuje sonda. Snímek je z dopoledne pracovního dne, část aut je tedy pryč.

## Co dopočet neumí
Neví o sloučených bytech, mezonetech a přestavbách. Rozdělení na místnosti v půdorysu je schéma, ne výkres.
