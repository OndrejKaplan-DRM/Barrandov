# BARRANDOV – stav (pracovní poznámky, 22. 12. 2026)
Stránka (soukromá, vlastník Ondřej): https://claude.ai/artifact/5nbteQNwTC1hwKkD7xVfhr, slug 26c286ba-5666-4d47-ac61-b05140d1d5a9. Zveřejnění: `python3 gen/sestav.py` → /home/claude/d (164 souborů, 95 MB), publish_files ve dvou dávkách (1: vše kromě data/b_*, 2: data/b_*); při změně kódu stačí změněné js.
## Souřadnice
UTM33N, počátek O=(455400,5542500); X=E-O.x, Z=-(N-O.y), Y=výška-300. HERO = sídliště (gen/hero.py HP), okolí = mesh IPR.
## Pořadí výroby dat (gen/)
dl_* → hero, dl_hero, top, dtm, fasady, okna, prep_bud, osmras, ground, exp_bud, exp_gnd, masks, ring, trees, cars, tram, net, exp_obj, detail → **rampa.py → tunely.py → vyhlad.py → koleje_teren.py → les.py → voda.py → bus.py → bunky.py → pack.py → sestav.py**. Zálohy původních: data/teren_puvodni.bin, data/tram_puvodni.json, data/ring*_puvodni.bin. Lidé: gen/lide/ (Rocketbox v /tmp/rb, může zmizet).
## Web (web/js)
start.js (spuštění, kvalita, smyčka) → spojka.js → main.js (boot, frame, simulate) · kamera.js (let/pesky/jizda/sleduj/film, mřížka střech) · ui.js, mapa.js, zvuk.js, prohlidka.js (záběry) · trams.js (poloha = funkce času) · traffic.js (IDM, přednosti, semafory, přechody, přejezdy, autobusy) · walkers.js · people.js (kosti v textuře) · vehicles.js (modely z kódu, Fleet) · props.js (lampy, koleje, tunely, zastávky, zdi) · pocasi.js (déšť, sníh, blesky, ptáci) · voda.js · world.js, veg.js, sky.js, env.js, shadow.js, post.js, glsl.js, assets.js, worker.js.
uExp = expozice jen pro svítící věci; světla jsou předexponovaná v JS.
## Zkoušky (test/)
v.mjs (volné pohledy z JSON), sim.mjs (provoz bez kreslení), film.mjs (kontrolní arch prohlídky), ui1/ui2.mjs (rozhraní, i dotyk), cpu.mjs (čas CPU na snímek), tri.mjs (trojúhelníky). ROOT=/home/claude/d zkouší výslednou složku.
Výsledky: sim 240 s: 144 aut, žádné zaseknuté, 12 dvojic se krátce překrylo; CPU 1,7 ms (úsporná), 2,9 ms (vysoká) na snímek bez kreslení.
## Neověřeno
FPS na skutečné grafice, zvuk poslechem, skutečný telefon, spuštění v Unrealu.
## 22. 12. ráno – provoz a Unreal
- traffic.js: průjezd křižovatkou se rezervuje celý (way/gate/take), kruhové objezdy mají kapacitu, úzká místa mezi zaparkovanými auty (uz) mají přednost podle vzdálenosti. Zkouška test/sim2.mjs (průnik natočených obdélníků): 13 dvojic za 300 s při 165 autech, nikdo nestojí déle než 50 s. Stejný kód v Pythonu: ue/…/Content/Python/barrandov/provoz.py (/tmp/zk5.py: 16 běhů po 400 s bez uváznutí).
- walkers.js: plynulé otáčení u lomů chodníku, žádné přeskoky.
- Trať: gen/rampa.py + vyhlad.py opravují nájezdy na mosty (dřív sklon až 19 %).
- Vývoz pro Unreal: gen/ue/export.mjs, export_vozy.mjs, export_sit.mjs, export_data.py → /home/claude/ue/BarrandovUE/Zdroj. Po každé změně tratě/terénu/vozidel spustit znovu (pořadí: export, export_vozy, export_sit, export_data lide orient).

## 22. 12. dopoledne – dolaďování
- Artefakt: verze 1797918697-5f8d (data b_*), pak druhá dávka (kód a zbytek dat). Otisk zveřejněných souborů: /tmp/d_zverejneno.md5 (porovnat s /home/claude/d a posílat jen změněné).
- **Pořadí výroby dat teď:** … tram → rampa → tunely → vyhlad (C a D přebírají výšky od A a B!) → koleje_teren → les (dno řeky, stromy mimo vodu) → strop (výška okolí pro kameru) → masks (SDF v uzlech, navazuje mezi buňkami) → **prizemi (fas2 → fas3) → vchody (adresy → dveře, vyřadí okna) → exp_bud (čte fas3)** → bunky → pack → sestav.
- Opravené chyby: bílé kruhy na fasádách při kolmém pohledu (pow ze záporného čísla), tramvaje končící na Barrandově jely až 3 m pod kolejí, terén prorůstal kolejemi, obrubníky na hranicích buněk nenavazovaly, dveře zadního článku tramvaje na špatné straně, řeka zmizela v síti, kamera mimo sídliště pod terénem.
- vchody.js: 665 vchodů podle adresních míst (450 u paneláků), tabulky s čísly, světlo do lampové mapy, hledání adresy v mapě, karta domu s adresami.
- fasady.py: orientace stěn se teď rozhoduje i podle výšky střech po obou stranách (strana()); 4 043 stěn z 14 695 bylo focených zevnitř (hlavně ustupující patra) a mělo nesmyslnou texturu. prep_bud.py: místa bez dat už nejsou černá.

## 22. 12. – závěr
- Artefakt: verze **1797923858-1b5b** (168 souborů). Unreal projekt odeslaný jako BarrandovUE.zip (153 MB), zabalený z /home/claude/ue/BarrandovUE (bez Saved a __pycache__).
- semafory.js: řízená je jen křižovatka u uzlu 173, ostatní návěstidla blikají oranžově. V Unrealu materiál M_Semafor + aktéři B:Semafor.
- veg.js: holé stromy mají na kartách listí větvičky (vetvicky(), valec() = osvětlení tenkého prutu); dálkové snímky opar z větviček. Stejně M_Listi v Unrealu.
- world.js seasonG: trávník podle období, skvrny, sedmikrásky a pampelišky do 17 m. Tráva nemá Fresnelův lesk (sss > .15).
- env.js uAmbK: okolní světlo zvednuté podle modelu IES (test/amb.mjs), u nízkého slunce ×1,7, u vysokého ×1,3.
- **Úsporná kvalita měla blízké fasády černé** (poloviční textura × souřadnice v plném rozměru) → uTs. Vždy zkoušet i `v.mjs usporna`.
- Déšť při MSAA kreslil záporné (černé) čárky → clamp.
- Shadery: žádné derivace ani texture() uvnitř podmínek (kvůli D3D11 ve Windows), vše předem nebo textureLod/textureGrad. Překlad běží souběžně už během stahování (main.js prekl/prelozeno), 43 programů, za běhu se nepřekládá nic.
- Unreal: v uzlech Custom žádné fwidth (Nanite), stopa bodu se počítá ze vzdálenosti. Nanite čte jen UV0–3.
- Zkoušky navíc: test/start.mjs (popisky načítání), test/ostre.mjs (ostrá smyčka), test/prg.mjs (počet shaderů).
