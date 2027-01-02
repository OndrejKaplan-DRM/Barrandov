# Changelog

Formát podle Keep a Changelog, verze podle SemVer.

## [3.1.1] – 2027-01-02

### Opraveno
- **Mříže v přízemí, věci na lodžiích, vyklopená křídla oken a bleskosvody** jsou v úsporné kvalitě zpátky. Verze 3.1.0 je vynechala spolu s prací, kterou šetřila.

## [3.1.0] – 2027-01-02

Rychlost vykreslování: kreslí se jen to, co je z daného místa opravdu vidět. Obraz zůstává stejný.

### Přidáno
- **Zakrývání:** co je celé schované za domem, skálou nebo kopcem, se nekreslí. Počítá se ve stejném snímku jen z místa oka, takže při otočení hlavy nic nemizí ani nenaskakuje.
- **Výběr po kusech** pro všechny vrstvy: povrch, domy, stavby, balkony, pražce, předměty, zeleň, auta, lidé, psi, skály, značky i okolní krajina. Co je menší než bod obrazu, odpadne.
- **Panel Měření vykreslování** v Nastavení: trojúhelníky, kreslení, co a proč odpadlo, čas snímku, procesoru a grafiky, rámečky a zmrazený záběr. Tlačítko **Změřit rychlost** projede čtyři trasy a dá výsledek ke zkopírování.

### Změněno
- **Trojúhelníků v obraze je v úsporné kvalitě o 69 % míň** (1,19 → 0,37 mil.), ve střední o 63 %, ve vysoké o 54 %. Volání kreslení na celý snímek kleslo na třetinu (úsporná 734 → 233).
- **Stíny** dostává každá kaskáda jen to, co do ní patří (úsporná 1,20 → 0,36 mil. trojúhelníků).
- **Lehčí shadery pro úspornou kvalitu:** povrch a fasády dají stejný obraz za zlomek práce. Výlohy a spáry paneláků jsou lehčí ve všech kvalitách.
- Přepínání podrobnosti má mrtvou zónu, na hranici nic nebliká.
- Nahodilé skvrny a opadaná omítka jsou na domech jinde než ve 3.0.0 (levnější šum).

## [3.0.0] – 2027-01-02

Fáze 6 grafické přestavby, poslední: obloha, opar, mokro a světlo. Všech šest fází ze `docs/SPEC.md` je hotových.

### Přidáno
- **Počasí „Po dešti“:** země je mokrá po skvrnách, v kalužích se zrcadlí domy, okna a lampy, asfalt ztmavne a mezi mraky prosvítá slunce.
- **Zatažená obloha má kresbu:** modrošedá břicha mraků a světlé kraje podle uličních fotek místo jednolité béžové. Platí i pro úspornou kvalitu.
- **Opar:** modré světlo se rozptyluje nejvíc, takže vzdálené kopce za řekou modrají a krajina má plány.
- **AgX** jako volba vedle ACES (F10): jemnější přechod do světel a klidnější barvy.

### Opraveno
- **Soumrak už není tma.** Odhad osvětlení od oblohy byl po západu slunce až čtrnáctkrát mimo, takže se clona neotevřela a pak jas najednou skočil.
- Clona se ve tmě otevírá i v noci, jen méně, aby noc zůstala nocí.
- Odrazy oken na mokré zemi neprskají po bodech.
- Odjezdová tabule není po skoku na jiné místo půl vteřiny prázdná.

## [2.9.0] – 2027-01-02

Fáze 5 grafické přestavby: auta, mobiliář a lidé.

### Přidáno
- **Čistá a špinavá auta:** každé auto je jinak dávno umyté. Prach sedí na prazích, za koly a na zádi, v zimě je to bělavá sůl, v kolech brzdový prach. Zrcátka odrážejí ulici, ne jen oblohu.
- **Kontejnery** mají čtyři podoby řady: srovnané, pootočené, s nedovřeným víkem, s krabicemi a pytli. Plast je vybledlý a odřený.
- **Nic nestojí úplně svisle:** lampy se odchylují nepatrně, sloupky, tabule a značky víc. Předměty na ulici mají splash od země a stékance.
- **Lidé a psi mají pod nohama měkký stín**, takže se ani pod mrakem nevznášejí. Na svahu stojí níž to chodidlo, které je níž. Chodí různě rychle, rozdíl je až 30 %.
- **Zastávka Geologická podle fotky z kabiny:** nohy na koncích nosníku, hustá lana ze stožáru, zuby na okraji střechy, namodralé sklo, zábradlí na betonových patkách, vitríny.
  **Odjezdové tabule s hodinami** ukazují skutečné odjezdy podle jízdního řádu.
- **Přejezd za Geologickou** má oranžový sloup lampy, bílé zděné pilířky a zákaz vstupu.
- **Kůra stromů** má zblízka hřebeny a mech a v parcích stojí břízy s bílou kůrou.

### Opraveno
- Lidé v oknech tramvají už nejsou ploché obrázky a skla vozů 15T a autobusů jsou tónovaná; v noci vnitřek vozu nepřepaluje obraz.
- Po spodní hraně aut neběží bílé tečky.
- Kruhy světlé hlíny kolem stromů v lese zmizely.

## [2.8.0] – 2027-01-02

Fáze 4 grafické přestavby: zeleň a skály.

### Přidáno
- **Jaro, které sedí na skutečnost:** na dubnovém leteckém snímku je vidět, co kde kvete. 57 sakur a slivoní kvete růžově, přes 490 třešní a trnek bíle a 260 zlatic žlutě, každá na svém místě.
- **Podzim po druzích:** javor mléč, červený javor, lípa s břízou, jasan a dub mají vlastní barvy i dobu opadu. Alej je jeden druh, dvě jsou podle podzimních fotek.
- **Vápencové skály** jsou z tenkých zvrásněných a rozlámaných vrstev jako skutečná Barrandovská skála, s nerovnými spárami, světlými lomy a tmavými stékanci.
  Pod stěnou leží suť, na římsách rostou trsy trávy a na jaře kvete tařice skalní.
- **Střešní zahrada u rotundy** na Trnkově náměstí: dva stromky, keře, pergola a pás kačírku.
- **Hlína**, kde se chodí: jedenáct vyšlapaných pěšinek odečtených ze snímku a okolí kmenů v trávníku. U zdí a obrubníků je tráva delší, sekačka tam nedosáhne.

### Opraveno
- **Větve už chodcům nevisí v obličeji:** stromy u chodníků, parkovišť a silnic mají koruny vyvětvené do dvou metrů a víc.
- 164 stromů, které na leteckém snímku nejsou (střechy, kontejnery, staveniště), zmizelo.
- Ve větru se kývou větve, kmen stojí.
- Holá místa v trávníku už nejsou zelená.

## [2.7.0] – 2027-01-01

Fáze 3 grafické přestavby: okna, vnitřky a obchodní parter.

### Přidáno
- **Obchody mají skutečný parter:** asi 80 stěn místo tří. Kde je v mapě provozovna, tam jsou výlohy s rámy, dveřmi a vnitřkem podle oboru: samoobsluha, drogerie a lékárna, pekárna, květinářství,
  oděvy, vinotéka, knihovna, nářadí a elektro, kavárna a restaurace s barem, kadeřnictví, prádelna, kancelář, fitness. Nápisy říkají jen druh, bez značek.
- **Byty mají sedm druhů pokojů:** obývák, kuchyň s linkou, ložnice, dětský pokoj, pracovna s knihami, jídelna a prázdný byt. Uprostřed stojí stůl, lampa nebo monitor, takže je za sklem hloubka.
- Večer padá z výloh světlo na chodník a po zavření zhasne. Kuchyně svítí bíleji, ložnice tlumeně, obchody studeně.
- Květináče na parapetech, venkovní rolety, sítě proti hmyzu, mírně zvlněný odraz ve dvojskle.
- Dům z rezavého plechu u náměstí na konci Štěpařské podle fotek.

### Opraveno
- **Přes sto vchodů bylo schovaných uvnitř domů**, na stěnách nad střechou nižší části. Teď jsou na stěnách, které stojí na zemi; s nimi i nápisy obchodů.
- Nápisy nad domy s pilíři už pilíře neřežou.

## [2.6.0] – 2027-01-01

Fáze 2 grafické přestavby: materiály a stárnutí. Barvy jsou změřené proti 21 uličním fotkám ze stejných míst.

### Přidáno
- **Asfalt jde s ulicí:** vyjeté stopy kol, překopy napříč, podélné výkopy, zalité spáry a praskliny, pás béžového prachu u obrubníku. Každá ulice má vlastní osu a staničení.
- **Obrubníky** se spárami, ulámanými hranami, mechem a šmouhami od pneumatik; poklopy v betonovém prstenci s rezavým rámem.
- **Hlubočepy a staré domy:** vápenná omítka s opadanými místy, pod kterými je cihla nebo kámen, vlhký pruh u země, šambrány, římsa a sokl z lomového vápence.
  Cihlová věž zámečku u smyčky, bílý domek u trati, statky s okny místo plechových hal.
- **Tašky:** každá má jiný odstín, tu a tam je vyměněná, na severní straně roste mech.
- **Okna po bytech:** hnědé, antracitové a zažloutlé rámy tam, kde si je nechal vyměnit jeden byt.
- Druh dlažby podle fotek (parkety, růžová, litý asfalt), rozevřené pilíře tramvajové estakády.

### Opraveno
- **Nezateplené paneláky** mají šedobéžová průčelí a hnědé štíty a atiku; dřív je přepálený letecký snímek dělal bílé nebo žlutohnědé. Severní štíty nejsou zelené.
- Zatažený den je světlejší a ve stínu se oko přizpůsobí (nejvýš o 1,35 EV).
- Červená věž na Trnkově náměstí je méně křiklavá.
- **Chodci u hran zdí a v podchodech:** berou povrch, po kterém jejich cesta vede; ze 6,5 m visících cest je nula. Kočárky nejezdí tam, kde metr před člověkem chybí zem.
- Zaparkovaná auta se nepřekrývají ani o kousek (o 23 méně z 6 853).

## [2.5.0] – 2027-01-01

Fáze 1 grafické přestavby: terén, skály, trať a hmoty domů.

### Přidáno
- **Vápencové skály** místo zelených kopců: 8,9 ha stěn s vrstvami, prasklinami a převisy (Barrandovské skály, okraj Prokopského údolí, zářezy drah).
- **Trať podle snímků z kabiny a snímku 5 cm:** tvarované betonové pražce, dřevěné na estakádách, pojistné úhelníky, betonové zídky s výřezy, červená roura, dřevěná protihluková stěna,
  štěrk, kostky, cihlová dlažba a tráva na správných úsecích, černé stožáry a převěsy v Hlubočepích, ojeté hlavy kolejnic, tmavý starý žlab podél trati.
- Čtyři nové domy u Devonské podle fotek, severní průčelí a terasy domu na Trnkově náměstí.

### Opraveno
- **U opěrných zdí už nejsou hromady a zuby:** výška se na každé straně zdi bere z vlastní strany (4 385 → 2 167 m v měřidle, zbytek jsou skutečné svahy).
- V zastávkách štěrk nezakrývá pražce. Svahy u železnice jsou zarostlé, štěrk leží jen pod kolejemi.
- Nikdo nechodí po trati: dvě cesty zakreslené v mapě do osy koleje zmizely.

### Výkon
- Odraz na hladině se počítá, jen když je hladina opravdu vidět. Nejnáročnější místo ve vysoké kvalitě: 1 345 → 960 volání kreslení, 10,9 → 6,9 mil. trojúhelníků.

## [2.4.0] – 2027-01-01

Fáze 0 grafické přestavby (`docs/SPEC.md`): závazné zadání, rozpočet výkonu a vady, které našel Ondřej.

### Opraveno
- **Lidé stojí na zemi.** Chodci si nesli výšku místa, kde se objevili, a muž s kočárkem se vznášel pět metrů nad ním. Na mostech, v podchodech a na schodech teď mají plynulou výšku.
- **Roh domu s Albertem na Trnkově náměstí:** otevřený rám s jediným pilířem na špici, trojúhelníkové terasy, průřezy v atice; obě průčelí červené věže a rotunda podle fotogrammetrie.
- **Albert v Lamačově ulici:** cihlové pilíře před zdí, zelené rámy, skleněná stěna přes dvě podlaží, vnitřek prodejny za sklem, žluté pásy (bez log).
- Kočárky nejezdí po schodech a na prudký svah.

### Přidáno
- Měřidlo fází: 14 míst s uliční fotkou a 4 pohledy, pokaždé stejné světlo, k tomu počty kreslení a čas procesoru.

## [2.3.1] – 2026-12-26

### Opraveno
- Keře nerostou z dlažby, vozovky ani uprostřed cest (přes tři tisíce kusů).

## [2.3.0] – 2026-12-26

### Přidáno
- **Psi:** sedm plemen, krok a klus podle měření skutečných psů, čichání, čekání u nohy, sed, prověšené vodítko. Ráno a pozdě večer jich potkáš nejvíc.
- **Kočárky:** hluboký, sportovní a golfky; nejezdí po schodech a nedají se srazit. Karta člověka ukáže, koho vede nebo veze.
- **Skutečné zvuky** místo syntézy: 126 nahrávek CC0, velká část z Prahy. Kroky podle povrchu, ptáci podle měsíce a hodiny, psi, děti a míč u hřiště, hovor, kočárek, sekačka,
  listí, déšť, hrom, potok, cvrčci, průjezdy aut, autobusů a tramvají, zvonek a dveře, jízda uvnitř tramvaje, zvony v 12 a 18 h, siréna první středu v měsíci ve 12 h.

### Opraveno
- Vchody: po schodech se dojde až ke dveřím (podesta pod stříškou byla neviditelná zeď), schody sahají k zemi, přes dveře nevede zábradlí balkonu, skříně stojí vedle podesty.
- Zaparkovaná auta nestojí ve zdech, stromech, kontejnerech, přede dveřmi ani na přechodech; stojany na kola nezavazí na schodech.
- Lidé nechodí skrz zaparkovaná auta a kontejnery, obejdou je; psi jdou mimo vozovku.
- Pád hry při dotyku s kočárkem. Dvě chybějící lampy.

### Zkoušky
- `test/vrstvy.mjs` hlídá, co se s čím překrývá v hotovém světě; `test/venceni.mjs`, `test/psi_pohyb.mjs`, `test/nahravky.mjs`, vchody v `test/chodec.mjs`.

## [2.2.0] – 2026-12-25

### Přidáno
- **Rozcestník** na začátku: „Barrandov - Architektonická 3D struktura“ a „Barrandov - virtuální procházka“. Přepnutí zachová místo, druhý režim stojí.
- **Technická a katastrální 3D mapa** (popis `docs/VYKRES.md`): 57 vrstev ve dvanácti skupinách, čím tmavší čára, tím jistější údaj. Vrstevnice po 1 a 5 m, 11 051 parcel s čísly,
  115 tisíc zaměřených čar technické mapy, 4 868 domů s patry, 137 tisíci okny a čísly, mosty, tunely, koleje, 20 tisíc znaků inženýrských sítí s odhadem průběhu, stromy, turistické značky,
  chráněná území, kóty domů a ulic, výšky křižovatek, schody (počet × výška / šířka stupně), síť S-JTSK, odhad bytů, schodišť, sklepů a garáží.
- V technické mapě: karta domu a parcely (bez vlastníků), rozložení domu po patrech, Rentgen jako lupa, Pod povrch, měření vzdáleností a ploch, svislý řez, hledání, filtr jistoty,
  podklady po jednom („Z čeho jsem vycházela“), Perspektiva, Axonometrie, Půdorys, barvy sítí a značek jako přepínač.
- Šest technik obrazu znovu a silněji: zastínění koutů pod auty, u obrubníků a pat zdí (GTAO), skutečná hloubka spár dlažby a kostek s vlastním stínem, zkosené hrany panelů,
  zarostlé kraje cest, prach u obrubníků, skvrny a žvýkačky, na podzim spadané listí, světlomety aut, autobusů a tramvají svítící na vozovku, zdi i lidi, kužele lamp v mlze,
  ranní mlha v údolí Vltavy a Prokopského potoka, prach a chmýří ve slunci, světlý obrys korun a lidí proti slunci.
- Pevní lidé, lampy, lavičky a další předměty; chůze, běh a skok podle skutečnosti, vlastní tělo a stín hráče, plavání, pády, vyhýbání chodců.

### Opraveno
- Pěšky se už nedá omylem vzlétnout; schody a lávky nemají pro chodce díry.
- Schody, zábradlí a zdi zastávek podle fotek, lesík u Polikliniky hustý a hůř průchozí, terén u opěrných zdí a podest.

## [2.1.0] – 2026-12-24

Pět sond (auto, tramvaj, chodec, dron, architekt) proměřilo svět proti snímkům, technické mapě a laserovému měření; opravy jsou v generátoru, ne ve výsledku.

### Přidáno
- Srážky: vozy jsou pevné, zavřenými dveřmi tramvaje a autobusu se neprojde a otevřenými se nastupuje a vystupuje chůzí. Řidiči mají reakční dobu a brzdnou dráhu,
  zvoní a troubí; koho nestihnou, toho srazí. Chodci se před vozem zastaví, pospíší si nebo uskočí, sražený upadne a vstane. Jde vypnout v Nastavení.
- Obě smyčky mají tři koleje s výhybkami, dlažbou a stožáry s lany do středu, tramvaje v nich čekají na skutečných odstavných kolejích.
- Estakády do Hlubočep se štěrkovým žlabem, služebními chodníky, červeným zábradlím a 21 oblouky; 58 stožárů a kolejová spojka na trati do Slivence.
- Klávesa J zkopíruje odkaz na místo, kde právě jsi.
- 65 domů postavených po vydání podkladů, 41 domů v dnešním tvaru, 52 zbouraných pryč; terén opravený na 33 ha (navážky, zářezy, dvory nad garážemi).
- 7 281 zaparkovaných aut rozpoznaných na snímku 5 cm, dvory a odstavné plochy pod nimi.
- Vodorovné značení ze snímku 5 cm: čáry se skutečným vzorem a šířkou, šipky, přechody, stíny, čáry stání; svislé značky podle sítě ulic.
- 40 dětských hřišť s houpačkami, skluzavkami a pískovišti, sportoviště s čárami, brankami a koši, dvě atletické dráhy, minigolf.
- Druh a barva dlažby, povrch hřišť, povrch trati a zálivy autobusů ze snímku.
- Druh každé stavby, byty na patře, dispozice a odhad podzemních garáží v kartě domu.
- Haly se sekčními vraty, obchody s proskleným vchodem, výlezy na střechu nad schodišti, hlavice odvětrání na skutečných místech.
- Chodci i na značených trasách do Prokopského, Dalejského a Chuchelského háje (síť 203 km), 72 schodišť z mapy, brány a branky v plotech.

- 23 mostů a lávek, které 3D model města nemá, mezi nimi lávka přes parkoviště u obchodního centra; schody na ni a na dvory nad garážemi v Devonské.
- 409 staveb, které technická mapa nezná, ale stojí: haly, kůlny, novější domy.
- Železnice v Prokopském údolí a u Vltavy: kolejnice, pražce, mostky, nástupiště s tabulemi; vlaky S6, S65, S7 a rychlíky podle jízdního řádu PID, přejezdy s výstražníky a závorami.
- Dalejský, Prokopský a další potoky s hladinou a korytem, nový park s retenční nádrží.
- Značka zastávky autobusu s nápisem BUS na 13 místech, ochranné ostrůvky přechodů, místa pro přecházení.
- Zahrady šesti mateřských škol, 22 zahradních bazénů.
- Komíny kotelen (sedm čtveřic rour, 15 až 31 m), stožáry operátorů, zvonička, tobogány AquaDreamu, kříže, boží muka, pomníky, hodiny, vedení 22 kV.
- Filmové městečko v areálu ateliérů: hradby s cimbuřím, hrad, brána s mostkem, 77 domků, městská ulice z průčelí a lešení; skutečné cesty, štěrk a louky kolem.
- Dětské dopravní hřiště s uličkami, kruhovým objezdem, zebrami, semafory a značkami v dětské velikosti.
- Příjezdové a odjezdové nástupiště konečné Slivenec s přístřešky; nová křižovatka K Holyni u zastávky Holyně.
- 46 mladých stromů v dlážděných kruzích a mřížích, osázené záhony, skalka s jezírky a balvany.
- Ustoupená patra, strojovny, světlíky a vzduchotechnika na 50 střechách, měděná věžička obchodního centra.
- 39 průčelí, která 3D model města nemá (lodžie a nižší patra před ustoupeným posledním patrem): dům na Trnkově náměstí, terasové domy, čtyři viladomy.
- Trnkovo náměstí: kruhové stupně, vodní kanál s mostky, kašna, terasa s hvězdou, lavičky kolem stromů.
- Skutečná průčelí i mimo jádro sídliště: 407 větších domů má okna, lodžie a barvy ze snímků stěn, 1 552 rodinných domů a garáží skutečnou barvu omítky.
- 33 domů a 62 menších hmot, které mapa nezná, ale ve výškách a na snímku stojí; 133 dvorů s trávou a dlažbou místo betonu.
- 841 střešních oken a 55 polí slunečních panelů na šikmých střechách, 333 řad panelů na 28 plochých (Lidl, haly v Holyni, školy), dalších 46 zahradních bazénů.
- Hustší lesy a skutečně široké koruny podle letní fotogrammetrie, keře v záhonech.
- Symboly vozíčku na vyhrazených stáních, šrafy a další nátěr, který nezapadá do žádného vzoru.
- Dvanáct technik obrazu, každá jde zvlášť vypnout v Nastavení: Procedural Noise, Normal Mapping, Roughness Map, Ambient Occlusion, Soft Shadows, Subsurface Scattering,
  Planar Reflection, Water Caustics, Fresnel Rim Light, Volumetric Fog, Emissive Bloom, ACES Tone Mapping.
- Orientační detaily: lampy podle typu a výšky změřené ze stínů, antény a satelity, vysílače na věžácích, pruhy na komínech, cedule provozoven, billboardy a malby na štítech (vlastní motivy bez značek).
- Vnitřky tramvají 15T a T3R.P podle fotek: sedadla, madla, označovače, displeje, stanoviště řidiče, cestující.
- Semafory pěti křižovatek se společným cyklem, stožáry s výložníkem, návěstidla pro chodce; auta i lidé jimi se řídí.
- Čerpací stanice se střechou na sloupech, stojany a obchodem; park se závěsnými lavicemi v oblouku; pergola se stoly.
- Větve bezlistých stromů a řasy vysoko nad mraky.

### Změněno
- Obloha má odstín a jas změřený z uličních fotek a za jasna se otáčí s pohledem, mraky mají skutečný tvar kup; vyvážení bílé podle světlých domů na fotkách.
- Omítky, beton, asfalt a dlažba mají špínu, stékance, záplaty a zrno; syrové panely mají spáry podle skutečného rozměru dílů.
- Zastávky tramvaje podle fotek: přímá schodiště s podestami, svislé zdi, zábradlí v krajní barvě a výšce, rampy, přístřešky.
- Lesík u Polikliniky je hustý podrost, skrz který není vidět a projde se jen pěšinami.
- Tramvaje 15T a T3R.P mají skutečný tvar čela, oken a dveří.
- Zaparkovaná auta mají skutečné barvy ze snímku (odstín dělený barvou země vedle vozu).
- Lidí na chodnících je tolik, kolik jich v okolí bydlí; v údolí jde po cestě jen pár.
- Přechody vedou od obrubníku k obrubníku a leží přesně na nátěru ze snímku.
- Řady oken a stropy sousedních stěn v jedné rovině; plynulý podélný profil ulic; vozidla se drží mezi skutečnými obrubníky.
- Vozidla mají čtvrtou úroveň podrobnosti pro dálku; za okny a otevřenými dveřmi tramvají, autobusů a vlaků je vidět vnitřek se sedadly a cestujícími.
- Vzdálená krajina se kreslí ze čtvrtiny trojúhelníků a stahuje o 4 MB méně, obraz se neliší: kvalita Úsporná kreslí při chůzi 0,8–1,35 místo 1,4–2,5 milionu trojúhelníků na snímek.
- Tramvaj drží odstup od vozu před sebou; když ji něco zdrží, zpoždění cestou dohání a v zastávce s dlouhým nástupištěm otevře i na druhém místě.

### Opraveno
- Při spuštění v noci se nevykreslilo nic (chyběla hloubková textura stínů); zatažená noc byla černá místo městské záře.
- Čerpací stanice, stříšky a pergola stály jako plné betonové kvádry.
- Popisek tlačítka Celá obrazovka ukazoval klávesu baterky; nápověda, nabídka a obsluha kláves mají jeden seznam. Uložené nastavení mimo rozsah se srovná.
- Tramvaje podle jízdního řádu stály v sobě (839 dvojic za den, teď žádná); auta a chodci na přejezdech nevěděli o linkách 12 a 15.
- Barevné výplně mezi okny paneláků (131 na 55 domech) a skvrnitý oranžový plášť haly ateliérů; pruhy na štítech mají skutečnou barvu místo vínové, 158 vymyšlených oken na barevných stěnách zmizelo.
- Černá, nazelenalá, krémová a růžová průčelí tam, kde je na snímku stín stromu nebo oblohy (147 stěn na 98 domech): bílé domy jsou bílé i na stinné straně, šedá škola není žlutá.
- Okna, která na stěně končila šikmým řezem (1 527 klínů stěn sloučených se sousedním), a větve stromů trčící ze zdí (446 stromů stálo uvnitř domů).
- Díry ve stěnách: mezi sekcemi paneláků chyběly štíty a 2 077 stupňů střech mířilo opačně, takže bylo z výšky vidět skrz dům.
- Opěrné zdi, které mapa nevede jako zeď (81 zdí, 3,9 km): u nástupišť na Chaplinově náměstí lezla dlažba po stěně jako záclona. Pět podest pod pergolou, kde byla díra, a zábradlí lávky, které přehradilo horní konec schodů.
- Terén u zdí domů bez příkopů, okna v ustoupených patrech a žádné okno přes okno, zem pod vysokými mosty není dlažba, kolejnice v dlažbě nemizí.
- Záhony a trávníky mezi stáním a u domů (1,1 ha), které byly zalité asfaltem, protože hlína v dubnu vypadá jako starý asfalt; podle letního snímku.
- Lesní a polní cesty jsou jeden pás štěrku nebo hlíny po skutečné ose, ne parcela asfaltu a vedle ní pěšina.
- Auta ve dvorech a na účelových cestách nejezdí krajem haly ani po trávě; osa cesty se srovná s povrchem.
- 619 balkonů viselo ve vzduchu nad ustoupenými patry; tyrkysové a oranžové skvrny na stinných stěnách.
- Směrové šipky podle šablon místo úlomků čar (157), čáry stání jen tam, kde je vidět nebo je zakrývá auto.
- Osmina fasád sídliště byla bez oken nebo s jedním sloupcem: 400 stěn (68 tisíc m²) přečtených ze snímku znovu; parkovací dům má svou fasádu.
- Domy složené z několika hmot problikávaly (stěny přes sebe) a každá hmota měla jinou omítku a okna; zahnuté domy na svahu mají skutečných
  dvanáct úrovní střech místo tří; rodinné domy s dostavěným patrem.
- Kraj vozovky vede aspoň za bílou čáru (67 míst, kde dělal esíčko); přerušované čáry se skutečným vzorem; 78 ostrůvků, záhonů a jamek stromů zpět; růžová dlažba stání.
- Zaparkovaná auta v sobě, keře v trávníku dvorů nad garážemi, černé postavy v dálce.
- Smyčka Slivenec jezdila na náspu nad zemí; ulice vedly po chodnících a po trávě; trávníky u vjezdů byly asfalt; přechody v lese, na střechách a ve šrafách; supermarket s okny kanceláře; označník Štěpařská otočený napříč ulicí.
- Vozidla uvázlá v zúženích mezi zaparkovanými auty.
- Barvy domů: tam, kde odstín z uličního snímku patřil sousednímu domu nebo stromu, platí fotogrammetrie; bílé domy už nejsou šedé; stinná strana domu má tutéž omítku jako osluněná.
- Velké stěny bez oken u terasových domů, lodžie nakreslené místo oken, výkladce a prosklený parter obchodů.
- V lese stojí zblízka skutečné stromy s listím a stínem (dřív rozmazané snímky), pod nimi je listí místo trávníku (63 ha).
- Obrubníky u zdí a zahrad se nevlní; dvě ulice mezi vilami už nejsou příkopy; břeh potoka není asfaltový.
- Dráty a táhla přístřešků jsou v dálce hladké čáry, ne řady teček.
- Domy postavené po roce 2012 mají skutečná průčelí ze snímku (dřív vymyšlená): Kaskády s balkony v pěti barvách, dva domy s vlnitými balkony, bloky z grafitových cihel.
- Hlavní budova filmových ateliérů s řadami oken, cihlovými halami a dvěma portiky; solární panely na obchodním domě.
- Ploché střechy bez schodů, červené krytiny a jehlany věží ve své barvě, zelené dvory na garážích, zaoblené zdi bez škvír.
- Dalších 37 průčelí přesně podle snímku: Kaskády, škola se žlutými rámy oken, barevné věže, klín věže u náměstí s lodžiemi přes dvě patra, rastr světlých pásů v dlažbě náměstí.

## [2.0.0] – 2026-12-22

### Přidáno
- Povrch ze zaměřených ploch technické mapy: rovné hrany, skutečné obrubníky, značení, schody.
- Čisté fasády podle pater, sloupců oken, lodžií a barev; vchody s čísly, balkony, zábradlí, střechy.
- Most přes Štěpařskou, lávka u Lidlu a dalších 46 mostů, podchody, průchody, podloubí, garáže, výdejní boxy, čerpací stanice, stání na vozíky.
- Sousední čtvrti a trať až na hranici Barrandova (4,5 × 2,8 km).
- Ovládání jako ve střílečce: skok, běh, přikrčení, nástroje v ruce, dvojklik na místo, dron, řízení auta.
- Interiéry tramvaje, autobusu a auta s rozhlížením po voze.
- Program pro Windows bez instalace.
- Nástroj na víceúrovňová místa (`tools/uzly/`) a kontrola světa.

### Změněno
- Zrychlený čas zrychlí i auta a chodce.
- Nová auta, stromy, mraky, tráva a zvuky; méně volání kreslení.

### Opraveno
- Bariéra v ústí tunelu, falešná cesta pod mostem, ostrůvky zeleně ve vozovce, stěny domů naruby v sousedních čtvrtích.

## [1.0.0] – 2026-12-22

- První verze: sídliště z leteckých snímků, tramvaje podle jízdního řádu, projekt pro Unreal Engine 5. Popis `docs/STAV_v1.md`.
