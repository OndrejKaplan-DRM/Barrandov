# TODO: co zbývá

Připomínky a jejich stav: `docs/ZADANI.md`. Důvody rozhodnutí: `DECISIONS.md`. Historie: `CHANGELOG.md`.

## Co musí ověřit člověk (v sandboxu není grafika, zvuk ani Unreal)
- [ ] Program na skutečném počítači s grafikou: plynulost v kvalitách Vysoká a Ultra, zámek myši, celá obrazovka
- [ ] Zvuk poslechem (tramvaj, déšť, ruch ulice)
- [ ] Telefon a dotykové ovládání na skutečném zařízení
- [ ] Unreal: první otevření `BarrandovUE.uproject`, překlad HLSL, import, výkon; poslat `Saved/Barrandov/vysledek.txt`

## Pět sond (docs/SONDY.md): co zbývá
- [ ] Zebra bez chodníku na druhé straně: v některých ulicích chodník nezná ani mapa, ani technická mapa
- [ ] Ochranné ostrůvky přechodů jsou zadané ručně (`ostrovy.py RUCNE`, 6 kusů); další hledat podle vyvýšení a barvy
- [ ] Strmé pěšiny v údolí (nad 22 %) mají hladký povrch; skutečné mají kořeny a dřevěné stupně
- [ ] Úsporná kvalita kreslí přes 2 miliony trojúhelníků, mez standardu je 1,5 (F3): zlevnit dálku
- [ ] Jízda vlakem zevnitř; provoz aut v Hlubočepích (síť ulic pro auta končí na hranici Barrandova)

## Známé vady a dluhy
- [ ] Zídka u nástupiště K Barrandovu je lehce zvlněná podle bodů zaměření
- [ ] Okna rodinných domů a domů za řekou jsou odhad podle druhu domu a počtu pater z RÚIAN (barva omítky je skutečná do x = 1 700 m)
- [ ] Hala 173788 se světlíky tvaru M, pruhy na střeše ateliérů, červené průčelí 800115 bez oken, čtyři haly u východního kraje (x 2 371–2 419)
- [ ] Domy jen z OSM bez modelu: (−1600, 362), (1125, −416), (−1538, 488)
- [ ] Střešní zahrada u (1064, 343) kreslená jako asfalt s auty; dvory 170325 zelené jen zčásti; štít 167594/5
- [ ] Chodci zdálky působí tmavě (jeden průměrný odstín na postavu)
- [ ] `tools/gen2/stavby.py` a `budovy.py` mají přes 600 řádků (standard A3); rozdělit při příští větší změně
- [ ] Měření cyklu vytvoř/ukliď (D2) není
- [ ] Nastavení má výchozí hodnoty ve `src/start.js` a popisky v `src/ui.js`; sjednotit do jednoho schématu (C1)

## Nápady na další verzi
- [ ] Odečíst z uličních snímků víc fasád mimo sídliště (postup `docs/PODKLADY.md`, nástroj `tools/gen2/budovy0.py`)
- [ ] Vnitřek stanic a obchodů u průchodů (Lidl, poliklinika, OC Barrandov)
- [ ] Autobusy podle jízdního řádu i za hranicí Barrandova
- [ ] Stránky na GitHub Pages (repo je veřejné; zapnout jen po dohodě s Ondřejem)
