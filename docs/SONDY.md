# Pět sond: automatická kontrola světa proti skutečnosti

Sonda je skript, který projede celou oblast, změří odchylky od pravidel a od podkladů, vypíše místa a uloží počty do `docs/sondy/<jméno>.json`.
Po opravě generátoru se pustí znovu a vypíše, kolik nálezů bylo předtím. Zadání Ondřeje (22. 12. 2026) je v `docs/ZADANI.md`.

| Sonda | Skript | Co kontroluje |
|---|---|---|
| 1 auto | `tools/sondy/auto.py`, dráhy vozidel `test/provoz.mjs` | kraje a výšky vozovky, ostrůvky, předměty ve vozovce, kola vozidel, čáry, uvázlá vozidla |
| 2 tramvaj | `tools/sondy/tram.py` | zlomy a výšky kolejí, osová vzdálenost, zastávky tam a zpět, průjezdný průřez, povrch na kříženích, trolej |
| 3 chodec | `tools/sondy/chodec.py` | povrch a sklon cest, schody, překážky, vchody, docházka na zastávku, přechody, ploty, stromy v čase, značené trasy |
| 4 dron | `tools/sondy/dron.py`, `vyska3d.c`, `dvojice.py` | chybějící domy, **tvar domů proti měření povrchu**, střechy, řady oken, **fasády bez oken proti snímku**, lodžie, schodiště a strojovny, komíny a stožáry z mapy, zvlněné obrysy |
| 5 architekt | `tools/sondy/architekt.py`, `docs/ARCHITEKT.md` | podlaží, počty bytů, lodžie na byt, druhy domů, garáže |
| díry | `tools/sondy/diry.py` nad `test/diry.mjs` | rub stěny viditelný zvenku: chybějící štít, stupeň střechy, škvíra |
| srážky | `test/srazky.mjs` | vozy v sobě (celý den jízdního řádu), dveře, brzdění, chodci proti vozům |

Celek hlídá `python3 test/svet.py`. Čísla posledního běhu jsou v `docs/sondy/*.json`.

## Postup
1. `node test/provoz.mjs` a `python3 tools/sondy/auto.py [kontrola …]` → výpis s místy; podrobně v `v2/sondy/auto.json`.
2. `python3 tools/sondy/nahled.py výstup.jpg auto "druh nálezu"` → mřížka výřezů snímku 5 cm s obrysy modelu. **Podívat se**, než se cokoli opraví.
   `python3 tools/sondy/pas.py výstup.jpg trat` nebo `… "Lamačova" 0 9999 6 13` → celá trať nebo ulice narovnaná do pásů.
3. Opravit generátor, ne výsledek. Přepočet `tools/gen2/sestav_svet.sh`.
4. Sondu znovu, porovnat „bylo“. Celek hlídá `python3 test/svet.py`.

## Podklady a co z nich platí
| Podklad | Rozlišení, datum | K čemu |
|---|---|---|
| Technická mapa Prahy, plochy | zaměření 1994–2024 | tvar ploch; **kód 702 není jen chodník**, slučuje i ulici a parkoviště |
| Technická mapa, linie 71800, 81800, 99810, 99812 | dtto | obrubníky a hrany cest; dělí plochy na skutečné dílky |
| Snímek bez listí (IPR) | 5 cm, 5.–10. 3. 2025 | značení, obrubníky, kmeny, co je pod korunami |
| Letní snímek (IPR) | 10 cm, 8. 6. 2024 | druhé datum: nátěr zůstává, auta a stíny se hýbou |
| Infračervený snímek (IPR) | 20 cm | NDVI: živá zeleň |
| OSM | prosinec 2026 | kudy se jezdí a chodí, novostavby |
| RÚIAN | prosinec 2026 | podlaží, byty a rok dokončení |

## Pravidla a naměřené hodnoty
**Dva vozy v sobě** (`test/srazky.mjs den`): jízdní řád má minutové rozlišení, takže podle něj jedou dva spoje naráz. Pustit celý den po sekundě a hledat překryv natočených obdélníků;
v první verzi 839 dvojic. Vůz potřebuje rozestup, vůz ve smyčce svou kolej a dvě trasy po téže koleji společné staničení (`src/rozestupy.js`).
Kolik kolejí má obratiště, prozradí počet spojů, které v něm podle řádu současně čekají: Slivenec až 7, Sídliště Barrandov až 5, na jednu kolej se vejdou 3 až 4.

**Díra ve stěně** (`test/diry.mjs`): počet trojúhelníků ani směr normál ji neukáže, obojí bylo v pořádku. Materiál domů vykreslí rub stěny jako světovou polohu do jiné hodnoty alfy
a z 515 pohledů z výšky 34 m se sečtou místa. Příčina byla společná stěna: soused ji zakrývá jen výškou své střechy v místě styku, ne nejvyšším bodem domu (strojovnou).

**Značení** (zápis délka/mezera/šířka; ověřeno na snímku a ve výkresu ministerstva dopravy, č. j. MD-44401/2025-940/6):
V 2a 3/6/0,125 m · V 2b 1,5/1,5/0,25 m a 3/1,5/0,125 m · V 4 plná 0,25 nebo 0,125 m, u zálivu 0,5/0,5/0,25 m · V 1a 0,125 m · V 5 0,5 m · V 7 pruhy 0,5 m po metru · V 13 šrafy 0,5/0,5 až 0,5/1,5 m.
Na snímku 5 cm má čára 0,125 m šířku v polovině výšky 0,24–0,28 m a čára 0,25 m 0,32–0,35 m. Kontrast nátěru proti asfaltu je 0,8–1,6, poměr léto ku jaru kolem 1; auta, stíny a obrubníky mají v druhém datu kolem 0.
Šipka V 9a ve městě: 4,85 m, dřík 0,22 → 0,15 m, hrot 0,5 × 2 m.

**Povrch podle snímku** (medián přes celý dílek, okraje 0,4 m se nepočítají): tráva NDVI 0,18 a jarní zeleň 0,47; asfalt a dlažba NDVI −0,03 až −0,08 a jarní zeleň 0; hlína je žlutší (b* nad 7,5). Ve stínu (přes 72 % dílku) jen NDVI.

**Vozovka**: kola každého vozidla stojí na vozovce; ostrůvek musí být vidět na snímku; kraj nemá víc než tři střídavé výchylky přes 12 cm na 6 m; změna sklonu do 11 % na 4 m; příčný sklon do 10 %.

**Zastávka autobusu** (ČSN 73 6425-1): nástupní hrana = součet dvou nejdelších vozidel + 1 m, nejvýš 37 m. Označník na chodníku 0,3–1 m za obrubníkem po pravé ruce řidiče.

**Přechod a stín V 13** vypadají na snímku stejně. Rozhodne úhel pruhů k ulici a posun jejich konců: přechod má pruhy podél jízdy a konce v jedné řadě
(posun do 0,30 délky, tam kde je přechod v OSM do 0,62), stín je má šikmo.

**Povrch trati** ze snímku 5 cm: zrnitost mezi kolejnicemi (směrodatná odchylka jasu / jas) nad 0,055 štěrk, pod 0,047 zpevněný; zeleň nad 5,5 travnatá trať. Křížení s cestou je vždy zpevněné.

**Terén v čase** (`teren_dnes.py`): povrch − terén nad ±0,3 m na hladké souvislé ploše = navezená nebo odkopaná zem. Rovná střecha, kterou mapa nezná, se od navážky pozná
podle kolmé hrany proti skutečnému okolí; ulice zaměřená za stavby jako výkop má dnes okolí ve stejné výšce. V zeleni se nízký kladný rozdíl nebere (tráva, obilí).

**Domy v čase** (`domy_dnes.py`): dům z 3D modelu města platí, když aspoň tři čtvrtiny střechy sedí do 1,5 m. Jinak se složí z rovných ploch v měření, zbouraný zmizí i ze země.
Hrbolatý povrch je les jen tam, kde dům není ani v OSM.

**Stromy v čase**: zaměřený kmen (rok z technické mapy) platí, když je nad ním dnes koruna; 24 % zaměřených stromů už nestojí. Kmen nesmí do cesty ani do průjezdného průřezu.

**Hlavice odvětrání** se hledají podle stínu na snímku: posun 0,85 m na metr výšky ve směru od Slunce; výškový model je o metr rozmazaný.

**Řady oken**: podlaha je v domě společná (podlaha lodžie, nadpraží běžného okna 2,35 m nad ní). Odečet stěny s odchylkou do 0,62 m se dorovná, okna o půl podlaží jinde jsou schodiště.

**Hřiště a sportoviště** (`hriste_povrch.py`, `hriste.py`): mapa zná jen druh „hřiště“ bez povrchu. Povrch se čte z barvy (Lab: písek 4/16, kačírek 1/8, tartan 24/15, antuka 17/28,
umělý trávník −20/14, modrá guma −3/−14); stín, větve a drobné prvky o povrchu nevypovídají, tam rozhoduje osvětlené okolí. Houpačky, skluzavky a pískoviště jsou odečtené okem z mřížky po metru.
Atletická dráha je šest čísel (střed, směr, rovinka, poloměr, šířka), ne obrys.

**Zaparkované auto dokládá zpevněnou plochu** (`dvory.py`): kde by auto ze snímku stálo v modelu na trávě, chybí v mapě dvůr nebo parkoviště. Kolem stavenišť to neplatí, tam auta stojí na hlíně.

**Trávník ve vozovce** (`ostrovy.py`): barva se porovnává s asfaltem do 10 m (b* o víc než 5 žlutší), ne s pevnou hodnotou; povrch vyšší než 0,55 m nad zemí je koruna nebo auto. Pás, který je zelený celý,
je trávník, a jen když jím vede cesta z mapy, je to polní cesta.

**Dlažba** (`dlazba.py`): červená a* nad 8,5, růžová 3,8–8,5, světlá jas nad 74. Druh povrchu se mění na hraně plochy nebo napříč cestou; skvrna uprostřed je stín nebo oprava.

**Druh stavby** (`druh_stavby.py`): RÚIAN + OSM + výška na podlaží + plocha. Jediné podlaží vyšší než 6 m na velké ploše je hala bez oken, supermarket má slepé stěny a prosklený vchod.

**Terén pod naměřeným povrchem**: zem nikdy není nad povrchem z laseru (stromy a domy ho jen zvedají); platí i tam, kde plocha neprojde sítem hladkosti. Dopočet neprochází domy: dvůr nad garáží
a ulice pod domem mají každý svou výšku. Koleje se berou ze stejného terénu.

**Přechod, který není v mapě**, musí mít na snímku pruhy světlejší než mezery; jinak je to rytmus stínů holých stromů.

**Zebra vede od obrubníku k obrubníku** (`zebry.py`): kousky mezi stínem, autem a sjetým nátěrem se spojí po společné ose, chybějící konec se dotáhne ke kraji, za kterým je chodník.
Zebra odnikud nikam není zebra (plechová střecha, šrafy, kmeny). Poloha z mapy se srovná se snímkem posunem po 0,4 × 0,1 m; na čistém asfaltu bez nátěru se nekreslí.

**Značka V 11a** (`v11.py`): klikatá čára a dva rámečky BUS 1,9 m; na 13 místech podle snímku, zuby po 6 až 15 m.

**Dům, který mapa nezná, není zbouraný dům.** Rozhoduje výška povrchu nad terénem (medián na půdorysu aspoň 1,8 m); samotná technická mapa vyřadila 409 stojících staveb.
Naopak dům jen v OSM bez výšky bývá bazén, terasa nebo zbouraný dům.

**Most z mapy** (`mosty_navic.py`): když je pod osou víc než 0,45 m (pěší) nebo 0,9 m (ostatní) volno, musí tam být mostovka. Šířka z čar 71425, výška z terénu za konci nebo z povrchu.
Kde výškopis prohlubeň nemá (propustek), most se nestaví.

**Potok** (`potoky.py`): hladina je dno výškopisu podél osy z OSM bez mostků a děr a po proudu nestoupá; koryto leží 15 cm pod ní. Kód 500 technické mapy je nádrž, 501 tok,
502 mokřad nebo okrasná zahrada, tedy ne voda.

**Hotový dvůr vedle staveniště** (`teren_dnes.py HOTOVE`): v okruhu 90 m od rozestavěného domu se navážky neberou; výjimky jsou dvory, které jsou na snímku dokončené.

**Trať železnice** nestoupá víc než 28 promile: obálka sklonu nad výškopisem ukáže přesně místa, kde trati chybí most (sedí na všech 48 mostů v modelu).

**Přerušovaná čára** (`overeni.py`): jas podél čáry se porovná s ideálním střídáním čárky a mezery. Skutečná řada má korelaci 0,5–0,98, vymyšlená z náhodných úlomků
kolem nuly; když jiný vzor sedí nad 0,75, čára se přepíše (z 19 falešných řad po půl metru jich 9 byly obyčejné 3/6 a 1,5/1,5).

**Bílá čára u kraje opravuje mapu** (`bile_kraje.py`): nátěr je o 50–90 stupňů jasu světlejší než asfalt, obrubník jen o 30. Čára se dá sledovat po metru i tam, kde ji mapa
zakryla trávou; asfalt sahá aspoň 0,42 m za její osu. Esíčka na kraji K Barrandovu byly metrové chyby zaměření, ne tvar silnice.

**Malý trávník v mapě je skutečný, i když je na snímku šedý**: hlína v dubnu má barvu asfaltu. Ze 53 trávníků do 90 m² uvnitř parkovišť jich na snímku obstálo 47.
Ochranný ostrůvek přechodu prozradí semafor nebo lampa, která by jinak stála ve vozovce.

**Barva stání** (`dlazba.py`): střechy aut a jejich stíny jsou hladké a šedé jako asfalt, před čtením barvy se musí odečíst.

**Čára na karoserii** (`overeni.py bez_aut()`): lesk střechy a bok bílé dodávky vypadají jako nátěr. Značka, která leží ze 70 % na rozpoznaném vozidle a mimo něj nepokračuje, není.
Totéž platí pro vybočení dlouhé čáry o několik decimetrů na pár metrech: čára sjela na bok auta (`retezy.py _bez_vyboceni()`).

**Řada stání** (`stani.py`): rozteč 2,3–2,8 m drží jen mezi sloupy, vjezdy a změnami šíře. Řada se dělí, dokud každé auto nestojí do 0,55 m od středu stání; čára nesmí vést pod autem.

**Zbylý nátěr** (`zbytky.py`): co je bílé na jarním i letním snímku z různých let a nevysvětlil to žádný řetěz, je skutečný nátěr (symbol vozíčku, šrafy, čáry hřiště).
Symboly a nápisy se hledají podle vzorku vystřiženého ze samotného snímku; nakreslená šablona je nenajde, protože nátěr je sjetý.

**Průčelí před ustoupeným patrem** (`pasy.py`): 3D model města kreslí terasový dům jako hranol podle posledního patra. Pozná se to tak, že na stěně modelu je na snímku vidět
jen horní patro a pod ním nic. Skutečnou rovinu najde vrchol hloubek fotogrammetrie 1 až 6,5 m před stěnou (zábradlí lodžií a zdi leží v jedné rovině).

**Zeď mimo rovinu modelu** (`fasada.srovnej()`): omítka bývá až 1,5 m vedle roviny modelu. Než se čtou okna a barvy, musí se hloubky počítat od skutečné zdi;
jinak se za barvu domu vezme to jediné, co v rovině modelu zbylo, tedy sklo v lodžiích.

**Lodžie musí mít hloubku** (`fasady_shoda.py`): výklenek je aspoň 30 cm za zdí, balkon před ní, nebo se výplň zábradlí liší od omítky. Když neplatí nic z toho, jsou to okna.
Z několika čtení téže stěny vyhraje to, jehož mapa oken nejlíp souhlasí s kontrastem proti zdi.

**Barva domu** (`barvy.py`): odstín určuje osluněná strana ve fotogrammetrii. Uliční snímek ho smí posunout nejvýš o 0,24 v log RGB, jinak trefil strom, auto nebo souseda.
Stinná stěna, která se od osluněné liší jen tmavostí a modrým nádechem oblohy, má tutéž omítku.

**Tmavá stěna na slunci** (`barvy.py osluneni()`): cihlově červená stěna má na slunci stejný jas jako bílá ve stínu. Rozhodne natočení ke Slunci (azimut 108°) a mez
odrazivosti: kdyby byla ve stínu, musela by odrážet přes 80 % světla, a to omítka neumí. Bez toho svítily vínové domy oranžově.

**Průčelí podle kontrastu** (`fasady_kontrast.py`): novostavba s bílou omítkou nemá panelový modul, který hledají první tři čtení. Okno je obdélník tmavší než 52 % místního jasu zdi,
otvory leží nad sebou s krokem 2,5–4,2 m a sloupce musí být úplné. Díra ve snímku uprostřed zdi je hluboká řada lodžií; pás, kde je ve všech patrech něco jiného než zeď, jsou balkony.
U paneláků se kontrastem nahrazuje jen zjevně špatné čtení, bledé závěsy by ubraly polovinu oken.
Stěna o jediném patře (ustoupené patro, přístavek) nemá opakování, podle kterého by se dala ověřit: platí, když aspoň dvě okna mají stejnou horní hranu,
nezačínají pod střechou a nekončí u země. Bez těch podmínek byla polovina nálezů stín u chodníku (43 stěn, po podmínkách 14).

**Okno přes okno** (`rozvrh.py bez_prekryvu()`): dvě čtení téže stěny se nesmí jen sečíst. Větší okno zůstane, menší zmizí v patrech, kde se kryjí; dotyk do čtvrt metru se rozdělí.

**Stěna jen z lodžií** nemá omítku k odečtení a kreslila se slepá (162 stěn, 12 600 m²). Dostane barvu zbytku domu (`barvy.py jeden()`).

**Dvě stěny v jedné rovině** (`opora.py kryta()`): stěna doplněná z tvaru domu nesmí ležet přes přečtené průčelí. Čísla vad nedosahovala (okna v datech byla), ukázala ji až dvojice pohledů.

**Zem pod holým stromem** (`hriste_povrch.py`): šedé větve a hlína mají v březnu barvu asfaltu. Co je na letním snímku zelené, není zpevněná plocha.

**Příkop u zdi domu** (`teren_zdi.py`): výškopis se pod domem dopočítává mezi oběma stranami, a kde je jedna o patro výš, klesá trávník před zdí do jámy. Pás 6 m od zdi se zvedne
na naměřený povrch. Když u zdi roste keř nebo stojí násep, rozhoduje povrch těsně u zdi a zem venku ve stejné výšce do 0,6 m (celkem 2,2 km zdí, 1,3 ha).

**Kraj zpevněné plochy** (`ulice_vyska.py okraje()`): metrový rastr u zdi míchá ulici se zahradou a obrubník se vlní. Krajní dva metry a metr za obrubníkem proto pokračují
v rovině vnitřku plochy; sonda auto hlídá odchylku nad 0,25 m.

**Lesní zem** (`lesni_zem.py`): pod souvislými korunami (nad 55 % v okruhu 7 m) je les tam, kde je země na jarním snímku hnědá (a* nad −1,2). Mapa tam vede trávník nebo pole i na desítkách hektarů.

**Malovaná průčelí** (`fasady_rucne.py`): rohy věží, schodovité plochy a boxy kolem oken automat nerozezná od stínu, který k zemi plynule tmavne a modrá. Pomůže seřadit stěny podle neshody
barevného vzoru, prohlédnout je vedle snímku a zapsat do tabulky (24 stěn za čtvrt hodiny).

**Tenký drát** se nekreslí trubkou podle skutečné tloušťky: pod bod obrazu se rozpadne na tečky. Drží se na šířce bodu a o to je průhlednější (`src/stavby.js`, druh 22).

**Dvojice pohledů** (`tools/sondy/dvojice.py`): šikmý pohled na náhodný dům v aplikaci vedle téhož pohledu do fotogrammetrie. Osm domů za dvě minuty ukázalo vady, které
tisíce změřených čísel neviděly: škvíry v zaoblených zdech, střechy rozsekané na schody, šedé jehlany, černé Kaskády. Pustit po každé větší změně domů a jen vyjmenovat rozdíly.

**Narovnaný pás** (`tools/sondy/pas.py`): snímek shora otočený tak, že osa trati nebo ulice vede vodorovně, a pod ním totéž s hranicemi ploch a nátěrem modelu. Celá trať
(5,3 km) jsou dva obrázky a každá vada vynikne jako porušený vzor. Za deset minut ukázal, co měřené sondy neviděly: žlab a chodníky estakád, 21 chybějících oblouků trolejí,
58 stožárů trati z roku 2025, kolejovou spojku u Holyně. Sonda trolejí byla spokojená, protože počítala s předpokládanými závěsy: **pravidlo, které si chybějící věc samo doplní, ji nikdy nenahlásí.**

**Estakáda tramvaje** (`stavby_mosty.py estakady()`): mostovka 3D modelu města je jen spodní deska. Štěrk leží 0,2 m pod temenem kolejnice ve žlabu mezi zídkami 3,7 m od osy trati,
služební chodník 0,42 m pod temenem, římsa a červené zábradlí 6,3 m od osy. Příčný řez dal medián naměřeného povrchu podél celého mostu, šířky dal jas narovnaného snímku.

**Zem pod estakádou** (`mostni.py VYSOKO`): pod nízkým mostem jsou svahy vydlážděné, od světlé výšky 6,5 m je pod ním táž zem jako vedle.

**Průčelí se čte vcelku** (`pruceli.py zapisy()`): model města dělí dům na desítky stěn, oko ne. Popis se píše v metrech od středu průčelí a ve výškách scény podle kolmého pohledu
s mřížkou (`dvojice.py … pruceli`), rozdělení na stěny, posun pater a vodorovné řezy se dopočítají. Osm průčelí Kaskád = 109 stěn.

**Střecha se spádem je jedna střecha** (`strechy.py`): skoro vodorovné trojúhelníky spojené hranou patří k sobě; při převýšení do 0,8 m se srovnají, jinak má každý svou rovinu
a společnou atiku. Dno hmoty pod terénem se nekreslí. Barva je z fotogrammetrie přesně shora, protože letecký snímek vysoké střechy leží o metry vedle.

**Modrá stěna je většinou stín** (`barvy.py`): stín barvu ztmaví a zamodří. Stěna, která je modrá a tmavší než bílé stěny téhož domu, je bílá stěna ve stínu, i když míří k jihu.
Přehnaně odečtený stín dělá opak: růžový až hnědý nádech u stinných stěn. Modrou potvrdí jen skutečně osluněná stěna.

**Modrá čára na zemi** (`overeni.py modre()`): ze 130 nalezených nebyla modrá ani jedna: zídky, hrany střech a bílý nátěr ve stínu (31 kusů).

**Železnice** (`zeleznice.py`, `vlaky.py`, `nadrazi.py`): kolej leží na mostovce jen tam, kde v mapě vede po mostě, jinak pod mostem projíždí. Na mostovku najede plynule (do 3,6 %).
V úrovňovém přejezdu je vozovka ve výšce kolejnic, výstražník stojí vpravo 4,6 m před osou koleje a zavře se aspoň 26 s před vlakem. Hrana nástupiště 1,67 m od osy.

**Záhon prozradí léto** (`zelen_leto.py`): zpevněná plocha, která je na letním snímku zelená (2G−R−B nad 5,5 % jasu), na jarním není šedá a nemá nad sebou korunu, je záhon
nebo trávník. Modrý nádech vyřadí bazény, sytost nad 0,30 zelená auta a střechy. Ze 48 náhodných kusů jich sedělo přes 90 %.

**Cesta v lese má jednu osu** (`lesni_cesty.py`): technická mapa vede polní cestu jako parcelu vozovky, často dvě půlky vedle sebe a pár metrů vedle cesty. Osa z OSM na snímku sedí,
rozhoduje proto ona i její povrch (surface, tracktype). Pás užší než 3,9 m se zpevněným povrchem je změřená vozovka a zůstává.

**Jízdní osa patří na povrch** (`tools/uzly/jizdni.py`): osa účelové cesty z mapy bývá až 4 m vedle. Posun do strany po půlmetrech hledá dynamické programování, konce v křižovatkách drží.
Kde se jezdí a povrch chybí, chybí kus cesty v plánu, ne auto v provozu. Mosty a tunely se do míry nepočítají (kola proti terénu nad 1,6 m).

**Lodžie musí mít za sebou zeď** (`opora.py`): nad ustoupeným patrem zeď není; kontrola `balkon bez zdi` našla 619 balkonů ve vzduchu.

**Čára stání potřebuje důkaz** (`nater.py`): buď je na snímku vidět, nebo ji zakrývá auto; jinak se nekreslí (z 1 699 čar zbylo 741). Šipka se pozná shodou s šablonou (průnik/sjednocení aspoň 0,60),
hrot musí být širší než dřík.

**Koruna se měří v létě** (`koruny_leto.py`): jarní laser vidí jen větve. Průměr koruny a stromy, které v jarním modelu splynuly, dává letní fotogrammetrie; strom se přidá jen tam,
kde i jarní povrch stojí aspoň metr nad zemí (jinak byl pokácen).

**Stavba, kterou model nemá** (`dron.py navic`, `domy_mimo.py`): povrch nad 2,2 m, na snímku bez zeleně, mimo všechny domy. Porovnává se s půdorysy těles, ne se střechami:
šikmé střechy v seznamu rovných chybí.

**Odečet stínu nesmí barvit** (`barvy.py bez_nadechu()`): místo, které bylo ve stínu méně modré než zbytek stěny, by po odečtu bylo oranžové. Rozdíl menší než sám odečet je světlo, ne barva.

**Malý dům: barva ano, okna ne** (`fasady_novostavby.py`): u rodinných domů čtení ze snímku 8 cm vymýšlí lodžie ze stromů. Skutečná je jen barva omítky, okna zůstávají podle typu domu.

**Kolik lidí jde po chodníku** (`hustota.py`): podle bytů, obchodů, škol a zastávek do 150 m, ne podle toho, kolik jich má být kolem kamery.

**Porovnání tříd povrchu se snímkem po celé ploše** (zeleň na tvrdém, šeď na měkkém, souvislé kusy nad 18 m²) najde místa, kde je mapa zastaralá celá: filmové městečko,
dopravní hřiště, křižovatka u nové trati. Tam nepomůže pravidlo, plochy se kreslí podle snímku (`rucne_plochy.py`, `areal.py`, `dopravni_hriste.py`, `kulisy_film.py`).

**Schodiště na rovině** v mapě znamená, že nahoře je lávka nebo dvůr na garáži, ne chybu mapy: převýšení se bere z naměřeného povrchu, dolní konec musí sedět na terénu.

**Svislé značky** technická mapa nemá. `svisle.py` je umisťuje podle sítě ulic a zásad TP 65 (vpravo, půl metru od kraje, 2,25 m nad zemí). Je to odhad podle pravidel, ne zaměření.

**Falešné poplachy, které zůstávají** (prohlédnuté na snímku, neopravovat): „chybějící schodiště“ u domů jsou většinou dva až čtyři stupně přímo u vchodu; „přechod bez zebry“
je nátěr na hřišti, parkoviště obchodu nebo staveniště; „vchod bez cesty“ mimo sídliště je zahrada za plotem.

## Nálezy, které změnily generátor
| Datum | Sonda | Nález | Příčina | Oprava |
|---|---|---|---|---|
| 22. 12. 2026 | auto | 119 úseků ulic, 6,3 km, vede po chodníku nebo po trávě | nepoužité linie obrubníků | `plochy.py` dělí plochy liniemi, `druhy.py` je zařadí podle důkazů |
| 22. 12. 2026 | auto | 51 km čar širokých 0,5 m | šířka měřená na snímku 10 cm | `znaceni5.py`, `retezy.py` |
| 22. 12. 2026 | dron | 93 domů z mapy bez modelu, 5 ha | podklady starší než zástavba | `zastavba.py` |
| 22. 12. 2026 | tramvaj | koleje se v tunelech slévaly, zlomy výšky | nejbližší osa místo souvislé | `koleje.py` dynamické programování, `bez_zlomu()` |
| 22. 12. 2026 | tramvaj | panel místo štěrku a naopak na stovkách metrů | ručně psaná tabulka úseků | `svrsek.py` čte povrch trati ze snímku |
| 22. 12. 2026 | chodec | 72 z 94 schodišť v OSM v modelu chybí | technická mapa je nemá | `schody_osm.py` |
| 22. 12. 2026 | chodec | vchody bez cesty a bez branky | mapa vede jen veřejné chodníky | `pristupy.py`, `brany.py` |
| 23. 12. 2026 | chodec | značené trasy do Prokopského a Dalejského údolí vedou mimo síť, po které lidé chodí | síť jen pro sídliště | `site.py rozsir()`, 203 km |
| 23. 12. 2026 | auto | v ulici se 45 auty jedno | rozpoznání podle barvy na 10 cm | `auta5.py` (YOLO-OBB na 5 cm), 7 281 aut |
| 23. 12. 2026 | auto | schody ve vozovce až půl metru | výškový model z doby před stavbou, zdi u silnice | `teren_dnes.py`, `ulice_vyska.py` |
| 23. 12. 2026 | dron | 41 domů má jiný tvar, 52 zbouraných, hala mimo mapu | 3D model města je starší | `domy_dnes.py` |
| 23. 12. 2026 | dron | řady oken a stropy sousedních stěn nenavazují | podlaží se počítalo pro každou stěnu zvlášť | `rady.py`, `radky()` v `budovy.py` |
| 23. 12. 2026 | architekt | všechna hřiště mají stejný zelený koberec, žádné houpačky ani branky | druh „hřiště“ v mapě nemá povrch | `hriste_povrch.py`, `hriste.py` |
| 23. 12. 2026 | auto | 890 aut ze snímku by stálo na trávě | dvory a odstavné plochy v mapě chybí | `dvory.py` |
| 23. 12. 2026 | auto | 123 trávníků vedených jako vozovka, 0,56 ha | mapa neodděluje trávník u vjezdů | `ostrovy.py` |
| 23. 12. 2026 | tramvaj | smyčka Slivenec na náspu 4,6 m nad zemí | niveleta ze staršího výškového modelu | `koleje.py na_teren()`, kontrola `teren` v sondě |
| 23. 12. 2026 | architekt | Kaufland a ateliéry s okny kanceláří | druh stavby jen z RÚIAN | `druh_stavby.py`, `drobne.py haly()` |
| 23. 12. 2026 | chodec | přechody v lese | rytmus stínů kmenů | `znaceni2.py je_na_snimku()` |
| 23. 12. 2026 | dron | dvůr nad garáží klesá ke stěnám o 2 m | dopočet terénu procházel domy | `teren_dnes.py pruchod()` |
| 23. 12. 2026 | dron | 409 stojících staveb v modelu chybí (haly, kůlny, nové domy) | za zbouraný se bral dům bez půdorysu v technické mapě | `budovy.py`, `domy_dnes.py vyska_nad_zemi()` |
| 23. 12. 2026 | chodec | lávka přes parkoviště u obchodního centra a dalších 22 mostů chybí | 3D model města drobné mosty nemá | `mosty_navic.py`, kontrola `mosty` v sondě dron |
| 23. 12. 2026 | dron | 400 fasád sídliště bez oken nebo s jedním sloupcem | barva zdi se brala z nejklidnějšího místa sloupce, ve stínu je jím sklo | `fasady4.py`, kontrola `fasady` |
| 23. 12. 2026 | dron | 527 dvojic stěn v téže rovině problikává | hmoty složeného domu stály v sobě od země | `domy_dnes.py rozdelene()`, `budovy.py dvojita()`, kontrola `dvojite` v `tools/uzly/kontrola.py` |
| 23. 12. 2026 | dron | zahnuté domy na svahu mají tři úrovně střech místo dvanácti | blízké výšky se slévaly řetězem přes celý dům | `hmoty.py stupne()` |
| 23. 12. 2026 | dron | rodinné domy bez dostavěného patra, chybějící nástavby | práh 40 m², který malý dům nesplní; kusy do čtvrtiny střechy se neřešily | `domy_dnes.py nesedi()`, `nastavby.py` |
| 23. 12. 2026 | dron | komíny kotelen, stožáry, tobogány chybí | 3D model města má jen domy | `dominanty.py`, kontrola `dominanty` |
| 23. 12. 2026 | auto | 48 dvojic zaparkovaných aut v sobě | totéž vozidlo rozpoznané na dvou dílcích snímku | `auta0.py bez_dvojic()`, kontrola `auta` |
| 23. 12. 2026 | chodec | schody na lávku a na dva dvory chybějí | výškopis je pod nimi rovný | `schody_osm.py podle_povrchu()`, `resic.py dvory()` |
| 23. 12. 2026 | chodec | zebra na střeše, ve šrafách, přetržená stínem | posuzoval se jen rytmus pruhů | `zebry.py` |
| 23. 12. 2026 | auto | zastávkám chybí klikatá čára s nápisem BUS | útržky čar bez vzoru se zahazovaly | `v11.py` |
| 23. 12. 2026 | tramvaj | železnice v údolí neměla kolejnice | dělal se jen tramvajový svršek | `zeleznice.py` |
| 23. 12. 2026 | auto | 71 vozidel uvázlo v zúženích mezi zaparkovanými auty | dvě protijedoucí čekala každé ve svém | `src/traffic.js` |
| 23. 12. 2026 | chodec | 9 km potoků bez hladiny, skalka ve dvoře jako rybniční dno | voda jen z ploch OSM, kód 502 brán jako voda | `potoky.py` |
| 23. 12. 2026 | chodec | nový park s retenční nádrží v modelu není | nezná ho žádná mapa, jen snímek | `potoky.py PARK` (odečet ze snímku) |
| 23. 12. 2026 | auto | 78 ostrůvků, záhonů a jamek stromů zalitých asfaltem | třídění podle průměrné barvy | `ostrovy.py zpet()` |
| 23. 12. 2026 | auto | kraj K Barrandovu dělá esíčka, tráva na bílé čáře | metrové chyby technické mapy | `bile_kraje.py` |
| 23. 12. 2026 | auto | vymyšlené řady krátkých čárek uprostřed pruhů | pět úlomků stačilo na „vzor“ | `overeni.py` |
| 23. 12. 2026 | chodec | dětské dopravní hřiště je jedna zpevněná plocha | technická mapa ho nezná, OSM ano | `dopravni_hriste.py` |
| 23. 12. 2026 | chodec | křižovatka K Holyni u zastávky Holyně ze stavu před stavbou trati | mapa starší než trať | `rucne_plochy.py` |
| 23. 12. 2026 | tramvaj | nástupiště konečné Slivenec napříč výhybkou, odjezdové chybí | příjezd i odjezd na staničení 0 | `stavby_stanice.py konecna()` |
| 23. 12. 2026 | dron | filmové městečko v ateliérech jako 160 stromů na hlíně | domy bez půdorysu v mapě vypadají ve výškách jako koruny | `kulisy_film.py`, `areal.py` |
| 23. 12. 2026 | chodec | 46 mladých stromů v dlážděných kruzích a mřížích chybí | korunu bez listí laser nevidí, na snímku má stín | `stromy.py MLADE` |
| 23. 12. 2026 | tramvaj | koleje železnice vyjely na silniční mosty nad tratí, až 14 m nad zem | mostovka se hledala jen podle půdorysu | `zeleznice.py mostovky_trati()`, kontrola `zeleznice` v sondě |
| 23. 12. 2026 | auto | čáry přes karoserie a stání pod auty | lesk vozu je bílý jako nátěr; jedna rozteč pro celou dlouhou řadu | `overeni.py bez_aut()`, `stani.py useky()` |
| 23. 12. 2026 | chodec | davy v Hlubočepích a v údolí | počet chodců nezávisel na zástavbě | `hustota.py` |
| 23. 12. 2026 | dron | 30 metrů široké stěny bez jediného okna na Trnkově náměstí a u viladomů | model města končí u ustoupeného patra, průčelí stojí 2–5 m před ním | `pasy.py`, `fasady5.py`, kontrola `fasady` |
| 23. 12. 2026 | dron | domy v jiné barvě než ve skutečnosti (šedý červeně, žlutý tmavě šedě) | odstín z uličního snímku sousedního domu nebo stromu | `barvy.py`, kontrola `odstiny` |
| 23. 12. 2026 | dron | bílé domy šedé | převod jasu z leteckého modelu tmavil světlé omítky o třetinu | `barvy.py globalne()` |
| 23. 12. 2026 | architekt | lodžie tam, kde má dům okna | průměr skupiny podobných sekcí, do které stěna nepatří | `fasady_shoda.py` |
| 23. 12. 2026 | chodec | kruhové náměstí s vodním kanálem jako šikmá plocha | výškopis po metru stupně rozmaže | `namesti.py` |
| 23. 12. 2026 | auto | obrubníky u zdí a zahrad se vlní až o metr (0,8 % plochy vozovek) | metrový rastr míchá výšku ulice a zahrady | `ulice_vyska.py okraje()`, kontrola `hrboly` v sondě |
| 23. 12. 2026 | auto | dvě ulice mezi vilami jako příkop hluboký 2,8 m | laserový terén z doby výkopu, mezi stromy zbyl jen úzký pruh ulice | `teren_dnes.py` |
| 23. 12. 2026 | auto | zalesněný břeh potoka jako 3 800 m² asfaltu | mapa ho vede v jedné ploše s ulicí | `rucne_plochy.py brehy()` |
| 23. 12. 2026 | auto | proužky trávy podél kraje vozovky | zbytky po posunu kraje | `ostrovy.py prouzky()` |
| 23. 12. 2026 | chodec | v lese stojí místo stromů rozmazané snímky, pod nimi trávník | lesní stromy se kreslily jen jako vzdálené, mapa vede nálet jako trávu | `src/veg.js`, `lesni_zem.py` |
| 23. 12. 2026 | dron | 24 průčelí s rozházenými barvami a okny | malovaný vzor vypadá jako stín | `fasady_rucne.py` |
| 23. 12. 2026 | tramvaj | dráty a táhla přístřešku proti obloze jako bílé tečky | trubka tenčí než bod obrazu | `src/stavby.js` druh drát |
| 23. 12. 2026 | dron (dvojice) | skrz zaoblené zdi je vidět trávník | stěny užší než 30 cm chyběly v předpočítaných datech | `budovy.py chybejici()` |
| 23. 12. 2026 | dron (dvojice) | ploché střechy jako schodiště s atikou na každém stupni (77 tis. m²) | trojúhelníky se skládaly po 12 cm výšky | `strechy.py` |
| 23. 12. 2026 | dron (dvojice) | domy po roce 2012 mají vymyšlená průčelí, Kaskády černá (110 tis. m² fasád) | ráz nových domů měl přednost před čtením ze snímku | `budovy.py`, `kaskady.py`, `pruceli.py` |
| 23. 12. 2026 | dron (dvojice) | dva domy s vlnitými balkony jako hladké zdi | 3D model města balkony nemá | `vlny.py` |
| 23. 12. 2026 | dron (dvojice) | bílé domy světle modré, stinné strany hnědé | vržený stín brán jako nátěr, přehnaný odečet stínu | `barvy.py` |
| 23. 12. 2026 | dron (dvojice) | červené střechy školy hnědé, jehlany věží šedé, dvory na garážích jako asfalt | náklon leteckého snímku, půlení barvy k šedé | `strechy.py`, `strechy_barvy.py` |
| 23. 12. 2026 | architekt (dvojice) | hlavní budova ateliérů bez pravidelných oken a bez portiků, obchodní dům bez solárních panelů | stromy před průčelím, v mapě nejsou | `pruceli_dalsi.py`, `pamatky.py`, `dominanty.py` |
| 23. 12. 2026 | auto | osamělé modré čáry na silnici a v zahradách | bílý nátěr a zídky ve stínu | `overeni.py modre()` |
| 23. 12. 2026 | dron | 619 balkonů visí ve vzduchu nad ustoupenými patry | lodžie se kreslila podle průčelí, ne podle zdi za ní | `opora.py`, kontrola `balkon bez zdi` |
| 23. 12. 2026 | auto | šipky rozpadlé na čáry, čáry stání tam, kde žádné nejsou | řetěz čar nahradil tvar, řada aut stačila jako doklad | `nater.py`, `stani.py` |
| 23. 12. 2026 | dron (dvojice) | les je v modelu řídký, země pod ním svítí | průměr korun z jarního laseru | `koruny_leto.py`, kontrola `porost` v sondě chodec |
| 23. 12. 2026 | dron (dvojice) | 33 domů a 62 menších hmot chybí, 133 dvorů jako beton | mapa je nezná, ve výškách jsou | `domy_mimo.py`, kontrola `navic` |
| 23. 12. 2026 | dron (dvojice) | tyrkysové a oranžové skvrny na stinných stěnách | odečet stínu bez osluněné stěny na srovnání | `barvy.py nedolozene()`, `bez_nadechu()` |
| 23. 12. 2026 | dron | průčelí mimo sídliště vymyšlená podle typu, i když je fotogrammetrie vidí | snímky stěn se dělaly jen pro 452 domů z první verze | `fasady_novostavby.py` |
| 23. 12. 2026 | dron | 841 střešních oken a 55 polí panelů na šikmých střechách chybí | model střech je hladký | `stresni_okna.py` |
| 23. 12. 2026 | auto | 159 úseků, kde auto jede krajem haly nebo po trávě | osa z mapy vedle cesty, betonový dvůr veden jako stavba | `tools/uzly/jizdni.py`, `site.py okraje()` |
| 23. 12. 2026 | auto, chodec | záhony a trávníky mezi stáním zalité asfaltem (1,1 ha) | holá hlína v dubnu má barvu asfaltu | `zelen_leto.py` |
| 23. 12. 2026 | chodec | lesní cesty jako dva pásy vedle sebe, jeden z asfaltu | parcela z technické mapy a pěšina z OSM | `lesni_cesty.py` |
| 23. 12. 2026 | dron | novostavby s bílou omítkou a černými okny jsou slepé | tři čtení hledají panelový modul | `fasady_kontrast.py` |
| 23. 12. 2026 | dron | vínové domy svítí oranžově | tmavá stěna na slunci má stejný jas jako bílá ve stínu | `barvy.py osluneni()` |
| 23. 12. 2026 | dron | domy na hlavním náměstí a 13 dalších s prázdným průčelím | přes přečtenou stěnu ležela prázdná kopie doplněná z tvaru domu | `opora.py kryta()` |
| 23. 12. 2026 | dron | 162 stěn celých z lodžií bez jediného otvoru | neměly vlastní barvu a kreslení je přeskočilo | `barvy.py jeden()` |
| 23. 12. 2026 | chodec | vchody pod zemí, trávník u zdi klesá do jámy | výškopis se pod domem dopočítává mezi oběma stranami | `teren_zdi.py` |
| 23. 12. 2026 | chodec | dětské hřiště a louka pod stromy jako asfalt | šedé větve na jarním snímku | `hriste_povrch.py` podle léta |
| 23. 12. 2026 | chodec | tři schodiště na svazích u domů chybějí | nezná je mapa, jen snímek | `schody_osm.py RUCNE` |
| 23. 12. 2026 | tramvaj | kolejnice na estakádách do Hlubočep půl metru nad holou deskou, žádné oblouky, šedé zábradlí | 3D model má jen spodní desku mostu, zaměření oblouky na mostech nemá | `stavby_mosty.py estakady()`, `stavby_trat.py OBLOUKY` |
| 23. 12. 2026 | tramvaj | trať ze Sídliště Barrandov na Slivenec bez stožárů, dráty visely ve vzduchu | technická mapa je starší než trať a sonda počítala předpokládané závěsy jako skutečné | `stavby_trat.py STOZARY`, `tools/sondy/pas.py` |
| 23. 12. 2026 | chodec | šedé „asfaltové“ srázy pod vysokými mosty | pravidlo o vydlážděném svahu platilo pro každý most | `mostni.py VYSOKO` |
