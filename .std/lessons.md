# Lekce projektu Barrandov

Formát: `- [rozsah] pravidlo. (důkaz, datum)`. Bez důkazu sem nic nepatří.

- [mapová data] U každé vrstvy se nejdřív ptát, jestli je to pohled shora, nebo stav na zemi. Technická mapa, ortofoto i model povrchu jsou pohled shora: dlažba mostovky se otiskla na zem pod 48 mosty a jela po ní auta. (`tools/uzly/`, 2026-12-22)
- [mapová data] Co je pod mostem, říkají skryté hrany geodetů (kódy 71810, 81810, 60409, 71430), ne fotka. (`tools/uzly/zdroje.py`, 2026-12-22)
- [3D modely města] Orientaci stěn ověřit paritou průsečíků paprsku, ne věřit pořadí vrcholů: 2 728 domů mimo sídliště mělo stěny naruby a chyběla jim čela. (`budovy0.orientuj`, pravidlo v `kontrola.py`, 2026-12-22)
- [generovaný svět] Oprava jedné vrstvy rozbije sousední: po opravě povrchu pod mosty vyrostly na mostovkách stromy, protože maska korun brala nový soubor. Každá vada dostane pravidlo do `kontrola.py`. (362 stromů, 2026-12-22)
- [kontrola vzhledu] Cílené pohledy najdou jen to, co už tuším. Po každém přepočtu 24 náhodných míst na chodnících v jedné mřížce; našly plachtu zastávky, auta na trávě a okna pod terénem. (2026-12-22)
- [kontrola vzhledu] Snímek modelu ze stejného místa a azimutu jako uliční fotka, vedle sebe: chybný materiál je vidět za minutu. (červené garáže s parkovištěm na střeše, 2026-12-22)
- [fasády] Vzhled neodečítat z fotky přímo do textury. Z fotky číst jen čísla (patra, sloupce, barvy, druh výplně), geometrii dopočítat podle typové řady a hloubku dát skutečným reliéfem. První verze s fotkami na stěnách vypadala rozmazaně, příliš čistá verze zase jako skica. (verze 1 × 2, 2026-12-22)
- [three.js, kreslení mimo smyčku] Snímek plátna brát ve stejné úloze jako kreslení (`B.frame(); canvas.toDataURL()`), jinak je buffer smazaný a zkušební snímek programu je černý. (CI běh 51132561926, 2026-12-22)
- [vývoz pro jiný engine] Vývoz musí spadnout na neplatném čísle: 125 lamp mělo polohu `null` a stavba prošla bez chyby, chyba se ukázala až za soumraku ve zkoušce simulace. (`export_vozy.mjs`, 2026-12-22)
- [náhradní modul místo Unrealu] Zkouška proti náhražce musí projít i stavy, které mění data: noc, sníh, kabinu, zrychlení. Samotná stavba bez chyby nic neříká o běhu. (`test/ue/zkus.py`, 2026-12-22)
- [dlouhý řetěz výpočtů] Roura `krok | tail` skryje pád kroku a další kroky pak běží nad starými daty; návratové kódy sledovat zvlášť. (`stavby.py` bez modulu `schodiste`, 2026-12-22)
- [Electron v GitHub Actions] Runner nemá grafiku: ve zkušebním režimu zapnout `--use-angle=swiftshader`, hráčům ne. Načtení 8,5 s, program 216 MB. (`shell/main.cjs`, 2026-12-22)
- [3D modely města] Roviny stěn skládat blízko počátku souřadnic: v UTM (5,5 milionu m) dá odchylka normály 0,0001 rozdíl vzdálenosti roviny 550 m, štít se rozpadl na tři stěny s vlastními okny a trhlinou. (`budovy.py`, dům 160500, 2026-12-22)
- [kontrola vzhledu] Když se opravuje druh místa, prohlédnout všechny kusy, ne vzorek: 20 průchodů vypadalo dobře, ze 103 mělo 40 béžovou slepou stěnu místo fasády domu. (`tools/uzly/pohledy.py` + `BEZ=1 node test/v.mjs`, 2026-12-22)
- [Python, víc složek v sys.path] Nový modul nesmí mít jméno staršího v jiné složce na cestě (`prizemi.py`): import vezme cizí soubor. Před dlouhým během zkusit importy všech kroků. (2026-12-22)
- [zapadlé detaily] Z polohy zaparkovaných aut jde dopočítat rozměření stání (rozteč 2,3–2,8 m): 113 řad, 973 čar, které na fotce auta zakrývají. (`stani.py`, 2026-12-22)
