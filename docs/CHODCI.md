# Lidé, psi a kočárky: odkud jsou rozměry a rychlosti

Zásada: nejdřív změřený zdroj, potom číslo v kódu, nakonec zkouška, která číslo v běžícím modelu znovu změří.

## Chůze lidí
| Co | Zdroj | Hodnota | Kde |
|---|---|---|---|
| volná chůze | Weidmann 1993 | 1,34 ± 0,26 m/s | `src/chodec.js`, `src/people.js` |
| do kopce a z kopce | Tobler 1993 | rychlost ~ e^(−3,5·\|s + 0,05\|) | `src/chodec.js` |
| chůze se psem | PMC11002884 | 4,29 ± 0,8 km/h = 1,19 m/s | `src/walkers.js` `spd` |

Lidé se drží volného pruhu cesty (`src/vyhybani.js`). Je-li cesta celá zatarasená, hledá se obchůzka do 3,3 m, ale ne vozovkou.

## Psi (`tools/gen2/psi.py`, `src/psi_pohyb.js`, `src/psi.js`)
Sedm plemen: labrador, německý ovčák, jezevčík, Jack Russell teriér, border kolie, francouzský buldoček a kříženec. Tvar je spočítaný z kostry a svalů.

| Co | Zdroj | Hodnota |
|---|---|---|
| výška v kohoutku a poměry těla | standardy FCI a The Kennel Club | labrador 56–57 cm, ovčák 60–65 cm a délka : výška 10 : 9 až 10 : 8,5, jezevčík dvakrát delší než vysoký, světlost nejméně čtvrtina |
| výšky dalších plemen | PMC2748280 | – |
| krok | PMC5015230 (29 psů, 0,9–1,1 m/s) | 22,3 kg: krok 0,74 ± 0,11 m za 0,73–0,75 s, opora 0,46 s |
| klus | tamtéž | 6,5 kg: krok 0,45 ± 0,10 m za 0,44 s, opora 0,18–0,21 s |
| jiné velikosti a rychlosti | Alexander a Jayes 1983 | délka kroku / výška kyčle = 2,4 · Fr^0,34 |
| pohyb lopatky | Fischer a Lilje 2011 | lopatka klouže po hrudníku a dělá větší část kroku přední nohy |
| čichání na vodítku | Westgarth a kol. 2010, PMC7132425 | 12,4 % času; 69 % lidí má jednoho psa, 24 % dva |

**Kolik psů:** v Praze bylo přihlášených 82 230 (2008), 83 270 (2009) a přes 80 tisíc (2017; echo24.cz). Na 23 461 obyvatel Hlubočep a Barrandova
(2021, ČSÚ) to vychází asi na 1 480 psů. Podíl chodců se psem se mění s hodinou: nejvíc ráno, navečer a pozdě večer.

## Kočárky (`src/kocarky.js`)
| Typ | Zdroj | Délka × šířka × výška |
|---|---|---|
| hluboký s korbou | prodejní list, drmax.cz | 102 × 60 × 116 cm, vnitřek korby 74 × 32 × 23 cm |
| sportovní | prodejní listy, drmax.cz a cybex-online.com | 83–118 × 60–68 × 96–113 cm, kola 20 a 29 cm |
| golfky | prodejní list, drmax.cz | 105 × 45 × 85 cm, kola 13 cm |

Tvary jsou vlastní a bez značek. Děti 0–14 let tvoří v Praze 15,3 % obyvatel (ČSÚ). Kočárek jede jen tam, kde nejsou schody, a srazit se nesmí.

## Zkoušky
- `node test/psi_pohyb.mjs`: krok proti měření, podíl opory, pořadí tlap, klouzání, čichání, sed (bez prohlížeče, 1 s).
- `node test/venceni.mjs`: vodítko, zdi, auta, vozovka, podíly podle hodiny, rychlosti.
- `node test/chodec.mjs chodci`: překážky, klouzání nohou, skoky a rychlosti všech lidí.

## Fotografie, podle kterých jsou zkontrolované poměry těl
Wikimedia Commons, jen prohlédnuto 25. 12. 2026: Labrador on Quantock (IDS.photos, CC BY-SA 2.0), Short-haired-Dachshund (Igor Bredikhin, CC BY 3.0),
German Shepherd DSC 0346 (gomagoti, CC BY-SA 2.5), Jack Russell Terrier bitch Demi (Radosław Drożdżewski, CC BY-SA 4.0), Border Collie 600 (CC BY-SA 3.0).
