# TODO: co zbývá

Připomínky a jejich stav: `docs/ZADANI.md`. Důvody rozhodnutí: `DECISIONS.md`. Historie: `CHANGELOG.md`.

## Co musí ověřit člověk (v sandboxu není grafika, zvuk ani Unreal)
- [ ] Program na skutečném počítači s grafikou: plynulost v kvalitách Vysoká a Ultra, zámek myši, celá obrazovka
- [ ] Zvuk poslechem (tramvaj, déšť, ruch ulice)
- [ ] Telefon a dotykové ovládání na skutečném zařízení
- [ ] Unreal: první otevření `BarrandovUE.uproject`, překlad HLSL, import, výkon; poslat `Saved/Barrandov/vysledek.txt`

## Rozpracováno: pět sond (docs/SONDY.md)
- [ ] `druhy.py` + `zastavba.py`: druh ploch podle důkazů, 65 nových domů, ulice, chodníky a pěšiny; pak celý přepočet světa a `test/svet.py`. **Data ve větvi `data` a vydání 2.0.0 jsou ještě ze stavu před touto změnou**
- [ ] Značení ze snímku 5 cm (`znaceni5.py` → `sipky.py` → `znaceni2.py`) zapojené do řetězu, prohlédnout po přepočtu
- [ ] Zálivy autobusů s kostkami a označníky u obrubníku (`zastavky.py`), záliv promítnout do `povrchy.py`
- [ ] Sondy tramvaj, chodec, dron, architekt
- [ ] Úsporná kvalita kreslí 2,0 milionu trojúhelníků, mez je 1,5 (F3): zlevnit dálku

## Známé vady a dluhy
- [ ] Dva dvory nad podzemními garážemi (budovy 1470219541, 1470219538) mají výšky z doby stavby; novější model ČÚZK je tam nejasný
- [ ] Zídka u nástupiště K Barrandovu je lehce zvlněná podle bodů zaměření
- [ ] Rytmus oken u novostaveb bez odečtené fasády (3 769 domů v kulisách) je odhad podle druhu domu a počtu pater z RÚIAN
- [ ] Vodorovné značení chybí na mostech, kde ho technická mapa neuvádí
- [ ] Chodci zdálky působí tmavě (jeden průměrný odstín na postavu)
- [ ] `tools/gen2/stavby.py` a `budovy.py` mají přes 600 řádků (standard A3); rozdělit při příští větší změně
- [ ] Měření cyklu vytvoř/ukliď (D2) není
- [ ] Nastavení má výchozí hodnoty ve `src/start.js` a popisky v `src/ui.js`; sjednotit do jednoho schématu (C1)

## Nápady na další verzi
- [ ] Odečíst z uličních snímků víc fasád mimo sídliště (postup `docs/PODKLADY.md`, nástroj `tools/gen2/budovy0.py`)
- [ ] Vnitřek stanic a obchodů u průchodů (Lidl, poliklinika, OC Barrandov)
- [ ] Autobusy podle jízdního řádu i za hranicí Barrandova
- [ ] Stránky na GitHub Pages (repo je veřejné; zapnout jen po dohodě s Ondřejem)
