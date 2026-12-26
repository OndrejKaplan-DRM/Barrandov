# Zvuky: skutečné nahrávky CC0 a syntéza jako záloha

Co hraje: kroky podle povrchu, ptáci podle měsíce a hodiny, štěkot, známky a dech psů, děti a míč u hřiště, hovor lidí, kočárek, sekačka, listí, déšť,
hrom, potok, cvrčci, ruch města ve dne a v noci, průjezdy aut, autobusů a tramvají, zvonek a dveře tramvaje, jízda uvnitř tramvaje, zvony v 12 a 18 h
a zkouška sirén první středu v měsíci ve 12 h. Bez nahrávek hraje dál syntéza ze `src/zvuk.js`.

**Zvuky nikdo neposlouchal.** Výběr stojí na měření, na síti CLAP a na spektrogramech. Rozhodne až Ondřejovo ucho.

## Odkud jsou
Freesound přes datovou sadu `benjamin-paine/freesound-laion-640k` (Hugging Face), jen licence CC0 1.0. Seznam 126 nahrávek s autory a odkazy:
`docs/zvuky_autori.csv`. Tramvaje, zvonek, dveře, jízda uvnitř, siréna, kroky a dav jsou z velké části z Prahy (školní nahrávky žáků Panské).

## Postup výroby (`tools/zvuky/`, mezivýsledky v `$ZVUK`, výchozí `/home/claude/zvuk/`)
1. `popisy.py`: z 1 352 souborů datové sady přečte jen popisy (228 212 nahrávek CC0) → `popisy.parquet`.
2. `stahni.py 5`: kandidáti podle `skupiny.py` (výrazy, zákazy, délky) → `fs/*.flac`, 817 kusů, 2,1 GB.
3. `vyber.py rozbor`, `vyber.py vyber`: rozstříhá události, změří šum, přebuzení a pásmo, porovná s větou sítí CLAP → `vyber.json`.
   Ruční zásahy jsou ve `skupiny.py`: `RUCNE` (určené nahrávky, případně od které vteřiny) a `VEN` (vyřazené).
4. `sestav.py`: propust, srovnání hlasitosti, bezešvé smyčky, MP3 → `web/data/zvuky.json`, `zvuky.mp3`, `dl_*.mp3`, `smy_*.mp3` (25 souborů, 5,6 MB).
5. `rec.py`: detektor hlasu a rozpoznávání řeči. Do hry nesmí žádná srozumitelná řeč ani hlášení namluvené skutečným hlasatelem.
6. `PCM=1 node test/nahravky.mjs` a `posud.py`: jedenáct situací se vykreslí bez reproduktoru a síť řekne, jak zní.

## Jak se hraje (`src/nahravky.js`)
- Krátké zvuky jsou v jednom souboru; průjezdy, hrom, siréna, zvony, dveře a smích se načtou, až když jsou potřeba, a po dvou minutách ticha se uvolní.
- Průjezd auta a tramvaje je načasovaný tak, aby vrchol hlasitosti padl na nejbližší bod dráhy; po tu dobu syntéza vozu ztichne.
- Hlasitost smyček se mění nejvýš čtyřikrát za vteřinu.
- Uvnitř tramvaje nejsou slyšet ptáci a syntetický motor jen drží výšku tónu podle rychlosti.

## Pasti
- Název nahrávky neručí za obsah a síť CLAP dá občas přednost kusu, kde hledaný zvuk zaniká v šumu (holub, hřiště, průjezd): prohlédnout spektrogram.
- Vlastní vůz je pro syntézu nejbližší tramvaj na vzdálenost 0 a přehlušil by nahrávku.
- Podmínka `a < b` je u NaN vždy nepravda: špatně pojmenovaný směr vozu prošel až do zvuku a ten se zastavil.
