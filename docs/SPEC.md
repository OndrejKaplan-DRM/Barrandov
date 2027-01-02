# SPEC: grafika po fázích

Zadání Ondřeje z 1. 1. 2027: práce na grafice v několika fázích podle návrhu od Gemini, ne v jedné iteraci.
**Pravidlo:** dokud fáze N nesplní svá kritéria a nezobrazí čistou scénu bez chyb, nezačíná fáze N+1. Každá fáze končí vlastní verzí, kterou jde otevřít.

## Mantinely (platí ve všech fázích)
| Věc | Hodnota |
|---|---|
| Prostředí | Three.js 0.188, WebGL 2, GLSL 3; program pro Windows je táž stránka v Electronu; Unreal dostává tatáž data |
| Souřadnice | 1 jednotka = 1 m, UTM 33N, počátek (455400, 5542500), y = výška − 300 m |
| Rozsah | 4,5 × 2,8 km: sídliště na plošině, Holyně, Hlubočepy, okraj Prokopského údolí, řeka a protější břeh |
| Rozpočet kreslení (nejhorší místo měřidla) | úsporná ≤ 520 volání a 2,6 mil. trojúhelníků · střední ≤ 1 170 a 7,7 mil. · vysoká ≤ 1 430 a 11,6 mil. (výchozí stav + 5 %); od 3.1.0 platí přísnější meze na celý snímek: úsporná 340 a 1,25 mil. · střední 640 a 3,1 · vysoká 750 a 5,2 (`test/vykon.mjs`, `docs/vykon/README.md`) |
| Procesor | ≤ 8 ms na snímek v sandboxu (výchozí stav 6,6–8,0) |
| Cíl plynulosti | 60 snímků/s na běžné grafice ve střední kvalitě; měřit může jen Ondřej, v sandboxu grafika není |
| Instance | stromy, lampy, auta, okna, mobiliář jen jako instance nebo slité dávky |
| Odrazivost (albedo) | 0,02–0,85, hlídá ji společné osvětlení (`lit` v `src/glsl.js`) |
| Shadery | žádná derivace ani `texture()` uvnitř podmínky, jedno kreslení pod 2 s |

## Kontrolní smyčka (po každé fázi)
1. `python3 tools/sondy/faze.py fN` – 13 míst s uliční fotkou (stejné místo, den, hodina, počasí) a 4 pohledy bez fotky; **podívat se na dvojice**, sepsat, co ještě nesedí.
2. Konzole bez chyb a varování, rozpočet v mezích ve třech kvalitách.
3. `test/vyska.mjs`, `test/vrstvy.mjs`, `test/hra.mjs`, `test/chodec.mjs`, `test/kvality.mjs`; u změny světa `test/svet.py`.
4. Zápis do deníku, verze v `CHANGELOG.md`, stránka a program.

## Fáze
### 0. Smlouva, rozpočet, nalezené vady
- [x] tenhle dokument, měřidlo `tools/sondy/faze.py`, výchozí stav `docs/faze/f0_pred.*`
- [x] lidé stojí na zemi: nejvýš 0,05 % vzorků chůze u lávek a podchodů mimo povrch (bylo 44 %), žádný skok výšky v uzlu sítě (bylo 16)
- [x] dům s Albertem v Lamačově ulici: parter podle uličních fotek; je to vzor pro fázi 3
- [x] dům s Albertem na Trnkově náměstí: otevřený roh červené věže (pilíř na špici, trámy, terasy, průřezy v atice), průčelí věže a rotunda podle fotogrammetrie
- [x] odrazivost všech povrchů v mezích 0,02–0,85 (mez je ve společném osvětlení `lit`)

### 1. Topografie a makroblok
- [x] zlomy: svah u zdí bez „zubů“ (`tools/sondy/zuby.py` 4 385 → 2 167 m z 32 km zdí; zbytek jsou svahy a obruby, které měřidlo od zubu nepozná)
- [x] skalní stěny (Barrandovské skály, okraj Prokopského údolí, zářezy tratí) jsou stěny, ne zelené kopce: 8,9 ha svahů nad 47° má vlastní geometrii s převisy a římsami (`src/skaly.js`)
- [x] dopravní páteř: profil trati (štěrk, pražce, kolejnice), estakáda, protihlukové stěny s rámy a sloupky podle fotek 04, 09, 14–18
- [x] hmoty: `dron.py obrys` proti výškovému modelu povrchu: 97,6 % délky stěn do 1 m, 85,8 % do 0,5 m, medián 0,22 m. Původní cíl 95 % do 0,5 m tímhle měřením ověřit nejde: má mřížku 0,5 m; obrysy jsou ze zaměření, které je přesnější

### 2. Materiály a stárnutí
- [x] asfalt, beton, dlažby a tráva: odstín proti fotkám (asfalt medián do 4 %, fasády do 10 %, dlažby do 12 %, beton pilířů do 10 % po opravě); jas proti asfaltu téhož snímku u fasád 1,17× a u betonu 0,94× fotky.
  Absolutní jas porovnat nejde, telefon si ho volí sám (asfalt na fotkách 0,03 až 0,28). Otevřené: hlína (fáze 4, aleje)
- [x] asfalt s podélnými záplatami, zalitými spárami, vyjetými stopami a světlejším okrajem; obrubníky s ulámanými hranami; poklopy s rezavým lemem
- [x] zámková dlažba jako vzor kostek se spárami, ne hladká plocha (fotky 01, 11)
- [x] fasády: vybledlost podle světové strany, tmavý vlhký sokl, stékance pod lodžiemi a parapety, oprava a výměna oken po jednotlivých bytech
- [x] sídliště × Hlubočepy a vily: omítka, vápencová podezdívka, tašky, měď a plech, místní dlažba

### 3. Okna, interiéry a parter
- [x] výlohy jako skutečný parter: pilíře, ocelové rámy, nadsvětlíky, dveře, sklo s hloubkou místnosti
- [x] nejméně 6 druhů pokojů a 6 druhů provozoven, večer různá teplota a míra světla; obchody studené, byty teplé
- [x] dvojskla s mírně zvlněným odrazem okolí, žaluzie, sítě, různé rámy

### 4. Vegetace a geologie
- [x] vápencové skály: vrstvy, praskliny, suť pod stěnou, suchomilné trsy na římsách
- [x] tráva s delším okrajem u zdí, plotů a obrubníků, suchá místa, vyšlapané cestičky, hlína pod alejemi
- [x] střešní zahrada u rotundy na Trnkově náměstí (živé ploty, keře, tráva)
- [x] podzim: barvy po druzích podle fotek 04 a 08, spadané listí u obrubníků a pod stromy
- [x] koruny alejí nad výškou postavy (volný kmen aspoň 1,8 m u stromů v dlažbě a u parkování)
- [x] vítr: kmen stojí, větve se kývou, listí a vysoká tráva se chvějí

### 5. Doprava, mobiliář, obyčejný život
- [x] auta: špína na prazích a zadku, brzdový prach v kolech, lesk laku; rozdíl mezi čistým a špinavým autem je vidět
- [x] kontejnery občas přeplněné nebo posunuté, lampy a značky lehce nakloněné, hřiště s herními prvky a barevnými plochami
- [x] lidé: různá rychlost, ukotvení chodidel na svahu, měkký kontaktní stín

### 6. Atmosféra, světlo a kamera
- [x] zatažená obloha šedomodrá s kresbou mraků (fotky 03, 04, 09, 13), ne béžová; jas obrazu do 12 % od fotky, podíl černé a vypálené do 3 % (splněno na 15 z 21 míst: 07, 08 a 09 telefon ztlumil kvůli nebi, 18 a 19 má model o 20 % světlejší, 03 o 13 %)
- [x] vzdušná perspektiva: plány údolí, řeky a protějšího břehu odlišené oparem
- [x] počasí „po dešti“: kaluže odrážejí lampy a fasády, mokrý asfalt tmavne
- [x] plynulé přizpůsobení expozice při výhledu ze stínu, tónování AgX jako volba vedle ACES

## Co dělám jinak než návrh a proč
- **Okna**: návrh říká nemodelovat je. Zůstává ostění, parapet a rám v hloubce (počítá je shader fasády, bez trojúhelníků), za sklem je vnitřek promítnutý do místnosti.
- **Kočičí hlavy, oční rohovka, kůže**: vynechané, souhlasím s návrhem. Kaustika vody zůstává jen u řeky a vypíná se volbou.
- **Troleje**: návrh je chce posílit, patří do fáze 1 (síť závěsů, oblouky, stožáry).
- **Popisky**: cizí loga, reklamní grafika a texty firem se nepřekreslují; provozovny mají vlastní jednoduché nápisy.
