# Zadání a připomínky (nejnovější nahoře)

Stav: ☐ neuděláno, ◐ rozdělané, ☑ hotové (aktualizuj při každé změně).

## 2. 1. 2027, 13:50 – uzavření sešny („tohle bude náš výchozí materiál, který budeme dál vylepšovat“)
- ☑ Předávka, paměť sešny do repa (`docs/PAMET.md`, `docs/predavky/`), kontrola standardů, zápis do deníku.
- ☑ Fotky reálného Barrandova uložené na tvorbu předmětů, testy věrohodnosti a zpřesnění struktur (větev `fotky`, `docs/FOTKY.md`).
- ☐ Ondřejova kontrola verze 3.0.0 (`docs/KONTROLA.md`); nálezy mají přednost.

## 2. 1. 2027, 02:16 – připomínka deníku
- ☑ Zapisovat hned při události; od 1:22 do 2:10 v deníku nic nebylo.

## 1. 1. 2027, 14:48 – grafika po fázích („nikoli v jedné iteraci, ale ve více“)
- ☑ Pán tlačí kočárek a vznáší se 5 m nad ním (fáze 0).
- ☑ Roh Alberta nevypadá jako ve skutečnosti (fáze 0); ověřit má Ondřej na místě.
- ☑ Práce na grafice po fázích přesně podle návrhu od Gemini: `docs/SPEC.md`, fáze 0 až 6, verze 2.4.0 až 3.0.0.

## 25. 12. 2026, 03:18 – chodec („teď jsem prošel cizím člověkem“, „šipkou nahoru jsem začal létat“)
- ☑ Lidmi se nedá projít: jsou pevní, po chvíli tlačení ustoupí, v běhu se leknou (`src/chodec.js`, zkouška `test/chodec.mjs`).
- ☑ Létání: tlačítko Vystoupit, zmizení vozu a šipka v záběru prohlídky u země přepínaly do letu; teď vždycky končí na zemi.
- ☑ Chůze jako člověk: 6 km/h, běh 16 km/h, krok 0,8 m, výskok půl metru, pomaleji do kopce a do schodů, na strmý svah se nevyleze. Tempo jde v Nastavení zrychlit.
- ☑ Schody a lávky bez děr (propadalo se v pruzích po metru a ve spárách u podest).
- ☑ Po Vltavě se nechodí, plave se; z bazénu se dá vylézt.
- ☑ Lampy, lavičky, koše, kontejnery, skříně, semafory a stojany jsou pevné (dřív se jimi procházelo).
- ☑ Ostatní chodci: vyhýbají se sobě i překážkám, chodí ve dvojicích, k zastávce přicházejí po chodníku; oblečení v celých kusech jedné barvy, přirozená pleť.
- ☑ Hráč má vlastní tělo a stín.
- ☑ Podívat se z pozice chodce na další věci: psi a kočárky, zvuky blízkých lidí (skutečné nahrávky, ucho je ještě neslyšelo), vchody (po schodech až ke dveřím).

## 25. 12. 2026, 03:14 – dvanáct technik podruhé, s popisy
- ☑ Zesílit šest slabších (dvojice bez / s ukládá `test/obraz.mjs`): Procedural Noise, Normal Mapping, Ambient Occlusion, Fresnel Rim Light, Volumetric Fog („dust and haze“), Emissive Bloom („glowing objects“).

## 25. 12. 2026, 03:04 – technická a katastrální 3D mapa, rozcestník
- ☑ Režim bez grafiky (`docs/VYKRES.md`; skutečný průběh sítí server města nevydává, je jen odhad): turistická a katastrální mapa, vrstevnice, inženýrské sítě, nemovitosti, ulice, čísla ulic a nemovitostí, kóty, nákresy interiérů, celý Barrandov technicky. „Ukázat, z čeho jsi vycházela.“
- ☑ Čím tmavší, tím jistější; světlejší šedá = odhad (byty, některé sklepy, garáže, podchody).
- ☑ Úvodní rozcestník: „Barrandov - Architektonická 3D struktura“ a „Barrandov - virtuální procházka“.
- ☑ Psát do deníku a číst ho; navrhnout úpravy skillů (25. 12. navrženy `mesto-z-dat`, `headless-webgl-testing`, `krajina-povrch-webgl`).

## 24. 12. 2026, 15:33 – dvanáct grafických technik
Každá jde v Nastavení → Techniky obrazu vypnout a porovnat; zkouška `test/obraz.mjs` ukládá dvojice bez / s.
- ☑ Procedural Noise (skvrny, praskliny, stékance), ☑ Normal Mapping, ☑ Roughness Map (Poly Haven, CC0), ☑ Ambient Occlusion.
- ☑ Soft Shadows (okraj podle vzdálenosti stínící hmoty; Vysoká a Ultra), ☑ Subsurface Scattering (listí, tráva, sníh, kůže).
- ☑ Planar Reflection (hladiny, od Střední), ☑ Water Caustics (bazény, kanál, potoky), ☑ Fresnel Rim Light (postavy proti slunci).
- ☑ Volumetric Fog (od Střední), ☑ Emissive Bloom, ☑ ACES Tone Mapping (doladěné proti sedmi uličním fotkám).

## 24. 12. 2026, 13:46 – orientační detaily („je to stále lepší a lepší“)
- ☑ Pouliční lampy skutečných typů (výšky ze stínů, na hlavních ulicích dvouramenné) a semafory s výložníkem na K Barrandovu.
- ☑ Antény na střechách: stožáry operátorů i malé domovní.
- ☑ Barevné pruhy na komínech kotelen.
- ☑ Cedule: směrové tabule, billboardy, označení provozoven (jen druh, bez značek).
- ☑ Kresby na štítech domů: na stejném místě a ve stejné velikosti vlastní malba bez textu (loga a reklamní grafika firem se nepřekreslují).
- ☑ Interiéry tramvají podle fotek.
- ☑ Zápis do deníku.

## 24. 12. 2026, 01:35 – důvěryhodnost detailů („model je už docela dobrý“, zatím neměl možnost ho projít)
- ◐ Schody dolů na nástupiště u Tilleho náměstí jsou divné, most tam má jiné zábradlí než ve skutečnosti.
- ◐ Chaplinovo náměstí: prohnutá zeď místo svislé a v ní zanořený automat na lístky („odchlíplá tapeta“).
- ☑ Najít fotky těchto veřejných míst a podle nich složit zábradlí a schodiště: nejprostší tvar, nejvýš jeden dva zlomy, po stranách zeď nebo zábradlí.
- ◐ Drobné detaily: styl, poloha a výška zábradlí.
- ◐ Lesík u zastávky Poliklinika Barrandov: hustý, neprůhledný a hůř prostupný, teď vypadá jako sad v moderním parku.
- ☑ Tramvaje: okna, dveře a tvar podle fotek skutečných vozů.
- ◐ Povrchy: šeď, patina, nepravidelnost, hrubé zrno, reliéf, zašlost, špína. Město teď vypadá vyřezané z mramoru a vápence.

## 23. 12. 2026, 20:26 – srážky („koukám na obrázky, docela dobrý“)
- ☑ Zavřenými dveřmi tramvaje (a autobusu) se nedá projít, zvenku ani zevnitř; otevřenými se nastupuje a vystupuje prostě chůzí.
- ☑ Auto i tramvaj hráče srazí, když nestihnou zabrzdit: řidič má reakční dobu a skutečnou brzdnou dráhu, delší na mokru a na sněhu.
- ☑ Jsou rizikem i pro ostatní chodce: rozhlížejí se, počkají, pospíší si nebo uskočí; koho vůz zasáhne, ten upadne a po chvíli vstane. Bez krve.
- ☑ Zápis do deníku, srovnání se standardy.
- ☑ Nalezeno cestou: tramvaje stály podle jízdního řádu v sobě, obě smyčky měly jednu kolej místo tří a přejezdy nevěděly o linkách 12 a 15.

## 22. 12. 2026, 16:49 – víceúrovňová místa („obrovský skok vpřed oproti prvotnímu nástřelu“)
- ☑ Pod mostem přes Štěpařskou nemůže být příčná cesta s autem, jsou tam jen schody k zastávce.
- ☑ Projít všechna podobná místa: mosty, tunely, podchody, podjezdy, zastřešená místa, podloubí, výklenky; dohledat z více zdrojů nejpravděpodobnější tvar.
- ☑ Skript napojený na několik nástrojů pro další podobné případy → `docs/UZLY.md`.
- ☑ Stejně jednoduché budovy: garáže, Alza boxy, technické budovy, přístavky, přístřešky na vozíky.

## 22. 12. 2026, 13:48 – vzhled paneláků
- ☑ Ani zkomolené fotkou, ani sterilní bez stínu a reliéfu.

## 22. 12. 2026, 11:39
- ☑ Paměť sešny do repa, standardy a deník. ◐ Podklady pro skill k Unreal Enginu (`docs/unreal/POZNATKY.md`).

## 22. 12. 2026, 11:32 – po první verzi („na první nástřel ok, ale čekal jsem víc“)
- ☑ Chodci a auta se zrychlí se zrychleným časem.
- ☑ V tramvaji se jde otočit dovnitř vozu.
- ☑ V tunelu není bariéra.
- ☑ Most přes Štěpařskou a lávka pro pěší u Lidlu.
- ☑ Tvary budov: patra, okna, vchody, zábradlí a barvy čisté a dopočítané podle stavebních zvyklostí.
- ☑ Silnice, cesty a chodníky bez zvlnění a falešných ostrůvků zeleně.
- ☑ Kulisy a zjednodušené sousední čtvrti až na hranici Barrandova.
- ☑ Ovládání jako ve 3D střílečkách, i s vlastním nápadem (nástroje v ruce, dron).
- ◐ Spustitelný soubor ke stažení (GitHub Actions → Releases).
- ◐ Všechno co nejrealističtější; vylepšit prakticky každou věc.
- ☑ Co dělá jinak Matthew Berman (`docs/BERMAN.md`).

Pochváleno (nerozbít): čísla popisná a názvy ulic, tramvaje, jízdní řády a provoz, půdorys a vrstevnice, denní doba, první tvary stromů,
keřů a aut, nastavení kvality.

## 22. 12. 2026, 01:28 – první zadání
„S využitím Unreal Enginu pro mě naprogramuj simulaci Barrandova. Mapu, ulice, auta, lidi, počasí, tramvaje, paneláky… Chci něco
ultrarealistického, co každého ohromí mírou dokonalosti a promyšlenosti.“ Samostatná práce bez otázek.

## Pět sond (22. 12. 2026, 21:40)
Každá sonda sleduje svůj obor, najde nesrovnalosti a navrhne opravy grafiky, mapy, vrstevnic, povrchů a průchodů. Postup i referenční data ukládat jako podklad pro skill.
☑ Všech pět sond běží a opravy jsou v generátoru (čísla, pravidla a seznam nálezů `docs/SONDY.md`, poslední měření `docs/sondy/*.json`).
◐ Dispozice bytů a podzemní garáže jsou odhad podle typu domu, počtu bytů a roku dokončení (`docs/ARCHITEKT.md`), ne skutečné plány.
◐ Stromy v čase: poloha a rok zaměření z technické mapy proti dnešní koruně (24 % zaměřených stromů už nestojí); srovnání s konkrétním starým snímkem, třeba z roku 2008, udělané není.

| Sonda | Co má hlídat (zkráceně z Ondřejovy zprávy) |
|---|---|
| **1 auto** (jako Street View) | povrch vozovek, značení, pruhy, zebry, křižovatky, parkoviště, provoz. Vady: nápadné zakřivení, strom nebo zelený ostrov ve vozovce, plocha, která se „nemůže rozhodnout“ mezi trávou a silnicí, klínovité poškození a zlom, auto tam, kde nejde projet, cikcak čáry a krajnice, zastávka s jinými rozměry než obvyklé. Srovnat s dobře čitelnými úseky. Jsou přechody všude, kde to dává smysl? Odpovídají čáry pravidlům silničního provozu? |
| **2 tramvaj** | koleje na sebe hladce navazují, troleje, tunely, točna, křížení s chodníkem a silnicí; zastávky „tam“ a „zpět“ nejsou nápadně posunuté nebo daleko od sebe |
| **3 chodec** (nejvíc práce) | cesty z turistických map a leteckých snímků z různých let; stálé × proměnlivé prvky (stromy z roku 2008 × dnes, zimní snímky); přesná poloha stromů, laviček, automatů, košů, zábradlí, sloupů; cesty dávají smysl ve svahu (schody), podbíhají domy, navazují na přechody, vedou do Prokopského, Dalejského údolí a Chuchelského háje; ke každé budově se dá dojít, z chodníku jsou vidět vchody (50 m domů bez dveří = chyba); u malé zástavby brány a branky |
| **4 dron** | domy jako celek: střechy (sokl, dveře, okno, komín, světlík, výtahová šachta), balkony (skoro každý byt, pravidelně), schodiště, výtahy a okna, která je osvětlují, vchody a podchody |
| **5 architekt** | málo typových prvků → odhad vnitřku všech budov (dispozice, plocha bytů, sklepy, chodby, výtahy, podzemní garáže i z počtu bytů a aut); zatřídění budov (byty, obchody, herny, hřiště, parkoviště, garáže, náměstí, zastávky, nebytové prostory, supermarkety, školy, úřady, domy, bytovky) a promítnutí do mapy |

Omezení: Mapy.cz a Google Maps zakazují obkreslování, jako náhrada otevřená data (IPR Praha, ČÚZK, OpenStreetMap, RÚIAN).

